"""Stage 66: the court of the megamall. Behind the lobby's shutters, of which the middle one is up: a hall two storeys
high under a glazed lantern in the roof, a frozen fountain, two escalators to a balcony round three sides, a sleigh
with its reindeer still hanging over it all. The town's evacuation point was here: camp beds under the west balcony,
the desks under the east one, and on the wall the sheets with the faces of the people nobody found.

Run after mall.py and concourse.py: python3 court.py [part ...]
parts: shell lantern court balcony fronts door (default: all). shell empties the court, so run the others after it.
"""
import math
import random
import sys

import mall
import parking_extra
import yard
from common import G, MALL, SEED, Vox, call, clear, detail, fill
from concourse import LANTERN, M as CM, bench, carton, planter, shut_front, stand, turn
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width
from mall import BASE, PANEL, PILASTER, TOP
from yard import CONC_D

X1, Z1, X2, Z2 = MALL
CX1, CX2, CZ1, CZ2 = -16, 16, 111, 125       # the court inside
LEV2 = G + 6                                  # the balcony slab; feet level of the balcony is one above
VOID = (-11, 111, 11, 120)                    # where the court is open to the roof
EYE = (0, 116)                                # centre of the lantern and of the fountain
OPEN = (-4, 112, 4, 120)                      # the opening in the roof slab
ESC = (-10, 9)                                # west column of each escalator; two wide, z = 111..120
DOOR = (-2, 2)                                # the shutter of the lobby's back wall that is up
W, D = (CX2 - CX1 + 1) * B, (CZ2 - CZ1 + 1) * B     # 528 x 240

M = mats(CM, {
    "step": {"stripes": ["black", "gray", "gray", "gray"], "axis": "y", "size": 1},
    "basin": {"mix": [["minecraft:packed_ice", 4], ["minecraft:snow", 2], ["minecraft:ice", 1]], "scale": 3, "smooth": 3},
    "canvas_g": "minecraft:wool:13", "blanket": "minecraft:wool:7", "blanket_b": "minecraft:wool:11", "blanket_r": "minecraft:wool:14",
    "skin": {"mix": ["minecraft:concrete_powder:1", "minecraft:stained_hardened_clay:0", "minecraft:concrete_powder:12", "minecraft:stained_hardened_clay:1"], "scale": [1, 9, 9]},
    "hair": {"mix": ["minecraft:concrete:15", "minecraft:concrete:12", "minecraft:concrete:4", "minecraft:concrete:7", "minecraft:concrete:1"], "scale": [1, 9, 9]},
    "bulbs": {"checker": ["amber", "black"], "size": 2},
})


def lx(x):
    """Bit x of a world x in the court models."""
    return (x - CX1) * B


def lz(z):
    return (z - CZ1) * B


def in_void(x, z):
    return VOID[0] <= x <= VOID[2] and VOID[1] <= z <= VOID[3]


# ---------------------------------------------------------------- shell
def tile(x, z):
    d = math.hypot(x - EYE[0], z - EYE[1])
    if 4.4 <= d < 5.4:
        return "minecraft:concrete:9"
    return "minecraft:concrete:8" if x % 8 == 0 else "chisel:laboratory:6"


def shell():
    """Normal blocks: the floor, the east wall, the balcony slab round three sides with a darker edge beam."""
    clear([CX1, G, CZ1], [CX2, TOP - 1, CZ2])
    v = Vox(tile=64)
    for x in range(CX1, CX2 + 1):
        for z in range(CZ1, CZ2 + 1):
            v.set(x, G - 1, z, tile(x, z))
            if not in_void(x, z):
                edge = any(in_void(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)))
                v.set(x, LEV2, z, CONC_D if edge else "chisel:laboratory:6")
        for y in range(G, LEV2):                               # piers and the wall over the units under the south balcony
            if x % 8 == 0 or y == G + 5:
                v.set(x, y, CZ2, PILASTER if x % 8 == 0 else PANEL)
    for z in range(CZ1, CZ2 + 1):
        for y in range(G, TOP):
            v.set(CX2 + 1, y, z, BASE if y == G else PANEL)
    v.flush("court shell")


