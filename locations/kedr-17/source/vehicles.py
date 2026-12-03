from geometry import Part
from fittings import crate,debris,pallet
from anvil import S


def wheels(p,zs,width,r,frontflat=False):
    for i,z in enumerate(zs):
        for x in (0,width-6):
            y=r-1 if i==0 and frontflat else r
            p.cylinder(x,y,z,r,6,'rubber','x')
            h=x if x==0 else x+5
            p.cylinder(h,y,z,r-2,1,'ink','x')
            p.cylinder(h-1 if x==0 else h+1,y,z,r-4,1,'olive','x')
            for dy,dz in ((2,0),(-2,0),(0,2),(0,-2)):
                p.box(h-1,y+dy,z+dz,h+2,y+dy+1,z+dz+1,'steel')
            if i==0 and frontflat:
                p.box(x,0,z-r//2,x+6,2,z+r//2,'rubber')


def cargo(p):
    p.box(5,9,4,34,14,105,'gunmetal')
    for x in (1,35): p.box(x,14,7,x+3,17,99,'oxide')
    wheels(p,(18,39,87),40,9,True)
    p.box(1,17,4,39,20,60,'oldwood')
    for y in (21,25,29):
        for x in (1,37):p.box(x,y,4,x+2,y+3,61,'olive' if y!=25 else 'canvas')
        for z in (4,59):p.box(1,y,z,39,y+3,z+2,'olive')
    for z in (6,21,42,58):
        for x in (0,38):p.box(x,17,z,x+2,34,z+2,'steel')
        p.path([(3,31,z),(4,42,z),(10,46,z),(28,46,z),(36,41,z),(37,31,z)],2,'oxide')
    for z in range(4,25):
        p.box(8,46,z,31,47,z+1,'canvas')
        p.box(3,41,z,8,43,z+1,'olive')
        p.box(32,36-z%4,z,37,41,z+1,'canvas')
    crate(p.sub(7,20,32),16,11,16,True)
    # Bonnet up, windscreen gasket still on the cab, one wing mirror folded in.
    p.box(2,16,63,38,30,81,'olive')
    for x in (1,36):
        p.box(x,26,62,x+3,44,66,'olive');p.box(x,27,78,x+3,43,81,'olive')
        p.box(x,30,67,x+2,40,78,'smoke');p.box(x,24,72,x+2,25,77,'silver')
    p.box(1,40,63,39,44,81,'olive')
    p.box(4,31,79,36,40,80,'blueglass');p.box(19,30,79,21,40,81,'gunmetal')
    for x in (7,22):p.line((x,31,81),(x+11,35,81),1,'rubber')
    p.box(3,28,63,36,39,64,'jade');p.box(10,30,62,30,38,64,'smoke')
    p.box(3,15,81,37,21,105,'olive');p.box(8,21,83,31,26,100,'gunmetal')
    p.box(10,23,83,15,29,91,'oxide');p.box(23,24,93,29,29,99,'gunmetal')
    p.path([(6,20,83),(4,35,90),(4,39,97)],1,'steel')
    for z in range(85,98,3): p.box(12,26,z,25,28,z+1,'oxide')
    for k in range(18):p.box(3,23+k,102-k//3,37,25+k,104-k//3,'olive')
    p.box(4,14,104,36,23,106,'rubber')
    for x in range(6,35,3):p.box(x,15,106,x+1,22,107,'steel')
    p.box(0,10,103,40,14,107,'oxide')
    for x in (1,32):
        p.cylinder(x+3,21,103,4,3,'gunmetal','z')
        p.cylinder(x+3,21,106,3,1,'enamel','z')
        p.box(x,18,79,x+6,21,99,'olive')
    p.line((1,38,69),(-4,40,72),1,'gunmetal');p.box(-6,37,71,-3,42,73,'steel')
    p.box(5,11,107,17,14,108,'ink');p.box(6,12,108,15,13,109,'enamel')
    p.text(9,24,61,'17','enamel')
    for x,z in ((3,66),(27,81),(31,21)):
        p.box(x,18,z,x+5,20,z+3,'oxide')


def scout(p):
    p.box(3,7,3,29,10,65,'gunmetal');wheels(p,(14,50),32,7)
    p.box(1,12,4,31,18,64,'ink');p.box(3,16,4,29,23,18,'rubber')
    p.box(1,18,48,31,24,64,'gunmetal')
    for x in (2,28):
        for z in (18,32,46): p.box(x,18,z,x+2,31,z+2,'ink')
        p.box(x,23,19,x+1,30,31,'smoke')
    p.box(1,30,15,31,33,47,'gunmetal');p.box(2,21,14,30,30,15,'smoke')
    for x in range(4,28):
        if x<10 or x>20:
            ht=4+(3*x)%6;p.box(x,22,46,x+1,22+ht,47,'smoke')
    p.box(3,21,46,29,23,49,'rubber')
    for x in (8,21):
        p.box(x,17,31,x+7,19,38,'leather');p.box(x,19,31,x+7,26,33,'leather')
        p.box(x+1,25,31,x+6,28,33,'ink')
    for i in range(12):
        x=1-i;p.box(x,15,35+i,x+2,23,38+i,'gunmetal')
        if i in (0,11):p.box(x,22,35+i,x+2,31,37+i,'ink')
        p.box(x,29,35+i,x+2,31,37+i,'ink')
    for i in range(10):
        x=29+i;p.box(x,15,21+i,x+2,23,24+i,'gunmetal')
        p.box(x,28,21+i,x+2,30,23+i,'gunmetal')
        if i%9==0:p.box(x,22,21+i,x+2,28,23+i,'rubber')
    for x in (2,24):p.box(x,16,64,x+6,20,66,'enamel')
    for x in range(10,22,2):p.box(x,15,64,x+1,20,66,'silver')
    p.box(0,10,64,32,13,67,'rubber');p.cylinder(16,19,0,7,3,'rubber','z')
    p.cylinder(16,19,-1,3,1,'steel','z')
    p.line((27,24,53),(27,44,51),1,'gunmetal')
    for x in (5,25):p.box(x,33,17,x+2,35,44,'steel')


def wrecks(w):
    cargo(Part(w,27.5,S+1,43))
    scout(Part(w,48.3,S+1,50,2))
    pallet(Part(w,28,S+1,41.5),21,15)
    crate(Part(w,26,S+1,42),14,12,15,True)
    crate(Part(w,29.7,S+1,41.2,1),11,10,15)
    crate(Part(w,25.2,S+1,43.8),12,9,12)
    debris(Part(w,46,S+1,47),837,'glass',25,13)
