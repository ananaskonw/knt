"""Stage 61: more life (and its absence) on the megamall lot. Planted islands with row signs at the ends of the stall
rows, a second wave of cars parked close to the mall, the vehicles of the evacuation (city bus, ambulance with its
stretcher, news van, taxi, snow plough in its own drift), the big Christmas tree west of the doors, and what people dropped.

Run after parking.py: python3 parking_extra.py [part ...]
parts: islands cars bus ambulance news taxi plough tree litter (default: all)
"""
import math
import random
import sys

import trees
import vehicles
from common import G, SEED, call, detail
from kit import B, box, cut, cyl, expr, group, line, path, sphere, text, text_width
from parking import ROWS, STALL_X1, cart, car, ground_snow, snow_depth, stall_centre

M = dict(vehicles.M)
M.update(trees.M)
M.update({
    "leaf": "minecraft:leaves:1",
    "soil": "minecraft:dirt:1",
    "needle": {"mix": [["minecraft:concrete:13", 4], ["minecraft:wool:13", 3], ["minecraft:stained_hardened_clay:13", 2], ["minecraft:concrete_powder:13", 2]], "scale": 2},
    "tinsel": {"mix": [["minecraft:gold_block", 3], ["minecraft:concrete:4", 2]], "scale": 1},
    "gold": "minecraft:gold_block",
    "dirty": {"mix": [["minecraft:snow", 9], ["minecraft:concrete_powder:8", 1], ["minecraft:gravel", 1]], "scale": 2, "smooth": 3},
    "bag": "minecraft:concrete:15",
    "candy": {"stripes": ["red", "white"], "axis": "y", "size": 3},
})
TREE = (-38, 90)          # block of the Christmas tree's trunk


def free(x1, z1, x2, z2, y1=1, y2=2):
    r = call("count_blocks", {"from": [x1, G + y1, z1], "to": [x2, G + y2, z2]})
    return r["non_air"] == 0


def place(ops, ln, wd, cx, cz, yaw, name, margin=2, drift=7.0, extra=None):
    """Puts a model (nose at x = 0, size ln x wd bits) with its centre on world x, z, turned yaw degrees clockwise from
    nose-west. The lot's snow is rebuilt from bits under it and banked up on the windward (west) side; what already
    stands in the touched blocks is kept."""
    rad = math.radians(yaw)
    hx = (abs(math.cos(rad)) * ln + abs(math.sin(rad)) * wd) / 2.0
    hz = (abs(math.sin(rad)) * ln + abs(math.cos(rad)) * wd) / 2.0
    x1, z1 = int(math.floor(cx - hx / B)) - margin, int(math.floor(cz - hz / B)) - margin
    x2, z2 = int(math.floor(cx + hx / B)) + margin, int(math.floor(cz + hz / B)) + margin
    nx, nz = x2 - x1 + 1, z2 - z1 + 1
    lx, lz = (cx - x1) * B, (cz - z1) * B
    snow = ground_snow(x1, z1, nx, nz)
    if drift:
        w, n1, n2 = lx - hx, lz - hz, lz + hz
        snow.append(expr([0, 0, 0], [nx * B, 16, nz * B], "y < %g*exp(-max(0,%g-x)/7)*step(x,%g)*smoothstep(%g,%g,z)*smoothstep(%g,%g,z)*(0.5+noise(z/7,3))"
                         % (drift * 1.6, w, w + 4, n1 - 8, n1 + 2, n2 + 8, n2 - 2), "snow", op="keep"))
    model = [group(ops, move=[lx - ln / 2.0, 0, lz - wd / 2.0], rotate=[0, yaw, 0], pivot=[ln / 2.0, 0, wd / 2.0])]
    detail([x1, G, z1], snow + model + (extra or []), materials=M, name=name, quiet=True, edit=True)
    return x1, z1


# ---------------------------------------------------------------- islands at the row ends
def row_sign(code):
    tw = text_width(code, 2)
    return [cyl([0, 0, 0], 1.1, 52, "steel"), box([-10, 37, -1], [20, 15, 2], "blue"), box([-10, 37, -1.3], [20, 15, 2.6], "white", hollow=1, open="z"),
            text(code, [-tw / 2.0, 39.5, 0.9], "white", pixel=2, depth=0.6), text(code, [-tw / 2.0, 39.5, -1.5], "white", pixel=2, depth=0.6, mirror="x"),
            sphere([0, 53, 0], [5, 2, 3], "snow")]