# ---------------------------------------------------------------- the lantern in the roof
def lantern():
    """A glazed pyramid over the court, on a kerb round a 9 x 9 opening in the roof slab. Snow lies on it; the light
    that gets through falls on the fountain."""
    rng = random.Random(SEED + 661)
    ox, oz = OPEN[0] - 1, OPEN[1] - 1
    n = (OPEN[2] - OPEN[0] + 3) * B                             # 176: the opening and a kerb block all round
    fill([OPEN[0], TOP, OPEN[1]], [OPEN[2], TOP + 1, OPEN[3]], "minecraft:air")
    c = n / 2.0
    surf = "56*(1-max(abs(x-80),abs(z-80))/80)"
    o = mall.roof_snow(ox, oz, n // B, n // B) + [cut([B, 0, B], [n - 2 * B, 16, n - 2 * B]),
                                                  box([8, 0, 8], [n - 16, 10, n - 16], "gray", hollow=8, open="y"),
                                                  {"type": "roof", "at": [8, 10, 8], "size": [n - 16, 56, n - 16], "style": "pyramid", "thickness": 2, "mat": "glass"}]
    for (cx, cz) in ((8, 8), (n - 8, 8), (8, n - 8), (n - 8, n - 8)):
        o.append(line([cx, 10, cz], [c, 67, c], 1.3, "steel"))
    for k in (48, 88, 128):
        for a, b in (([k, 10, 8], [c, 66, c]), ([k, 10, n - 8], [c, 66, c]), ([8, 10, k], [c, 66, c]), ([n - 8, 10, k], [c, 66, c])):
            o.append(line(a, b, 0.9, "steel"))
    o += [expr([8, 10, 8], [n - 16, 64, n - 16], "y >= %s && y < %s+1.5+3.5*noise(x/9,z/9) && noise(x/19,z/17) > 0.22" % (surf, surf), "snow", op="keep"),
          line([c, 66, c], [c, 78, c], 0.8, "steel")]
    for _ in range(18):                                         # icicles under the kerb, inside
        side, k = rng.randrange(4), rng.randrange(20, n - 20) + 0.5
        x, z = ((k, 17.5), (k, n - 17.5), (17.5, k), (n - 17.5, k))[side]
        o.append({"type": "line", "op": "keep", "from": [x, 9.5, z], "to": [x, 9.5 - rng.choice((10, 14, 18, 24)), z], "r": 1.0, "r2": 0.4, "mat": "icicle"})
    # the icicles hang through the slab's thickness: the clip reaches one block down, inside the opening only they are
    detail([ox, TOP + 1, oz], o, clip=[0, -B, 0, n, 5 * B, n], materials=M, name="lantern")


# ---------------------------------------------------------------- court floor, fountain, escalators, sleigh
def escalator(rng, luggage=False):
    """An escalator, 32 wide, in a run of 160: a clear block in front of it, the landing, then 112 up over 112 to the
    balcony. Steps a player can climb, glass sides, handrails."""
    side = [[16, 2], [32, 2], [144, 114], [160, 114], [160, 132], [144, 132], [32, 20], [16, 20]]
    body = [[16, 0], [32, 0], [144, 112], [160, 112], [160, 96], [144, 92], [52, 0]]
    o = [{"type": "stairs", "at": [4, 0, 32], "size": [24, 112, 112], "dir": "+z", "steps": 28, "mat": "step"},
         box([4, 0, 16], [24, 2, 16], "dsteel"), box([4, 110, 144], [24, 2, 16], "dsteel"), box([4, 2, 30], [24, 1, 2], "yellow"), box([4, 112, 144], [24, 1, 2], "yellow"),
         {"type": "prism", "op": "cut", "points": [[52, 0], [144, 92], [144, 0]], "axis": "x", "from": 0, "depth": 32},     # open under the truss
         {"type": "prism", "points": body, "axis": "x", "from": 2, "depth": 2, "mat": "plate"}, {"type": "prism", "points": body, "axis": "x", "from": 28, "depth": 2, "mat": "plate"}]
    for x in (2, 28):
        o += [{"type": "prism", "points": side, "axis": "x", "from": x, "depth": 2, "mat": "glass"},
              path([[x + 1, 21, 17], [x + 1, 21, 32], [x + 1, 133, 144], [x + 1, 133, 159]], r=1.3, mat="rubber")]
    o += [box([8, 0, 100], [16, 46, 6], "conc"), box([6, 46, 98], [20, 3, 10], "conc")]                             # the pier half way
    if luggage:
        o += [group(parking_extra.suitcase("red"), move=[9, 36, 62]),
              group(parking_extra.suitcase("green"), move=[12, 70, 96], rotate=[0, 20, 0], pivot=[0, 0, 0]), box([12, 2, 20], [4, 3, 8], "blue")]
    return o


