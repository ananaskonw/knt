"""Stage 25: along the road. Power line on wooden poles, street lamps at the entries, road signs, marker posts, a guard rail
with a car through it, the bus shelter, the truck jackknifed across the road in the east and the road block in the west.

Run: python3 roadside.py [part ...]     parts: poles lamps signs posts rail shelter truck block (default: all)
"""
import math
import random
import sys

import terrain
from common import G, ROAD_HALF, SEED, call, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width
from parking import M as PM, car, lamp

M = dict(PM)
M.update({"pole": "minecraft:log:1", "creosote": "minecraft:log2:1", "wire": "minecraft:coal_block", "signblue": "minecraft:concrete:11", "signgreen": "minecraft:concrete:13"})

POLE_Z = 10
POLES = [-198, -174, -150, -126, -102, -78, -46, -22, 22, 46, 70, 94, 118, 142, 166, 190]
BROKEN = {-102: "lean", 118: "down"}
ARM_Y, TOP_Y = 136, 150            # crossarm and pole top, bits above the foot
WIRE_Z = (-18, 0, 18)


def foot(x, z):
    return terrain.ground(x, z)


def pole_ops(state):
    ops = [cyl([0, -12, 0], 2.6, TOP_Y + 12, "pole"), box([-2, ARM_Y, -22], [4, 4, 44], "creosote"), line([0.5, ARM_Y - 14, 0.5], [0.5, ARM_Y + 1, -14.5], 0.9, "steel"),
           line([0.5, ARM_Y - 14, 0.5], [0.5, ARM_Y + 1, 14.5], 0.9, "steel"), cyl([0, TOP_Y, 0], 3, 1, "steel"),
           expr([-3, TOP_Y + 1, -3], [6, 4, 6], "y < 2+2*noise(x,z)", "snow"), expr([-2, ARM_Y + 4, -22], [4, 4, 44], "y < 1.5+2*noise(x/2,z/5)", "snow")]
    for wz in WIRE_Z:
        ops += [cyl([0, ARM_Y + 4, wz], 1.3, 3, "white"), cyl([0, ARM_Y + 5, wz], 1.8, 1, "white")]
    ops.append(box([-3.2, 40, -1], [0.8, 6, 4], "yellow"))
    if state == "lean":
        return group(ops, rotate=[19, 0, 0], pivot=[0, 0, 0])
    if state == "down":
        return group(ops, rotate=[84, 12, 0], pivot=[0, 0, 0])
    return group(ops)


