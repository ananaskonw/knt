from math import cos, pi, sin
from random import Random
from anvil import S
from geometry import Part
from fittings import (banker, crate, debris, drum, extinguisher, lamp, mug, pallet, paper, phone,
                      rail, stool, table)


def ridge(x):
    return S+7+min(x-20,45-x)//3


def roofglass(x,z):
    return x in (26,27,38,39) and (11<=z<=15 or 22<=z<=27 or 32<=z<=36)


def buildings(w):
    rng=Random(947)
    w.fill(21,S,7,44,S,40,'cast')
    for z in range(7,41):
        for x in (21,44):
            for y in range(S+1,S+7):
                mat='cast' if y<S+4 else ('rust' if (z//5+x)%3==0 else 'plate')
                if y==S+1 and z%9<3:mat='mossbrick'
                if z in (7,13,20,27,34,40):mat='stonebrick'
                w.block(x,y,z,mat)
            if z%7 in (1,2,3,4) and 10<z<39:
                w.fill(x,S+4,z,x,S+5,z,'air')
    for x in range(21,45):
        for z in (7,40):
            for y in range(S+1,S+7):
                w.block(x,y,z,'cast' if y<=S+5 else 'rust' if (x//4)%3==1 else 'plate')
    w.fill(29,S+1,40,36,S+5,40,'air')
    w.fill(22,S+1,16,43,S+5,16,'cast')
    w.fill(30,S+1,16,33,S+4,16,'air')
    # A small heated guard lodge was added after the original concrete contract.
    w.fill(45,S,52,52,S+4,59,'brick');w.fill(46,S+1,53,51,S+3,58,'air')
    w.fill(45,S+1,55,45,S+3,56,'air')
    for x in range(47,51):w.fill(x,S+2,59,x,S+3,59,'air')
    for z in (53,54,57):w.fill(45,S+2,z,45,S+2,z,'air')
    w.fill(44,S+5,51,53,S+5,60,'stone_slab:8')
    w.fill(51,S+5,53,51,S+7,53,'brick'); w.block(51,S+8,53,'grate')
    for x,z in ((13,7),(16,7),(13,10),(16,10)):
        w.fill(x,S+1,z,x,S+7,z,'timber')
    w.fill(12,S+7,6,17,S+7,11,'wood')
    # Factory chain-link has actual panel connections. Lose two bays at the east washout.
    for z in range(2,55):
        for x in (10,58):
            if x==58 and 29<=z<=33:continue
            w.block(x,S,z,'cast')
            w.fill(x,S+1,z,x,S+2,z,'fencewire')
    for x in range(10,59):
        for z in (2,54):
            if z==54 and (36<=x<=44 or 45<=x<=52):continue
            w.block(x,S,z,'cast')
            w.fill(x,S+1,z,x,S+2,z,'fencewire')


def sash(p,w=48,h=32,damage=1):
    p.box(0,0,0,w,2,3,'gunmetal');p.box(0,h-2,0,w,h,3,'gunmetal')
    for x in range(0,w,12):
        p.box(x,0,0,x+2,h,3,'steel')
        for y in range(2,h-2,12):
            if (x//12+3*y//12+damage)%5!=1:
                p.box(x+2,y,1,min(w,x+12),min(h-2,y+11),2,'smoke')
            else:
                for k in range(3):p.box(x+2+k,y,1,x+3+k,y+max(1,5-k*2),2,'glass')
    for y in range(12,h,12):p.box(0,y,0,w,y+1,3,'steel')


def pitched_roof(w):
    rng=Random(1981)
    for x in range(20,46):
        for z in range(6,42):
            sheet=(x//2*19+z//4*7)%31
            metal='zinc' if sheet<12 else 'patina' if sheet<23 else 'tar' if sheet<27 else 'oxide'
            damaged=(x+3*z)%13 in (2,5,7)
            skylight=roofglass(x,z)
            p=Part(w,x,S+7,z)
            for u in range(0,16,2):
                along=(x-20)*16+u
                y=4+min(along,415-along)//3
                crest=1 if u in (2,10) else 0
                if skylight:
                    if not damaged: p.box(u,y,0,u+2,y+1,16,'clear')
                    p.box(u,y-1,0,u+2,y+2,2,'gunmetal')
                    if u==0:p.box(u,y-1,0,u+1,y+2,16,'steel')
                    if damaged and u<6:p.box(u,y,1,u+2,y+1,5-u//2,'glass')
                else:
                    p.box(u,y+crest-2,0,u+2,y+crest,16,metal)
                    if z%4==1:p.box(u,y+crest,0,u+2,y+crest+1,2,'oxide' if sheet%5==0 else 'gunmetal')
                    w.sunshield.add((x,S+7+(y+crest-1)//16,z))
                if z in (7,40) and 21<=x<=44:
                    p.box(u,0,0,u+2,y,16,'form' if (x+z)%6==1 else 'cast')
                if (z in (6,41) or sheet==27) and not skylight and rng.randrange(4)==0:
                    p.box(u,y+crest,6,u+2,y+crest+1,rng.randrange(9,16),'oxide')
            if z in (10,21,31):p.box(3,0,6,5,2,10,'gunmetal')
    cap=Part(w,32,S+11,6)
    cap.box(9,6,0,23,8,576,'gunmetal')
    cap.box(13,8,0,20,10,576,'zinc')


def warehouse(w):
    rng=Random(5131)
    for side,turn in ((21,3),(45,1)):
        for z in range(10,39):
            if z%7==1 and z+3<39:
                sash(Part(w,side,S+4,z if turn==1 else z+4,turn),64,32,z)
        # Gutter run, drips and the stripe of flaking paint under each downspout.
        q=Part(w,side,S+7,7);q.line((0,-1,0),(0,-1,525),3,'oxide')
        for z in (9,28,38):
            p=Part(w,side,S+1,z)
            p.path([(0,92,0),(-3,89,0),(-3,14,0),(1,7,3)],3,'oxide')
        for z in range(8,40):
            if z%7 in (1,2,3,4) and z>10:continue
            p=Part(w,side,S+3,z,turn)
            for k in (2,8,14):p.box(k,0,0,k+2,54,2,'oxide' if z%9<2 else 'gunmetal')
    # Each truss has a tie beam, paired rafters and alternating open web diagonals.
    for i,z in enumerate((9,15,21,27,33,39)):
        p=Part(w,22,S+6,z)
        p.box(0,0,0,350,3,4,'gunmetal')
        p.path([(0,4,1),(174,61,1),(350,4,1)],4,'oxide')
        for x in range(0,350,25):
            ht=round(4+min(x,350-x)*.325)
            p.line((x,2,1),(x,ht,1),2,'gunmetal')
            xx=min(348,x+25);h2=round(4+min(xx,350-xx)*.325)
            p.line((x,ht if (x//25)%2 else 2,1),(xx,2 if (x//25)%2 else h2,1),2,'oxide')
        if i in (1,3,4):lamp(p.sub(110,-3,0),36,i!=3,3)
    pitched_roof(w)
    for x,z in ((24,12),(40,18),(40,35)):
        p=Part(w,x,ridge(x)+1,z)
        p.cylinder(8,0,8,6,9,'steel');p.cylinder(8,9,8,9,2,'gunmetal')
    # Travelling crane: festooned supply, monorail and the hook left over an empty pallet.
    for x in (24,42):
        p=Part(w,x,S+6,17);p.box(0,-2,0,4,3,316,'gunmetal')
    p=Part(w,24,S+6,29)
    p.box(0,-5,0,291,0,6,'warning');p.box(0,-5,13,291,0,19,'ochre')
    for i in range(0,283,20):
        p.line((i,-3,3),(i+15,-3,16),2,'gunmetal')
    p.box(111,-11,1,136,-4,18,'oxide')
    for k in range(10):
        p.cylinder(124,-13-3*k,9,3,2,'gunmetal','z' if k%2 else 'x',2)
    p.path([(124,-41,9),(124,-47,9),(128,-50,9),(133,-48,9),(134,-44,9)],3,'warning')
    # The loading shutter is frozen halfway up. Paint is interrupted by missing slats.
    p=Part(w,29,S+1,40)
    for yy in range(53,80,3):p.box(0,yy,11,128,yy+2,15,'jade' if yy%4 else 'steel')
    for x in (-4,128):p.box(x,0,11,x+4,79,16,'gunmetal')
    p.box(-14,80,16,145,100,18,'viridian')
    p.text(-8,84,18,'ЛЕСОУЧАСТОК', 'enamel',2);p.text(103,84,18,'04','warning',2)
    p.text(-7,96,18,'1981','mint')
    extinguisher(Part(w,37,S+1,39,2))
    for x,z,levels in ((22.3,36,3),(25,36.4,1),(39,32,4),(22,26,2)):
        p=Part(w,x,S+1,z)
        for t in range(levels):pallet(p.sub(t%2,5*t,t%3))
    for x,z,m in [(40,37,'jade'),(41,37,'oxide'),(40.4,36,'viridian'),(23,32,'oxide'),(24,32,'jade')]:
        drum(Part(w,x,S+1,z),8,0,8,m)
    drum(Part(w,41,S+1,34),7,7,1,'redlead',False,'z')
    for x,z in [(22,24),(39,39),(25,29)]:debris(Part(w,x,S+1,z),x+z,'rubble',25,8)
    for x,z in ((25,35),(24,34),(38,33),(39,34)):crate(Part(w,x,S+1,z),15,15,15)
    for x in (22,36):
        container(Part(w,x,S+1,17),81,81,42,'oxide' if x==22 else 'viridian',False)
    container(Part(w,29.6,S+1,17),90,92,51,'redlead',True)
    vault(w)


def container(p,w,d,h,paint,passage):
    for x in (0,w-3):
        p.box(x,0,0,x+3,h,d,paint)
        for z in range(2,d,7):p.box(x-1,2,z,x+4,h-2,z+2,'oxide' if z%4==0 else paint)
    p.box(0,h-3,0,w,h,d,paint);p.box(0,h-3,d,w,h,d+3,'gunmetal')
    if not passage:
        p.box(1,0,d-3,w-2,h-2,d,paint)
        for x in range(4,w,7):p.box(x,2,d,x+2,h-3,d+2,'oxide')
        for x in (w//2-7,w//2+7):p.box(x,2,d+2,x+2,h-3,d+4,'steel')
        p.text(5,h-12,d+2,'Л 17','enamel')
    else:
        p.box(w-21,0,d-3,w-2,h,d,paint)
        p.line((2,1,d),(16,1,d+28),3,'oxide');p.line((2,h-3,d),(16,h-3,d+28),3,'oxide')
        for k in range(13):
            p.box(2+k,2,d+2*k,5+k,h-3,d+2*k+3,paint)
        p.text(w-19,h-12,d,'09','enamel')


def vault(w):
    p=Part(w,30,S+1,16)
    for x in (-4,64):
        p.box(x,0,0,x+4,68,16,'gunmetal')
    p.box(-4,64,0,68,69,16,'bolts')
    # The leaf has run beyond its recess. The left-hand two metres remain passable.
    p=p.sub(-4,0,0)
    p.box(32,0,3,96,63,14,'gunmetal')
    p.box(35,3,14,93,59,16,'steel')
    p.box(39,7,16,89,55,18,'jade')
    for i in range(6):
        p.box(32+i,2+i*6,15,35+i,7+i*6,19,'rubber')
    for x in (39,85):
        for y in (8,20,41,53):p.box(x,y,18,x+3,y+3,20,'copper')
    p.cylinder(63,31,18,15,3,'gunmetal','z',12)
    p.wheel(63,31,23,13,'z','oxide')
    for y in (8,46):
        p.cylinder(88,y,11,5,11,'steel','y');p.box(84,y+3,13,100,y+7,18,'gunmetal')
    p.text(40,49,18,'Д-4','enamel')
    p.path([(36,1,17),(40,12,17),(35,18,17),(39,28,17)],3,'ink')
    p.box(-10,32,9,-5,45,13,'gunmetal');p.box(-9,39,13,-6,42,14,'alarm')


def lodge(w):
    sash(Part(w,47,S+2,59.8),64,32,3)
    for z in (53,54,57):sash(Part(w,45,S+2,z+1,1),16,16,z)
    p=Part(w,47,S+1,56.9)
    table(p,47,17,15,'wood','jade')
    phone(p.sub(2,15,3));paper(p,19,15,3,8,9);mug(p,36,15,8)
    banker(p,41,15,4);stool(Part(w,49,S+1,56,2),True)
    paper(Part(w,47.6,S+1,55),1,0,1);p=Part(w,47,S+3,58.8,2)
    p.box(0,0,0,23,14,2,'wood');p.box(2,2,2,21,12,3,'kraft');p.text(3,4,3,'17 XI','ink')
    p=Part(w,45,S+3,58,1);p.box(0,-2,0,31,10,3,'redlead');p.text(2,1,3,'КПП 04','enamel')
    p=Part(w,44,S+1,54)
    p.box(0,0,0,8,19,13,'gunmetal');p.cylinder(3,16,5,4,8,'oxide','z')
    for i in range(45):
        x=-i;yy=17+i//12
        p.box(x,yy,3,x+1,yy+4,7,'red' if i//7%2 else 'enamel')
    p.path([(-44,21,5),(-50,17,5),(-56,17,5)],3,'redlead')
    for x in (35,44):
        q=Part(w,x,S+1,54);q.box(3,0,2,11,26,10,'cast');q.box(4,19,3,10,25,9,'warning')
    debris(Part(w,45.4,S+1,58.2),77,'glass',17,7)


def perimeter(w):
    rng=Random(819)
    def run(p,length,breaches=()):
        for i in range(0,length*16,64):
            if any(a<=i/16<b for a,b in breaches):continue
            p.box(i-1,0,6,i+2,37,9,'oxide');p.line((i,36,7),(i,42,11),2,'gunmetal')
        for i in range(length*2):
            if any(a<=i/2<b for a,b in breaches):continue
            x=i*8; droop=-2 if i%8 in (3,4,5) else 0
            p.path([(x,38+droop,10),(x+2,42+droop,13),(x+5,41+droop,15),(x+7,37+droop,13),(x+8,38+droop,10)],1,'steel')
            if i%2==0:p.line((x+2,40+droop,12),(x+4,44+droop,14),1,'oxide')
    run(Part(w,10,S+1,2),48)
    run(Part(w,10,S+1,54),48,[(26,43)])
    run(Part(w,10,S+1,54,3),52)
    run(Part(w,59,S+1,2,1),52,[(27,32)])
    p=Part(w,58,S+1,29)
    p.line((8,0,0),(20,29,8),3,'oxide')
    for i in range(8):
        p.line((10,18+i,2),(17,11+i,10+i),1,'steel')
    for x,z,t in [(17,54,0),(53,54,0),(58,43,3),(28,2,2),(10,24,1)]:
        p=Part(w,x,S+2,z+.94 if not t else z,t)
        p.box(0,0,0,27,15,2,'enamel');p.box(1,1,2,26,14,3,'redlead')
        p.text(3,6,3,'СТОП','chalk');p.box(3,3,3,23,4,4,'enamel')
    # Timber triangulation, patchwork guard hut and one missing run of ladder rungs.
    p=Part(w,13,S+1,7)
    for z in (3,48):
        p.line((4,3,z),(49,91,z),3,'wood');p.line((49,3,z),(4,91,z),3,'oldwood')
    for x in (3,48):
        p.line((x,4,4),(x,91,48),3,'wood')
    p=Part(w,12,S+8,6)
    for x in (6,79):
        for z in (6,79):p.box(x,0,z,x+4,45,z+4,'wood')
    for z in (5,81):
        p.box(4,0,z,84,15,z+3,'oldwood')
        p.box(4,32,z,84,36,z+3,'wood')
    for x in (5,81):p.box(x,0,6,x+3,14,81,'wood')
    for x in range(-2,91,5):
        y=40+min(x+2,91-x)//5
        p.box(x,y,-3,x+5,y+2,90 if x!=68 else 72,'oldwood' if x%3 else 'rust')
    for x in (1,10):p.line((x,-112,91),(x,4,84),2,'wood')
    for j in range(-102,3,6):
        if j not in (-84,-78,-72,-30):p.line((1,j,85-j//17),(10,j,85-j//17),2,'kraft')
    for i in range(9):
        a=p.sub(2+(i%3)*12,4*(i//6),57+(i//3%2)*7)
        a.box(0,0,0,13,4,7,'canvas');a.box(1,4,1,12,5,6,'olive')
    p.box(60,0,62,72,3,74,'steel');p.box(65,3,66,68,17,69,'gunmetal')
    p.cylinder(66,20,63,8,14,'oxide','z');p.cylinder(66,20,77,7,2,'enamel','z')
    p.cylinder(66,20,79,8,1,'gunmetal','z',6)
    for x in (62,66,70):p.box(x,14,80,x+1,27,81,'steel')
