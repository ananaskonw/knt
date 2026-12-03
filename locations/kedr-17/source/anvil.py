"""Edit a private 1.12.2 Forge seed, preserving registry IDs and the taiga around it."""
import gzip
import io
import json
import struct
import zipfile
import zlib
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import nbtlib as n
import numpy as np

from materials import specification
X0, Z0 = -288, 208
LOW, HIGH, H = -16, 112, 128
N = HIGH - LOW
S, F = 70, 40  # Floor block elevations (the walking surface is one higher).


def unpack(a):
    v = np.asarray(a, dtype=np.int8).view('u1')
    b = np.empty((len(v), 2), 'u1')
    b[:, 0], b[:, 1] = v & 15, v >> 4
    return b.reshape(16,16,16)


def packed(a):
    v = a.reshape(-1).astype('u1')
    return n.ByteArray(((v[1::2] << 4) | (v[::2] & 15)).view('i1'))


def payload(f):
    out = io.BytesIO()
    f.write(out)
    return out.getvalue()


class Region:
    def __init__(self, path):
        raw = path.read_bytes()
        self.records = {}
        for i in range(1024):
            p = int.from_bytes(raw[4*i:4*i+3], 'big') * 4096
            if p:
                length, = struct.unpack_from('>I', raw, p)
                assert raw[p+4] == 2
                self.records[i] = raw[p+5:p+4+length]

    def encode(self):
        head, data = bytearray(8192), bytearray()
        for i, blob in sorted(self.records.items()):
            rec = struct.pack('>IB', len(blob)+1, 2) + blob
            sectors = (len(rec)+4095)//4096
            assert sectors < 256
            struct.pack_into('>I', head, 4*i, (2+len(data)//4096)*256+sectors)
            data.extend(rec.ljust(sectors*4096, b'\0'))
        return head + data


class World:
    def __init__(self, base):
        self.level = n.load(Path(base)/'level.dat')
        if int(self.level['Data']['RandomSeed']) != 1986111703 or 'Player' in self.level['Data']:
            raise ValueError('Use the unmodified dedicated-server survey seed described in the field guide.')
        ids = self.level['FML']['Registries']['minecraft:blocks']['ids']
        self.ids = {str(t['K']): int(t['V']) for t in ids}
        self.names = {v:k for k,v in self.ids.items()}
        self.region = Region(Path(base)/'region/r.-1.0.mca')
        self.blocks = np.zeros((H,N,N), dtype='uint16')
        self.chunks = {}
        self.micro, self.entities = {}, {}
        self.materials, self.material_index = ['air'], {'air':0}
        self.sunshield=set()
        self.host = self.state('littletiles:blocklittletiles')
        for z in range(LOW,HIGH,16):
            for x in range(LOW,HIGH,16):
                cx, cz = (X0+x)//16, (Z0+z)//16
                i = cx%32 + (cz%32)*32
                c = n.File.parse(io.BytesIO(zlib.decompress(self.region.records[i])))
                self.chunks[x,z] = (i,c)
                for section in c['Level']['Sections']:
                    y = int(section['Y'])*16
                    if y>=H: continue
                    a = np.asarray(section['Blocks']).view('u1').astype('uint16').reshape(16,16,16)
                    if 'Add' in section: a |= unpack(section['Add']).astype('uint16') << 8
                    self.blocks[y:y+16,z-LOW:z-LOW+16,x-LOW:x-LOW+16] = (a << 4) | unpack(section['Data'])

    @lru_cache(maxsize=None)
    def state(self, material):
        spec, tint, _ = specification(material)
        if tint is not None:
            raise ValueError(f'{material} is a LittleTiles finish, not a full block')
        ns, name, *meta = spec.split(':')
        return (self.ids[ns+':'+name]<<4) | (int(meta[0]) if meta else 0)

    def fill(self,x1,y1,z1,x2,y2,z2,m):
        """Inclusive block bounds. Architecture is laid down before the miniature work."""
        target=self.blocks[y1:y2+1,z1-LOW:z2-LOW+1,x1-LOW:x2-LOW+1]
        if self.micro and np.any(target==self.host):
            for dy,dz,dx in np.argwhere(target==self.host):
                self.micro.pop((x1+dx,y1+dy,z1+dz),None)
        target[:] = self.state(m)

    def block(self,x,y,z,m):
        self.blocks[y,z-LOW,x-LOW] = self.state(m)
        self.micro.pop((x,y,z),None)
        self.entities.pop((x,y,z),None)

    def at(self,x,y,z):
        return int(self.blocks[y,z-LOW,x-LOW])

    def material(self,m):
        if m not in self.material_index:
            self.material_index[m] = len(self.materials)
            self.materials.append(m)
        return self.material_index[m]

    def bits(self,x1,y1,z1,x2,y2,z2,m):
        """Half-open, world-space sixteenths. A later fitting trims an earlier one."""
        if x1>=x2 or y1>=y2 or z1>=z2: return
        mi = self.material(m)
        for y in range(y1//16,(y2-1)//16+1):
            for z in range(z1//16,(z2-1)//16+1):
                for x in range(x1//16,(x2-1)//16+1):
                    key=(x,y,z)
                    a=self.micro.get(key)
                    if a is None:
                        if mi==0: continue
                        old=self.at(x,y,z)
                        # Inlays in full blocks keep the original backing.
                        if old and old!=self.host:
                            ns=self.names[old>>4]
                            if ns in ('minecraft:water','minecraft:flowing_water','minecraft:trapdoor','minecraft:ladder',
                                      'minecraft:stone_brick_stairs','chisel:ironpane'):
                                continue  # Keep fluid, connections, collision and interactive state native.
                            bg=0 if ns=='minecraft:tallgrass' else self.material(ns+(':'+str(old&15) if old&15 else ''))
                        else: bg=0
                        a=self.micro[key]=np.full((16,16,16),bg,'u1')
                        self.blocks[y,z-LOW,x-LOW]=self.host
                    a[max(0,y1-16*y):min(16,y2-16*y),max(0,z1-16*z):min(16,z2-16*z),
                      max(0,x1-16*x):min(16,x2-16*x)]=mi

    def entity(self,x,y,z,kind,**fields):
        self.entities[x,y,z]=n.Compound(id=n.String(kind),x=n.Int(X0+x),y=n.Int(y),z=n.Int(Z0+z),**fields)

    def sign(self,x,y,z,face,lines):
        self.block(x,y,z,'wall_sign:'+str(face))
        self.entity(x,y,z,'minecraft:sign',**{'Text'+str(i+1):n.String(json.dumps({'text':s},ensure_ascii=False))
                                              for i,s in enumerate((lines+['']*4)[:4])})

    def finish(self, path):
        from geometry import mesh
        chunk_tiles=defaultdict(list)
        emit=np.zeros_like(self.blocks,'i1')
        for (x,y,z),a in self.micro.items():
            if self.at(x,y,z)!=self.host: raise ValueError(f'full block overwrote fittings at {(x,y,z)}')
            groups=mesh(a)
            if not groups:
                self.blocks[y,z-LOW,x-LOW]=0
                continue
            tiles=n.List[n.Compound]()
            for mi, boxes in groups.items():
                spec,tint,glow=specification(self.materials[mi])
                ns,name,*meta=spec.split(':')
                assert ns+':'+name in self.ids, spec
                t=n.Compound(block=n.String(spec))
                if len(boxes)==1: t['box']=n.IntArray(boxes[0])
                else: t['boxes']=n.List[n.IntArray]([n.IntArray(b) for b in boxes])
                if tint is not None: t['color']=n.Int(tint-0x1000000)  # opaque ARGB
                if glow:
                    t['glowing']=n.Byte(1)
                    emit[y,z-LOW,x-LOW]=max(emit[y,z-LOW,x-LOW], 15 if self.materials[mi] in ('tube','ice','aqua') else 13 if self.materials[mi]=='phosphor' else 10)
                tiles.append(t)
            self.entity(x,y,z,'minecraft:littletilestileentity',grid=n.Int(16),content=n.Compound(tiles=tiles))
        for (x,y,z),e in self.entities.items(): chunk_tiles[(x//16*16,z//16*16)].append(e)
        sky,light,height=self.lighting(emit)
        for (x,z),(i,chunk) in self.chunks.items():
            c=chunk['Level']
            c['HeightMap']=n.IntArray(height[z-LOW:z-LOW+16,x-LOW:x-LOW+16].ravel())
            c['LightPopulated']=n.Byte(1)
            # Only authored tile entities are inside the rebuilt footprint.
            existing=[e for e in c['TileEntities'] if self.at(int(e['x'])-X0,int(e['y']),int(e['z'])-Z0) not in (0,self.host)
                      and (int(e['x'])-X0,int(e['y']),int(e['z'])-Z0) not in self.entities]
            c['TileEntities']=n.List[n.Compound](existing+chunk_tiles[x,z])
            c['Entities']=n.List[n.Compound]()
            c.pop('TileTicks',None)
            sections=n.List[n.Compound]()
            for y in range(0,H,16):
                sl=np.s_[y:y+16,z-LOW:z-LOW+16,x-LOW:x-LOW+16]
                b=self.blocks[sl]; ids=b>>4
                if not b.any(): continue
                sec=n.Compound(Y=n.Byte(y//16),Blocks=n.ByteArray((ids&255).astype('u1').ravel().view('i1')),
                               Data=packed(b&15),SkyLight=packed(sky[sl]),BlockLight=packed(light[sl]))
                if ids.max()>255: sec['Add']=packed(ids>>8)
                sections.append(sec)
            c['Sections']=sections
            self.region.records[i]=zlib.compress(payload(chunk),6)
        self.set_spawn()
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
            for name,data in [('level.dat',gzip.compress(payload(self.level),mtime=0)),('region/r.-1.0.mca',self.region.encode())]:
                info=zipfile.ZipInfo('Kedr-17/'+name,date_time=(1986,11,17,4,12,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                out.writestr(info,data)
        return len(self.micro)

    def lighting(self,light):
        ids=self.blocks>>4
        opacity=np.full(4096,15,'i1')
        for name in ('air','glass','clear','stained_glass','iron_bars','glass_pane','ladder','trapdoor','wall_sign','standing_sign','web','tallgrass','deadbush','brown_mushroom','red_mushroom','vine','torch','carpet','stone_button','spruce_fence','iron_trapdoor','redstone_torch','rail','double_plant','chest','stone_brick_stairs','stone_stairs','stone_slab','spruce_stairs','littletiles:blocklittletiles','chisel:ironpane'):
            opacity[self.state(name)>>4]=0
        for name,k in [('leaves',1),('leaves2',1),('water',3),('flowing_water',3),('minecraft:ice',3)]:
            opacity[self.state(name)>>4]=k
        op=opacity[ids]
        for x,y,z in self.sunshield: op[y,z-LOW,x-LOW]=15
        sky=np.zeros_like(light)
        direct=np.full((N,N),15,'i1')
        height=np.zeros((N,N),'i4')
        for y in reversed(range(H)):
            direct=np.maximum(0,direct-np.where((direct<15)&(op[y]==0),1,op[y]).astype('i1'))
            sky[y]=direct
            use=(height==0)&(op[y]>0)
            height[use]=y+1
        for m,k in [('lamp',15),('glowstone',15),('torch',14),('redstone_torch',7),('lava',15),('flowing_lava',15),('lit_redstone_lamp',15)]:
            light[ids==self.state(m)>>4]=k
        attenuation=np.maximum(op,1)
        for a in (sky,light):
            for _ in range(15):
                reach=a.copy()
                for axis in (0,1,2):
                    b=np.swapaxes(a,0,axis); r=np.swapaxes(reach,0,axis)
                    np.maximum(r[1:],b[:-1],out=r[1:])
                    np.maximum(r[:-1],b[1:],out=r[:-1])
                new=np.maximum(a,reach-attenuation)
                if np.array_equal(new,a): break
                a[:]=new
        return sky,light,height

    def set_spawn(self):
        d=self.level['Data']
        x,z=X0+55,Z0+77
        y=1+max(h for h in range(S-6,S+8) if self.at(55,h,77)!=0)
        d.update(LevelName=n.String('КЕДР-17  /  Kedr-17'),SpawnX=n.Int(x),SpawnY=n.Int(y),SpawnZ=n.Int(z),
                 DayTime=n.Long(12280),Time=n.Long(12280),GameType=n.Int(2),allowCommands=n.Byte(1),
                 Difficulty=n.Byte(0),raining=n.Byte(0),thundering=n.Byte(0))
        for k,v in {'doDaylightCycle':'false','doWeatherCycle':'false','doMobSpawning':'false','mobGriefing':'false',
                    'doFireTick':'false','randomTickSpeed':'0','spawnRadius':'0','keepInventory':'true'}.items():
            d['GameRules'][k]=n.String(v)
        d['Player']=n.Compound(Pos=n.List[n.Double]([x+.5,y+.05,z+.5]),Rotation=n.List[n.Float]([136.,2.]),
                    Motion=n.List[n.Double]([0.,0.,0.]),OnGround=n.Byte(1),Dimension=n.Int(0),Health=n.Float(20),
                    foodLevel=n.Int(20),Air=n.Short(300),Fire=n.Short(-20),playerGameType=n.Int(2),
                    Inventory=n.List[n.Compound](),abilities=n.Compound(flying=n.Byte(0),mayfly=n.Byte(0),mayBuild=n.Byte(0),
                    invulnerable=n.Byte(0),instabuild=n.Byte(0),flySpeed=n.Float(.05),walkSpeed=n.Float(.1)))
