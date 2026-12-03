"""The 04:12 incident: the signal travels from the test chair to the core and dies at tape B."""
from math import cos, pi, sin, sqrt
from random import Random
from anvil import F
from geometry import Part
from fittings import (breaker,buttons,cart,crate,crt,debris,extinguisher,keybed,lamp,meter,
                      mug,paper,rail,reel,stool,table)


def placard(p,heading,code,paint='viridian',width=65):
    p.box(0,0,0,width,19,2,paint);p.box(2,2,2,width-2,3,3,'warning')
    p.text(3,9,2,heading,'chalk',2 if len(heading)*8<width-5 else 1)
    p.text(3,3,2,code,'enamel')
    for x in (1,width-3):
        for y in (1,16):p.box(x,y,2,x+1,y+1,3,'gunmetal')


def ceiling(w,x,z,h,rows,cols,turn=0):
    for j,zz in enumerate(rows):
        for i,xx in enumerate(cols):
            p=Part(w,x+xx,h,z+zz,turn)
            lamp(p,28,not (i==1 and j==1))
            for k in (3,24):p.box(k,2,1,k+1,4,3,'rubber')


def supply(w,room,points):
    p=Part(w,room[0],room[1],room[2])
    for dx,mat in ((0,'rubber'),(2,'gunmetal'),(4,'rubber')):
        p.path([(x+dx,y,z) for x,y,z in points],1,mat)
    for x,y,z in points[1:-1]:p.box(x-1,y,z-2,x+6,y+1,z+1,'steel')


def rack(p,index):
    p.box(0,0,0,21,53,12,'gunmetal');p.box(2,2,12,19,51,13,'jade')
    p.box(1,0,13,20,3,14,'rubber');p.box(1,48,13,20,51,14,'enamel')
    p.text(3,44,14,f'{index+1:02}','paper')
    if index in (0,1,3,5,6):
        p.box(2,23,13,19,43,15,'ink')
        reel(p,7,36,15,5);reel(p,15,31,15,4)
        p.path([(3,35,17),(7,27,17),(13,25,17),(18,29,17)],1,'copper')
        for j in range(4):
            p.box(3,7+j*3,13,17,8+j*3,15,'rubber')
            p.box(14,7+j*3,15,16,8+j*3,16,'phosphor' if (index+j)%3 else 'amber')
    else:
        for row in range(7):
            for col in range(5):
                m=('phosphor','oxide','redlead','amber','viridian')[(row*3+col+index)%5]
                p.box(3+col*3,10+row*4,13,5+col*3,11+row*4,15,m)
    for k in (5,9,13,17):p.box(k,4,13,k+1,7,14,'black')


def console(p,i):
    p.box(0,0,2,32,3,19,'rubber');p.box(1,3,3,31,16,17,'viridian')
    p.box(0,14,0,32,17,22,'enamel')
    for j in range(5):p.box(2+j*3,5,17,3+j*3,12,18,'gunmetal')
    crt(p.sub(3,17,-1),('radar','code','wave','crack','code','radar')[i],
        'aqua' if i==2 else 'phosphor')
    keybed(p,2,17,15,16);buttons(p,21,17,7,4,4,17+i)
    for x in (22,26,30):p.line((x,18,2),(x+1,21,3),1,'silver')
    if i in (1,5):
        p.cylinder(27,17,19,3,1,'ink');p.path([(27,18,19),(26,24,18),(23,26,16)],1,'steel')
        p.box(22,25,15,25,27,17,'rubber')