def shrub(r):
    return [sphere([0, r * 0.7 + 2.2, 0], [r, r * 0.8, r], "snow"), sphere([0, r * 0.7, 0], [r, r * 0.8, r], "leaf")]


def bin_():
    return [cyl([0, 0, 0], 5, 14, "gray"), cyl([0, 14, 0], 5.6, 1.5, "black"), cyl([0, 5, 0], 5.2, 4, "green"), sphere([0, 16.5, 0], [5, 2.5, 5], "snow")]


def islands():
    rng = random.Random(SEED + 190)
    n = 0
    for ri, r in enumerate(ROWS):
        for ci, ix in enumerate((-68, -8, 7, 67)):
            code = "ABCD"[ri] + str(ci + 1)
            ox, oz = ix - 1, r - 1
            ops = ground_snow(ox, oz, 4, 12)
            isl = [box([0, 0, 0], [32, 5, 160], "yellow", round=13, round_axis="y"),
                   box([0, 0, 0], [32, 5, 160], "conc", round=13, round_axis="y", clip=[0, 0, 10, 32, 5, 150]),
                   box([3, 0, 3], [26, 4.4, 154], "soil", round=11, round_axis="y")]
            ops.append(group(isl, move=[16, 0, 16]))
            ops.append(expr([8, 0, 8], [48, 14, 176], "y < 7.8-0.9*len(max(0,abs(x-24)-12),max(0,abs(z-88)-76))+5*(noise(x/7,z/9)-0.5)", "snow", op="keep"))
            ops.append(group(row_sign(code), move=[32, 4, 30]))
            spots = [44, 70, 122, 148]
            rng.shuffle(spots)
            for z in spots[:2 if ci in (1, 2) else 3]:
                ops.append(group(shrub(rng.uniform(6.5, 9)), move=[32 + rng.uniform(-3, 3), 4, 16 + z]))
            if rng.random() < 0.5:
                ops.append(group(bin_(), move=[32, 4, 16 + 150]))
            detail([ox, G, oz], ops, materials=M, name="island " + code, quiet=True, edit=True)
            if ci in (0, 3):      # a bare tree on the outer islands; the inner ones carry the lamp posts
                h = rng.uniform(6.0, 8.5)
                t = [{"type": "group", "ops": trees.tree(h * B, rng.choice(("birch", "birch", "oak")), rng), "move": [6 * B + 16, 4, 6 * B]}]
                detail([ix - 6, G, r + 5 - 6], t, materials=M, name="island tree", quiet=True, edit=True)
            n += 1
    print("  %d islands" % n)


# ---------------------------------------------------------------- more parked cars, thick near the mall
def cars():
    rng = random.Random(SEED + 191)
    colours = ["red", "blue", "white", "lgray", "gray", "black", "green", "brown", "cyan", "quartz", "orange", "purple", "white", "gray", "black"]
    kinds = ["sedan", "sedan", "hatch", "hatch", "suv", "suv", "van", "pickup"]
    n = tries = 0
    while n < 26 and tries < 400:
        tries += 1
        row, col, south = rng.choice((0, 1, 1, 2, 2, 2, 3, 3, 3, 3)), rng.randint(0, 43), rng.random() < 0.5
        cx, cz = stall_centre(row, col, south)
        if abs(cx) <= 9 or abs(cx) >= 65 or not free(int(cx) - 1, int(cz) - 2, int(cx) + 1, int(cz) + 2):
            continue
        roll = rng.random()
        ops, ln, wd = car(rng.choice(kinds), rng.choice(colours), rng, snow=rng.choice((2, 3, 3, 4, 5)), door=roll < 0.1, burnt=0.1 <= roll < 0.15, smashed=0.15 <= roll < 0.38)
        place(ops, ln, wd, cx + rng.uniform(-0.2, 0.2), cz + rng.uniform(-0.3, 0.3), rng.choice((90, 270)) + rng.uniform(-3, 3), "car", margin=1)
        n += 1
    print("  %d more cars in %d tries" % (n, tries))


# ---------------------------------------------------------------- the evacuation that stopped
def cone(tipped=False):
    o = [box([-3.5, 0, -3.5], [7, 1, 7], "orange"), {"type": "cylinder", "base": [0, 1, 0], "r": 2.8, "r2": 0.8, "h": 9, "mat": "orange"},
         {"type": "cylinder", "base": [0, 4.5, 0], "r": 1.9, "r2": 1.5, "h": 2, "mat": "white"}]
    return group(o, rotate=[0, 0, 90], pivot=[0, 0, 0], move=[0, 3, 0]) if tipped else group(o)