def fountain(rng):
    """The fountain, frozen as it ran, centred on the origin: basin 52 across the radius, two bowls, ice hanging from both."""
    o = [cyl([0, 0, 0], 52, 11, "quartz"), cyl([0, 9, 0], 55, 2, "lgray"), {"type": "cylinder", "op": "cut", "base": [0, 3, 0], "r": 47, "h": 10},
         cyl([0, 3, 0], 47, 4, "basin"), expr([-47, 6, -47], [94, 1, 94], "len(x-47,z-47) < 44 && rand(x,z) > 0.975", "gold"),
         expr([-47, 7, -47], [94, 4, 94], "len(x-47,z-47) < 46 && y < 2.4*noise(x/7,z/7)+0.3", "snow"),
         {"type": "revolve", "base": [0, 3, 0], "axis": "y", "profile": [[9, 0], [7, 4], [4, 8], [4, 22], [9, 25], [22, 29], [23, 32], [6, 33], [3.5, 36], [3.5, 46], [6, 48], [13, 51], [14, 53], [4, 54], [2.5, 60], [0.5, 63]], "mat": "quartz"},
         cyl([0, 55, 0], 2.2, 10, "ice"), sphere([0, 66, 0], 3, "ice")]
    for (r, y0, n, drop) in ((22.5, 29, 34, 18), (13.5, 51, 20, 14)):
        for i in range(n):
            a = i * 6.283 / n + rng.uniform(-0.05, 0.05)
            h = drop * rng.uniform(0.35, 1.0)
            o.append(line([r * math.cos(a), y0, r * math.sin(a)], [r * math.cos(a), y0 - h, r * math.sin(a)], 1.2, "icicle", r2=0.4))
    for i in range(7):                                          # the jets, frozen into humps where they landed
        a = i * 0.9 + 0.3
        o.append(sphere([32 * math.cos(a), 8, 32 * math.sin(a)], [5, 3, 5], "ice"))
    return o


def cot(rng, used=True):
    """A camp bed along z: 12 wide, 32 long."""
    o = [box([0, 4, 0], [12, 1, 32], "canvas_g"), box([0, 4, 0], [1, 1, 32], "steel"), box([11, 4, 0], [1, 1, 32], "steel")]
    o += [box([x, 0, z], [1, 4, 1], "steel") for x in (0, 11) for z in (2, 15, 29)]
    if used:
        o += [box([1, 5, 9 + rng.randint(0, 6)], [10, 2, 16 + rng.randint(0, 5)], rng.choice(("blanket", "blanket_b", "blanket_r", "blanket")), round=1),
              box([2, 5, 1], [8, 2, 6], "white", round=1)]
    return o


def reindeer(nose):
    """Looking east. 20 long, 23 high to the antlers, 6 wide."""
    return [box([0, 8, 1], [13, 5, 4], "brown"), box([1, 0, 1], [2, 8, 2], "brown"), box([1, 0, 3], [2, 8, 2], "brown"), box([10, 0, 1], [2, 8, 2], "brown"), box([10, 0, 3], [2, 8, 2], "brown"),
            line([12.5, 12, 3], [15.5, 16.5, 3], 1.4, "brown"), box([14, 15, 1.5], [5, 3, 3], "brown"), box([-1, 11, 2], [2, 2, 2], "white"),
            box([19, 16, 2], [2, 2, 2], "led_r" if nose else "black"),
            line([15.5, 18, 2], [13.5, 23, 0], 0.8, "wood_l"), line([15.5, 18, 4], [13.5, 23, 6], 0.8, "wood_l"), line([14.6, 20.5, 1], [17, 22.5, 0.5], 0.8, "wood_l"),
            line([14.6, 20.5, 5], [17, 22.5, 5.5], 0.8, "wood_l"), box([4, 12, 0], [3, 2, 6], "red"), box([5, 14, 2], [1, 1, 2], "gold")]


