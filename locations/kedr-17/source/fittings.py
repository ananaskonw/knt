"""Workshop jigs reused with different paint, contents and damage in each department."""
from math import cos, pi, sin
from random import Random


def table(p,w=36,d=16,h=15,top='wood',frame='gunmetal'):
    p.box(0,h-2,0,w,h,d,top)
    for x in (2,w-4):
        for z in (2,d-4):
            p.box(x,0,z,x+2,h-2,z+2,frame)
            p.box(x-1,0,z-1,x+3,1,z+3,'rubber')
        p.box(x,4,3,x+2,6,d-2,frame)
    p.box(3,5,3,w-2,7,5,frame)


def stool(p,fallen=False,cover='olive'):
    if fallen:
        p.box(1,1,0,13,3,11,cover); p.box(1,0,10,13,9,12,cover)
        for x in (2,10):
            p.line((x,3,2),(x,12,-4),2,'steel'); p.line((x,3,9),(x,10,14),2,'steel')
        return
    for x,z in ((1,1),(10,2),(1,9),(10,9)): p.box(x,0,z,x+2,8,z+2,'steel')
    p.box(0,7,0,13,10,12,cover)
    for x in (1,10): p.box(x,9,0,x+2,18,2,'gunmetal')
    p.box(0,13,-1,13,19,2,cover)


def paper(p,x,y,z,w=7,d=8,ink='ink'):
    p.box(x,y,z,x+w,y+1,z+d,'paper')
    for i in range(1,d-1,2):
        p.box(x+1,y+1,z+i,x+w-(2 if i%3 else 1),y+2,z+i+1,ink)


def mug(p,x,y,z):
    p.cylinder(x,y,z,3,4,'enamel');p.cylinder(x,y+4,z,3,1,'enamel','y',2)
    p.cylinder(x,y+4,z,2,1,'leather')
    p.box(x+2,y+1,z-1,x+5,y+2,z+1,'enamel');p.box(x+4,y+2,z-1,x+5,y+4,z+1,'enamel')
    p.box(x+2,y+3,z-1,x+5,y+4,z+1,'enamel')


def phone(p):
    p.box(0,0,0,11,2,9,'rubber'); p.box(1,2,1,10,4,8,'ink')
    p.cylinder(6,4,5,3,1,'steel','y',2);p.box(5,4,4,7,5,6,'enamel')
    for x in (0,8): p.box(x,4,0,x+3,6,4,'rubber')
    p.box(1,5,0,10,7,2,'ink')
    p.path([(0,4,2),(-3,1,2),(-3,1,6),(-1,1,7)],1,'rubber')