def suitcase(col, open_=False):
    o = [box([0, 0, 0], [13, 5, 9], col, round=1), box([0, 2.2, -0.2], [13, 0.6, 9.4], "black"), box([5, 5, 3.5], [3, 1.2, 2], "black")]
    if open_:
        o = [box([0, 0, 0], [13, 3, 9], col, hollow=0.8, open="top"), box([0.8, 0.8, 0.8], [11.4, 1.6, 7.4], {"mix": ["white", "blue", "red", "lgray"], "scale": 2}),
             box([0, 0, 9], [13, 2.6, 9], col, hollow=0.8, open="top"), box([3, 3, 6], [5, 1, 6], "white"), box([9, 2.5, -4], [4, 0.8, 5], "red")]
    return o


def bus():
    rng = random.Random(SEED + 192)
    ops, ln, wd = vehicles.bus(rng)
    stop = [cyl([0, 0, 0], 1.1, 54, "steel"), box([-7, 40, -1], [14, 14, 2], "blue"), text("BUS", [-5.5, 46, 0.9], "white", depth=0.6), text("7 12", [-7.5 + 0.5, 41, 0.9], "white", depth=0.6),
            text("BUS", [-5.5, 46, -1.5], "white", depth=0.6, mirror="x"), sphere([0, 55, 0], [6, 2, 3], "snow")]
    x1, z1 = place(ops, ln, wd, 60.5, 91.0, 2, "bus", margin=3, drift=9)
    extra = [group(stop, move=[(54.5 - x1) * B, 0, (94.5 - z1) * B])]
    for (x, z, t) in ((56.0, 88.6, False), (57.6, 88.2, False), (59.4, 88.5, True), (61.5, 88.0, False)):
        extra.append(group([cone(t)], move=[(x - x1) * B, 2 * max(1, snow_depth(int(x), int(z))), (z - z1) * B]))
    # what was left at the open door: bags, a case burst open, a toy
    extra += [group(suitcase("red"), move=[(55.2 - x1) * B, 3, (89.0 - z1) * B], rotate=[0, 25, 0]), group(suitcase("blue", True), move=[(56.6 - x1) * B, 3, (89.3 - z1) * B], rotate=[0, -15, 0]),
              group([sphere([0, 2.5, 0], 2.6, "brown"), sphere([0, 6, 0], 2, "brown"), sphere([-1.6, 7.6, 0], 0.9, "brown"), sphere([1.6, 7.6, 0], 0.9, "brown"), sphere([0, 5.6, -1.7], 0.8, "card")],
                    move=[(57.9 - x1) * B, 4, (89.6 - z1) * B])]
    detail([x1, G, z1], extra, materials=M, name="bus stop", quiet=True, edit=True)


def body_bag(full=True):
    if not full:
        return [box([0, 0, 0], [30, 1.6, 10], "bag", round=1), box([4, 1.6, 4.6], [22, 0.3, 0.8], "lgray")]
    return [sphere([15, 2.6, 5], [15, 3.2, 5], "bag"), sphere([6, 3.4, 5], [4.5, 3.4, 4], "bag"), sphere([25, 3, 5], [4, 3, 3.2], "bag"), box([3, 5.2, 4.7], [24, 0.5, 0.6], "lgray"),
            expr([0, 3, 0], [30, 5, 10], "y < 2.6*noise(x/4,z/4)-0.4", "snow", op="keep")]


def wheelchair():
    o = [{"type": "torus", "center": [8, 6, 0], "axis": "z", "R": 5.2, "r": 0.8, "mat": "black"}, {"type": "torus", "center": [8, 6, 11], "axis": "z", "R": 5.2, "r": 0.8, "mat": "black"},
         box([3, 8, 1], [10, 1.5, 9], "blue"), box([11.5, 8, 1], [1.5, 12, 9], "blue"), line([12, 19, 1], [16, 20, 1], 0.6, "steel"), line([12, 19, 10], [16, 20, 10], 0.6, "steel"),
         line([3, 8, 1.5], [0, 2, 1.5], 0.6, "steel"), line([3, 8, 9.5], [0, 2, 9.5], 0.6, "steel"), box([-2, 1.5, 1], [3, 0.8, 3], "steel"), box([-2, 1.5, 7], [3, 0.8, 3], "steel"),
         cyl([1, 1.5, 0.5], 1.5, 1, "black", axis="z"), cyl([1, 1.5, 9.5], 1.5, 1, "black", axis="z")]
    return o


