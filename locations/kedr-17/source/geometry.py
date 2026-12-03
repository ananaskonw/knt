"""Small solid modelling vocabulary. Dimensions in a Part are sixteenths of a block."""
from collections import defaultdict
from functools import lru_cache
from itertools import groupby
from math import ceil, cos, pi, sin, sqrt


@lru_cache(4096)
def _row(row):
    out=[]; x=0
    for mat,group in groupby(row):
        end=x+sum(1 for _ in group)
        if mat: out.append((mat,x,end))
        x=end
    return tuple(out)


@lru_cache(2048)
def _layer(raw):
    active={}; out=[]
    for z in range(17):
        spans=set(_row(raw[z*16:z*16+16])) if z<16 else set()
        for s in active.keys()-spans: out.append((*s,active.pop(s),z))
        for s in spans-active.keys(): active[s]=z
    return tuple(sorted(out))


def mesh(a):
    active={}; out=defaultdict(list)
    for y in range(17):
        spans=set(_layer(a[y].tobytes())) if y<16 else set()
        for s in sorted(active.keys()-spans):
            mat,x,xx,z,zz=s
            out[mat].append((x,active.pop(s),z,xx,y,zz))
        for s in spans-active.keys(): active[s]=y
    return out


FONT = dict(zip(
    '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-./:№',
    ('75557','26227','71747','71717','55711','74717','74757','71111','75757','75717',
     '25755','65656','34443','65556','74647','74644','34553','55755','72227','11152',
     '55655','44447','57755','57775','25552','65644','25573','65655','34716','72222',
     '55557','55552','55775','55255','55222','71247','00700','00002','11244','02020','57655')))
FONT.update({c:FONT[t] for c,t in zip('АВЕКМНОРСТХ','ABEKMHOPCTX')})
FONT.update({'Д':'25577','И':'55775','Л':'35555','У':'55224','Ч':'55711','Ш':'55557',
             'Б':'74656','Г':'74444','З':'61216','П':'75555','Ь':'44656','Я':'35355',
             'Ц':'55573','Ф':'27772','Э':'31713','Ы':'55757','Ю':'57757','Й':'25775'})


class Part:
    def __init__(self,w,x,y,z,turn=0,*,bits=False):
        self.w=w; self.x,self.y,self.z=(x,y,z) if bits else (16*x,16*y,16*z)
        self.turn=turn%4

    def xyz(self,x,y,z):
        dx,dz=((x,z),(-z,x),(-x,-z),(z,-x))[self.turn]
        return round(self.x+dx),round(self.y+y),round(self.z+dz)

    def sub(self,x,y,z,turn=0):
        return Part(self.w,*self.xyz(x,y,z),self.turn+turn,bits=True)

    def box(self,x,y,z,xx,yy,zz,m):
        a,b=self.xyz(x,y,z),self.xyz(xx,yy,zz)
        self.w.bits(*(min(v,q) for v,q in zip(a,b)),*(max(v,q) for v,q in zip(a,b)),m)

    def line(self,a,b,width,m):
        delta=[v-u for u,v in zip(a,b)]
        steps=max(1,ceil(max(map(abs,delta))))
        if delta.count(0)>=2:
            self.box(*(min(v,q)-width//2 for v,q in zip(a,b)),*(max(v,q)+(width+1)//2 for v,q in zip(a,b)),m)
        else:
            for i in range(steps+1):
                v=[round(p+d*i/steps)-width//2 for p,d in zip(a,delta)]
                self.box(*v,*(p+width for p in v),m)

    def path(self,points,width,m):
        for a,b in zip(points,points[1:]): self.line(a,b,width,m)

    def cylinder(self,x,y,z,r,length,m,axis='y',inner=0):
        # The centre lies between voxels; outside dimensions are exactly twice r.
        for v in range(-r,r):
            d=abs(v+.5); outer=round(sqrt(max(0,r*r-d*d)))
            hole=round(sqrt(max(0,inner*inner-d*d))) if d<inner else 0
            for a,b in ((-outer,-hole),(hole,outer)) if hole else ((-outer,outer),):
                if axis=='y': self.box(x+a,y,z+v,x+b,y+length,z+v+1,m)
                elif axis=='z': self.box(x+a,y+v,z,x+b,y+v+1,z+length,m)
                else: self.box(x,y+v,z+a,x+length,y+v+1,z+b,m)

    def wheel(self,x,y,z,r,axis='z',mat='red'):
        self.cylinder(x,y,z,r,2,mat,axis,r-2 if r>=5 else r-1)
        for i in range(6):
            u,v=round((r-1)*cos(i*pi/3)),round((r-1)*sin(i*pi/3))
            end=(x+u,y+v,z) if axis=='z' else (x+u,y,z+v) if axis=='y' else (x,y+v,z+u)
            self.line((x,y,z),end,1 if r<8 else 2,mat)
        self.box(x-1,y-1,z-1,x+2,y+2,z+2,'steel')

    def text(self,x,y,z,word,m='chalk',scale=1):
        for i,ch in enumerate(word.upper()):
            for down,row in enumerate(FONT.get(ch,'00000')):
                for col in range(3):
                    if int(row)&(4>>col):
                        u=x+(4*i+col)*scale; v=y+(4-down)*scale
                        self.box(u,v,z,u+scale,v+scale,z+1,m)
