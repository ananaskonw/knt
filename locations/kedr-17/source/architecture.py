"""Excavation and circulation: all coordinates are relative to the survey benchmark."""
from math import ceil, cos, pi, sin
from random import Random
from anvil import F,S
from geometry import Part
from fittings import breaker, cart, crate, debris, extinguisher, helmet, lamp, paper, rail, transducer


ROOMS={
    'command':(21,18,36,33,F,6), 'lab':(18,39,35,56,F,6),
    'cells':(45,51,58,68,F,5), 'reactor':(1,14,20,33,F-5,10),
    'archives':(45,17,58,30,F,5), 'ward':(45,34,56,47,F,5),
    'barracks':(19,59,34,76,F,5),
}
# (interior bounds, floor block, clear height)
ROUTES=[
    (38,18,42,67,F,4), (35,24,38,26,F,3), (42,23,46,25,F,3),
    (42,40,46,42,F,3), (34,46,38,48,F,3), (42,57,46,59,F,3),
    (33,64,38,66,F,3), (11,35,38,37,F,3), (11,31,13,35,F,3),
    (37,5,47,8,F,3),(45,7,47,17,F,3),(38,15,47,17,F,3),
    (38,16,42,18,F,4),
]
SERVICE=[(4,31,5,49,F,2),(5,48,19,49,F,2),(3,5,4,16,F,2),(4,5,37,6,F,2)]


def shell(w,x,z,xx,zz,f,h,medical=False):
    w.fill(x,f,z,xx,f+h+1,zz,'cast')
    w.fill(x+1,f+1,z+1,xx-1,f+h,zz-1,'air')
    w.fill(x+1,f,z+1,xx-1,f,zz-1,'labtile' if medical else 'tile')
    for y,m in ((f+1,'teal'),(f+2,'quartz' if medical else 'panel'),(f+3,'ceramic' if medical else 'cast')):
        w.fill(x,y,z,xx,y,z,m); w.fill(x,y,zz,xx,y,zz,m)
        w.fill(x,y,z,x,y,zz,m); w.fill(xx,y,z,xx,y,zz,m)
    if medical:
        for yy,material in ((1,'labtile'),(2,'quartz'),(3,'ceramic'),(4,'ceramic')):
            w.fill(x,f+yy,z,xx,f+yy,z,material);w.fill(x,f+yy,zz,xx,f+yy,zz,material)
            w.fill(x,f+yy,z,x,f+yy,zz,material);w.fill(xx,f+yy,z,xx,f+yy,zz,material)
    # Formwork bays, not random holes: cracks concentrate at the cold joints.
    for X in range(x+2,xx,5):
        for Z in (z,zz):
            w.fill(X,f+1,Z,X,f+h,Z,'bolts' if X%3==0 else 'stonebrick')
            if X%4==0: w.block(X,f+2,Z,'crack')
    for Z in range(z+3,zz,6):
        for X in (x,xx):w.fill(X,f+1,Z,X,f+h,Z,'stonebrick')


def excavation(w):
    for name,(x,z,xx,zz,f,h) in ROOMS.items():
        shell(w,x,z,xx,zz,f,h,name=='ward')
    for x,z,xx,zz,f,h in ROUTES+SERVICE:
        for a,b,c,d in [(x-1,z-1,xx+1,z-1),(x-1,zz+1,xx+1,zz+1),(x-1,z,x-1,zz),(xx+1,z,xx+1,zz)]:
            for X in range(a,c+1):
                for Z in range(b,d+1):
                    for y in range(f+1,f+h+1):
                        if w.at(X,y,Z)==w.state('stone'): w.block(X,y,Z,('teal','panel','cast','cast')[min(3,y-f-1)])
        w.fill(x,f,z,xx,f,zz,'tile' if h>2 else 'grate')
        w.fill(x,f+h+1,z,xx,f+h+1,zz,'cast')
    for x,z,xx,zz,f,h in ROUTES+SERVICE: w.fill(x,f+1,z,xx,f+h,zz,'air')
    # The northern transfer gallery skirts the freight hoist rather than passing through it.
    w.fill(29,F,7,39,S+4,16,'cast');w.fill(30,F+1,7,38,S+3,15,'air')
    w.fill(29,F+4,6,39,S+5,6,'cast')
    w.fill(37,F+1,6,38,F+3,8,'air')
    w.fill(30,S+1,16,33,S+4,16,'air')
    w.fill(40,F-2,9,44,S+4,14,'bolts');w.fill(41,F-1,10,43,S+3,13,'air')
    w.fill(44,F+1,11,45,F+3,12,'air')
    w.fill(40,S+1,10,40,S+3,12,'air')
    for X in (20,21):
        w.fill(X,F+1,21,X,F+4,30,'air')
        for Z in (20,31):w.fill(X,F+1,Z,X,F+4,Z,'plate')
    # A ladder with a flush surface hatch; no flying or 1.12 swimming pose required.
    w.fill(5,F+1,45,5,S+1,45,'air');w.fill(4,F+1,45,4,S,45,'mossbrick')
    w.fill(5,F+1,45,5,S,45,'ladder:5');w.block(5,S+1,45,'trapdoor:3')
    for Z in (21,29,44,53,61):
        w.block(38,F,Z,'crack')
    for Z in (21,29,38,45,53,61,66):w.block(41,F+5,Z,'lamp')