def ambulance():
    rng = random.Random(SEED + 193)
    ops, ln, wd = vehicles.ambulance(rng)
    x1, z1 = place(ops, ln, wd, 11.5, 81.6, 173, "ambulance", margin=3)
    g = vehicles.gurney()
    extra = [group(g, move=[(4.2 - x1) * B, 2 * max(1, snow_depth(4, 83)) - 1, (82.6 - z1) * B], rotate=[0, 24, 0], pivot=[17, 0, 6])]
    for (x, z, t) in ((7.0, 79.3, False), (9.5, 78.9, True), (15.5, 84.2, False)):
        extra.append(group([cone(t)], move=[(x - x1) * B, 2 * max(1, snow_depth(int(x), int(z))), (z - z1) * B]))
    detail([x1, G, z1], extra, materials=M, name="stretcher", quiet=True, edit=True)
    # the row nobody came back for, between the tent and the truck, and a chair by the tent door
    ox, oz = 14, 88
    rows = []
    for i in range(5):
        rows.append(group(body_bag(i != 3), move=[10 + rng.uniform(-2, 2), 2 * max(1, snow_depth(ox + 1, oz + 1 + i)), 6 + i * 13.5], rotate=[0, rng.uniform(-6, 6), 0], pivot=[15, 0, 5]))
    rows.append(group(wheelchair(), move=[62, 5, 4], rotate=[0, 200, 0], pivot=[8, 0, 5]))
    detail([ox, G, oz], rows, materials=M, name="body bags", quiet=True, edit=True)


def news():
    rng = random.Random(SEED + 194)
    ops, ln, wd = vehicles.newsvan(rng)
    x1, z1 = place(ops, ln, wd, -30.5, 81.4, 196, "news van", margin=3)
    # the camera still on its tripod, knocked over, and a cable back to the van
    cam = [line([0, 0, 0], [4, 22, 3], 0.7, "black"), line([8, 0, 0], [4, 22, 3], 0.7, "black"), line([4, 0, 7], [4, 22, 3], 0.7, "black"),
           box([0, 22, 0], [12, 6, 6], "gray"), cyl([-3, 25, 3], 2.2, 4, "black", axis="x"), box([12, 23, 1.5], [2, 4, 3], "black")]
    extra = [group(cam, move=[(-26.2 - x1) * B, 5, (84.4 - z1) * B], rotate=[0, 30, 78], pivot=[4, 0, 3]),
             path([[(-26.0 - x1) * B, 6.5, (84.6 - z1) * B], [(-27.5 - x1) * B, 5.5, (83.6 - z1) * B], [(-28.6 - x1) * B, 6.0, (83.9 - z1) * B], [(-29.5 - x1) * B, 6.5, (82.6 - z1) * B]], 0.6, "black", smooth=True)]
    detail([x1, G, z1], extra, materials=M, name="tv camera", quiet=True, edit=True)


def taxi():
    rng = random.Random(SEED + 195)
    ops, ln, wd = vehicles.taxi(rng)
    x1, z1 = place(ops, ln, wd, -53.0, 93.4, 184, "taxi", margin=2)
    extra = [group(suitcase("brown"), move=[(-54.8 - x1) * B, 2 * max(1, snow_depth(-55, 95)), (95.0 - z1) * B], rotate=[0, 40, 0]),
             group(suitcase("green"), move=[(-53.6 - x1) * B, 2 * max(1, snow_depth(-54, 95)), (95.3 - z1) * B], rotate=[0, -20, 0])]
    detail([x1, G, z1], extra, materials=M, name="taxi luggage", quiet=True, edit=True)


def plough():
    rng = random.Random(SEED + 196)
    # the pile it pushed up in the corner of the lot, a cart and a sign post caught in it
    ox, oz = -76, 82
    pile = ground_snow(ox, oz, 11, 15) + [
        expr([0, 0, 0], [11 * B, 64, 15 * B], "y < 54*exp(-(pow((x-84)/62,2)+pow((z-132)/84,2)))+7*noise(x/11,z/11)+5*noise(x/4,z/4)-3", "dirty"),
        group([cart(True)], move=[112, 30, 96], rotate=[20, 40, 25], pivot=[6, 0, 3]),
        group([cyl([0, 0, 0], 1.1, 60, "steel"), box([-7, 46, -1], [14, 14, 1.5], "blue"), text("P", [-3, 48, 0.4], "white", pixel=2, depth=0.6)], move=[44, 20, 70], rotate=[0, 30, -28], pivot=[0, 0, 0])]
    detail([ox, G, oz], pile, materials=M, name="snow pile")
    ops, ln, wd = vehicles.plough(rng)
    place(ops, ln, wd, -71.4, 76.6, 268, "plough", margin=2, drift=6)