def keybed(p,x,y,z,width=13):
    p.box(x,y,z,x+width,y+1,z+6,'gunmetal')
    for r in range(3):
        for i in range((width-1)//2): p.box(x+1+2*i,y+1,z+2*r,x+2+2*i,y+2,z+2*r+1,'linen')
    p.box(x+3,y+1,z+5,x+width-3,y+2,z+6,'steel')


def crt(p,screen='code',ink='phosphor',size=1):
    p.box(3,0,3,13,2,12,'gunmetal');p.box(4,2,3,12,4,10,'steel')
    p.box(2,5,-1,14,15,10,'gunmetal');p.box(0,3,4,16,16,13,'jade')
    p.box(1,5,13,15,15,14,'rubber');p.box(2,6,14,14,14,15,'ink')
    if screen=='radar':
        p.cylinder(8,10,15,4,1,ink,'z',3);p.line((8,10,15),(11,12,15),1,ink)
        p.box(5,8,15,6,9,16,'amber')
    elif screen=='wave':
        p.path([(2,9,15),(5,9,15),(6,11,15),(7,7,15),(9,13,15),(10,9,15),(13,9,15)],1,ink)
    elif screen=='code':
        for j,k in enumerate((8,5,9,4)): p.box(3,12-2*j,15,3+k,13-2*j,16,ink)
        p.box(10,6,15,12,7,16,'phosphor')
    elif screen=='crack': p.path([(4,14,15),(8,10,15),(7,8,15),(12,6,15)],1,'slate')
    p.box(13,3,13,15,4,14,'amber' if screen!='off' else 'oxide')
    for v in (5,8,11): p.box(v,15,0,v+1,16,7,'rubber')


def buttons(p,x,y,z,cols=8,rows=3,seed=1):
    rng=Random(seed)
    p.box(x-1,y,z-1,x+cols*3,y+1,z+rows*3,'gunmetal')
    for r in range(rows):
        for i in range(cols):
            p.box(x+3*i,y+1,z+3*r,x+3*i+2,y+2,z+3*r+2,
                  rng.choice(['viridian','enamel','redlead','amber','phosphor','oxide','alarm']))


def meter(p,x,y,z,needle=1,r=5):
    p.cylinder(x,y,z,r,2,'rubber','z');p.cylinder(x,y,z+2,r-1,1,'enamel','z')
    p.line((x,y-1,z+3),(x+needle,y+r-3,z+3),1,'redlead')
    for off in (-r+2,0,r-2): p.box(x+off,y+1,z+3,x+off+1,y+2,z+4,'ink')


def reel(p,x,y,z,r=6):
    p.cylinder(x,y,z,r,2,'silver','z');p.cylinder(x,y,z+2,2,1,'gunmetal','z')
    for k in range(3):
        a=2*pi*k/3
        u,v=x+round(.58*r*cos(a)),y+round(.58*r*sin(a))
        p.cylinder(u,v,z+2,2,1,'ink','z')


def banker(p,x,y,z):
    p.cylinder(x,y,z,4,2,'gunmetal');p.cylinder(x,y+2,z,1,7,'copper')
    p.box(x-4,y+8,z,x+5,y+9,z+1,'copper'); p.box(x-5,y+8,z-2,x+6,y+11,z+3,'viridian')
    p.box(x-4,y+8,z+3,x+5,y+9,z+4,'tube');p.box(x+4,y+5,z+2,x+5,y+8,z+3,'copper')


def lamp(p,length=30,lit=True,dropped=0):
    p.box(0,0,0,length,2,5,'gunmetal')
    for x in (2,length-4): p.box(x,-1,0,x+2,0,5,'steel')
    for z in (1,3): p.box(2,-1,z,length-2,0,z+1,'tube' if lit else 'slate')
    if dropped:
        p.line((1,2,2),(1,2+dropped,2),1,'rubber')
        p.line((length-2,2,2),(length-4,dropped+2,3),1,'copper')


def extinguisher(p):
    p.box(-4,1,-1,5,16,1,'rubber');p.cylinder(0,2,4,4,12,'red')
    p.cylinder(0,14,4,3,2,'red'); p.box(-1,16,3,2,18,5,'steel')
    p.box(-3,18,3,5,19,5,'gunmetal');p.box(-2,6,8,3,11,9,'paper')
    p.path([(3,17,3),(6,15,3),(6,7,4),(5,4,5)],1,'rubber')


def breaker(p):
    p.box(0,0,0,15,21,4,'gunmetal');p.box(1,1,4,14,20,5,'ink')
    p.box(-2,0,3,0,21,14,'jade')
    for i,m in enumerate(('red','warning','skyblue','olive','copper')):
        x=2+2*i;p.box(x,13,5,x+2,17,7,'enamel')
        p.path([(x,14,6),(x,10,7),(x+2,8,8),(x,4,9),(x+1,1,8)],1,m)
    p.box(2,18,5,7,19,7,'alarm')


def crate(p,w=15,h=13,d=14,opened=False):
    p.box(0,0,0,w,2,d,'wood')
    for y in range(2,h,4):
        for z in (0,d-2): p.box(0,y,z,w,min(h,y+3),z+2,'kraft')
        for x in (0,w-2): p.box(x,y,1,x+2,min(h,y+3),d-1,'wood')
    for x in (0,w-2):
        for z in (0,d-2): p.box(x,0,z,x+2,h,z+2,'umber')
    if not opened:
        for x in range(0,w,4): p.box(x,h,0,min(x+3,w),h+1,d,'wood')
    p.line((1,2,d),(w-2,h-2,d),2,'tan')
    p.box(w//2-2,h//2,d+1,w//2+2,h//2+2,d+2,'paper')


def pallet(p,w=28,d=20):
    for x in (1,w//2,w-4): p.box(x,0,0,x+3,3,d,'oldwood')
    for z in range(0,d,4): p.box(0,3,z,w,5,min(d,z+3),'wood')


def drum(p,x,y,z,paint='oxide',lid=True,axis='y'):
    p.cylinder(x,y,z,6,16,paint,axis)
    for v in (0,4,12,15):
        a=(x,y+v,z) if axis=='y' else (x,y,z+v)
        p.cylinder(*a,7,1,'gunmetal',axis,5)
    if lid and axis=='y': p.cylinder(x+2,y+16,z+2,2,1,'steel')


def rail(p,a,b,h=15,paint='warning'):
    p.line((a[0],a[1]+h,a[2]),(b[0],b[1]+h,b[2]),2,paint)
    p.line((a[0],a[1]+h//2,a[2]),(b[0],b[1]+h//2,b[2]),1,paint)
    steps=max(1,round(max(abs(b[0]-a[0]),abs(b[2]-a[2]))/17))
    for i in range(steps+1):
        x,y,z=[round(u+(v-u)*i/steps) for u,v in zip(a,b)]
        p.box(x-1,y,z-1,x+1,y+h,z+1,paint);p.box(x-2,y,z-2,x+2,y+2,z+2,'gunmetal')


def cart(p,fallen=False):
    if fallen:
        p.box(2,0,0,5,14,20,'steel');p.box(13,0,0,15,14,20,'steel')
        for z in (1,17):
            for y in (1,11):
                p.box(0,y,z,18,y+2,z+2,'gunmetal');p.cylinder(17,y,z,2,2,'rubber','z')
    else:
        for x in (1,15):
            for z in (1,10): p.cylinder(x,2,z,2,2,'rubber','z');p.box(x,2,z,x+2,19,z+2,'steel')
        for y in (5,14): p.box(0,y,0,19,y+2,14,'steel')
        p.box(1,18,0,18,20,2,'steel')


def debris(p,seed,kind='glass',spread=30,count=14):
    rng=Random(seed)
    for _ in range(count):
        x,z=rng.randrange(spread),rng.randrange(spread)
        if kind=='glass':
            p.box(x,0,z,x+rng.randrange(1,5),1,z+rng.randrange(1,4),rng.choice(['glass','blueglass','silver']))
        elif kind=='papers':
            p.box(x,0,z,x+rng.randrange(3,8),1,z+rng.randrange(4,8),rng.choice(['paper','chalk','kraft']))
            p.box(x+1,1,z+2,x+3,2,z+3,'slate')
        elif kind=='brass': p.box(x,0,z,x+2,1,z+1,'copper')
        else: p.box(x,0,z,x+rng.randrange(2,7),rng.randrange(1,4),z+rng.randrange(2,6),rng.choice(['crack','cast','moss']))


def helmet(p):
    p.cylinder(6,0,6,6,2,'rubber');p.cylinder(6,2,6,5,3,'gunmetal');p.cylinder(6,5,6,3,2,'gunmetal')
    p.box(1,1,9,11,3,12,'ink')


def transducer(p,broken=False):
    # An inert survey prop: ribbed ceramic shell, finder and a severed trailing lead.
    p.box(0,2,2,21,6,7,'gunmetal');p.box(2,1,2,6,4,8,'rubber')
    for x in (8,11,14):p.box(x,1,1,x+2,7,8,'copper')
    p.box(4,6,3,12,8,6,'steel');p.box(6,7,4,10,8,6,'blueglass')
    if broken:
        p.path([(19,4,4),(24,2,5),(26,1,8)],1,'copper');p.box(28,0,8,34,4,13,'jade')
    else:p.box(18,3,3,27,5,6,'slate')
