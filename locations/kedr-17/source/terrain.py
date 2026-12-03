from math import cos, exp, hypot, sin
from random import Random

from anvil import LOW,HIGH,S
from geometry import Part


def road(z):
    knots=[(32,33),(40,33.5),(47,37),(55,40),(63,42),(71,49),(78,56),(90,58),(101,64)]
    for (a,x),(b,u) in zip(knots,knots[1:]):
        if z<b: return x+(u-x)*max(0,(z-a)/(b-a))
    return 64


def distance_to_yard(x,z):
    return hypot(max(10-x,0,x-57),max(2-z,0,z-54))


def ground(w):
    rng=Random(41863)
    heights={}
    mats=[w.state(m)>>4 for m in ('grass','dirt','gravel','sand','stone','clay','water','moss')]
    for z in range(LOW,HIGH):
        for x in range(LOW,HIGH):
            a=w.blocks[:,z-LOW,x-LOW]
            orig=next((y for y in range(108,48,-1) if a[y]>>4 in mats),63)
            heights[x,z]=orig
            ed=min(x+12,96-x,z+12,101-z)
            if ed<=0: continue
            edge=min(1,ed/11)
            yard=distance_to_yard(x,z)
            rd=abs(x-road(z)) if z>=36 else 30
            bank=min(1,yard/9, max(0,(rd-3)/7))
            relief=1.3+2.3*sin(x*.12+z*.07)+1.4*cos(z*.19-x*.06)+.7*sin(z*.37+x*.16)
            relief+=5*exp(-((x-68)**2+(z-19)**2)/103)-4*exp(-((x-4)**2+(z-64)**2)/29)
            h=round(orig*(1-edge)+(S+bank*relief)*edge)
            heights[x,z]=h
            # Blend into native trees at the survey boundary rather than cutting a square cliff.
            if edge<1 and h==orig: continue
            w.fill(x,max(19,min(orig,h)-11),z,x,h-3,z,'stone')
            w.fill(x,h-2,z,x,h-1,z,'dirt')
            w.fill(x,h+1,z,x,115,z,'air')
            yardfloor=yard<.1
            t='grass' if rng.random()<.78 else 'podzol'
            if yardfloor:
                t='loam' if rng.random()<.79 else rng.choice(['gravel','dirt','podzol'])
            if z>36 and rd<3.1+.36*sin(z*.9):
                t='concrete:7' if rd<2.2 or rng.random()<.76 else rng.choice(['stained_hardened_clay:7','gravel'])
            elif z>36 and rd<4.3: t=rng.choice(['loam','gravel','podzol'])
            w.block(x,h,z,t)
            if bank>.8 and h<S-1 and x<15 and z>54: w.fill(x,h+1,z,x,S-1,z,'water')
    # Soil below the installation is continuous, even where the original seed had caves.
    w.fill(0,27,1,62,62,78,'stone')
    return heights


def spruce(w,h,x,z,rng,tall=None):
    y=h[x,z]+1
    if w.at(x,y,z)==w.state('water'): return
    H=tall or rng.randrange(9,19)
    lean=rng.choice([-1,0,0,1]) if H>12 else 0
    w.fill(x,y,z,x,y+H-1,z,'timber')
    bare=rng.randrange(3,max(4,H//2))
    for dy in range(bare,H+2):
        ax=x+(lean if dy>H*.79 else 0)
        tier=(dy-bare)%3
        radius=max(.65,(H+1-dy)/(H+1-bare)*3.25 + (1-tier)*.5)
        for dz in range(-4,5):
            for dx in range(-4,5):
                if abs(dx)+abs(dz)*.95>radius*1.48+rng.uniform(-.52,.28): continue
                if max(abs(dx),abs(dz))>radius+.28: continue
                if (dx or dz or dy>=H) and not w.at(ax+dx,y+dy,z+dz): w.block(ax+dx,y+dy,z+dz,'leaf')
    if H>=14:
        p=Part(w,x,y,z)
        for a,b,c in [(7,3,1),(0,7,-9),(15,4,8)]:
            p.line((8,10,8),(a,b,c),3,'timber')


def nature(w,h):
    rng=Random(81629); planted=[]
    for _ in range(1200):
        x,z=rng.randrange(-6,91),rng.randrange(-5,94)
        if distance_to_yard(x,z)<3 or (z>34 and abs(x-road(z))<5.5): continue
        if hypot(x-6,z-45)<3.5 or any(hypot(x-a,z-b)<4 for a,b in planted): continue
        planted.append((x,z)); spruce(w,h,x,z,rng)
    for x,z in [(11,37),(55,13),(12,52),(53,4),(53,36)]:
        spruce(w,h,x,z,rng,8+rng.randrange(4))
    for _ in range(1980):
        x,z=rng.randrange(-6,91),rng.randrange(-5,94); d=distance_to_yard(x,z)
        if z>34 and abs(x-road(z))<4 or d<.1 and not (x<18 or x>51): continue
        if hypot(x-6,z-45)<2: continue
        y=h[x,z]+1
        if not w.at(x,y,z) and w.at(x,y-1,z) in [w.state(q) for q in ('dirt','loam','podzol','grass')]:
            w.block(x,y,z,rng.choice(['fern']*8+['weed']*4+['brown_mushroom','red_mushroom']))
    # Stormfall: sawn heartwood, a lifted root plate and a few mossy limbs.
    for x,z,d,n in [(2,56,0,4),(66,47,1,6),(16,67,0,5),(74,9,1,4),(1,24,1,3),(43,82,0,4)]:
        y=h[x,z]+1; p=Part(w,x,y,z,d)
        p.cylinder(7,6,0,6,n*16,'timber','z'); p.cylinder(7,6,n*16,5,1,'kraft','z')
        p.cylinder(7,6,n*16+1,3,1,'wood','z',2)
        for j in range(2,n*2):
            p.line((7,8,j*7),(rng.randrange(-5,19),rng.randrange(10,19),j*7-3),2,'oldwood')
        for j in range(4): p.box(5+j,11,j*12,10+j,13,j*12+8,'mossfelt')
    for x,z,rx,rz in [(17,44,28,14),(43,56,23,9),(50,47,32,12),(33,61,16,12)]:
        for dz in range(-2,3):
            for dx in range(-3,4):
                if (dx*16/rx)**2+(dz*16/rz)**2 < 1:
                    w.block(x+dx,S,z+dz,'water')
                    w.block(x+dx,S-1,z+dz,'loam')
    for z in range(42,78):
        if z in range(52,56) or z%7==0: continue
        for offs in (-1.35,1.3):
            xx=road(z)+offs
            p=Part(w,xx,h[round(xx),z]+1,z)
            for k in (1,8):
                p.line((0,0,k),(3,0,k+3),1,'mud')
        if z in (43,62,68,73):
            p=Part(w,road(z)-2,S+1,z)
            p.path([(0,0,2),(11,0,7),(14,0,6),(19,0,13),(33,0,14)],1,'rubber')