def command(w):
    y=F+1
    ceiling(w,22,19,F+6.75,(2,8),(2,8))
    for i in range(8):rack(Part(w,22.3+i*1.46,y,19.12),i)
    for i,(x,z,t) in enumerate([(25,23,0),(27,23,0),(29,23.45,0),
                                (31,24.2,0),(32.8,26,1),(25,25.25,3)]):
        console(Part(w,x,y,z,t),i)
    for x,z in [(26,24.9),(30,25.5),(31.4,27.7)]:stool(Part(w,x,y,z),cover='jade')
    p=Part(w,25.7,y,29)
    table(p,62,19,14,'wood');paper(p,7,14,3,9,11);mug(p,26,14,9)
    p.cylinder(39,14,8,4,2,'steel','y',3);p.box(38,16,8,42,17,9,'chalk')
    p.box(46,14,3,59,16,14,'viridian');p.text(47,16,14,'Б','paper')
    # Radar repeater over the tape wall; the second trace freezes at 04:12.
    p=Part(w,25,F+4.45,19)
    p.box(0,0,0,95,29,2,'gunmetal');p.box(2,2,2,93,27,3,'ink')
    for x in range(7,65,7):p.box(x,4,3,x+1,25,4,'viridian')
    for yy in (7,14,21):p.box(4,yy,3,65,yy+1,4,'viridian')
    p.path([(4,10,4),(13,10,4),(19,13,4),(27,12,4),(32,23,4),(35,6,4),(40,17,4),(48,11,4),(63,11,4)],1,'phosphor')
    p.text(68,16,3,'04:12','amber');p.text(67,6,3,'КАНАЛ','mint')
    for xx in (22,34):extinguisher(Part(w,xx,y+.5,32.85,2))
    window=Part(w,21,F+1,21)
    window.box(8,2,0,10,62,160,'clear')
    for zoff in (0,79,158):
        window.box(7,0,zoff,12,64,zoff+2,'gunmetal')
        for yy in (3,29,60):window.box(11,yy,zoff,14,yy+2,zoff+3,'steel')
    for z in range(21,31):
        p=Part(w,21.95,F+1,z,3)
        p.box(0,0,0,16,3,2,'gunmetal');p.box(0,60,0,16,64,2,'gunmetal')
        if z in (22,27):p.box(2,0,0,4,64,2,'steel')
    supply(w,(22,y,20),[(0,0,0),(19,0,7),(42,0,8),(53,0,20),(56,0,47),(69,0,50)])
    placard(Part(w,34,F+3,32.98,2),'СМЕНА Б','ПУЛЬТ 01','viridian',60)
    w.sign(34,F+2,19,3,['ОПЕРАТОРСКАЯ','TAPE B / 11・86','04:12 — HOLD','Смена не сдана'])


