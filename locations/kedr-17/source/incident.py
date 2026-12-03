"""Small, local traces join the two occupations of the site: shift B and the later survey."""
import json
from math import sin,pi
from random import Random
import nbtlib as n
from anvil import F,S
from geometry import Part
from fittings import debris,lamp,meter,rail
from science import placard


def book(slot,title,author,pages):
    return n.Compound(Slot=n.Byte(slot),id=n.String('minecraft:written_book'),Count=n.Byte(1),Damage=n.Short(0),
                      tag=n.Compound(title=n.String(title),author=n.String(author),resolved=n.Byte(1),
                      pages=n.List[n.String]([n.String(json.dumps({'text':s},ensure_ascii=False)) for s in pages])))


def cabinet(w,x,y,z,face,title,items):
    w.block(x,y,z,'chest:'+str(face))
    w.entity(x,y,z,'minecraft:chest',CustomName=n.String(title),Items=n.List[n.Compound](items))


def papertrail(w):
    cabinet(w,50,S+1,53,3,'ДЕЖУРНЫЙ / Gate register',[book(12,'Entry 41 — night freight','T. Sokolova',[
        'FORESTRY DISTRICT 04\nGate copy / 16 Nov 1986\n\n22:10. No timber left the yard. We still weighed six loaded wagons. I entered them as empty.',
        '03:48. The crane bell rang from the shed. There is no bell on that crane. Misha left his tea on the sill.',
        'For the relief: enter the red container with the missing leaf. Keep left at the wheel. The hoist has no floor. Use the stairs.'])])
    cabinet(w,47,F+1,27,5,'ОПИСЬ 6 / Accession index',[book(10,'Folio 6 / carbon copy','I. Korin',[
        'KEDR-17 / COPY 3\n17 XI 1986\n\n03:51 — Three beds made ready. No names supplied.\n04:08 — Reference sample B goes blue before the field comes on.',
        '04:12 — Both tape drives stop in the same centimetre of oxide. The control watch still ticks. The physician has signed the column for yesterday.',
        'Evacuation pencilled in: opposite the split cylinder, follow the low amber service lamps. A ladder runs up beside the old stump.'])])
    cabinet(w,28,F+1,74,2,'ПОСТ 06 / Returned effects',[book(14,'No return traffic','Survey party / field copy',[
        'Second entry. We parked the black car behind the lorry. No snow or leaves had settled on the bonnet of either.',
        'All three lamps over the ward are cold. The receiver in Cell Two is warm. Leave it on its pegs. We are going back by the forestry hatch.'])])


def clock(p):
    p.cylinder(0,0,0,11,2,'gunmetal','z');p.cylinder(0,0,2,9,1,'enamel','z')
    for i in range(12):
        from math import cos
        a=i*pi/6;x=round(7*sin(a));y=round(7*cos(a));p.box(x,y,3,x+1,y+1,4,'ink')
    p.line((0,0,4),(6,2,4),1,'gunmetal');p.line((0,0,4),(4,-3,4),2,'redlead')


def relay(w):
    # One iron rivet circulates in a six-hopper ring. No commands or global tick function.
    for i,(x,z,meta) in enumerate(((38,50,3),(38,51,3),(38,52,4),(37,52,2),(37,51,2),(37,50,5))):
        w.block(x,F+6,z,'hopper:'+str(meta))
        items=n.List[n.Compound]()
        if i==0:items.append(n.Compound(Slot=n.Byte(0),id=n.String('minecraft:iron_nugget'),Count=n.Byte(1),Damage=n.Short(0)))
        w.entity(x,F+6,z,'minecraft:hopper',Items=items,TransferCooldown=n.Int(7))
    w.block(39,F+6,50,'unpowered_comparator:1')
    w.entity(39,F+6,50,'minecraft:comparator',OutputSignal=n.Int(0))
    w.block(40,F+6,50,'iron');w.block(40,F+5,50,'redstone_lamp')
    p=Part(w,40,F+5,50)
    for x in (0,14):p.box(x,-2,0,x+2,0,16,'gunmetal')
    for z in (0,4,8,12):p.box(2,-1,z,14,0,z+1,'steel')