def sleigh():
    """Looking east. 24 long, 14 high, 10 wide."""
    return [box([0, 4, 0], [18, 6, 10], "red"), cut([2, 6, 2], [14, 5, 6]), box([0, 4, 0], [3, 12, 10], "red"), box([0, 15, 0], [3, 1, 10], "gold"), box([0, 9, 0], [18, 1, 10], "gold"),
            path([[18, 6, 5], [21, 8, 5], [22, 12, 5], [20, 14, 5]], r=1.2, mat="red"),
            path([[-3, 3.5, 0.5], [0, 1, 0.5], [18, 1, 0.5], [22, 3, 0.5], [22.5, 6, 0.5]], r=1.0, mat="gold"), path([[-3, 3.5, 9.5], [0, 1, 9.5], [18, 1, 9.5], [22, 3, 9.5], [22.5, 6, 9.5]], r=1.0, mat="gold"),
            box([3, 1, 0], [1, 3, 1], "gold"), box([14, 1, 0], [1, 3, 1], "gold"), box([3, 1, 9], [1, 3, 1], "gold"), box([14, 1, 9], [1, 3, 1], "gold"),
            sphere([8, 13, 5], [5, 4.5, 4], "minecraft:wool:12"), box([12, 10, 3], [4, 4, 4], "green"), box([13, 10, 3], [2, 4, 4], "gold")]