def poles():
    rng = random.Random(SEED + 100)
    for x in POLES:
        y = foot(x, POLE_Z)
        st = BROKEN.get(x)
        if st == "down":
            detail([x - 2, y, POLE_Z - 2], [group([pole_ops(st)], move=[2 * B + 8, 4, 2 * B + 8])], materials=M, name="pole", quiet=True)
        else:
            detail([x - 2, y, POLE_Z - 2], [group([pole_ops(st)], move=[2 * B + 8, 0, 2 * B + 8])], materials=M, name="pole", quiet=True)
    # wires span by span; next to a broken pole they hang to the ground instead
    for a, b in zip(POLES, POLES[1:]):
        ya, yb = foot(a, POLE_Z), foot(b, POLE_Z)
        y0 = min(ya, yb)
        span = (b - a) * B
        ops = []
        for wz in WIRE_Z:
            pa = [8, (ya - y0) * B + ARM_Y + 7.5, 2 * B + 8 + wz + 0.5]
            pb = [span + 8, (yb - y0) * B + ARM_Y + 7.5, 2 * B + 8 + wz + 0.5]
            if a in BROKEN or b in BROKEN:
                good, bad = (pa, pb) if b in BROKEN else (pb, pa)
                if rng.random() < 0.8:
                    d = 1 if bad[0] > good[0] else -1
                    ops.append(path([good, [good[0] + d * span * 0.25, good[1] - 60, good[2] + rng.uniform(-6, 6)], [good[0] + d * span * 0.42, (terrain.ground(a + (b - a) // 2, POLE_Z) - y0) * B + 2, good[2] + rng.uniform(-14, 14)],
                                     [good[0] + d * span * 0.6, (terrain.ground(a + (b - a) // 2, POLE_Z) - y0) * B + 1.5, good[2] + rng.uniform(-20, 20)]], r=0.8, mat="wire", smooth=True))
                continue
            ops.append(path([pa, pb], r=0.8, mat="wire", sag=span * 0.035))
        if ops:
            detail([a, y0, POLE_Z - 2], ops, materials=M, name="wires", quiet=True)
    print("  poles and wires done")


def lamps():
    """Single street lamps at the station driveways and the mall entries; the ones marked lit carry a real light."""
    rng = random.Random(SEED + 101)
    lit = []
    for (x, z, state, turn) in ((-33, -9, "ok", 90), (16, -9, "dead", 90), (33, -9, "bent", 90), (-12, 9, "dead", 270), (12, 9, "ok", 270), (-66, 9, "ok", 270), (-50, 9, "dead", 270)):
        y = foot(x, z)
        ops = [cyl([0, 0, 0], 4, 10, "conc"), cyl([0, 10, 0], 1.6, 122, "steel"), line([0, 130, 0], [22, 138, 0], 1.2, "steel"), box([18, 136, -3], [12, 3, 6], "gray"),
               box([19, 135.4, -2], [10, 0.8, 4], "glow" if state == "ok" else "quartz"), expr([18, 139, -3], [12, 5, 6], "y < 2+2.5*noise(x/3,z/3)", "snow")]
        g = group(ops, rotate=[0, turn, 0 if state != "bent" else 13], pivot=[0, 0, 0])
        detail([x - 2, y, z - 2], [group([g], move=[2 * B + 8, 0, 2 * B + 8])], materials=M, name="street lamp", quiet=True)
        if state == "ok":
            dz = -1 if turn == 270 else 1
            lit.append({"x": x, "y": y + 7, "z": z + dz, "block": "minecraft:end_rod:0"})
    call("set_blocks", {"blocks": lit})
    print("  street lamps done")


def board(lines, w, h, col, fg="white", pixel=1, border="white"):
    """A sign face in the y-z plane, readable from the west. Returns ops with the board's min corner at the origin."""
    ops = [box([0, 0, 0], [1.5, h, w], col), box([-0.5, 0, 0], [0.5, h, w], border, hollow=1, open="x")]
    for i, t in enumerate(lines):
        tw = text_width(t, pixel)
        ops.append(text(t, [-0.8, h - (i + 1) * (6 * pixel + 1) - 1, (w - tw) / 2.0], fg, pixel=pixel, facing="x", depth=0.8))
    return ops


def signs():
    """Traffic signs. Those on the south verge face west (seen driving east), those on the north verge face east."""
    def put(x, z, face_east, ops, h=40, post=True):
        y = foot(x, z)
        g = [box([0, 0, 0], [2, h, 2], "steel")] if post else []
        g.append(group(ops, move=[-1 if not face_east else 3, h - 2, 0]))
        m = group(g, rotate=[0, 180, 0] if face_east else None, pivot=[1, 0, 1])
        detail([x - 3, y, z - 3], [group([m], move=[3 * B + 7, -4, 3 * B + 7])], materials=M, name="sign", quiet=True)

    def centred(ops, w):
        return [group(ops, move=[0, 0, -w / 2.0 + 1])]

    # guide board to the mall, two posts
    for (x, z, east) in ((-92, 9, False), (60, -9, True)):
        w = 62
        b = board(["MEGAMALL", "500 M >" if not east else "< 500 M"], w, 26, "signblue", pixel=1)
        b += [box([0, -40, 6], [2, 40, 2], "steel"), box([0, -40, w - 8], [2, 40, 2], "steel"), expr([-1, 26, 0], [3, 5, w], "y < 2+2*noise(z/5,1)", "snow")]
        put(x, z, east, centred(b, w), h=44, post=False)
    for (x, z, east) in ((70, 9, False), (-64, -9, True)):
        w = 44
        b = board(["POLAR", "FUEL 24H"], w, 22, "signgreen", pixel=1)
        b += [box([0, -40, 6], [2, 40, 2], "steel"), box([0, -40, w - 8], [2, 40, 2], "steel"), expr([-1, 22, 0], [3, 5, w], "y < 2+2*noise(z/5,1)", "snow")]
        put(x, z, east, centred(b, w), h=44, post=False)
    # speed limit discs and an ice warning
    for (x, z, east) in ((-140, 9, False), (140, -9, True)):
        disc = [cyl([0, 9, 1], 9, 1.5, "white", axis="x"), cyl([-0.5, 9, 1], 9, 0.6, "red", axis="x", hollow=2), text("50", [-0.9, 6, -2.5], "black", pixel=1, facing="x", depth=0.8)]
        put(x, z, east, disc, h=34)
    for (x, z, east) in ((-170, 9, False), (112, -9, True)):
        tri = [{"type": "prism", "points": [[-9, 0], [11, 0], [1, 17]], "axis": "x", "from": 0, "depth": 1.5, "mat": "red"},
               {"type": "prism", "points": [[-5.5, 2], [7.5, 2], [1, 13]], "axis": "x", "from": -0.4, "depth": 1.2, "mat": "white"},
               box([-0.6, 4, 0.5], [0.6, 6, 1], "black"), box([-0.6, 6.5, -2], [0.6, 1, 6], "black")]
        put(x, z, east, tri, h=32)
    print("  signs done")


def posts():
    """Reflector posts on both verges, every 16 blocks, most of them half buried."""
    rng = random.Random(SEED + 102)
    for x in range(-208, 209, 16):
        for z in (-(ROAD_HALF + 2), ROAD_HALF + 2):
            if terrain.flat_dist(x, z) == 0 or rng.random() < 0.12:
                continue
            y = foot(x, z)
            lean = rng.choice((0, 0, 0, 8, -11, 25))
            ops = [group([box([0, -10, 0], [2, 28, 3], "white"), box([-0.4, 12, 0.5], [0.6, 4, 2], "red"), box([1.8, 12, 0.5], [0.6, 4, 2], "white"), box([0, 16, 0], [2, 2, 3], "black")],
                         move=[7, 0, 7], rotate=[lean, 0, 0], pivot=[0, 0, 1])]
            detail([x, y, z], ops, materials=M, name="post", quiet=True)
    print("  marker posts done")


def rail():
    """Guard rail on the north verge east of the station, torn open where a car left the road."""
    z = -(ROAD_HALF + 2)
    for x0 in range(64, 128, 16):
        y = foot(x0 + 8, z)
        ops = []
        gap = x0 == 96
        ln = 16 * B
        for px in range(0, ln, 32):
            if gap and 64 <= px <= 160:
                continue
            ops.append(box([px + 1, -8, 9], [3, 24, 3], "steel"))
        if not gap:
            ops += [box([0, 9, 7], [ln, 6, 1.5], "steel"), box([0, 11, 6.4], [ln, 2, 0.8], "lgray")]
        else:
            ops += [box([0, 9, 7], [60, 6, 1.5], "steel"), box([176, 9, 7], [ln - 176, 6, 1.5], "steel"),
                    group([box([0, 0, 0], [70, 6, 1.5], "steel")], move=[60, 9, 7], rotate=[0, 38, -8], pivot=[0, 0, 0]),
                    group([box([0, 0, 0], [50, 6, 1.5], "steel")], move=[176, 9, 7], rotate=[0, 150, 12], pivot=[0, 0, 0])]
        detail([x0, y, z - 1], ops, materials=M, name="rail", quiet=True)
    # the car that went through, nose down in the trees' edge
    rng = random.Random(SEED + 103)
    cx, cz = 104.5, -12.5
    y = foot(int(cx), int(cz))
    ops, ln, wd = car("sedan", "blue", rng, snow=3, smashed=True, door=True)
    detail([int(cx) - 4, y, int(cz) - 4], [expr([0, 0, 0], [9 * B, 12, 9 * B], "y < 5+3*noise(x/11,z/11)", "snow"),
                                           group(ops, move=[4 * B - ln / 2.0, 1, 4 * B - wd / 2.0], rotate=[0, 62, -7], pivot=[ln / 2.0, 0, wd / 2.0])], materials=M, name="crashed car")
    print("  rail done")


def shelter():
    """Bus shelter on the south verge by the west entry of the mall lot."""
    x, z = -48, 8
    y = foot(x, z)
    w, d, h = 76, 28, 42
    ops = [expr([-16, 0, -8], [w + 32, 10, d + 20], "y < 4+3*noise(x/13,z/13)", "snow")]
    ops += [box([0, 0, d - 2], [2, h, 2], "steel"), box([w - 2, 0, d - 2], [2, h, 2], "steel"), box([0, 0, 0], [2, h, 2], "steel"), box([w - 2, 0, 0], [2, h, 2], "steel"),
            box([2, 4, d - 1.5], [w - 4, h - 6, 1.5], "glass"), box([0.3, 4, 2], [1.5, h - 6, d - 4], "glass"), box([w - 1.8, 4, 2], [1.5, h - 6, d - 4], "glass"),
            {"type": "expr", "op": "cut", "at": [30, 4, d - 2], "size": [40, 34, 3], "inside": "len(x-20,(y-14)*0.9) < 13+6*noise(x/4,y/4)"},
            box([-3, h, -6], [w + 6, 2.5, d + 8], "gray"), box([-4, h - 1, -7], [w + 8, 1.5, d + 10], "blue", hollow=1.5, open="y"),
            expr([-3, h + 2.5, -6], [w + 6, 9, d + 8], "y < 4+4*noise(x/11,z/7)", "snow"),
            box([6, 7, d - 12], [w - 12, 1.5, 9], "wood_l"), box([8, 0, d - 10], [2, 7, 5], "steel"), box([w - 10, 0, d - 10], [2, 7, 5], "steel"),
            box([w + 6, 0, 4], [2, 46, 2], "steel"), box([w + 2, 34, 4], [10, 12, 1.5], "signblue"), text("BUS", [w + 3, 41, 3.2], "white", pixel=1, depth=0.8, mirror="x"),
            text("12", [w + 4, 35, 3.2], "yellow", pixel=1, depth=0.8, mirror="x"), box([w - 22, 10, d - 2.6], [16, 22, 0.8], "white"),
            box([w - 21, 11, d - 3.0], [14, 20, 0.5], {"mix": [["white", 5], ["black", 2], ["lgray", 2]], "scale": [3, 1, 1]}),
            cyl([-9, 0, 10], 4, 13, "gray", hollow=1), cyl([-9, 13, 10], 4.4, 1.5, "black")]
    rng = random.Random(SEED + 104)
    for _ in range(18):
        ix = rng.randint(-2, w + 2) + 0.5
        ops.append(line([ix, h - 1, -6.5], [ix, h - 1 - rng.choice((3, 5, 7, 10)), -6.5], 0.8, "icicle", r2=0.4))
    detail([x, y, z], ops, materials=M, name="bus shelter")


def truck():
    """An articulated truck jackknifed across both lanes in the east; nobody drives past it."""
    x, z = 150, -6
    ops = [expr([0, 0, 0], [14 * B, 9, 13 * B], "y < (3+4*noise(x/17,z/17))*step(0.45,noise(x/40,z/11))", "snow")]
    cab = [box([0, 9, 0], [34, 30, 38], "red", round=2), box([-0.6, 22, 3], [0.8, 12, 32], "glassd"), box([4, 22, -0.6], [18, 12, 0.8], "glassd"), box([4, 22, 37.8], [18, 12, 0.8], "glassd"),
           box([-1.5, 9, 2], [2, 5, 34], "gray"), box([-0.8, 14, 3], [0.8, 3, 6], "glow"), box([-0.8, 14, 29], [0.8, 3, 6], "glow"), box([-0.8, 12, 12], [0.8, 8, 14], "black"),
           box([34, 9, 4], [26, 6, 30], "gray"), cyl([44, 15, 19], 9, 2, "steel"), cyl([6, 39, 4], 1.5, 12, "steel"), cyl([6, 39, 34], 1.5, 12, "steel"),
           expr([0, 39, 0], [34, 7, 38], "y < 3+3*noise(x/7,z/7)", "snow")]
    for wx in (10, 44, 54):
        for wz in (-1, 34):
            cab.append(cyl([wx, 7, wz], 7, 5, "rubber", axis="z"))
    trailer = [box([0, 16, 0], [170, 44, 40], "white"), box([0, 16, 0], [170, 3, 40], "gray"), box([0, 58, 0], [170, 2, 40], "lgray"), box([2, 12, 4], [166, 4, 32], "gray"),
               text("POLAR FOODS", [42, 34, 40.2], "blue", pixel=2, depth=0.8), text("POLAR FOODS", [42, 34, -0.8], "blue", pixel=2, depth=0.8, mirror="x"),
               box([168.6, 18, 2], [1.5, 40, 17], "lgray"), group([box([0, 0, 0], [1.5, 40, 17], "lgray")], move=[168.6, 18, 21], rotate=[0, -70, 0], pivot=[0, 0, 17]),
               expr([0, 60, 0], [170, 9, 40], "y < 4+4*noise(x/13,z/9)", "snow"), box([14, 0, 12], [3, 12, 3], "steel"), box([14, 0, 26], [3, 12, 3], "steel")]
    for wx in (120, 138, 156):
        for wz in (-1, 36):
            trailer.append(cyl([wx, 7, wz], 7, 5, "rubber", axis="z"))
    for k in range(9):       # crates of the load spilled out of the open door
        trailer.append(group([box([0, 0, 0], [9, 7, 9], ("card", "lblue", "white")[k % 3])], move=[176 + (k % 3) * 11, (k // 3) * 0 + 0, 6 + (k // 3) * 12 + (k % 2) * 3], rotate=[0, k * 23, 0]))
    ops.append(group(cab, move=[2 * B, 0, 9 * B], rotate=[0, -28, 0], pivot=[30, 0, 19]))
    ops.append(group(trailer, move=[3 * B + 8, 0, 4 * B + 4], rotate=[0, 62, 0], pivot=[0, 0, 20]))
    detail([x, G, z], ops, materials=M, name="truck")


def block():
    """Road block in the west: concrete barriers, a board, a patrol car left across the lane."""
    x = -168
    ops = [expr([0, 0, 0], [8 * B, 9, 13 * B], "y < (2+4*noise(x/17,z/17))*step(0.4,noise(x/30,z/13))", "snow")]
    jersey = [{"type": "prism", "points": [[0, 0], [10, 0], [8, 4], [6.5, 14], [3.5, 14], [2, 4]], "axis": "z", "from": 0, "depth": 44, "mat": "conc"},
              box([3.5, 9, 4], [3, 3, 36], {"stripes": ["red", "white"], "axis": "z", "size": 6}), expr([3, 14, 0], [4, 5, 44], "y < 1.5+2*noise(z/7,3)", "snow")]
    for i in range(4):
        ops.append(group(jersey, move=[30 + (i % 2) * 5, 0, 6 + i * 50], rotate=[0, (-6, 4, -3, 8)[i], 0]))
    ops.append(group(board(["ROAD CLOSED", "QUARANTINE ZONE"], 70, 22, "yellow", fg="black", border="black") + [box([0, -30, 6], [2, 30, 2], "steel"), box([0, -30, 62], [2, 30, 2], "steel")],
                     move=[22, 30, 70]))
    detail([x, G, -ROAD_HALF], ops, materials=M, name="road block")
    rng = random.Random(SEED + 105)
    cops, ln, wd = car("sedan", "white", rng, snow=3, police=True)
    detail([x + 9, G, -4], [group(cops, move=[1 * B, 0, 2 * B], rotate=[0, 70, 0], pivot=[ln / 2.0, 0, wd / 2.0]),
                            expr([0, 0, 0], [6 * B, 8, 7 * B], "y < 2+3*noise(x/11,z/11)", "snow", op="keep")], materials=M, name="patrol car")


PARTS = {"poles": poles, "lamps": lamps, "signs": signs, "posts": posts, "rail": rail, "shelter": shelter, "truck": truck, "block": block}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
