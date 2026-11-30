"""Stage 32: inside the store. Drop ceiling, shelving, coolers, counter, wreckage, snow blown in, the blood and the hole.

Uses the store model frame (see store.py): Y = 16 is the floor, X/Z in bits from the store's north-west corner.
Run: python3 interior.py [part ...]     parts: ceiling fixtures counter debris hole backrooms (default: all)
"""
import math
import random
import sys

from common import G, SEED, SHAFT, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text
from store import CE, D, EXTRA, FL, OX, OY, OZ, PART_Z, W, X, Z

CEIL = 70                                   # underside of the drop ceiling
SHOP_Z1 = PART_Z + 11                       # south face of the partition
IN_X1, IN_X2, IN_Z2 = 16, W - 16, D - 16    # inner faces of the walls (before the 3 bit plaster)

MORE = {
    "ctile": {"brick": {"mix": [["white", 7], ["quartz", 4], ["minecraft:concrete_powder:0", 2], ["minecraft:stained_hardened_clay:0", 1]]},
              "mortar": "lgray", "size": [16, 16], "gap": 1, "bond": 0, "plane": "floor"},
    "shelf": "lgray",
    "pegboard": {"checker": ["lgray", "quartz"], "size": 1},
    "laminate": "minecraft:planks:2",
    "screen_static": "chisel:laboratory:10",
    "cans": {"mix": ["red", "lgray", "blue", "green", "orange", "yellow"], "scale": [2, 3, 2]},
    "boxes": {"mix": [["card", 5], ["minecraft:stained_hardened_clay:1", 2], ["minecraft:stained_hardened_clay:4", 1]], "scale": [7, 6, 7]},
    "mags": {"mix": ["red", "white", "lblue", "yellow", "pink", "black", "lime"], "scale": [4, 5, 1]},
    "cups": "white",
    "dirty": {"mix": [["minecraft:concrete_powder:8", 3], ["minecraft:concrete_powder:12", 2], ["none", 4]], "scale": 2, "smooth": 3},
}
M = mats(EXTRA, MORE)

LIT = ((X(8), Z(-45)), (X(-8) + 8, Z(-44)))     # fixtures that still work (over the counter, by the coolers)


def build(ops, name, edit=False):
    return detail([OX, OY, OZ], ops, materials=M, name=name, edit=edit)


# ---------------------------------------------------------------- ceiling
def fixture(lit):
    return [box([0, 0, 0], [34, 3, 12], "steel"), box([2, -0.5, 2], [30, 1.5, 3], "lamp" if lit else "quartz"),
            box([2, -0.5, 7], [30, 1.5, 3], "lamp" if lit else "quartz")]