def court():
    """All that stands in the court below the balcony, and in the open middle up to the roof: one model."""
    rng = random.Random(SEED + 662)
    clear([CX1, G, CZ1], [CX2, G + 5, CZ2 - 1])                 # the row z = CZ2 belongs to the units' fronts
    clear([VOID[0], LEV2, VOID[1]], [VOID[2], TOP - 1, VOID[3]])
    cx, cz = lx(EYE[0]) + 8, lz(EYE[1]) + 8
    o = [group(fountain(rng), move=[cx, 0, cz])]
    for i, ex in enumerate(ESC):
        o.append(group(escalator(rng, luggage=i == 0), move=[lx(ex), 0, 0]))
    # round piers under the balcony edge
    for (px, pz) in [(x, 121) for x in (-12, -4, 4, 12)] + [(x, z) for x in (-12, 12) for z in (111, 116)]:
        o += [cyl([lx(px) + 8, 0, lz(pz) + 8], 5, 96, "conc_w"), cyl([lx(px) + 8, 0, lz(pz) + 8], 6.5, 4, "gray"), cyl([lx(px) + 8, 90, lz(pz) + 8], 6.5, 6, "gray")]
    # the sleigh over the fountain, hung from the roof: Rudolph in front, his nose still on
    y0 = 9 * B - 6
    train = [group(sleigh(), move=[-52, 0, -5]), group(reindeer(False), move=[-22, 2, -3]), group(reindeer(True), move=[6, 5, -3]),
             line([-30, 10, 0], [-21, 14, 0], 0.7, "gold"), line([-8, 15, 0], [7, 18, 0], 0.7, "gold")]
    o.append(group(train, scale=1.7, rotate=[0, -24, 0], pivot=[0, 0, 0], move=[cx + 6, y0, cz - 2]))
    for (wx, wz, wy) in ((-56, 26, 27), (-12, 6, 26), (31, -13, 31)):
        o.append(box([cx + wx, y0 + wy, cz + wz], [1, 14 * B - y0 - wy, 1], "steel"))
    # under the west balcony: camp beds in two rows, what was left on and under them, the wall of the missing
    for row, bx in enumerate((6, 40)):
        for k in range(4):
            bz = 14 + k * 38 + (6 if row else 0)
            if row == 1 and k == 2:
                o.append(group(cot(rng, False), move=[bx + 4, 12, bz + 4], rotate=[0, 30, 98], pivot=[0, 0, 0]))
                continue
            o.append(group(cot(rng, rng.random() < 0.8), move=[bx, 0, bz], rotate=[0, rng.randint(-5, 5), 0], pivot=[6, 0, 16]))
            if rng.random() < 0.6:
                o.append(group(parking_extra.suitcase(rng.choice(("red", "blue", "gray", "green")), rng.random() < 0.3), move=[bx + 14, 0, bz + rng.randint(2, 14)], rotate=[0, rng.randint(0, 90), 0], pivot=[0, 0, 0], op="keep"))
    o += [box([0, 68, 22], [1, 12, 62], "white"), text("MISSING", [1, 69, 26], "red", pixel=2, facing="x", depth=1, mirror="z")]
    for row in range(4):
        z = 10
        while z < 150:
            if rng.random() < 0.82:
                y = 17 + row * 12 + rng.randint(-1, 1)
                paper = rng.choice(("paper", "paper", "paper", "yellow", "pink"))
                o += [box([0, y, z], [1, 9, 7], paper), box([0, y + 7, z + 2], [1, 1, 3], "hair"), box([0, y + 5, z + 2], [1, 2, 3], "skin"),
                      box([0, y + 2, z + 1], [1, 1, 5], "gray"), box([0, y + 1, z + 1], [1, 1, 3], "gray")]
            z += rng.choice((8, 9, 9, 10))
    for _ in range(16):                                         # what was put down under the faces
        z = rng.uniform(12, 150)
        o += [cyl([3 + rng.uniform(0, 4), 0, z], 0.9, rng.choice((2, 3, 4)), "white", op="keep")]
    o += [line([4.5, 0.5, 60 + i * 3], [3 + i, 9, 62 + i * 4], 0.6, "dead") for i in range(4)] + [sphere([3.5, 2, 96], [2.5, 2, 2.5], "minecraft:wool:12"), sphere([3.5, 5, 96], 1.8, "minecraft:wool:12")]
    # under the east balcony: the desks of the evacuation point, its banner, water, blankets, a stretcher
    ex = lx(12)
    o += [box([W - 1, 62, 8], [1, 18, 150], "red"), text("EVACUATION POINT B", [W - 2, 66, 12], "white", pixel=2, facing="x", depth=1),
          box([W - 1, 48, 30], [1, 10, 100], "white"), text("BUSES LEAVE FROM GATE 2", [W - 2, 50, 34], "black", pixel=1, facing="x", depth=1)]
    for tz in (20, 70):
        o += [box([ex + 20, 11, tz], [14, 1, 40], "white"), box([ex + 21, 0, tz + 1], [1, 11, 1], "steel"), box([ex + 32, 0, tz + 1], [1, 11, 1], "steel"),
              box([ex + 21, 0, tz + 38], [1, 11, 1], "steel"), box([ex + 32, 0, tz + 38], [1, 11, 1], "steel"),
              box([ex + 22, 12, tz + 4], [9, 5, 12], "card"), box([ex + 23, 12, tz + 20], [7, 1, 9], "paper"), box([ex + 24, 12, tz + 31], [6, 1, 8], "brown"),
              cyl([ex + 30, 12, tz + 34], 1.3, 5, "white")]
        o.append(group([box([0, 6, 0], [9, 1, 9], "blue"), box([8, 7, 0], [1, 9, 9], "blue")] + [box([x, 0, z], [1, 6, 1], "steel") for x in (0, 8) for z in (0, 8)],
                       move=[ex + 38, 0, tz + 14 + (0 if tz < 50 else 8)], rotate=[0, 0 if tz < 50 else 40, 0], pivot=[0, 0, 0]))
    o += [group(yard.pallet(24, 20), move=[ex + 40, 0, 124]), box([ex + 41, 4, 125], [22, 12, 18], "bottles"), box([ex + 41, 16, 125], [22, 1, 18], "glass"),
          box([ex + 42, 17, 126], [12, 8, 16], "bottles"), box([ex + 10, 0, 126], [22, 14, 16], "blanket"), box([ex + 11, 14, 127], [20, 4, 14], "blanket_b"),
          box([ex + 12, 18, 128], [18, 3, 12], "blanket_r")]
    sx = lx(ESC[1]) + 6                                         # a stretcher put down behind the east escalator
    o += [box([sx + 1, 6, 170], [10, 1, 34], "canvas"), box([sx, 5, 168], [1, 1, 38], "steel"), box([sx + 11, 5, 168], [1, 1, 38], "steel"),
          box([sx + 1, 0, 172], [1, 5, 1], "steel"), box([sx + 10, 0, 172], [1, 5, 1], "steel"), box([sx + 1, 0, 200], [1, 5, 1], "steel"), box([sx + 10, 0, 200], [1, 5, 1], "steel")]
    # way out sign over the lobby door, tubs, a bench by the fountain, what people dropped
    o += [box([cx - 14, 70, 0], [28, 10, 1], "green"), text("EXIT", [cx - 8, 72, 1], "white", pixel=1, depth=1), box([cx + 9, 73, 1], [3, 3, 1], "white")]
    o += [group(planter(rng), move=[lx(-8) + 2, 0, 136]), group(planter(rng), move=[lx(7) + 2, 0, 136])]
    o += [group(bench(), move=[cx - 22, 0, cz + 62])]
    for _ in range(40):
        x, z = rng.uniform(70, W - 70), rng.uniform(6, D - 50)
        if math.hypot(x - cx, z - cz) < 58 or abs(x - lx(ESC[0]) - 16) < 22 or abs(x - lx(ESC[1]) - 16) < 22:
            continue
        o.append(group([box([0, 0, 0], [5, 6, 2.5], "bag"), box([1, 6, 1], [3, 1.5, 0.6], "white")] if rng.random() < 0.5 else [box([0, 0, 0], [4, 1, 6], "paper")],
                       move=[x, 0, z], rotate=[0, rng.randint(0, 179), 0], op="keep"))
    detail([CX1, G, CZ1], o, clip=[0, 0, 0, W, 14 * B, D - B], materials=M, name="court")
    v = Vox(tile=64)                                            # the slab round the open middle, in case the model strayed into it
    for x in range(CX1, CX2 + 1):
        for z in range(CZ1, CZ2 + 1):
            if not in_void(x, z):
                edge = any(in_void(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)))
                v.set(x, LEV2, z, CONC_D if edge else "chisel:laboratory:6")
    v.flush("balcony slab")
    call("set_blocks", {"blocks": [{"x": x, "y": LEV2 - 1, "z": z, "block": "minecraft:air"} for (x, z) in ((-14, 115), (14, 114))]})
    call("set_blocks", {"blocks": [{"x": x, "y": LEV2 - 1, "z": z, "block": "minecraft:end_rod:0"} for (x, z) in ((-14, 115), (14, 114))]})