# ---------------------------------------------------------------- the Christmas tree
def tree():
    rng = random.Random(SEED + 197)
    H, R, T = 300.0, 74.0, 37.5
    c = 104.0                       # trunk in model bits: the centre of block 6 of a 13 block square
    ox, oz = TREE[0] - 6, TREE[1] - 6

    def prof(y):
        return (1 - y / H) * R * (0.58 + 0.42 * (1 - (y % T) / T)) + 2

    P = ("((1-y/%g)*%g*(0.58+0.42*(1-mod(y,%g)/%g))+2+9*(noise(x/7,y/5,z/7)-0.5)+(1-y/%g)*5*sin(11*atan2(z-%g,x-%g)+1.7*floor(y/%g)))"
         % (H, R, T, T, H, c, c, T))
    P2 = P.replace("y", "(y-2.6)").replace("mod((y-2.6)", "mod(max(0,y-2.6)")
    L = "len(x-%g,z-%g)" % (c, c)
    ops = ground_snow(ox, oz, 13, 13)
    # little snow under the branches
    ops.append({"type": "expr", "op": "cut", "at": [0, 0, 0], "size": [208, 16, 208], "inside": "y > 2+1.5*noise(x/6,z/6) && %s < 60+8*noise(x/9,z/9)" % L})
    ops += [cyl([c, 0, c], 15, 13, "red"), cyl([c, 5, c], 15.4, 3, "gold"), cyl([c, 13, c], 13, 1, "soil"), cyl([c, 0, c], 5.5, 44, "wood_d")]
    ops.append(expr([0, 20, 0], [208, H, 208], "%s < %s && %s > %s-5 && noise(x/12,y/14,z/12) > 0.53" % (L, P2, L, P2), "snow"))
    ops.append(expr([0, 20, 0], [208, H, 208], "%s < %s && (%s > %s-11 || mod(y,%g) < 3.2)" % (L, P, L, P, T), "needle"))
    # tinsel in one long spiral, a string of lamps in another: most of them dead
    for kind in (0, 1):
        pts = []
        for i in range(150):
            t = i / 149.0
            y = 6 + t * (H - 34)
            a = t * 7.2 * 2 * math.pi + kind * math.pi
            r = prof(y) + 1.2
            pts.append([c + math.cos(a) * r, 20 + y, c + math.sin(a) * r])
        if kind == 0:
            ops.append(path(pts, 0.9, "tinsel"))
        else:
            ops.append(path(pts, 0.55, "black"))
            for i, p in enumerate(pts[::2]):
                lit = rng.random() < 0.35
                col = rng.choice((("red_l", "amber", "blue_l", "chisel:antiblock:10", "chisel:antiblock:13") if lit else
                                  ("minecraft:stained_hardened_clay:14", "minecraft:stained_hardened_clay:4", "minecraft:stained_hardened_clay:11", "minecraft:stained_hardened_clay:5")))
                ops.append(sphere([p[0], p[1] - 1.2, p[2]], 1.3, col))
    for i in range(96):             # baubles
        y = rng.uniform(4, H - 60)
        a = rng.uniform(0, 2 * math.pi)
        r = prof(y) + 0.2
        ops.append(sphere([c + math.cos(a) * r, 20 + y - 2, c + math.sin(a) * r], rng.choice((2.8, 3.3, 3.8)), rng.choice(("red", "gold", "blue", "iron", "red", "gold", "purple"))))
    star = [[0, 13], [3, 4.2], [12.4, 4], [5, -1.6], [7.6, -10.5], [0, -5.2], [-7.6, -10.5], [-5, -1.6], [-12.4, 4], [-3, 4.2]]
    ops.append(group([{"type": "prism", "points": [[c + u, 20 + H + 9 + v] for u, v in star], "axis": "z", "from": c - 1.5, "depth": 3, "mat": "gold"},
                      cyl([c, 20 + H - 6, c], 1.2, 12, "gold")], rotate=[0, 30, 17], pivot=[c, 20 + H - 4, c]))
    # presents under the branches, a rope on candy posts round it all, one stretch trampled down
    for i in range(11):
        a = i * 0.57 + rng.uniform(-0.1, 0.1)
        r = rng.uniform(40, 82)
        w, h, d = rng.uniform(8, 16), rng.uniform(6, 13), rng.uniform(8, 14)
        col, rib = rng.choice((("red", "gold"), ("blue", "white"), ("green", "red"), ("white", "red"), ("purple", "gold"), ("card", "red")))
        ops.append(group([box([0, 0, 0], [w, h, d], col), box([w / 2.0 - 1, 0, -0.2], [2, h + 0.3, d + 0.4], rib), box([-0.2, 0, d / 2.0 - 1], [w + 0.4, h + 0.3, 2], rib),
                          sphere([w / 2.0, h + 1, d / 2.0], [2.5, 1.5, 2.5], rib)],
                         move=[c + math.cos(a) * r - w / 2.0, 2, c + math.sin(a) * r - d / 2.0], rotate=[0, rng.uniform(0, 90), 0], pivot=[w / 2.0, 0, d / 2.0]))
    posts = []
    for i in range(14):
        a = i * 2 * math.pi / 14
        if i in (4, 5):
            continue
        px, pz = c + math.cos(a) * 88, c + math.sin(a) * 88
        ops += [cyl([px, 0, pz], 1.4, 17, "candy"), sphere([px, 18, pz], 1.8, "gold")]
        posts.append([px, 16, pz])
    ops.append(path(posts[:4], 0.6, "red", sag=4))
    ops.append(path(posts[4:] + posts[:1], 0.6, "red", sag=4))
    ops.append(expr([0, 0, 0], [208, 14, 208], "y < 5*smoothstep(64,80,%s)*noise(x/8,z/8)+2*step(90,%s)" % (L, L), "snow", op="keep"))
    detail([ox, G, oz], ops, materials=M, name="christmas tree")
    # a glow from inside, as if part of the string still had power
    call("set_blocks", {"blocks": [{"x": TREE[0], "y": G + y, "z": TREE[1], "block": "minecraft:glowstone"} for y in (3, 8, 12)]})