def ceiling():
    rng = random.Random(SEED + 40)
    ops = [box([IN_X1, CEIL, SHOP_Z1], [IN_X2 - IN_X1, 2, IN_Z2 - SHOP_Z1], "ctile")]
    # plenum clutter that shows through the holes: ducts, conduits, sagging cables
    ops.append(box([X(-9), CEIL + 4, SHOP_Z1 + 10], [X(8) - X(-9), 6, 14], "steel"))
    ops.append(box([X(-1), CEIL + 4, SHOP_Z1 + 10], [14, 6, 120], "steel"))
    for zz in (Z(-46) + 3.5, Z(-42) + 6.5):
        ops.append(line([IN_X1, CEIL + 6.5, zz], [IN_X2, CEIL + 6.5, zz], 0.9, "gray"))
    # missing tiles (holes), a few of them hanging down or lying on the floor
    holes = [(-9, -47), (-8, -47), (-5, -44), (-4, -44), (-4, -43), (0, -46), (1, -46), (3, -41), (6, -45), (6, -44), (9, -42), (-10, -40), (2, -43)]
    for (hx, hz) in holes:
        ops.append(cut([X(hx) + 1, CEIL, Z(hz) + 1], [15, 2, 15]))
    for (hx, hz, rx, rz) in ((-5, -44, 0, 62), (0, -46, -70, 0), (6, -45, 0, -48), (2, -43, 55, 0)):
        ops.append(group([box([0, -1.5, 0], [15, 1.5, 15], "quartz")], move=[X(hx) + 1, CEIL + 1, Z(hz) + 1], rotate=[rx, 0, rz], pivot=[0, 0, 0]))
    for (fx, fz, ry, rx) in ((X(-9), Z(-41), 20, 0), (X(-1), Z(-44), 70, 4), (X(3) + 4, Z(-40), 0, -6), (X(7), Z(-43) + 6, 40, 0)):
        ops.append(group([box([0, 0, 0], [15, 1.5, 15], "quartz")], move=[fx, FL + (2 if rx else 0), fz], rotate=[rx, ry, 0]))
    # light fixtures: three rows of two; two hang by one end, two still work
    spots = [(X(-8) + 8, Z(-44), "lit"), (X(-8) + 8, Z(-40), "ok"), (X(-2), Z(-45), "hang_x"), (X(-2), Z(-41), "ok"),
             (X(8), Z(-45), "lit"), (X(5), Z(-41), "hang_z")]
    for (sx, sz, st) in spots:
        f = fixture(st == "lit")
        if st == "hang_x":
            ops.append(cut([sx - 18, CEIL, sz - 7], [36, 2, 14]))
            ops.append(group(f, move=[sx - 17, CEIL - 1, sz - 6], rotate=[0, 0, -38], pivot=[0, 3, 0]))
            ops.append(path([[sx + 6.5, CEIL + 8, sz + 0.5], [sx + 3.5, CEIL - 6, sz + 1.5], [sx + 8.5, CEIL - 17, sz + 0.5]], r=0.75, mat="rubber", smooth=True))
        elif st == "hang_z":
            ops.append(cut([sx - 18, CEIL, sz - 7], [36, 2, 14]))
            ops.append(group(f, move=[sx - 17, CEIL - 1, sz - 6], rotate=[0, 0, 24], pivot=[34, 3, 0]))
            ops.append(path([[sx - 9.5, CEIL + 8, sz + 0.5], [sx - 12.5, CEIL - 4, sz + 2.5], [sx - 8.5, CEIL - 12, sz + 1.5]], r=0.75, mat="rubber", smooth=True))
        else:
            ops.append(group(f, move=[sx - 17, CEIL - 1, sz - 6]))
    # loose wires hanging out of the holes
    for (hx, hz) in ((-9, -47), (-4, -43), (1, -46), (9, -42)):
        px, pz = X(hx) + 6.5, Z(hz) + 8.5
        n = rng.randint(10, 26)
        ops.append(path([[px, CEIL + 7, pz], [px + 2, CEIL - n * 0.5, pz + 1], [px - 1, CEIL - n, pz + 3]], r=0.75, mat=rng.choice(("rubber", "red", "yellow")), smooth=True))
    # security mirror dome and a dead camera
    ops.append({"type": "dome", "center": [X(4) + 8, CEIL, SHOP_Z1 + 10], "r": 7, "mat": "steel", "rotate": [180, 0, 0]})
    ops.append(box([IN_X2 - 9, CEIL - 6, IN_Z2 - 10], [5, 4, 7], "white"))
    ops.append(box([IN_X2 - 8, CEIL - 5, IN_Z2 - 12], [3, 2, 2], "black"))
    build(ops, "ceiling")
    # real light above the two working fixtures: lanterns let into the roof slab
    for (sx, sz) in LIT:
        wx, wz = OX + int(sx // B), OZ + int(sz // B)
        fill([wx, G + 4, wz], [wx, G + 4, wz], "minecraft:sea_lantern", updates=True)


# ---------------------------------------------------------------- shelving and appliances
def gondola(length, stock, rng):
    """Double sided shelf unit along z, centred on x = 0. 16 wide, 28 high. stock = share of shelf space still filled."""
    ops = [box([-8, 0, 0], [16, 3, length], "gray"), box([-1, 3, 0], [2, 25, length], "pegboard"),
           box([-8, 0, 0], [16, 28, 1.5], "shelf"), box([-8, 0, length - 1.5], [16, 28, 1.5], "shelf"), box([-8, 27, 0], [16, 1, length], "shelf")]
    for lvl in (3, 9, 15, 21):
        for side in (-1, 1):
            xa = -8 if side < 0 else 1
            ops.append(box([xa, lvl, 1.5], [7, 1, length - 3], "shelf"))
            z = 2
            while z < length - 4:
                run = rng.randint(4, 14)
                if rng.random() < stock:
                    ops.append(box([xa + (0 if side < 0 else 1), lvl + 1, z], [6, rng.choice((3, 4, 4, 5)), min(run, length - 2 - z)],
                                   rng.choice(("goods", "goods", "cans", "packs", "bottles"))))
                z += run + rng.randint(0, 3)
    return ops


def cooler(doors, rng):
    """Glass door cooler along x, front facing south (+z). 25 bits per door, 13 deep, 46 high."""
    w = doors * 25 + 3
    ops = [box([0, 0, 0], [w, 46, 13], "gray"), cut([2, 4, 2], [w - 4, 34, 11]), box([0, 40, 0], [w, 6, 14], "blue"),
           box([0, 40, 14], [w, 1, 0.6], "orange"), box([2, 4, 2], [w - 4, 34, 1], "white")]
    for lvl in (4, 12, 20, 28):
        ops.append(box([2, lvl, 3], [w - 4, 1, 8], "shelf"))
        x = 3
        while x < w - 6:
            run = rng.randint(5, 16)
            if rng.random() < 0.55:
                ops.append(box([x, lvl + 1, 4], [min(run, w - 4 - x), 6, 6], "bottles"))
            x += run + rng.randint(1, 4)
    for i in range(doors):
        dx = 2 + i * 25
        ops.append(box([dx + 24, 4, 11], [1.5, 34, 2], "gray"))
        state = ("shut", "open", "shut", "smashed", "shut", "shut")[i % 6]
        leaf = [box([0, 0, 0], [23, 34, 1.5], "steel", hollow=1.5, open="z"), box([1.5, 1.5, 0.4], [20, 31, 0.8], "glass"), box([19, 12, 1.5], [1.2, 9, 1.5], "black")]
        if state == "open":
            ops.append(group(leaf, move=[dx, 4, 11.5], rotate=[0, -75, 0], pivot=[0, 0, 0]))
        elif state == "smashed":
            leaf.append({"type": "expr", "op": "cut", "at": [1.5, 1.5, 0], "size": [20, 31, 2], "inside": "len((x-10)/10,(y-15)/15) < 0.8+0.5*noise(x/3,y/3)"})
            ops.append(group(leaf, move=[dx, 4, 11.5]))
        else:
            ops.append(group(leaf, move=[dx, 4, 11.5]))
    ops.append(text("COLD DRINKS", [(w - 43) // 2, 41, 14.2], "white", pixel=1, depth=0.8))
    return ops


def fixtures():
    rng = random.Random(SEED + 41)
    ops = []
    # coolers along the partition, x = -11 .. -4
    ops.append(group(cooler(5, rng), move=[IN_X1 + 3, FL, SHOP_Z1]))
    # gondola 1 still stands, half looted; gondola 2 fell east against the third one
    ops.append(group(gondola(80, 0.45, rng), move=[X(-7) + 8, FL, Z(-46)]))
    ops.append(group(gondola(80, 0.25, rng), move=[X(-4) + 8, FL, Z(-46)], rotate=[0, 0, -58], pivot=[8, 0, 0]))
    ops.append(group(gondola(48, 0.3, rng), move=[X(0), FL, Z(-45)], rotate=[0, 0, -14], pivot=[8, 0, 0]))
    # coffee and hot food along the west wall
    cs = [box([0, 0, 0], [13, 14, 80], "gray"), box([0, 14, 0], [14, 1.5, 80], "laminate"), box([12, 2, 2], [1, 10, 36], "blue"), box([12, 2, 42], [1, 10, 36], "blue"),
          box([1, 15.5, 4], [10, 12, 9], "black"), box([2, 17, 13], [8, 6, 0.6], "steel"), box([3, 24, 13], [2, 1, 0.6], "red"),
          box([1, 15.5, 16], [10, 12, 9], "steel"), box([2, 17, 25], [8, 6, 0.6], "black"),
          cyl([4, 15.5, 30], 1.6, 7, "cups"), cyl([8, 15.5, 31], 1.6, 5, "cups"), cyl([5, 15.5, 35], 1.6, 3, "cups"),
          box([1, 15.5, 40], [11, 8, 14], "white"), box([12, 17, 41], [0.6, 5, 9], "black"),               # microwave
          box([1, 15.5, 58], [11, 9, 18], "glass", hollow=1), box([1, 15.5, 58], [11, 2, 18], "steel"),    # roller grill
          box([1, 24.5, 58], [11, 1, 18], "steel")]
    for i in range(4):
        cs.append(line([2.5, 18.5, 60.5 + i * 4], [10.5, 18.5, 60.5 + i * 4], 0.8, "steel"))
    cs.append(text("HOT", [12.2, 30, 60], "red", pixel=1, facing="x", depth=0.8, mirror="z"))
    ops.append(group(cs, move=[IN_X1 + 3, FL, Z(-46)]))
    # ATM by the door, forced open
    atm = [box([0, 0, 0], [12, 30, 11], "lgray"), box([0, 30, 0], [12, 5, 11], "blue"), text("ATM", [0.5, 30.5, 11.2], "white", pixel=1, depth=0.8),
           box([2, 19, 11], [8, 7, 0.6], "black"), box([2, 14, 10], [8, 3, 2], "gray"), cut([2, 2, 5], [8, 10, 7]),
           group([box([0, 0, 0], [8, 10, 1], "lgray")], move=[2, 2, 11], rotate=[0, 100, 0], pivot=[0, 0, 0]),
           box([3, 3, 6], [6, 2, 4], "steel"), group([box([0, 0, 0], [6, 2, 9], "steel")], move=[12, 0, 14], rotate=[0, 35, 0])]
    ops.append(group(atm, move=[IN_X1 + 3, FL, Z(-40)], rotate=[0, 90, 0], pivot=[0, 0, 0]))
    # ice cream chest under the west window
    ch = [box([0, 0, 0], [40, 14, 13], "white"), box([0, 4, 13], [40, 2, 0.6], "red"), cut([2, 5, 2], [36, 9, 9]), box([2, 5, 2], [36, 3, 9], "goods"),
          box([1, 13, 1], [20, 1, 11], "glass"), box([24, 13.6, 1], [15, 1, 11], "glass"), text("ICE CREAM", [3, 7.5, 13.2], "blue", pixel=1, depth=0.8)]
    ops.append(group(ch, move=[X(-9), FL, IN_Z2 - 3 - 14], rotate=[0, 180, 0], pivot=[20, 0, 6.5]))
    # magazine rack under the east window, baskets by the door, wet floor sign, spinner rack on its side
    mg = [box([0, 0, 0], [44, 26, 2], "gray")]
    for i, y in enumerate((2, 9, 16)):
        mg.append(box([1, y, -3 + i * 0.01], [42, 1, 4], "gray"))
        mg.append(box([2, y + 1, -2], [40, 5, 1.5], "mags"))
    ops.append(group(mg, move=[X(6), FL, IN_Z2 - 3 - 2]))
    for i in range(4):
        ops.append(box([X(-1) - 6 + (i % 2), FL + i * 2, IN_Z2 - 20], [11, 2.5, 8], "red", hollow=1, open="top"))
    ops.append(group([box([0, 0, 0], [6, 10, 1], "yellow"), box([1, 4, 1], [4, 3, 0.4], "black")], move=[X(2), FL, Z(-43)], rotate=[-20, 30, 0]))
    ops.append(group([box([0, 0, 1], [6, 10, 1], "yellow")], move=[X(2), FL, Z(-43)], rotate=[20, 30, 0], pivot=[0, 0, 2]))
    sp = [cyl([0, 0, 0], 5, 1.5, "gray"), cyl([0, 1.5, 0], 0.9, 26, "steel")]
    for lvl in (5, 11, 17, 23):
        sp.append(cyl([0, lvl, 0], 4.5, 0.8, "steel"))
        sp.append({"type": "cylinder", "base": [0, lvl + 0.8, 0], "axis": "y", "r": 4, "h": 3, "hollow": 1.5, "mat": "goods"})
    ops.append(group(sp, move=[X(2) + 4, FL + 5, Z(-45)], rotate=[0, 40, 88], pivot=[0, 0, 0]))
    # promo stack of crates near the door
    for i, (dx, dz, n) in enumerate(((0, 0, 3), (11, 1, 2), (3, 11, 2), (14, 12, 1))):
        for k in range(n):
            ops.append(box([X(3) + dx, FL + k * 6, Z(-41) + dz], [10, 6, 10], ("blue", "red", "lblue")[(i + k) % 3], hollow=1, open="top"))
            ops.append(box([X(3) + dx + 1, FL + k * 6 + 1, Z(-41) + dz + 1], [8, 5, 8], "bottles"))
    build(ops, "shop fixtures")


# ---------------------------------------------------------------- counter
def counter():
    rng = random.Random(SEED + 42)
    cx = X(5) + 2                      # customer side face of the counter
    z1, z2 = Z(-47), Z(-41)            # north end, south face
    ops = [
        box([cx, FL, z1], [12, 14, z2 - z1], "gray"),
        box([cx, FL, z2 - 12], [X(10) - cx, 14, 12], "gray"),
        box([cx - 1, FL + 14, z1], [14, 1.5, z2 - z1 + 1], "laminate"),
        box([cx - 1, FL + 14, z2 - 13], [X(10) - cx + 1, 1.5, 14], "laminate"),
        box([cx - 0.6, FL + 3, z1 + 2], [0.6, 9, z2 - z1 - 4], "blue"), box([cx - 0.8, FL + 6, z1 + 2], [0.4, 2, z2 - z1 - 4], "orange"),
        box([cx + 2, FL + 3, z2], [X(10) - cx - 4, 9, 0.6], "blue"), box([cx + 2, FL + 6, z2 + 0.2], [X(10) - cx - 4, 2, 0.6], "orange"),
        # the flap at the east end, thrown open against the wall
        group([box([0, 0, 0], [IN_X2 - 3 - X(10), 1.5, 12], "laminate")], move=[X(10), FL + 14, z2 - 13], rotate=[0, 0, 84], pivot=[IN_X2 - 3 - X(10), 0, 0]),
    ]
    # under-counter shelves on the clerk's side
    ops.append(cut([cx + 4, FL + 2, z1 + 3], [8, 10, z2 - z1 - 20]))
    ops.append(box([cx + 4, FL + 7, z1 + 3], [8, 1, z2 - z1 - 20], "shelf"))
    ops.append(box([cx + 5, FL + 2, z1 + 6], [6, 4, 20], "boxes"))
    ops.append(box([cx + 5, FL + 8, z1 + 30], [6, 3, 24], "paper"))
    # register with the drawer pulled out, card terminal, scanner, lottery case, gum rack, bell
    top = FL + 15.5
    reg = [box([0, 0, 0], [10, 4, 10], "black"), box([1, 4, 5], [8, 6, 4], "black"), box([1.5, 5, 4.4], [7, 4, 0.6], "screen_static"),
           box([1, 4, 1], [8, 0.6, 3], "lgray"), box([1, 0.5, -6], [8, 3, 7], "gray", hollow=0.8, open="top"), box([2, 1.3, -5], [6, 1, 5], "green")]
    ops.append(group(reg, move=[cx + 14, top, z2 - 12]))
    ops.append(box([cx + 2, top, z2 - 9], [4, 2, 6], "gray"))
    ops.append(box([cx + 2.5, top + 2, z2 - 8], [3, 0.6, 3], "lime"))
    ops.append(group([box([0, 0, 0], [16, 8, 7], "glass", hollow=0.8), box([1, 1, 1], [14, 5, 5], "mags")], move=[cx + 1, top, z1 + 30]))
    ops.append(group([box([0, 0, 0], [8, 10, 5], "steel", hollow=0.8, open="z"), box([1, 1, 1], [6, 8, 3], "packs")], move=[cx + 1, top, z1 + 52]))
    ops.append(cyl([cx + 30, top, z2 - 5], 1.5, 1.5, "glow"))
    ops.append(box([cx + 44, top, z2 - 9], [9, 0.6, 6], "paper"))
    ops.append(box([cx + 46, top + 0.6, z2 - 8], [5, 0.6, 1], "blood_dry"))
    # cigarette wall behind the clerk: low cabinet and a rack above it, half emptied
    ex = IN_X2 - 3
    ops.append(box([ex - 10, FL, Z(-48) + 4], [10, 14, Z(-43) - Z(-48) - 4], "gray"))
    ops.append(box([ex - 11, FL + 14, Z(-48) + 4], [11, 1.5, Z(-43) - Z(-48) - 4], "laminate"))
    ops.append(box([ex - 6, FL + 20, Z(-48) + 6], [6, 36, Z(-43) - Z(-48) - 10], "gray"))
    for lvl in range(FL + 22, FL + 54, 5):
        ops.append(box([ex - 7, lvl, Z(-48) + 7], [1, 1, Z(-43) - Z(-48) - 12], "shelf"))
        z = Z(-48) + 8
        while z < Z(-43) - 8:
            run = rng.randint(3, 10)
            if rng.random() < 0.5:
                ops.append(box([ex - 7.5, lvl + 1, z], [1.5, 3, min(run, Z(-43) - 6 - z)], "packs"))
            z += run + rng.randint(0, 4)
    ops.append(text("TOBACCO", [ex - 6.6, FL + 57, Z(-47)], "white", pixel=1, facing="x", depth=0.8))
    # clerk's stool knocked over
    ops.append(group([cyl([0, 0, 0], 3.5, 1.5, "black"), cyl([0, -9, 0], 0.9, 9, "steel"), cyl([0, -10, 0], 4, 1, "steel")],
                     move=[X(6) + 5, FL + 4, Z(-43) + 6], rotate=[0, 30, 82], pivot=[0, 0, 0]))
    build(ops, "counter")


# ---------------------------------------------------------------- wreckage on the floor
def debris():
    rng = random.Random(SEED + 43)
    ops = []
    cols = ("red", "yellow", "blue", "orange", "lime", "white", "lblue", "purple", "green", "pink")
    areas = [(X(-6), Z(-46), X(1), Z(-41), 70), (X(-10), Z(-47), X(-7), Z(-41), 22), (X(1), Z(-46), X(5), Z(-40), 30), (X(-8), Z(-41), X(4), Z(-39), 18)]
    for (xa, za, xb, zb, n) in areas:
        for _ in range(n):
            px, pz = rng.uniform(xa, xb), rng.uniform(za, zb)
            kind = rng.random()
            if kind < 0.55:
                s = [rng.choice((2, 3, 4)), rng.choice((1, 2, 3)), rng.choice((2, 3, 5))]
                ops.append(group([box([0, 0, 0], s, rng.choice(cols))], move=[px, FL, pz], rotate=[0, rng.randint(0, 179), 0]))
            elif kind < 0.8:
                if rng.random() < 0.5:
                    ops.append(cyl([px, FL, pz], 1.3, 3, rng.choice(cols)))
                else:
                    ops.append(cyl([px, FL + 1.3, pz], 1.3, 4, rng.choice(cols), axis=rng.choice(("x", "z"))))
            else:
                ops.append(group([box([0, 0, 0], [rng.choice((3, 4)), 0.6, rng.choice((4, 5))], "paper")], move=[px, FL, pz], rotate=[0, rng.randint(0, 179), 0]))
    # broken glass under the smashed panes and by the door
    for (gx, gw) in ((X(-10) + 44, 44), (X(4), 36), (X(0), 48)):
        ops.append(expr([gx - 6, FL, IN_Z2 - 3 - 34], [gw + 12, 1, 34], "rand(x,z) > 0.86+0.1*(%d-z)/34" % 34, "glass"))
        ops.append(expr([gx - 6, FL + 3, D + 2], [gw + 12, 1, 20], "rand(x,z+50) > 0.93", "glass", op="keep"))
    # snow blown in through the broken panes and the open door
    for (gx, gw, deep) in ((X(-10) + 44, 44, 40), (X(4), 36, 30), (X(0) + 2, 44, 56)):
        ops.append(expr([gx - 14, FL, IN_Z2 - 3 - deep], [gw + 28, 16, deep],
                        "y < (11*smoothstep(0,%d,z)+2*noise(x/6,z/6)-1.5)*smoothstep(0,10,min(x,%d-x)+3*noise(z/5,1))" % (deep, gw + 28), "snow", op="keep"))
    # dirt and wet footprints trodden in from the door
    ops.append(expr([X(-1), FL, Z(-45)], [X(5) - X(-1), 1, Z(-39) - Z(-45)], "noise(x/9,z/9) > 0.63 && rand(x,z) > 0.45", "dirty", op="keep"))
    build(ops, "debris")


# ---------------------------------------------------------------- the hole and the blood
def hole():
    hx1, hz1, hx2, hz2 = X(SHAFT[0]), Z(SHAFT[1]), X(SHAFT[2] + 1), Z(SHAFT[3] + 1)
    cxh, czh = (hx1 + hx2) / 2.0, (hz1 + hz2) / 2.0
    hw, hd = (hx2 - hx1) / 2.0, (hz2 - hz1) / 2.0
    edge = "max(abs(x-%f)/%f,abs(z-%f)/%f)" % (cxh - hx1 + 8, hw, czh - hz1 + 8, hd)
    ops = [
        # break through the slab: ragged edge, wider at the top where the tiles came away
        {"type": "expr", "op": "cut", "at": [hx1 - 8, 0, hz1 - 8], "size": [hx2 - hx1 + 16, 16, hz2 - hz1 + 16],
         "inside": "%s < 0.93+0.12*noise(x/5,z/5)+0.05*step(13,y)+0.04*noise(x/2,z/2)" % edge},
    ]
    # tiles lifted and cracked around the edge
    for (ax, az, bx_, bz_) in ((hx1 - 3, hz1 + 10, hx1 - 15, hz1 + 2), (hx1 + 20, hz2 + 2, hx1 + 12, hz2 + 15), (hx2 + 1, hz1 + 30, hx2 + 12, hz1 + 38),
                               (hx1 - 2, hz2 - 12, hx1 - 14, hz2 - 4), (hx2 - 20, hz1 - 2, hx2 - 9, hz1 - 13)):
        ops.append({"type": "line", "op": "cut", "from": [ax + 0.5, 15.5, az + 0.5], "to": [bx_ + 0.5, 15.5, bz_ + 0.5], "r": 0.6})
    build(ops, "hole cut", edit=True)
    add = []
    rng = random.Random(SEED + 44)
    # rebar sticking out of the broken slab
    for i in range(14):
        t = rng.random()
        side = i % 4
        if side == 0:
            a, d = [hx1 - 1, 8.5, hz1 + t * (hz2 - hz1)], [rng.uniform(5, 13), rng.uniform(-6, 2), rng.uniform(-3, 3)]
        elif side == 1:
            a, d = [hx2 + 1, 8.5, hz1 + t * (hz2 - hz1)], [-rng.uniform(5, 13), rng.uniform(-6, 2), rng.uniform(-3, 3)]
        elif side == 2:
            a, d = [hx1 + t * (hx2 - hx1), 8.5, hz1 - 1], [rng.uniform(-3, 3), rng.uniform(-6, 2), rng.uniform(5, 13)]
        else:
            a, d = [hx1 + t * (hx2 - hx1), 8.5, hz2 + 1], [rng.uniform(-3, 3), rng.uniform(-6, 2), -rng.uniform(5, 13)]
        add.append(line(a, [a[0] + d[0], a[1] + d[1], a[2] + d[2]], 0.75, "rust2"))
    # rubble and broken tile on the ledge
    for _ in range(26):
        px = rng.choice((rng.uniform(hx1 - 14, hx1 - 3), rng.uniform(hx2 + 2, hx2 + 10)))
        pz = rng.uniform(hz1 - 6, hz2 + 10)
        add.append(group([box([0, 0, 0], [rng.choice((2, 3, 4)), rng.choice((1, 1, 2)), rng.choice((2, 3))], rng.choice(("conc", "quartz", "lgray", "conc")))],
                         move=[px, FL, pz], rotate=[0, rng.randint(0, 179), 0]))
    # a rope tied round the counter foot, going over the edge
    cx = X(5) + 2
    add.append(path([[cx + 12.5, FL + 3.5, hz1 + 20.5], [cx + 20.5, FL + 1, hz1 + 22.5], [hx1 + 2.5, FL + 0.8, hz1 + 24.5], [hx1 + 6.5, FL - 6, hz1 + 25.5],
                     [hx1 + 7.5, FL - 15.5, hz1 + 25.5]], r=0.8, mat="wood_l", smooth=True))
    add.append({"type": "torus", "center": [cx + 12, FL + 3.5, hz1 + 20.5], "axis": "x", "R": 2.5, "r": 0.8, "mat": "wood_l"})
    # blood: a splash on the east wall under the rack, runs below it, a drag smear into the hole, a hand mark on the flap side of the counter
    ex = IN_X2 - 3
    sy, sz = FL + 17, Z(-44) + 6
    for dz, n in ((-9, 7), (-4, 11), (1, 5), (6, 9), (10, 4)):
        add.append(box([ex - 10.6, FL + 14 - n, sz + dz], [0.6, n, 1], "blood_dry"))
    add.append(expr([ex - 11, FL + 14, sz - 12], [9, 2.6, 26], "noise(x/2.5,z/2.5) > 0.5 && y < 1.2", "blood", op="keep"))
    smear = "y < 1 && abs(z-(%f+0.22*(x-%f)+2.5*sin(x/6))) < 2.2+1.8*noise(x/4,3) && rand(x,z) > 0.18" % (Z(-43) + 6 - hz1 + 8, X(10) - hx1 + 8.0)
    add.append(expr([hx2 - 2, FL, hz1 - 8], [X(11) - hx2 + 10, 1, Z(-42) - hz1 + 16], smear.replace("x-%f" % (X(10) - hx1 + 8.0), "x-0"), "blood", op="keep"))
    for i in range(4):   # finger streaks clawed towards the edge
        zz = hz2 - 22 + i * 3
        add.append(box([hx2 + 1, FL, zz], [rng.randint(7, 12), 0.7, 1], "blood"))
    add.append(expr([hx2 - 4, FL - 14, hz2 - 26], [5, 14, 16], "rand(z,y) > 0.55 && noise(z/3,y/5) > 0.45", "blood_dry", op="paint"))
    # hand mark on the counter top next to the flap
    hm = [box([0, 0, 0], [3, 0.6, 3], "blood")] + [box([i - 0.5 + (0 if i < 3 else 0.3), 0, 3], [0.8, 0.6, 2 + (i % 2)], "blood") for i in range(4)]
    add.append(group(hm, move=[X(9) + 4, FL + 15.5, Z(-42) + 3], rotate=[0, 200, 0]))
    build(add, "hole dressing")
    paint = [expr([hx2 - 6, FL - 15, hz2 - 26], [8, 15, 18], "rand(z,y) > 0.5 && noise(z/3,y/6) > 0.42 && x > 3", "blood_dry", op="paint"),
             # the splash itself: recolours whatever surface is there (cabinet front and top, rack, packs), so nothing floats
             expr([ex - 13, FL + 2, sz - 16], [13, 34, 34],
                  "noise(x/2.3,y/2.3,z/2.3) > 0.4+0.034*len(x-2,(y-14)*1.1,(z-17)*0.9)", "blood", op="paint")]
    build(paint, "blood", edit=True)


# ---------------------------------------------------------------- back rooms
def backrooms():
    rng = random.Random(SEED + 45)
    ops = []
    z1, z2 = 16, PART_Z + 5
    # --- storage (x -11 .. -3): racks with boxes, pallet, mop bucket, breaker panel
    sx1, sx2 = IN_X1 + 3, X(-2) + 5
    for rz in (z1 + 3, z1 + 3):
        pass
    rack = [box([0, 0, 0], [1.5, 44, 12], "steel"), box([62.5, 0, 0], [1.5, 44, 12], "steel")]
    for lvl in (2, 14, 26, 38):
        rack.append(box([0, lvl, 0], [64, 1, 12], "steel"))
        x = 2
        while x < 56:
            w = rng.choice((8, 10, 12))
            if rng.random() < 0.7:
                rack.append(box([x, lvl + 1, 1 + rng.randint(0, 2)], [w, rng.choice((6, 8, 9)), 9], "card"))
                rack.append(box([x + w // 2 - 0.5, lvl + 1, 1], [1, 9, 0.5], "paper"))
            x += w + 1
    ops.append(group(rack, move=[sx1 + 30, FL, z1 + 3]))
    ops.append(group(rack, move=[sx1 + 2, FL, z2 - 30], rotate=[0, 90, 0], pivot=[0, 0, 0]))
    for i in range(3):
        for k in range(2 - (i % 2)):
            ops.append(box([sx1 + 104 + i * 11, FL + 3 + k * 9, z1 + 30 + (i % 2) * 4], [10, 9, 12], "card"))
    ops.append(box([sx1 + 102, FL, z1 + 28], [36, 3, 20], "wood_l"))
    ops.append(cyl([sx1 + 20, FL, z2 - 12], 4, 7, "yellow", hollow=1))
    ops.append(line([sx1 + 20.5, FL + 2, z2 - 11.5], [sx1 + 12.5, FL + 38, z2 - 4.5], 0.8, "wood_l"))
    ops.append(group([box([0, 0, 0], [3, 14, 10], "gray"), group([box([0, 0, 0], [0.8, 14, 10], "lgray")], move=[3, 0, 0], rotate=[0, -115, 0], pivot=[0, 0, 0])]
                     + [box([3, 2 + i * 2, 2], [0.6, 1, 6], ("black", "red")[i % 2]) for i in range(5)], move=[sx1, FL + 22, z1 + 30]))
    # storage door: leaf swung into the room
    ops.append(group([box([0, 0, 0], [14, 34, 1.5], "gray"), box([11, 16, 1.5], [2, 1, 1.5], "steel")], move=[X(-7) + 1, FL, PART_Z + 5], rotate=[0, 80, 0], pivot=[0, 0, 0]))
    ops.append(text("STAFF", [X(-7) - 2, FL + 37, PART_Z + 11], "black", pixel=1, depth=0.6))
    # --- restroom (x -1 .. 3)
    rx1, rx2 = X(-2) + 11, X(4) + 5
    ops.append(box([rx1, FL, z1 + 3], [rx2 - rx1, 30, z2 - z1 - 3], "dado", hollow=1, open="y"))
    wc = [box([0, 0, 0], [8, 6, 10], "quartz", round=2), box([0, 6, 0], [8, 1, 10], "white"), box([0, 0, -4], [8, 14, 4], "quartz"), box([3, 14, -3], [2, 1, 2], "steel")]
    ops.append(group(wc, move=[rx1 + 40, FL, z1 + 8]))
    ops.append(group([box([0, 0, 0], [9, 3, 12], "quartz"), cut([1, 1, 2], [6, 2, 8]), box([4, -12, 4], [2, 12, 3], "steel"), box([0.5, 3, 5], [1.5, 3, 1.5], "steel")],
                     move=[rx1 + 1, FL + 12, z1 + 30]))
    ops.append(box([rx1 + 1, FL + 22, z1 + 28], [0.8, 16, 16], "steel"))
    ops.append({"type": "expr", "op": "cut", "at": [rx1 + 1, FL + 22, z1 + 28], "size": [0.8, 16, 16], "inside": "abs(z-y*0.7-2) < 0.6 || abs(z+y*0.5-13) < 0.6"})
    ops.append(cyl([rx2 - 9, FL + 16, z1 + 8], 2, 3, "white", axis="x"))
    ops.append(group([box([0, 0, 0], [14, 34, 1.5], "white"), box([11, 16, 1.5], [2, 1, 1.5], "steel")], move=[X(1) + 1, FL, PART_Z + 5], rotate=[0, 28, 0], pivot=[0, 0, 0]))
    ops.append(text("WC", [X(1) + 4.5, FL + 37, PART_Z + 11], "black", pixel=1, depth=0.6))
    # --- office (x 5 .. 11): desk with CCTV monitors, chair, safe, cabinet, pin board
    ox1, ox2 = X(4) + 11, IN_X2 - 3
    desk = [box([0, 12, 0], [56, 1.5, 14], "wood_d"), box([0, 0, 0], [1.5, 12, 14], "wood_d"), box([54.5, 0, 0], [1.5, 12, 14], "wood_d"), box([38, 2, 1], [16, 10, 12], "wood_d"),
            box([4, 13.5, 2], [12, 10, 9], "lgray"), box([5, 15, 11], [10, 7, 0.6], "screen_static"),
            box([20, 13.5, 2], [12, 10, 9], "lgray"), box([21, 15, 11], [10, 7, 0.6], "black"),
            box([8, 13.5, 12], [12, 0.8, 2], "black"), box([38, 13.5, 3], [10, 0.6, 8], "paper"), cyl([51, 13.5, 4], 1.4, 3, "white")]
    ops.append(group(desk, move=[ox1 + 4, FL, z1 + 3]))
    ops.append(group([cyl([0, 0, 0], 4, 1, "black"), cyl([0, 1, 0], 0.9, 6, "steel"), box([-4, 7, -4], [8, 2, 8], "blue"), box([-4, 9, 3], [8, 9, 1.5], "blue")],
                     move=[ox1 + 30, FL + 4, z1 + 34], rotate=[86, 40, 0], pivot=[0, 0, 0]))
    safe = [box([0, 0, 0], [16, 18, 14], "gray"), cut([2, 2, 2], [12, 14, 12]), box([2, 9, 2], [12, 1, 10], "steel"),
            group([box([0, 0, 0], [14, 16, 2], "gray"), cyl([7, 8, 2], 2.5, 1, "steel", axis="z")], move=[1, 1, 14], rotate=[0, -110, 0], pivot=[0, 0, 0])]
    ops.append(group(safe, move=[ox2 - 18, FL, z1 + 3]))
    ops.append(box([ox2 - 12, FL, z2 - 22], [12, 30, 14], "lgray"))
    for i in range(3):
        ops.append(box([ox2 - 13 - (5 if i == 1 else 0), FL + 2 + i * 9, z2 - 21], [1 + (5 if i == 1 else 0), 8, 12], "gray"))
    ops.append(box([ox1, FL + 22, z1 + 26], [0.8, 16, 24], "wood_l"))
    for _ in range(9):
        ops.append(box([ox1 + 0.8, FL + 23 + rng.randint(0, 11), z1 + 27 + rng.randint(0, 19)], [0.5, rng.choice((3, 4)), rng.choice((3, 4))], rng.choice(("paper", "yellow", "paper", "pink"))))
    for _ in range(16):
        ops.append(group([box([0, 0, 0], [4, 0.6, 3], "paper")], move=[rng.uniform(ox1 + 4, ox2 - 20), FL, rng.uniform(z1 + 20, z2 - 4)], rotate=[0, rng.randint(0, 179), 0]))
    # office door torn off, leaning in the opening
    ops.append(group([box([0, 0, 0], [14, 34, 1.5], "wood_d"), box([11, 16, 1.5], [2, 1, 1.5], "steel")], move=[X(10) + 2, FL, PART_Z + 12], rotate=[-14, 8, 6], pivot=[0, 0, 0]))
    ops.append(text("OFFICE", [X(10) - 4, FL + 37, PART_Z + 11], "black", pixel=1, depth=0.6))
    build(ops, "back rooms")


PARTS = {"ceiling": ceiling, "fixtures": fixtures, "counter": counter, "debris": debris, "hole": hole, "backrooms": backrooms}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
