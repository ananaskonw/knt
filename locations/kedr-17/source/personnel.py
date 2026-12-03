from math import cos,pi,sin
from random import Random
from anvil import F
from geometry import Part
from fittings import (banker,cart,crate,crt,debris,extinguisher,helmet,lamp,meter,mug,paper,
                      stool,table,transducer)
from science import ceiling,placard


def shelf(p,length,seed,double=True,levels=9):
    rng=Random(seed);depth=15 if double else 9
    for x in (0,length//2,length-2):
        for z in (1,depth-2):
            p.box(x,0,z,x+2,7*levels+1,z+2,'oxide')
            p.box(x-1,0,z-1,x+3,2,z+3,'gunmetal')
    for j in range(levels):
        y=2+j*7; p.box(0,y,0,length,y+1,depth,'gunmetal')
        for side in (0,1) if double else (0,):
            x=2;z=9 if side else 0
            while x<length-5:
                width=rng.choice((4,4,4,5,5,6))
                if x+width>=length-1:break
                col=rng.choice(('kraft','kraft','tan','umber','leather','paper'))
                if rng.randrange(24)==0:
                    # Exposed foolscap with individual tabs, where a carton is out.
                    for dx in range(width-1):
                        p.box(x+dx,y+1,z+2,x+dx+1,y+4+dx%2,z+6,
                              ('ochre','paper','slate','leather')[dx%4])
                else:
                    p.box(x,y+1,z,x+width-1,y+6,z+6,col)
                    face=z+6 if side or not double else z-1
                    p.box(x,y+4,face,x+width-1,y+5,face+1,'umber')
                    p.box(x+1,y+2,face,x+3,y+3,face+1,'paper' if j%4 else 'skyblue')
                x+=width
    p.box(0,levels*7-1,0,length,levels*7+1,depth,'steel')
    p.box(1,47,depth,length//4,53,depth+1,'viridian');p.text(2,48,depth+1,str(seed%90),'chalk')
    p.line((1,4,depth//2),(length-2,58,depth//2),1,'oxide')


def archives(w):
    y=F+1
    for i,(x,length) in enumerate(((47.5,79),(49.8,88),(52.1,76),(54.4,83),(56.7,78))):
        shelf(Part(w,x,y,19.12,1),length,322+i)
    shelf(Part(w,46.15,y,18.03),179,244,False)
    shelf(Part(w,57.95,y,19.4,1),138,102,False)
    shelf(Part(w,55.2,y,29.93,2),102,113,False,7)
    # Drawers run parallel to the aisle. The rear bank is a darker, older accession.
    for x in (46.18,47.27):
        p=Part(w,x,y,28.65)
        p.box(0,0,0,15,49,12,'viridian')
        for j in range(7):
            p.box(1,2+j*6,12,14,7+j*6,13,'jade');p.box(5,4+j*6,13,10,5+j*6,15,'copper')
    for x in (48.25,52.3):
        p=Part(w,x,y,26.2);table(p,43,19,15,'wood','oldwood')
        banker(p,6,15,4);paper(p,12,15,9,8,8);stool(p.sub(10,0,25),cover='leather')
        p.box(22,15,3,40,16,16,'slate')
        for a in (24,30,36):p.box(a,16,5,a+1,17,14,'paper')
        p.path([(23,16,6),(37,16,6),(37,16,10),(31,16,10),(31,16,14)],1,'chalk')
        for a in (21,39):p.cylinder(a,16,3,2,14,'paper','z')
        p.cylinder(19,17,7,3,1,'gunmetal','y',2)
        p.line((21,17,9),(24,17,12),1,'wood')
    p=Part(w,55.35,y,25)
    for x in (1,12):
        p.path([(x,0,0),(x,5,14),(x,12,30)],2,'oxide')
    for z in (0,10,20,29):p.box(0,z//3,z,15,z//3+2,z+3,'steel')
    for i in range(5):
        p.box(1+3*i,0,29+i%3,4+3*i,3+i%2,35+i%3,'kraft')
    debris(Part(w,55.4,y,26.1),912,'papers',29,13)
    p=Part(w,57.88,y+1,26.8,1)
    p.box(0,0,0,33,29,3,'gunmetal');p.box(3,3,3,30,26,4,'ink')
    p.box(5,5,4,27,7,6,'kraft');p.box(7,7,4,17,9,6,'paper')
    for i in range(18):
        u=2+i;p.box(u,2,4+i,u+2,27,6+i,'jade')
    p.wheel(16,14,23,5,'z','steel')
    for a in (2,25):p.cylinder(3,a,4,2,4,'oxide')
    for x,z in ((46,18),(56,19),(56,28)):w.block(x,F+5,z,'cobweb')
    ceiling(w,46,18,F+5.75,(1,6,10),(1,6))
    placard(Part(w,57.9,F+4,24,1),'АРХИВ','ОПИСЬ 6 / Б','viridian',54)
    w.sign(50,F+2,29,2,['ДЕЛО № 0412','Выдача по описи','RETURN THE LOG','до 06:00'])


def bed(p,i,hospital=False):
    levels=(10,) if hospital else (9,31)
    W,D=17,34
    for x in (0,W-2):
        for z in (0,D-2):
            p.box(x,1,z,x+2,levels[-1]+9,z+2,'steel' if hospital else 'gunmetal')
            if hospital:p.cylinder(x+1,2,z,2,2,'rubber','z')
    for j,y in enumerate(levels):
        p.box(0,y-3,0,W,y-1,D,'steel')
        p.box(1,y-1,1,W-1,y+3,D-1,'linen' if hospital else 'canvas')
        p.box(2,y+3,2,15,y+5,9,'chalk' if hospital else 'linen')
        fabric=('linen','mint','enamel')[i%3] if hospital else ('olive','slate','viridian','umber')[(i+j)%4]
        for x in range(1,W-1):
            t=12+((x//3+i+j)%3)
            p.box(x,y+3,t,x+1,y+4+(x%7==3),D-2,fabric)
            if (x+i)%8==1:p.box(x,y+4,t+3,x+1,y+5,t+9,'canvas' if hospital else 'jade')
        for z in (1,D-2):p.line((1,y+8,z),(W-2,y+8,z),2,'steel')
        if hospital and i==1:
            p.box(3,y+4,17,8,y+5,22,'dryblood');p.box(6,y+4,21,10,y+5,24,'umber')
    if not hospital:
        for x in (0,7):p.box(x,0,34,x+2,38,36,'gunmetal')
        for yy in (4,10,16,22,28,34):p.box(1,yy,34,8,yy+1,36,'steel')


def iv(p):
    p.cylinder(6,1,6,3,2,'steel')
    for a,b in [((6,2,6),(0,1,2)),((6,2,6),(12,1,3)),((6,2,6),(7,1,13))]:
        p.line(a,b,1,'steel');p.box(b[0],0,b[2],b[0]+2,2,b[2]+2,'rubber')
    p.box(5,2,5,7,33,7,'steel')
    p.path([(6,32,6),(12,32,6),(12,29,6)],1,'steel')
    p.box(9,22,5,15,29,8,'glass');p.box(10,23,6,14,26,8,'skyblue')
    p.path([(12,22,6),(12,15,6),(10,12,4),(9,10,0),(12,10,-2)],1,'enamel')


def medical(w):
    y=F+1
    for i,z in enumerate((35.5,39.4,43.45)):
        p=Part(w,55.65,y,z,1);bed(p,i,True);iv(p.sub(20,0,8))
        p.box(-2,68,0,28,70,2,'silver');p.box(27,68,0,29,70,43,'silver')
        for j in range((23,9,30)[i]):
            zz=j+2
            xx=26+(j//3)%2
            p.box(xx,20+j%3,zz,xx+1,66,zz+1,'mint' if j%6<3 else 'linen')
            if j%6==0:p.box(xx,66,zz,xx+1,69,zz+1,'steel')
        p.box(4,22,-1,18,24,8,'steel')
        crt(p.sub(4,24,-11),('off','wave','crack')[i],'phosphor')
    # Transilluminator: two distinct radiographs pinned to the same luminous glass.
    p=Part(w,46.05,F+2.4,38.4,3)
    p.box(0,0,0,39,27,3,'gunmetal');p.box(2,2,3,37,25,4,'ice')
    for x in (4,21):
        p.box(x,4,4,x+14,23,5,'slate');p.box(x+6,5,5,x+8,21,6,'mint')
        for j in range(5):
            p.path([(x+2,17-j*2,5),(x+4,18-j*2,5),(x+6,17-j*2,5)],1,'chalk')
            p.path([(x+8,17-j*2,5),(x+10,18-j*2,5),(x+12,17-j*2,5)],1,'chalk')
        p.box(x+5,22,5,x+9,24,6,'gunmetal')
    # Theatre table and ceiling light: one head detached and hanging below the rest.
    q=Part(w,48.75,y,42.1)
    q.box(1,0,5,20,3,26,'rubber');q.cylinder(11,3,14,5,10,'steel')
    q.box(0,13,0,21,16,34,'silver');q.box(1,16,1,20,18,10,'linen')
    q.box(1,16,11,20,18,29,'jade');q.box(2,18,23,18,19,31,'linen')
    q.box(-5,14,6,0,16,21,'steel');q.box(21,14,6,26,16,21,'steel')
    q.path([(1,79,6),(1,65,6),(10,60,10),(11,53,13)],3,'steel')
    q.cylinder(11,49,13,8,4,'gunmetal')
    for i in range(5):
        a=i*2*pi/5;x=11+round(cos(a)*8);z=13+round(sin(a)*8)
        yy=46 if i!=2 else 39
        q.line((11,50,13),(x,yy+2,z),1 if i==2 else 3,'rubber' if i==2 else 'steel')
        q.cylinder(x,yy,z,4,3,'steel');q.cylinder(x,yy-1,z,3,1,'tube' if i not in (2,4) else 'ink')
    p=Part(w,47.0,y,35.1)
    p.box(0,13,0,38,42,8,'mint');p.box(2,15,8,36,40,9,'ink')
    for yy in (16,26,36):
        p.box(1,yy,1,37,yy+1,11,'steel')
        for i in range(6):
            x=3+5*i;p.box(x,yy+1,7,x+3,yy+5,10,'enamel' if i%2 else 'oxide')
            p.box(x,yy+5,7,x+3,yy+6,10,'chalk')
    p.box(1,15,11,18,39,12,'glass');p.box(18,15,10,20,39,22,'steel')
    for i in (0,4,6):p.box(20+i,37-i//2,10,24+i,39,11,'glass')
    debris(Part(w,48,y,36),508,'glass',18,6)
    p=Part(w,48,y,37);p.cylinder(3,2,3,2,6,'enamel','z')
    for i in (1,4,9,13):p.box(6+i,0,7+i%3,7+i,1,9+i%3,'chalk')
    for i in range(8):p.box(10+i,0,12+i//2,11+i,1,16+i//2,'linen' if i!=4 else 'dryblood')
    cart(Part(w,47,y,44));ceiling(w,46,35,F+5.75,(2,8),(0,5))
    placard(Part(w,52,F+3.4,46.97,2),'САНЧАСТЬ','КАРАНТИН','viridian',62)
    w.sign(47,F+2,46,2,['ПОСТ № 2','Три койки','Intake: 03:51','Signed: E. Moroz'])


def locker(p,i,opened=False):
    p.box(0,0,0,13,37,10,'gunmetal');p.box(1,1,10,12,36,11,'ink')
    if opened:
        p.box(-1,1,10,1,36,21,'jade');p.box(2,16,10,11,18,12,'steel')
        p.box(3,18,8,10,22,12,'olive')
    else:
        p.box(0,1,11,13,36,12,'jade' if i%3 else 'olive')
        for j in range(3):p.box(2,28+j*2,12,11,29+j*2,13,'rubber')
        p.box(9,14,12,11,18,14,'steel')
        p.box(3,21,12,9,23,13,'paper')


def meshpanel(p,w,h):
    for x in range(-h,w,6):
        a=max(0,-x);b=min(h,w-x)
        if b>a:p.line((x+a,a,0),(x+b,b,0),1,'gunmetal')
        if b>a:p.line((x+a,h-a,0),(x+b,h-b,0),1,'steel')
    for x in range(0,w,32):p.box(x,0,-1,x+2,h,2,'gunmetal')
    p.box(0,h-2,-1,w,h,2,'steel');p.box(0,0,-1,w,2,2,'oxide')


def armoury(p):
    meshpanel(p,58,43);meshpanel(p.sub(81,0,0),25,43)
    meshpanel(p.sub(0,0,96,3),96,43)
    meshpanel(p.sub(59,0,0,1),24,39)
    p.box(61,0,-1,83,1,1,'warning')
    q=p.sub(8,0,74)
    q.box(0,3,0,73,6,12,'wood');q.box(0,29,0,73,31,5,'gunmetal')
    for x in range(3,72,8):q.box(x,28,3,x+2,32,7,'steel')
    # Silhouettes on museum-style pegs; the missing pieces leave empty outlines.
    for x in (8,29):
        q.path([(x,7,5),(x+2,16,5),(x+5,19,5),(x+7,32,5)],3,'gunmetal')
        q.box(x,6,4,x+4,13,8,'wood');q.box(x+2,14,4,x+7,20,7,'olive')
    q=p.sub(88,0,53)
    q.box(0,0,0,13,2,11,'steel');q.line((6,2,5),(6,30,5),2,'wood')
    q.box(-2,13,2,16,26,10,'gunmetal');q.box(0,12,3,14,15,9,'rubber')
    for x in (0,7):q.box(x,14,9,x+6,19,11,'olive')
    p.box(85,28,55,101,30,61,'gunmetal')
    q=p.sub(13,0,22);table(q,37,14,14,'oldwood')
    transducer(q.sub(3,14,2));q.line((31,14,3),(27,14,10),1,'steel')
    q.cylinder(30,15,9,2,1,'silver','y',1)
    crate(p.sub(51,0,43),16,9,13,True);crate(p.sub(69,0,56),14,8,13,True)


def barracks(w):
    y=F+1
    for i,(x,z) in enumerate([(20.4,60.3),(23.4,60.3),(20.35,66.2),(20.5,71.7),(23.35,71.5)]):
        bed(Part(w,x,y,z),i)
        if i%2==0:
            p=Part(w,x+1.4,y,z+.2);crate(p,10,9,11);mug(p,5,10,5)
    for i in range(7):locker(Part(w,26+i*.91,y,60.12),i,i in (2,6))
    # The mess table is frozen mid-game. One knight lies beside the board.
    p=Part(w,27.4,y,63.2);table(p,52,24,15,'wood','jade')
    for ix in range(8):
        for iz in range(8):p.box(2+2*ix,15,3+2*iz,4+2*ix,16,5+2*iz,'enamel' if (ix+iz)%2 else 'rubber')
    for ix,iz in ((0,0),(1,0),(2,3),(3,0),(5,2),(6,2),(6,5),(7,7),(0,6),(3,6),(7,4)):
        p.box(2+2*ix,16,3+2*iz,3+2*ix,18+ix%2,4+2*iz,'paper' if iz<4 else 'oxide')
    p.box(19,15,13,22,16,15,'enamel')
    for i in range(4):
        x=24+4*i;z=4+i%2*5;p.box(x,15,z,x+3,16,z+5,'paper')
        p.box(x+1,16,z+2,x+2,17,z+3,'red' if i%2 else 'rubber')
    for x,z in ((44,5),(40,17)):
        p.cylinder(x,15,z,2,4,'steel');p.cylinder(x,19,z,2,1,'steel','y',1)
    p.cylinder(22,15,3,2,6,'viridian');p.cylinder(22,21,3,1,3,'viridian')
    for px,pz in ((4,31),(27,31),(20,-14)):stool(p.sub(px,0,pz),cover='olive')
    p=Part(w,26.6,y,68.9);armoury(p)
    placard(p.sub(4,28,-3,2),'СКЛАД','ОПЕЧАТАН','redlead',46)
    p=Part(w,20.2,y+2,64.5,3);p.box(0,0,0,23,22,2,'wood')
    p.box(2,2,2,21,20,3,'paper');p.text(4,13,3,'НОЯБ','redlead');p.text(4,3,3,'17','ink',2)
    ceiling(w,20,60,F+5.75,(1,6,12),(2,9));extinguisher(Part(w,33.9,y+.5,62,1))
    w.sign(30,F+3,75,2,['СКЛАД № 6','Custody: 22:00','Seal broken','17.11.86'])