# ---------------------------------------------------------------- dropped on the way out
def litter():
    rng = random.Random(SEED + 198)
    n = 0
    for _ in range(60):
        x, z = rng.uniform(-60, 60), rng.uniform(56, 83)
        if abs(x) < 6:
            z = rng.uniform(30, 83)
        if not free(int(x) - 1, int(z) - 1, int(x) + 1, int(z) + 1):
            continue
        base = 2 * snow_depth(int(x), int(z))
        kind = rng.choice(("case", "case", "bags", "bags", "cone", "papers", "papers", "boot"))
        if kind == "case":
            o = suitcase(rng.choice(("red", "blue", "black", "brown", "green", "gray")), rng.random() < 0.35)
        elif kind == "bags":
            o = []
            for k in range(rng.randint(1, 3)):
                col = rng.choice(("white", "red", "yellow", "lblue"))
                o += [box([k * 7, 0, rng.uniform(0, 3)], [5, 6, 3], col), line([k * 7 + 1, 6, 1.5], [k * 7 + 2.5, 8, 1.5], 0.4, col), line([k * 7 + 4, 6, 1.5], [k * 7 + 2.5, 8, 1.5], 0.4, col)]
        elif kind == "cone":
            o = [cone(rng.random() < 0.6)]
        elif kind == "papers":
            o = [box([rng.uniform(0, 14), rng.uniform(0, 0.6), rng.uniform(0, 14)], [4, 0.5, 5.5], "paper", rotate=rng.uniform(0, 90)) for k in range(rng.randint(3, 7))]
        else:
            o = [box([0, 0, 0], [6, 2.5, 3], "black", round=1), box([0, 2.5, 0], [3, 4, 3], "black")]
        ox, oz = int(x) - 1, int(z) - 1
        ops = ground_snow(ox, oz, 3, 3) + [group(o, move=[16 + (x % 1) * 8, max(0, base - 1), 16 + (z % 1) * 8], rotate=[0, rng.uniform(0, 360), 0], pivot=[6, 0, 4])]
        detail([ox, G, oz], ops, materials=M, name="litter", quiet=True, edit=True)
        n += 1
    print("  %d dropped things" % n)


PARTS = {"islands": islands, "cars": cars, "bus": bus, "ambulance": ambulance, "news": news, "taxi": taxi, "plough": plough, "tree": tree, "litter": litter}

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(PARTS)):
        print(name, flush=True)
        PARTS[name]()