# ---------------------------------------------------------------- level 2
def rail(length, along="x"):
    """Balustrade of glass with a steel rail, 18 high, standing on the slab edge along x (or z)."""
    o = [box([0, 0, 6], [length, 16, 1], "glass"), box([0, 16, 5], [length, 2, 3], "steel")] + [box([k, 0, 5], [2, 16, 3], "steel") for k in range(0, length, 32)]
    return o if along == "x" else [group(o, rotate=[0, 90, 0], pivot=[0, 0, 0], move=[16, 0, 0])]


def poster(w, h, cols, title, tcol="white"):
    """A film poster in a frame, on a wall that looks east: origin = its lower north corner."""
    return [box([0, 0, 0], [1, h + 4, w + 4], "black"), {"type": "box", "at": [1, 2, 2], "size": [1, h, w], "mat": {"gradient": list(cols), "axis": "y", "from": 2, "to": h + 2, "dither": True, "space": "local"}},
            text(title, [2, 4, 2 + (w - text_width(title)) // 2], tcol, facing="x", depth=1, mirror="z")]


def balcony():
    """Level 2: the balustrade round the open middle with garlands on it, the cinema's front on the west wall, KIDS PLANET
    on the east wall, both shut; a photo booth, benches and a machine along the south wall."""
    rng = random.Random(SEED + 663)
    y0 = LEV2 + 1
    clear([CX1, y0, CZ1], [VOID[0] - 1, TOP - 1, CZ2])
    clear([VOID[2] + 1, y0, CZ1], [CX2, TOP - 1, CZ2])
    clear([VOID[0], y0, VOID[3] + 1], [VOID[2], TOP - 1, CZ2])
    h = (TOP - y0) * B                                          # 112
    o = []
    # balustrade: along the south edge of the void (with two gaps for the escalators), and down both sides
    zs = lz(VOID[3] + 1)
    for (a, b) in ((lx(VOID[0]) - 16, lx(ESC[0])), (lx(ESC[0]) + 32, lx(ESC[1])), (lx(ESC[1]) + 32, lx(VOID[2]) + 32)):
        o.append(group(rail(b - a), move=[a, 0, zs - 4]))
    for xs in (lx(VOID[0]) - 16, lx(VOID[2]) + 16):
        o.append(group(rail(zs, "z"), move=[xs + (0 if xs < W / 2 else -2), 0, 0]))
    for xs in (lx(VOID[0]) - 9, lx(VOID[2]) + 24):
        o.append(path([[xs + 0.5, 15.5, 2], [xs + 0.5, 15.5, 54], [xs + 0.5, 15.5, 106], [xs + 0.5, 15.5, zs - 2]], r=1.3, mat="needle", sag=0))
        o += [sphere([xs + 0.5, 15.5, z], 2.2, "red") for z in (28, 80, 132)]
    # the cinema, west wall: the name in bulbs, doors with a chain, three posters, the box office hatch
    o += [box([0, 70, 20], [3, 24, 120], "navy"), box([3, 70, 20], [1, 24, 120], "bulbs"), box([3, 74, 26], [1, 16, 108], "navy"),
          text("CINEMA 1-6", [4, 77, 41], "amber", pixel=2, facing="x", depth=1, mirror="z"),
          box([0, 0, 60], [2, 52, 44], "alu"), box([2, 2, 62], [1, 48, 19], "glassd"), box([2, 2, 83], [1, 48, 19], "glassd"), box([3, 22, 78], [1, 4, 8], "steel"),
          path([[3.5, 26.5, 72.5], [4.5, 22.5, 81.5], [3.5, 26.5, 90.5]], r=0.8, mat="steel"), box([3, 30, 68], [1, 9, 28], "white"), text("CLOSED", [4, 32, 71], "red", facing="x", depth=1, mirror="z")]
    for i, (cols, title) in enumerate(((("navy", "lblue", "white"), "POLAR"), (("black", "red", "orange"), "THE GATE"), (("green", "lime", "yellow"), "SANTA 3"))):
        o.append(group(poster(30, 40, cols, title), move=[0, 12, (8, 112, 150)[i]]))
    o += [box([0, 0, 190], [14, 40, 30], "navy"), box([14, 16, 196], [1, 16, 18], "glass"), box([12, 14, 194], [4, 2, 22], "quartz"), text("TICKETS", [15, 34, 194], "amber", facing="x", depth=1, mirror="z")]
    # KIDS PLANET, east wall: a rainbow over the way in, the shutter down, a rocket to ride, a machine of balls
    for i, c in enumerate(("red", "orange", "yellow", "lime", "lblue", "purple")):
        r = 54 - i * 4
        o.append(path([[W - 2.5, 6 + r * math.sin(t * math.pi / 12), 80 + r * math.cos(t * math.pi / 12)] for t in range(13)], r=2, mat=c))
    o += [box([W - 3, 0, 50], [2, 44, 60], "shutter"), box([W - 4, 0, 50], [1, 2, 60], "steel"), box([W - 3, 62, 34], [2, 12, 92], "yellow"),
          text("KIDS PLANET", [W - 4, 63, 37], "red", pixel=2, facing="x", depth=1)]
    o += [cyl([W - 30, 0, 150], 5, 2, "gray"), cyl([W - 30, 2, 150], 1.5, 6, "steel"), {"type": "cylinder", "base": [W - 40, 10, 150], "axis": "x", "r": 5, "h": 22, "mat": "red"},
          {"type": "cone", "base": [W - 18, 10, 150], "axis": "x", "r": 5, "h": 9, "mat": "white"}, box([W - 40, 6, 149], [4, 12, 2], "blue"), box([W - 33, 15, 148], [6, 3, 4], "tint"),
          cyl([W - 20, 0, 190], 4, 14, "red"), sphere([W - 20, 20, 190], 7, "glass"), sphere([W - 20, 19, 190], 5.5, "goods"), cyl([W - 20, 26, 190], 3, 2, "red")]
    # along the south wall: a photo booth, benches, a machine, the way to the toilets
    o += [box([200, 0, D - 22], [34, 36, 22], "gray"), cut([204, 0, D - 22], [14, 30, 18]), box([204, 8, D - 23], [14, 22, 1], "velvet"), box([222, 4, D - 23], [10, 30, 1], "white"),
          text("PHOTO", [200 + 7, 30, D - 23], "red", pixel=1, depth=1, mirror="x"), box([225, 10, D - 23], [4, 12, 1], "black"),
          group(bench(), move=[120, 0, D - 14]), group(bench(), move=[300, 0, D - 14]),
          box([360, 0, D - 13], [16, 30, 12], "blue"), box([361, 9, D - 14], [10, 17, 1], "black"), box([362, 11, D - 14], [8, 12, 1], "cans"),
          box([430, 40, D - 1], [28, 9, 1], "blue"), text("WC", [440, 42, D - 2], "white", pixel=1, depth=1, mirror="x")]
    for _ in range(10):
        x, z = rng.choice(((rng.uniform(8, 70), rng.uniform(10, D - 30)), (rng.uniform(W - 70, W - 10), rng.uniform(10, D - 30)), (rng.uniform(90, W - 90), rng.uniform(170, D - 30))))
        o.append(group(carton(rng), move=[x, 0, z], rotate=[0, rng.randint(0, 179), 0], pivot=[0, 0, 0], op="keep"))
    # nothing of this may stand in the open middle: cut it out of the model, the court model owns it
    o.append(cut([lx(VOID[0]), 0, 0], [(VOID[2] - VOID[0] + 1) * B, h, lz(VOID[3] + 1)]))
    detail([CX1, y0, CZ1], o, clip=[0, 0, 0, W, h, D], materials=M, name="balcony")
    call("set_blocks", {"blocks": [{"x": x, "y": TOP, "z": z, "block": CONC_D} for (x, z) in ((-14, 118), (14, 118), (0, 123))]})
    call("set_blocks", {"blocks": [{"x": x, "y": TOP, "z": z, "block": LANTERN if x == -14 else "chisel:laboratory:9"} for (x, z) in ((-14, 118), (14, 118), (0, 123))]})


# ---------------------------------------------------------------- the units under the south balcony, the lobby door
SOUTH = ((-15, -9, "SHOES", "brown", "white", {"notes": 1}), (-7, -1, "PERFUME", "purple", "white", {"mark": True}),
         (1, 7, "JEWELS", "black", "yellow", {"torn": True}), (9, 15, "BAGS", "red", "white", {"notes": 2, "mark": True}))


def fronts():
    """Four shuttered units in the row under the south balcony."""
    rng = random.Random(SEED + 664)
    for (a, b, name, col, tcol, opt) in SOUTH:
        w = (b - a + 1) * B
        fill([a, G, CZ2], [b, G + 4, CZ2], "minecraft:air")
        detail([a, G, CZ2], turn(shut_front(w, name, col, tcol, rng, **opt), w), clip=[0, 0, 0, w, 5 * B, B], materials=M, name="front " + name.lower(), quiet=True)
    print("  fronts done")


def door():
    """The middle shutter of the lobby's back wall, run up: the way from the lobby into the court."""
    a, b = DOOR
    w = (b - a + 1) * B
    fill([a, G, Z1 + 9], [b, G + 3, Z1 + 9], "minecraft:air")
    detail([a, G, Z1 + 8], [cut([0, 0, 11], [w, 64, 5])], materials=M, name="lobby shutter", quiet=True, edit=True)
    o = [box([0, 0, 5], [2, 64, 6], "alu"), box([w - 2, 0, 5], [2, 64, 6], "alu"), box([2, 53, 7], [w - 4, 11, 2], "shutter"), box([2, 51, 6], [w - 4, 2, 4], "steel")]
    detail([a, G, Z1 + 9], o, clip=[0, 0, 0, w, 64, B], materials=M, name="court door", quiet=True)


PARTS = {"shell": shell, "lantern": lantern, "court": court, "balcony": balcony, "fronts": fronts, "door": door}

if __name__ == "__main__":
    back = stand((0.5, G, 111.6))
    try:
        for n in (sys.argv[1:] or list(PARTS)):
            PARTS[n]()
    finally:
        call("teleport", back)