def period_details(w):
    rng=Random(19861117);y=F+1
    # Cold joints, old form ties and repair patches; rust descends from a specific fastening.
    for z in (7,40):
        p=Part(w,21 if z==40 else 45,S+1,z+1 if z==40 else z,0 if z==40 else 2)
        for bay in range(6):
            if z==40 and bay in (2,3):continue
            for k in (0,63):p.box(bay*64+k,0,0,bay*64+k+1,73,1,'rain')
            for xx in (6,48):
                for yy in (9,36,64):
                    x=bay*64+xx
                    p.box(x,yy,0,x+2,yy+2,1,'gunmetal')
                    if (xx+yy+bay)%3==0:p.box(x,yy-5-bay,0,x+1,yy,1,'oxide')
            if bay%2:
                p.path([(bay*64+22,43,0),(bay*64+25,37,0),(bay*64+24,30,0),(bay*64+30,26,0)],1,'rain')
            p.box(bay*64,47,0,bay*64+62,48,1,'spall')
    p=Part(w,38,S+2,41)
    p.box(0,0,0,67,15,1,'patina');p.text(4,4,1,'ТАРА / 04','chalk')
    # Scrap canopy and a wall of power boxes explain the off-centre loading door.
    p=Part(w,40.6,S+1,41)
    for x in (0,19):
        p.box(x,3,0,x+16,29,6,'patina');p.box(x+2,5,6,x+14,26,7,'jade')
        p.box(x+10,15,7,x+12,19,8,'steel')
        for k in (7,10,13):p.box(x+3,k,7,x+9,k+1,8,'rubber')
        p.path([(x+5,29,3),(x+5,35,3),(x+9,39,1),(x+9,50,1)],2,'gunmetal')
    p=Part(w,22,S+1,41);p.text(2,11,0,'НОРМА','rain')
    for x,z,t in ((43,52,0),(30,41,0),(36,42,0),(37,54,0)):
        p=Part(w,x,S+1,z,t)
        for k in range(7):
            xx=rng.randrange(25);zz=rng.randrange(4)
            p.box(xx,0,zz,xx+rng.randrange(2,7),1,zz+2,'spall')
    for x,z in ((45,60),(11,30),(18,2)):
        p=Part(w,x,S+1,z)
        for j in range(12):
            xx=rng.randrange(8,18);zz=rng.randrange(4,12)
            p.line((xx,0,zz),(xx+rng.randrange(-4,5),rng.randrange(4,12),zz+1),1,'mossfelt')
    # Telegraph feeders track the old road, then stop at a torn service drop.
    poles=[(58,78,7),(47,66,7),(40,51,8),(42,41,7)]
    for i,(x,z,h) in enumerate(poles):
        p=Part(w,x,S+1,z);p.box(4,0,4,10,h*16,10,'timber');p.box(-7,h*16-8,4,22,h*16-5,10,'wood')
        for dx in (-4,18):
            p.box(dx-1,h*16-5,6,dx+2,h*16,9,'steel')
            for yy in (-3,0):p.cylinder(dx,h*16+yy,7,3,1,'mint')
    for i in range(len(poles)-1):
        a,b=poles[i],poles[i+1];p=Part(w,0,S+1,0)
        for dx in (-4,18):
            pts=[]
            for k in range(11):
                t=k/10
                pts.append((round(16*(a[0]+t*(b[0]-a[0])))+dx,
                            round(16*(a[2]+t*(b[2]-a[2]))-sin(pi*t)*(12+i*2)),
                            round(16*(a[1]+t*(b[1]-a[1])))+7))
            p.path(pts,1,'rubber')
    p=Part(w,53,S+1,71)
    p.box(6,0,6,9,20,9,'wood');p.box(1,16,7,16,27,9,'enamel')
    p.text(2,19,9,'04','ink');p.box(2,17,9,14,18,10,'redlead')
    # A broad painted datum and the numbers are readable before the smaller door plates.
    for x,z,t,nr in [(38,30.7,3,1),(43,20.2,1,2),(43,37.3,1,3),(38,51.5,3,4),(43,54.3,1,5),(38,62.3,3,6)]:
        p=Part(w,x,y+1,z,t)
        p.text(0,1,1,f'{nr:02}','jade',3)
    for Z in range(18,68):
        for X,turn in ((38,3),(43,1)):
            if w.at(37 if X==38 else 43,F+2,Z)==0:continue
            p=Part(w,X,y,Z+1 if X==38 else Z,turn)
            p.box(0,14,0,16 if Z%6 else 12,17,1,'jade' if Z%8!=2 else 'patina')
            if Z%4==0:p.box(0,37,0,1,55,1,'rain')
    for Z in (30,49,56):
        p=Part(w,42,y,Z)
        p.path([(4,0,1),(9,0,7),(7,0,11),(14,0,17),(14,0,21)],1,'rubber')
    for i,(x,z,t) in enumerate([(22,19,0),(19,40,0),(46,35,0),(20,60,0),(46,18,0)]):
        p=Part(w,x,F+4,z,t)
        for j in range(2):p.box(0,7+j*3,0,100,8+j*3,2,'steel' if j else 'oxide')
    clock(Part(w,33.6,F+4.4,19.06))
    # The original vault frame carried a caged inspection lamp, still on the night supply.
    p=Part(w,31.1,S+4.5,17.0)
    lamp(p,29);p.box(-2,-1,0,0,3,6,'oxide')
    p=Part(w,32.3,S+1,17.16);p.text(0,49,0,'17','enamel',2)
    for Z in (8,14):
        p=Part(w,30.2,F+4,Z);p.box(0,0,0,5,10,4,'gunmetal');p.box(1,2,4,4,8,5,'amber')
    # Long-term seepage at the stair and a mineral tide line in the cooling chamber.
    for Y in (F+9,F+18,F+24):
        p=Part(w,30,Y,12.6,3);p.box(0,0,0,16,2,1,'mossfelt')
        for j in (1,7,11):p.box(j,-j,0,j+1,0,1,'rain')
    for Z in (18,25,28):
        p=Part(w,2.01,F-3,Z,3)
        p.box(0,3,0,32,5,1,'viridian');p.text(2,7,1,'-05','jade')
    # A cut conduit and a chalked direction keep the escape loop discoverable.
    for x,z,turn,word in [(5.95,45,3,'ВЫХОД'),(4,7,0,'02'),(46,6,0,'01'),(38,12,3,'-30')]:
        p=Part(w,x,y+.5,z,turn)
        p.box(0,0,0,29,10,2,'viridian');p.text(2,2,2,word,'enamel')
    fabric(w)
    papertrail(w);relay(w)