def shard(p,x,y,z,r,h,lean=0,energy=False):
    for dy in range(h):
        factor=min(1,(dy+2)/(h*.22),(h-dy)/(h*.43))
        radius=max(1,round(r*factor));cx=x+round(lean*dy/h)
        for dz in range(-radius,radius):
            width=max(1,radius-max(0,abs(dz)-radius//3))
            # Flat mineral faces, not an ellipsoid; a bright edge lives on one face only.
            p.box(cx-width,y+dy,z+dz,cx+width,y+dy+1,z+dz+1,'lapis' if dz<1 else 'ochreblue')
            if dz>=radius//2:
                p.box(cx-width,y+dy,z+dz,cx-width+2,y+dy+1,z+dz+1,'aqua' if energy else 'skyblue')


def tank(p,broken,seed):
    rng=Random(seed);cx=cz=24;r=22
    p.cylinder(cx,0,cz,24,4,'gunmetal');p.cylinder(cx,4,cz,22,2,'steel','y',17)
    p.cylinder(cx,5,cz,19,1,'ink');p.cylinder(cx,6,cz,8,2,'jade')
    p.cylinder(cx,7,cz,6,1,'aqua','y',4)
    # Keep walls continuous on 1/16 grid, but break individual angular panels outwards.
    for i in range(104):
        a=i*2*pi/104; b=(i+1)*2*pi/104
        x,z=round(cx+r*cos(a)),round(cz+r*sin(a))
        xx,zz=round(cx+r*cos(b)),round(cz+r*sin(b))
        if broken and (-.85<cos(a-.5)<.75 or sin(a)>.1):
            ht=3+(i*19%14)
            p.box(min(x,xx),6,min(z,zz),max(x,xx)+1,ht+6,max(z,zz)+1,'clear')
            if i%6<2:p.box(x,65-i%10,z,x+1,71,z+1,'glass')
        else:
            p.box(min(x,xx),6,min(z,zz),max(x,xx)+1,71,max(z,zz)+1,'clear')
    for dx,dz in ((-21,0),(21,0),(0,-21),(0,21)):
        p.box(cx+dx-1,4,cz+dz-1,cx+dx+2,72,cz+dz+2,'gunmetal')
        for yy in (11,35,65):p.box(cx+dx-2,yy,cz+dz-2,cx+dx+3,yy+2,cz+dz+3,'steel')
    for yy,m in ((70,'steel'),(73,'gunmetal'),(77,'oxide')):
        p.cylinder(cx,yy,cz,23,3,m,'y',17)
    p.cylinder(cx,74,cz,15,4,'grate');p.cylinder(cx,70,cz,5,6,'aqua')
    if not broken:
        p.box(23,7,23,25,73,25,'aqua')
        shard(p,24,22,24,7,28,3,True);shard(p,18,21,25,3,15,-4);shard(p,29,25,21,3,18,4)
        for j in range(7):
            xx,zz=rng.randrange(16,33),rng.randrange(18,32)
            p.box(xx,13+j*7,zz,xx+1,14+j*7,zz+1,'ice')
    else:
        for j in range(9):
            xx,zz=rng.randrange(3,46),rng.randrange(31,60)
            p.line((xx,1,zz),(xx+2,rng.randrange(1,5),zz+2),2,'blueglass')
    p.box(20,2,47,30,5,49,'enamel')


def scope(p):
    p.box(0,0,0,9,2,8,'rubber');p.box(2,2,1,7,3,6,'silver')
    p.path([(6,2,3),(8,6,3),(7,9,3),(5,11,3)],2,'jade')
    p.line((5,11,3),(2,8,3),2,'rubber');p.line((5,11,3),(8,14,3),2,'steel')
    p.box(1,5,1,6,6,6,'ink');p.box(2,6,2,4,7,5,'blueglass')


def glassware(p,quantity=6):
    p.box(0,0,0,quantity*3+2,1,7,'steel');p.box(0,5,1,quantity*3+2,6,6,'gunmetal')
    for i in range(quantity):
        x=2+i*3
        p.box(x,1,2,x+2,4+i%3,4,'aqua' if i%3==0 else 'ochreblue')
        p.box(x,5,2,x+1,9,4,'glass');p.box(x,9,2,x+2,10,4,'redlead' if i%3==1 else 'enamel')


def manipulator(p,points):
    for j,(a,b) in enumerate(zip(points,points[1:])):
        p.line(a,b,3,'gunmetal');p.line((a[0]+2,a[1],a[2]),(b[0]+2,b[1],b[2]),1,'copper')
        p.cylinder(a[0],a[1],a[2],4,3,'steel','z')
        p.cylinder(a[0],a[1],a[2]+3,2,1,'oxide','z')
    x,y,z=points[-1];p.box(x-1,y-3,z-1,x+2,y+2,z+2,'enamel');p.line((x,y-3,z),(x,y-6,z),1,'steel')


def lab(w):
    y=F+1
    for i,(x,z,broken) in enumerate([(19.5,40.1,False),(24.2,40.1,False),(29.8,40.55,True),(20.0,51.3,True)]):
        tank(Part(w,x,y,z),broken,11+i)
    ceiling(w,19,40,F+6.7,(4,11),(2,9))
    p=Part(w,26.5,y,47.7)
    p.box(-11,0,-11,20,2,24,'plate')
    for x in (-9,16):
        for z in (-9,19):p.cylinder(x,2,z,2,2,'steel')
    p.cylinder(5,2,5,7,7,'gunmetal');p.box(-3,8,-1,15,11,16,'steel');p.box(-2,11,0,14,14,16,'leather')
    for j in range(16):p.box(-3,12+j,-1-j//4,15,13+j,2-j//4,'leather')
    p.box(0,27,-6,12,32,-2,'gunmetal');p.box(1,28,-2,11,31,0,'leather')
    for x in (-5,15):
        p.box(x,10,1,x+3,19,5,'steel');p.box(x-1,18,1,x+4,20,16,'leather')
        p.box(x-1,20,10,x+4,21,13,'umber');p.box(x-2,18,10,x,21,13,'copper')
    p.box(0,6,17,13,8,26,'gunmetal');p.box(1,8,22,12,10,25,'leather')
    for points in [[(-17,3,3),(-17,26,3),(-9,35,-3),(1,32,-2)],
                   [(26,4,6),(26,22,6),(18,28,7),(16,22,7)],
                   [(14,2,-19),(14,28,-19),(6,36,-13),(5,35,-4)]]:
        manipulator(p,points)
    for dx in (0,5,10): p.path([(dx,28,-5),(dx-1,20,-9),(dx-2,7,-11),(dx+5,1,-12),(29+dx,1,-16)],1,'rubber')
    p=Part(w,31.5,y,49.5,1);table(p,44,17,15,'steel');crt(p.sub(2,15,0),'wave','aqua')
    keybed(p,2,15,13,14);buttons(p,23,15,3,5,3);paper(p,30,15,11,8,5)
    stool(p.sub(4,0,25))
    for i,z in enumerate((44,49)):
        p=Part(w,19.2,y,z+3,3);table(p,42,16,15,'steel','jade')
        scope(p.sub(2,15,3));glassware(p.sub(17,15,4),6)
        p.box(8,15,11,23,16,15,'silver');p.line((11,16,12),(20,16,13),1,'steel')
    p=Part(w,26,y,54.9,2);table(p,37,16,15,'steel')
    p.box(6,15,3,27,17,15,'gunmetal');p.box(6,17,3,27,27,5,'steel')
    for i in range(4):p.box(9+i*4,17,7,11+i*4,18,12,'blueglass')
    cart(Part(w,29.5,y,50.6));debris(Part(w,31,y,43.8),819,'glass',40,23)
    for x,z in ((31,40),(32,40),(19,53)):
        q=Part(w,x,y+1,z)
        for i in range(6):
            q.path([(i*2,0,0),(4+i*2,7,0),(3+i*3,13,0),(7+i*3,17,0)],2,'ochreblue' if i%2 else 'skyblue')
    supply(w,(27,y,48),[(0,0,0),(15,0,1),(21,0,7),(35,0,5),(49,0,21),(68,0,22)])
    placard(Part(w,26,F+4.5,55.97,2),'ЛАЗУРИТ','СЕРИЯ Б / 86','viridian',74)
    w.sign(32,F+3,55,2,['ОПЫТ Б-04','Сеть отключена','Last sample:','17.XI.1986'])


def cellblock(w):
    y=F+1; p=Part(w,49.4,y,52)
    for i in range(3):
        # Open aisle is west of the cells; partition walls are cast in place.
        q=p.sub(0,0,i*80)
        if i:
            q.box(0,0,-3,119,66,0,'cast');q.box(0,16,-4,118,21,-3,'teal')
        q.box(0,0,0,4,4,79,'gunmetal');q.box(0,56,0,4,62,79,'gunmetal')
        for j in range(1,79,5):
            if 24<=j<=52:continue
            q.box(1,3,j,3,57,j+2,'gunmetal')
        for z in (23,52):q.box(-1,0,z,5,59,z+3,'steel')
        if i!=1:
            q.box(0,0,27,4,52,51,'jade')
            q.box(-1,12,30,1,14,48,'oxide');q.box(-2,18,34,0,24,45,'rubber')
            q.box(-3,21,34,-1,24,44,'steel')
            for k in (31,35,39,43,47):q.box(0,38,k,4,49,k+1,'ink')
        else:
            for k in range(24):
                xx=-6-k//2;zz=29+k
                q.box(xx,1+k//7,zz,xx+3,38+k//4,zz+1,'jade')
            for a,b in [((0,10,26),(-6,6,26)),((0,44,26),(-3,40,27))]:q.line(a,b,3,'oxide')
            for j in range(5):
                q.path([(114,j*4+9,12),(114,j*4+3,20),(114,j*3+1,29)],2,'rubber')
            for j in range(8):
                q.cylinder(60+j*3,2,34+j,3,1,'steel','z' if j%2 else 'x',2)
            for j in range(7):q.box(40+j*2,0,47+j%3,46+j*2,1,54+j%4,'dryblood')
        q.box(92,9,12,115,12,55,'cast');q.box(92,0,14,97,10,19,'gunmetal')
        q.box(1,47,7,4,55,19,'redlead')
        lamp(q.sub(86,73,17),21,i!=1)
        pp=Part(w,49.35,y+2,52+i*5+.35,1);pp.text(0,0,0,f'{i+1:02}','warning')
    for idx,z in enumerate((54,60,65.5)):
        q=Part(w,46.6,y,z,3)
        for a in ((-7,0,-5),(9,0,-4),(1,0,10)): q.line(a,(1,13,1),2,'gunmetal')
        q.cylinder(1,13,1,4,3,'steel');q.cylinder(1,19,-7,5,18,'gunmetal','z')
        for j in range(-4,9,3):q.cylinder(1,19,j,6,2,'copper','z',4)
        for j in range(4):q.cylinder(1,19,11+j,4+j,1,'steel','z',max(1,2+j))
        q.box(0,19,13,2,21,18,'aqua');q.box(-8,0,-8,-1,6,-1,'jade')
        q.path([(-5,5,-5),(-5,1,1),(-3,1,3),(1,11,2)],1,'rubber')
    debris(Part(w,48.3,y,60.1),716,'rubble',23,8)
    placard(Part(w,47,F+4,52),'ИЗОЛЯТОР','К-03','redlead',64)
    w.sign(56,F+2,52,3,['КАМЕРА 01','Тишина','DO NOT RESET','приёмник'])


def walkway(p,w,d,turnbars=False):
    # The grating sits flush with the corridor sill; the slots reveal the lower pit.
    for z in range(0,d,4):p.box(0,12,z,w,16,min(d,z+2),'gunmetal')
    for x in range(0,w,12):p.box(x,10,0,min(x+2,w),14,d,'steel')
    p.box(0,12,0,2,16,d,'steel');p.box(w-2,12,0,w,16,d,'steel')
    for z in (0,d-2):p.box(0,12,z,w,16,z+2,'steel')


def reactor(w):
    y=F-4    # pit walking plane, five metres beneath the observation window
    for x,z,xx,zz in ((4,17,16,18),(4,28,16,29),(4,19,5,27),(15,19,16,27)):
        w.fill(x,y-1,z,xx,y-1,zz,'blueglass')
        w.fill(x,y,z,xx,y,zz,'water')
        for X in range(x,xx+1,3):w.block(X,y-2,z,'lamp')
    floor=Part(w,0,F,0)
    for x,z,wide,deep in [(2,15,18,2),(2,30,18,3),(2,17,2,13),(17,17,3,13),(13,26,4,2)]:
        walkway(Part(w,x,F,z),wide*16,deep*16)
    # Solid piers at the tenons, open web below the long spans.
    for x,z in ((3,16),(18,16),(3,31),(18,31),(3,23),(18,23)):
        p=Part(w,x,y,z);p.box(5,0,5,12,72,12,'plate')
        for dx in (-14,16):p.line((8,49,8),(8+dx,75,8),3,'oxide')
    rails=[((4,30),(17,30)),((4,17),(15,17)),((4,17),(4,29)),((17,17),(17,25.8)),
           ((17,28.2),(17,30)),((13,26),(17,26)),((13,28),(17,28)),((13,26),(13,28))]
    for (a,b) in rails:
        rail(floor,(round(a[0]*16),16,round(a[1]*16)),(round(b[0]*16),16,round(b[1]*16)),15,'warning')
    # Access ladder and an unrailed bite in the north landing.
    w.fill(15,y,16,15,F,16,'plate')
    for yy in range(y,F+2):w.block(15,yy,17,'ladder:3')
    center=Part(w,10.5,y,23)
    center.cylinder(0,0,0,48,7,'gunmetal');center.cylinder(0,7,0,46,4,'plate')
    center.cylinder(0,11,0,43,3,'oxide','y',31)
    center.cylinder(0,12,0,32,3,'steel','y',26)
    for yy in (18,58,98,131):
        center.cylinder(0,yy,0,45,4,'gunmetal','y',37)
        center.cylinder(0,yy+4,0,45,2,'copper','y',40)
        center.cylinder(0,yy+6,0,43,2,'oxide','y',38)
    helix=[(round(43*cos(k*pi/36)),28+round(k*.35),round(43*sin(k*pi/36))) for k in range(289)]
    center.path(helix,2,'copper')
    for i in range(8):
        a=i*pi/4; x,z=round(40*cos(a)),round(40*sin(a))
        center.box(x-3,10,z-3,x+4,137,z+4,'gunmetal')
        for yy in (22,62,102,128):
            center.box(x-5,yy,z-5,x+6,yy+4,z+6,'steel')
            center.box(x-2,yy+1,z-6,x+2,yy+3,z-5,'copper')
    # Individual blue inspection panes leave a broken bay on the podium side.
    for j in range(3):
        for i in range(152):
            a=i*2*pi/152;b=(i+1)*2*pi/152
            if i%19 in (0,1,18) or (j==1 and i in range(7,18)):continue
            x,z,xx,zz=[round(37*f) for f in (cos(a),sin(a),cos(b),sin(b))]
            center.box(min(x,xx),26+40*j,min(z,zz),max(x,xx)+1,57+40*j if j<2 else 130,max(z,zz)+1,'clear')
    center.cylinder(0,137,0,44,4,'plate');center.cylinder(0,141,0,38,3,'copper','y',31)
    center.cylinder(0,141,0,20,3,'grate');center.cylinder(0,10,0,8,128,'aqua','y',5)
    for yy in (16,56,96,129):
        center.cylinder(0,yy,0,35,2,'aqua','y',33)
    for angle in (0,2,4):
        a=angle*pi/3
        center.box(round(27*cos(a)),20,round(27*sin(a)),round(27*cos(a))+2,130,round(27*sin(a))+2,'ice')
    shard(center,0,19,0,22,95,6,True);shard(center,-14,38,5,9,41,-8,True)
    shard(center,12,47,-5,8,44,9,True);shard(center,5,81,1,7,37,-6,True)
    for i in range(8):
        a=i*2*pi/8
        x,z=round(29*cos(a)),round(29*sin(a))
        center.box(x,15,z,x+2,136,z+2,'aqua' if i%2==0 else 'lapis')
    for a,b,c,m in [((-40,16,3),(-94,16,3),(-131,16,3),'oxide'),
                      ((40,105,9),(100,105,9),(140,125,9),'steel'),
                      ((-8,112,-39),(-8,112,-83),(-8,135,-122),'copper'),
                      ((12,36,39),(12,36,89),(12,13,128),'oxide')]:
        center.path([a,b,c],8,m);center.path([(x,y+4,z+2) for x,y,z in (a,b,c)],2,'aqua')
        for k in range(1,5):
            x,y2,z=[round(u+(v-u)*k/5) for u,v in zip(a,b)]
            center.box(x-5,y2-5,z-5,x+5,y2+5,z+5,'gunmetal')
    podium=Part(w,14.4,F+1,26.35,1)
    podium.box(0,0,0,26,3,13,'rubber');podium.box(2,3,1,24,15,12,'jade')
    podium.box(-1,14,-1,27,17,14,'enamel')
    for i in range(3):
        x=3+i*8;podium.box(x,17,2,x+5,18,9,'ink')
        podium.line((x+2,18,6),(x+2,24-i,3+i),2,'steel')
        podium.box(x,23-i,2+i,x+5,26-i,5+i,'red')
    for i in range(2):meter(podium,6+i*13,11,12,-1 if i==0 else 2,4)
    p=Part(w,19.95,F+2,27.5,1);breaker(p)
    for i in range(3):p.line((5+i,7+i,7),(2+i,10+i*2,8),1,'amber')
    for z in (17,24,30):
        p=Part(w,2,F+4,z,3);lamp(p,28,z!=24)
        p=Part(w,19.9,F+4,z,1);lamp(p,24,z!=30)
    for x in (5,15):lamp(Part(w,x,F+5.7,20),34)
    placard(Part(w,6.2,F+2.9,15),'РЕАКТОР','КОНТУР 02','redlead',85)
    for Z in (20,27):
        p=Part(w,2.05,y+.5,Z,3)
        p.box(0,0,0,27,33,3,'gunmetal');p.cylinder(14,17,3,12,2,'rubber','z')
        p.cylinder(14,17,5,11,1,'steel','z',9)
        for k in range(5):
            a=2*pi*k/5;p.line((14,17,6),(14+round(cos(a)*9),17+round(sin(a)*9),6),3,'slate')
        for i in range(2,25,4):p.box(i,3,7,i+1,31,8,'gunmetal')
    w.sign(18,F+2,32,2,['ОХЛАЖДЕНИЕ','COOLING LOOP 2','Лёд на стекле','17.XI / 04:12'])