def stair(w):
    y=S; p=Part(w,0,0,0)
    # Square spiral: five risers to each two-block-deep landing, thirty in all.
    sides=[([(x,z) for x in range(32,37) for z in (14,15)],1,(37,14,38,15)),
           ([(x,z) for z in range(13,8,-1) for x in (37,38)],2,(37,7,38,8)),
           ([(x,z) for x in range(36,31,-1) for z in (7,8)],0,(30,7,31,8)),
           ([(x,z) for z in range(9,14) for x in (30,31)],3,(30,14,31,15))]
    w.fill(30,S,14,31,S,17,'tile')
    for k in range(6):
        cells,meta,landing=sides[k%4]
        yy=y
        for i in range(0,10,2):
            y-=1
            for x,z in cells[i:i+2]:w.block(x,y,z,'stone_brick_stairs:'+str(meta))
        a,b,c,d=landing;w.fill(a,y,b,c,y,d,'grate')
        if k%4==0: lo,hi=(32,yy+1,14),(37,y+1,14)
        elif k%4==1:lo,hi=(37,yy+1,14),(37,y+1,9)
        elif k%4==2:lo,hi=(37,yy+1,9),(32,y+1,9)
        else:lo,hi=(32,yy+1,9),(32,y+1,14)
        rail(p,tuple(v*16 for v in lo),tuple(v*16 for v in hi),13,'oxide')
        s=Part(w,30 if k%2==0 else 39,y+3.25,8 if k%2 else 15.85,1 if k%2 else 3)
        s.box(1,0,0,10,8,3,'rubber');s.box(2,2,3,9,6,5,'alarm')
        for j in (3,6):s.box(j,1,5,j+1,7,6,'steel')
    for X,Z in ((30,8),(38,14)):
        p.cylinder(X*16+4,(F+1)*16,Z*16+5,3,(S-F+2)*16,'oxide')
        for Y in range(F+3,S+3,4):p.cylinder(X*16+4,Y*16,Z*16+5,4,3,'steel')
    for y in range(F+4,S,6):
        w.block(39,y,11,'mossbrick');w.block(29,y,13,'crack')
    for z in range(11,14):w.block(43,F-2,z,'lamp')
    # The crashed freight bed sags across the pit. Cable ends never meet the cage.
    c=Part(w,41,F-1,10)
    for i in range(0,44,3):c.box(i,2+i//8,0,i+3,5+i//8,58,'graterust')
    for x,z,h in [(1,2,37),(41,2,32),(3,52,27),(42,53,39)]:
        c.path([(x,4,z),(x,19,z),(x-4,h,z+2)],2,'gunmetal')
    c.path([(-1,37,4),(15,32,3),(37,32,4)],2,'warning')
    for x,z,L in [(4,7,17),(37,11,23),(22,47,11)]:
        c.line((x,(S-F+3)*16,z),(x,(S-F+3-L)*16,z),2,'rubber')
        for q in (-2,1,3):
            c.line((x,(S-F+3-L)*16,z),(x+q,(S-F+3-L)*16-5,z+q),1,'steel')
    breaker(Part(w,43,F+2,13,2))
    for i in range(3):
        c.line((39,31+i*3,36),(36-i,34+i*2,39),1,'amber')
    # The plant escape hatch is screened by a stump and a bent ventilation cowl.
    p=Part(w,6,S+1,45); p.cylinder(6,0,6,7,11,'timber');p.cylinder(6,11,6,6,1,'wood')
    p.path([(7,0,20),(7,13,20),(12,17,20),(20,17,20)],3,'viridian')


def passage_detail(w):
    rng=Random(117); floor=F+1
    # Vanishing lines: three separate services retain their identity through every bay.
    p=Part(w,38,floor,18)
    for dx,dy,mat in [(3,54,'rubber'),(6,55,'ink'),(9,55,'rubber'),(12,54,'rubber'),
                      (68,55,'oxide'),(74,55,'steel')]:
        p.line((dx,dy,0),(dx,dy,798),2 if dx<15 else 4,mat)
    p.box(18,55,0,31,62,800,'duct')
    for i in range(0,50,2):
        v=i*16
        p.box(17,54,v,32,63,v+2,'gunmetal')
        if i%6==0:
            for j in range(1,12,2): p.box(18+j,53,v+3,19+j,55,v+13,'rubber')
        if i%4==0:
            p.box(1,52,v,14,53,v+2,'steel')
            for x in (68,74):p.cylinder(x,55,v,4,2,'gunmetal','z')
    for i in (4,19,37):
        # Valve stems on the aisle face, out of the walking line.
        q=p.sub(70,40,i*16)
        q.line((0,14,0),(0,1,0),2,'copper');q.wheel(0,0,0,6,'z')
    for i in range(2,49,5):
        q=p.sub(40,62-(5 if i in (17,37) else 0),i*16)
        lamp(q.sub(0,0,0,1),27,i not in (12,17,32),7 if i in (17,37) else 0)
    # Route numbers were painted by the door crews, not centred in every wall panel.
    for i,(Z,left) in enumerate([(24,True),(25,False),(41,False),(47,True),(58,False),(65,True)]):
        s=Part(w,38 if left else 43,floor+1,Z-1,3 if left else 1)
        s.box(0,2,0,41,15,2,'viridian' if i!=4 else 'redlead')
        s.text(2,6,2,'SECTOR');s.text(28,5,2,f'{i+1:02}', 'warning')
        for k in (1,38):s.box(k,12,2,k+1,13,3,'steel')
    for Z,turn,X in [(31,3,38),(51,1,43),(62,3,38)]:
        extinguisher(Part(w,X,floor+.5,Z,turn))
    breaker(Part(w,43,floor+1,33,1));breaker(Part(w,38,floor+1,56,3))
    for i in range(4):
        p=Part(w,43,floor+1,54,1)
        p.path([(i*3,18,1),(i*3+4,11,1),(i*3+3,5,1),(i*3+10,0,1)],2,'ink')
    for Z in (22,36,52,64):
        q=Part(w,38,floor,Z)
        for i in range(7):q.line((i*4,0,0),(i*4+5,0,6),2,'warning' if i%2==0 else 'rubber')
    cart(Part(w,38.4,floor,52.3),True)
    paper(Part(w,39,floor,52),1,0,3);debris(Part(w,41,floor,54),237,'brass',20,11)
    helmet(Part(w,41.7,floor,55));transducer(Part(w,39.6,floor,58.3),True)
    crate(Part(w,42,floor,61),11,7,13,True)
    for x,z,k in [(38,32,'papers'),(41,51,'glass'),(39,62,'rubble')]:
        debris(Part(w,x,floor,z),z+9,k,25,8)
    for X,Z,L,turn in [(4,32,15,0),(18,49,12,1),(4,6,29,3)]:
        q=Part(w,X,floor,Z,turn)
        for y,m in ((24,'oxide'),(28,'steel')):q.line((3,y,0),(3,y,L*16),3,m)
        for k in range(1,L,3):
            q.box(0,22,16*k,7,23,16*k+2,'gunmetal')
            q.box(0,18,16*k,4,21,16*k+4,'amber')
    for X,Z in ((4,32),(5,46),(17,49),(19,6)):breaker(Part(w,X,floor+.5,Z))