def fabric(w):
    # Jointed casting slabs and two narrow wheel lanes run up to the disguised door.
    for z in range(18,40):
        for x in range(22,44):
            m='form' if x%5==2 and z%5==3 else 'cast'
            if x in (29,36) and z in (29,30,34,35):m='fracture'
            w.block(x,S,z,m)
    p=Part(w,22,S+1,18)
    for x in range(0,350,58):p.box(x,0,0,x+1,1,345,'spall')
    for z in range(14,342,54):p.box(0,0,z,349,1,z+1,'spall')
    for x in (111,186):
        for z in range(24,331,32):
            p.box(x,0,z,x+2,1,z+19,'ochre')
            p.box(x+2,0,z+8,x+3,1,z+16,'mud')
    # Broken hoist cable is coiled near its winch, not spread evenly over the floor.
    q=Part(w,40,S+1,26.5)
    q.box(0,0,0,24,4,16,'gunmetal');q.cylinder(3,11,8,8,18,'oxide','x')
    for x in range(5,21,2):q.cylinder(x,11,8,7,1,'rubber','x')
    q.path([(8,16,9),(5,7,15),(1,1,18),(-7,1,19),(-11,1,23),(-8,1,29),
            (0,1,30),(3,1,27),(0,1,22),(-8,1,21),(-19,1,25)],1,'rubber')
    p=Part(w,24.25,S+2,39.96,2)
    placard(p,'СТРОП','1.5 Т','redlead',42)
    for x,z,t in ((29,34,0),(34,31,2),(37,21,1)):
        p=Part(w,x,S+1,z,t);p.path([(0,0,0),(8,0,3),(13,0,2),(18,0,8),(27,0,10)],1,'rain')
    # A collapsed ventilation bypass. One can crouch through the short low passage
    # in 1.12.2, or use the adjacent full-height service loop.
    w.fill(7,F,43,11,F+3,48,'cast')
    w.fill(5,F+1,43,10,F+2,44,'air')
    w.fill(9,F+1,43,10,F+2,49,'air')
    w.fill(5,F,43,10,F,44,'grate');w.fill(9,F,43,10,F,48,'grate')
    for x in range(6,10):
        for z in (43,44):
            p=Part(w,x,F+1,z)
            p.box(0,27,0,16,32,16,'duct')
            p.box(0,27,1,16,28,2,'gunmetal')
    p=Part(w,10.98,F+1.4,45,1);p.box(0,0,0,13,8,2,'rubber');p.box(1,1,2,12,6,3,'amber')
    for x,z in ((3,19),(3,23),(4,7),(37,6)):
        q=Part(w,x,F+1,z);q.box(1,21,0,11,27,2,'gunmetal');q.box(2,22,2,10,25,3,'tube')
    # One steel corner of the air duct is lifted by a loose wall bracket.
    p=Part(w,38,F+4.4,37)
    p.path([(0,0,0),(9,-3,1),(18,0,2),(24,-1,2)],1,'rubber')
    # The paint delaminates around leaking pipe collars, not across the whole room.
    for x,y,z,turn in ((19,42,52,3),(46,41,37,3),(46,41,43,3),(22,41,30,3),
                         (35.98,42,27,1),(46,42,20,3),(20,41,69,3),(57.95,41,62,1)):
        q=Part(w,x,y,z,turn)
        for i,(a,b,c,d) in enumerate([(0,4,9,7),(2,7,6,9),(9,5,14,6),(13,2,18,4),(16,3,23,5),
                                        (21,1,24,2),(29,6,31,8),(4,9,6,14)]):
            q.box(a,b,0,c,d,1,('spall','rain','umber','spall')[i%4])
    # The real hatch is untouched; all of its camouflage lies on the neighbouring rim.
    q=Part(w,6.1,S+1,44.75)
    for i in range(6):q.line((i*2,0,1),(i*2+4,4+i%3,3+i%2),1,'mossfelt')


def last_round(w):
    # Damaged stencil and delamination follow opposite sides of the containment breach.
    p=Part(w,43,F+1.3,55.6,1)
    for x,y,xx,yy in [(4,4,20,8),(8,8,22,13),(6,13,18,20),(12,20,19,26),(10,26,15,30),
                       (20,9,24,13),(0,3,6,5),(17,19,21,22),(5,14,7,17)]:
        p.box(x,y,0,xx,yy,1,'tar')
    for i in range(4):p.path([(4+i*3,29,1),(10+i*3,19,1),(8+i*3,13,1),(18+i*3,3,1)],1,'ink')
    for z in (36,41,45):
        q=Part(w,46,F+1,z+1,3)
        q.path([(0,34,0),(5,29,0),(6,21,0),(11,17,0),(10,10,0)],1,'rain')
        q.box(2,1,0,3,14,1,'spall')
    # A few loose tie notes in a glass-front permit cabinet by the gate.
    p=Part(w,44.85,S+2,57.7,1)
    p.box(0,0,0,22,18,3,'wood');p.box(2,2,3,20,16,4,'kraft')
    for a,b in ((3,4),(11,7)):
        p.box(a,b,4,a+7,b+7,5,'paper')
        for k in (1,3,5):p.box(a+1,b+k,5,a+5,b+k+1,6,'slate')
    # Freight hoist machinery is carried on the wall rather than floating over the hoistway.
    p=Part(w,41,S+3,10)
    p.box(0,1,4,44,5,13,'gunmetal');p.cylinder(3,10,9,8,32,'oxide','x')
    for dx in (6,19,32):p.cylinder(dx,10,9,10,2,'steel','x',6)
    p.path([(36,11,10),(40,11,14),(43,8,16)],3,'gunmetal')
    w.sign(38,S+2,8,3,['ЛИФТ ГРУЗОВОЙ','НЕ ВХОДИТЬ','Load: 1.5 t','Out of service'])
    # Fence light castings are cantilevered over the existing clear walking route.
    for x,z in ((11,15),(54,53),(57,18)):
        p=Part(w,x,S+1,z)
        p.box(6,0,5,10,55,9,'oxide');p.path([(8,53,7),(8,57,9),(8,57,19)],2,'steel')
        p.cylinder(8,53,19,4,4,'gunmetal');p.cylinder(8,52,19,3,1,'enamel' if x!=54 else 'tube')
