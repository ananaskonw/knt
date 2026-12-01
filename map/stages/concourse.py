"""Stage 65: inside the megamall, the west wing. Behind the lobby's west wall a shopping gallery runs under the glazed ridge
of the roof to the tower of freight lift B3: shop fronts on both sides, the Christmas decoration still up, snow where the
panes gave way, frost and crystals where the lift tower stands. A staff door leads on through a service corridor into the
receiving bay, so the lot, the lobby, the gallery, the bay and the lift are one walk.

Run after mall.py, yard.py and lift.py: python3 concourse.py [part ...]
parts: shell fronts gallery overhead service electro shops (default: all). shell empties the wing, so run the others after it.
"""
import math
import random
import sys

import interior
import mall
import parking
import parking_extra
import yard
from common import G, MALL, SEED, Vox, call, clear, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width
from lift import lining
from mall import BASE, PANEL, PILASTER, TOP
from yard import CONC, CONC_D, crystals

X1, Z1, X2, Z2 = MALL
WX1, WX2 = -61, -18                 # the gallery inside: from the lift tower to the lobby wall
GZ1, GZ2 = 104, 108                 # its rows, the ones under the glazed ridge
NZ, SZ = 103, 109                   # rows of its north and south wall
VX1 = -22                           # from here east the gallery is a low vestibule under the solid roof
LEV = G + 5                         # ceiling slab of the shops, string course of the gallery walls
PARTITIONS = (-56, -48, -40, -24)   # walls between the units on the south side
COR = (-75, 110, -57, 112)          # the service corridor behind the tower, x1, z1, x2, z2
RAMP = (-62, -60)                   # where its floor comes down from the bay's level to the mall's
STAFF_DOOR, BAY_DOOR = -58, -72     # doors in the row z = SZ: gallery to corridor, corridor to receiving bay
GLASS, BLACK, LANTERN = "minecraft:stained_glass:15", "minecraft:concrete:15", "minecraft:sea_lantern"
LAMPS = {-56: False, -48: False, -40: True, -32: False, -24: True}      # cube lamps under the trusses: x, alive

M = mats(yard.M, interior.M, mall.M, {
    "rgrille": {"brick": "none", "mortar": "steel", "size": [10, 7], "gap": 1, "bond": 0.5, "plane": "wall"},
    "rgrille_z": {"brick": "none", "mortar": "steel", "size": [10, 7], "gap": 1, "bond": 0.5, "plane": "wall", "along": "z"},
    "needle": parking_extra.M["needle"], "tinsel": parking_extra.M["tinsel"], "gold": "minecraft:gold_block", "candy": parking_extra.M["candy"],
    "navy": "minecraft:concrete:11", "velvet": "minecraft:wool:14", "fur": "minecraft:wool:0", "carpet": "minecraft:wool:14",
    "spray": {"mix": [["minecraft:concrete:14", 4], ["none", 1]], "scale": 1},
    "dead": {"mix": [["minecraft:concrete_powder:12", 3], ["minecraft:stained_hardened_clay:12", 2], ["minecraft:concrete_powder:4", 1]], "scale": 1},
    "poster": {"gradient": ["minecraft:concrete:11", "minecraft:concrete:3", "minecraft:concrete:0"], "axis": "y", "dither": True},
    "panel_g": "chisel:concrete_lightgray:7",
    "rime": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 2], ["none", 2]], "scale": 1},     # on walls: lacy, not a sheet
})


def gx(x):
    """Bit x of a world x in the gallery models."""
    return (x - WX1) * B


def turn(ops, w):
    """A front drawn to look south (+z), turned to look north: for the units on the south side."""
    return [group(ops, rotate=[0, 180, 0], pivot=[0, 0, 0], move=[w, 0, B])]


def bays():
    """The runs between the pilasters, (x1, x2) inclusive."""
    out, a = [], WX1
    for x in range(WX1, WX2 + 2):
        if x % 8 == 0 or x > WX2:
            if x - 1 >= a:
                out.append((a, x - 1))
            a = x + 1
    return out


# ---------------------------------------------------------------- shell
def tile(x, z):
    if x % 8 == 0:
        return "minecraft:concrete:8"
    if x % 8 == 4 and z == 106:
        return "minecraft:concrete:9"
    return "chisel:laboratory:6"


def wall(x, y):
    """The gallery walls above the shop fronts: panels between pilasters, a band of dark glazing for level 2."""
    if x % 8 == 0:
        return PILASTER
    if y == LEV:
        return BASE
    return GLASS if G + 8 <= y <= G + 10 else PANEL


def shell():
    """Normal blocks: floors, the two gallery walls, the units behind the south wall, the corridor, the opening in the roof
    slab under the glazing, the opening in the lobby wall."""
    clear([WX1, G, NZ], [WX2, TOP - 1, Z2 - 1])
    clear([X1 + 1, G, SZ + 1], [WX1 - 1, TOP - 1, Z2 - 1])
    v = Vox(tile=64)
    for x in range(WX1, WX2 + 1):
        pil = x % 8 == 0
        for z in range(GZ1, GZ2 + 1):
            v.set(x, G - 1, z, tile(x, z))
        for y in range(G, TOP):
            if y >= LEV or pil:
                v.set(x, y, NZ, wall(x, y))
                v.set(x, y, SZ, wall(x, y))
            elif x < PARTITIONS[0] and x != STAFF_DOOR or (x == STAFF_DOOR and y > G + 1):
                v.set(x, y, SZ, BASE if y == G else PANEL)                 # the blank wall with the staff door
            if G + 8 <= y <= G + 10 and not pil:
                v.set(x, y, NZ - 1, BLACK)
                v.set(x, y, SZ + 1, BLACK)
        for z in range(SZ + 1, Z2):
            v.set(x, LEV, z, CONC_D)                                       # ceiling of the units
        if x >= VX1:
            for z in range(GZ1, GZ2 + 1):
                v.set(x, LEV, z, CONC_D)                                   # ceiling of the vestibule
    for z in range(GZ1, GZ2 + 1):                                          # the gallery's east end, over the vestibule
        for y in range(LEV + 1, TOP):
            v.set(VX1, y, z, PANEL)
    for px in PARTITIONS:
        for z in range(SZ + 1, Z2):
            for y in range(G, LEV):
                v.set(px, y, z, BASE if y == G else PANEL)
    for z in range(SZ + 2, Z2):                                            # west wall of what lies behind the lobby
        for y in range(G, TOP):
            v.set(WX2 + 1, y, z, BASE if y == G else PANEL)
    for z in range(NZ, SZ + 1):                                            # the lift tower's wall, and the wall over its head
        for y in range(G, TOP):
            v.set(WX1 - 1, y, z, lining(y) if y < G + 10 else PANEL)
    # service corridor: floor at the bay's level west of the ramp, south wall, ceiling
    cx1, cz1, cx2, cz2 = COR
    for x in range(cx1, cx2 + 1):
        for z in range(cz1, cz2 + 2):
            if x < RAMP[0] and z <= cz2:
                v.set(x, G, z, CONC_D)
            if x < WX1:
                v.set(x, LEV, z, CONC_D)
            if z == cz2 + 1:
                for y in range(G, LEV):
                    v.set(x, y, z, CONC_D if y == G else CONC)
    v.flush("concourse shell")
    fill([WX1, TOP, GZ1], [VX1 - 1, TOP, GZ2], "minecraft:air")            # the well under the glass is open now
    fill([WX2 + 1, G, GZ1], [WX2 + 1, G + 4, GZ2], "minecraft:air")        # the way in from the lobby


# ---------------------------------------------------------------- shop fronts
def fascia(w, name, col, tcol):
    return [box([0, 64, 3], [w, 16, 12], col), text(name, [(w - text_width(name, 2)) // 2, 67, 15], tcol, pixel=2, depth=1)]


def notice(x, y, z, head="red"):
    """A sheet of paper taped to something that looks south."""
    return [box([x, y, z], [9, 12, 1], "paper"), box([x + 1, y + 9, z + 0.5], [7, 2, 1], head)] + \
           [box([x + 1, y + k, z + 0.5], [7 - (k % 3), 1, 1], "gray") for k in (2, 4, 6)]



def shut_front(w, name, col, tcol, rng, torn=False, mark=False, notes=0):
    """A unit with its roller shutter down, w wide, 80 high, 16 deep, looking south."""
    o = [box([0, 0, 0], [w, 80, 3], "black")] + fascia(w, name, col, tcol)
    o += [box([0, 0, 3], [4, 64, 12], "alu"), box([w - 4, 0, 3], [4, 64, 12], "alu"), box([4, 60, 3], [w - 8, 4, 12], "alu"),
          box([4, 0, 9], [w - 8, 60, 2], "shutter"), box([4, 0, 8], [w - 8, 3, 4], "steel"), box([w // 2 - 2, 3, 11], [4, 3, 1.5], "black")]
    if torn:        # one corner pried up and bent: darkness behind
        o.append({"type": "expr", "op": "cut", "at": [4, 0, 8], "size": [44, 34, 5], "inside": "y < 30-x*0.72+3*noise(x/4,2)"})
        o.append(line([6, 30, 10.5], [46, 1.5, 12.5], 1.2, "steel"))
    if mark:        # the search teams' spray
        cx = w // 2 - 22
        o += [line([cx, 26, 11.5], [cx + 20, 48, 11.5], 0.9, "spray"), line([cx, 48, 11.5], [cx + 20, 26, 11.5], 0.9, "spray"),
              text("12/24", [w // 2 + 6, 40, 11], "spray", pixel=1, depth=1), text("0", [w // 2 + 12, 30, 11], "spray", pixel=1, depth=1)]
    for i in range(notes):
        o += notice(10 + i * 14 + rng.randint(0, 3), 34 + rng.randint(-3, 3), 11)
    return o


def flower_front(w, rng):
    """The florist on the north side: only a shop window deep, buckets of what froze behind the glass."""
    o = [box([0, 0, 0], [w, 80, 2], "pink"), box([3, 0, 2], [w - 6, 2, 8], "lgray")] + fascia(w, "FLOWERS", "pink", "white")
    o += [box([3, 24, 2], [w - 6, 1, 7], "glass"), box([3, 44, 2], [w - 6, 1, 6], "glass")]
    for lvl, depth in ((2, 8), (25, 7), (45, 6)):
        x = 6
        while x < w - 10:
            r = rng.choice((2.5, 3, 3.5))
            cz = 2 + depth / 2.0
            o.append(cyl([x, lvl, cz], r, rng.choice((4, 5, 6)), rng.choice(("steel", "lblue", "white", "green", "lgray"))))
            for _ in range(rng.randint(2, 5)):
                a, ln = rng.uniform(0, 6.283), rng.uniform(7, 15 if lvl < 40 else 10)
                tip = [x + 3.2 * math.cos(a), lvl + 4 + ln, cz + 2.4 * math.sin(a)]
                o.append(line([x, lvl + 4, cz], tip, 0.6, "dead"))
                o.append(sphere(tip, rng.choice((1.1, 1.4, 1.7)), rng.choice(("dead", "dead", "brown", "red", "purple"))))
            x += rng.randint(9, 15)
    o += [box([0, 0, 9], [3, 64, 5], "alu"), box([w - 3, 0, 9], [3, 64, 5], "alu"), box([0, 61, 9], [w, 3, 5], "alu"), box([3, 0, 10], [w - 6, 4, 3], "gray"),
          box([3, 4, 11], [w - 6, 57, 1.5], "glass")]
    o += [box([k - 1, 4, 10], [2, 57, 3], "alu") for k in range(38, w - 8, 37)]
    # the cold drew on the pane from the bottom up
    o.append(expr([3, 4, 12], [w - 6, 57, 1], "noise(x/6,y/6) > 0.5+0.5*smoothstep(0,44,y)", "rime", op="keep"))
    return o


def glass_front(w, name, col, tcol, rng, door=None, leaf=(0, 0), smash=(), grille=None, stickers=()):
    """A glazed front looking south: frame, stall riser, panes, a pair of doors (leaf = opening angle of each), holes in the
    glass (x, y, r), a roller grille down to the height given."""
    o = fascia(w, name, col, tcol)
    o += [box([0, 0, 8], [3, 64, 5], "alu"), box([w - 3, 0, 8], [3, 64, 5], "alu"), box([0, 61, 8], [w, 3, 5], "alu"), box([3, 0, 9], [w - 6, 5, 3], "gray"),
          box([3, 5, 10], [w - 6, 56, 1.5], "glass")]
    for (sx, sy, text_, scol) in stickers:
        tw = text_width(text_, 1)
        o += [box([sx, sy, 11], [tw + 4, 9, 1], scol), text(text_, [sx + 2, sy + 2, 12], "white", pixel=1, depth=1)]
    for (bx, by, r) in smash:
        o.append({"type": "expr", "op": "cut", "at": [bx - 34, 5, 9], "size": [68, 56, 5], "inside": "len(x-34,(y-%d)*0.85) < %d+8*noise(x/5,y/5)" % (by - 5, r)})
        o.append(expr([bx - 30, 0, 12], [60, 2, 4], "rand(x,z) > 0.8", "glass", op="keep"))
    if door:
        a, b = door
        lw = (b - a) / 2.0
        o.append(cut([a, 0, 8], [b - a, 50, 6]))
        o += [box([a - 2, 0, 8], [2, 52, 5], "alu"), box([b, 0, 8], [2, 52, 5], "alu"), box([a - 2, 50, 8], [b - a + 4, 2, 5], "alu")]
        for side, ang in zip((0, 1), leaf):
            if ang is None:
                continue                                                   # this leaf is gone
            lf = [box([0, 0, 0], [lw, 48, 1.5], "alu", hollow=2, open="z"), box([2, 2, 0.4], [lw - 4, 44, 0.8], "glass"), box([lw - 4, 20, -1.5], [1.5, 8, 4.5], "steel")]
            if side == 0:                                                  # positive angles swing out, towards the viewer
                o.append(group(lf, move=[a, 0, 10], rotate=[0, ang, 0], pivot=[0, 0, 0]))
            else:
                o.append(group(lf, mirror="x", pivot=[0, 0, 0], move=[b, 0, 10], rotate=[0, -ang, 0]))
    o += [box([k - 1, 5, 9], [2, 56, 3], "alu") for k in range(32, w - 8, 32) if not (door and door[0] - 4 < k < door[1] + 4)]
    if grille is not None:
        o += [box([3, grille, 13], [w - 6, 61 - grille, 1], "rgrille"), box([3, grille, 12.5], [w - 6, 2, 2], "steel")]
    return o


#          x1,  x2,  name, fascia, letters, options
NORTH = ((-61, -57, "KEY BAR", "gray", "yellow", {"notes": 1}),
         (-55, -49, "OPTICS", "blue", "white", {"torn": True}),
         (-47, -41, "BOOKS", "brown", "white", {"mark": True}),
         (-39, -33, "TEA + COFFEE", "green", "white", {"notes": 2}),
         (-31, -25, "FLOWERS", None, None, {}),
         (-23, -18, "PHOTO", "black", "yellow", {"mark": True, "notes": 1}))


def fronts():
    """The unit fronts in the two wall rows, five blocks high. The south side's rooms are dressed by the shop parts.
    Open door leaves reach into the rows beside the wall, so the fronts are added (edit) to what stands there:
    run this part after the gallery and the shops."""
    rng = random.Random(SEED + 650)
    for (a, b) in bays():
        fill([a, G, NZ], [b, G + 4, NZ], "minecraft:air")
        if a > PARTITIONS[0]:
            fill([a, G, SZ], [b, G + 4, SZ], "minecraft:air")
    fill([STAFF_DOOR, G, SZ], [STAFF_DOOR, G + 1, SZ], "minecraft:air")
    for (a, b, name, col, tcol, opt) in NORTH:
        w = (b - a + 1) * B
        ops = flower_front(w, rng) if col is None else shut_front(w, name, col, tcol, rng, **opt)
        detail([a, G, NZ], ops, clip=[0, 0, -B, w, 5 * B, 2 * B], materials=M, name="front " + name.lower(), quiet=True, edit=True)
    south = {
        (-55, -49): glass_front(112, "TOYLAND", "yellow", "red", rng, door=(40, 72), grille=0),
        (-47, -41): glass_front(112, "MODA", "black", "white", rng, door=(40, 72), stickers=((8, 30, "SALE", "red"), (84, 30, "-70%", "red"))),
        (-39, -33): glass_front(112, "ELECTRO", "navy", "yellow", rng, smash=((40, 30, 20), (78, 22, 13))),
        (-31, -25): glass_front(112, "TV AUDIO PC", "navy", "yellow", rng, door=(36, 76), leaf=(100, None), smash=((98, 34, 11),)),
        (-23, -18): glass_front(96, "PHARMACY", "white", "green", rng, door=(34, 62), leaf=(0, 80), smash=((20, 28, 12),), grille=30),
    }
    for (a, b), ops in south.items():
        w = (b - a + 1) * B
        detail([a, G, SZ], turn(ops, w), clip=[0, 0, -B, w, 5 * B, 2 * B], materials=M, name="front %d" % a, quiet=True, edit=True)
    # the staff door, pushed right open, and the frame of the way into the lobby with its sign
    door = [box([0, 0, 5], [16, 32, 6], "steel", hollow=1.5, open="z"), cut([1.5, 0, 5], [13, 30.5, 6]),
            group([box([0, 0, 0], [13, 30, 1.5], "gray"), box([10, 13, -1], [1.5, 4, 3.5], "steel"), box([3, 20, -0.5], [7, 5, 0.6], "white")],
                  move=[1.5, 0, 6], rotate=[0, 86, 0], pivot=[0, 0, 0])]
    detail([STAFF_DOOR, G, SZ], door, materials=M, name="staff door", quiet=True, edit=True)
    fill([WX2 + 1, G, GZ1], [WX2 + 1, G + 4, GZ2], "minecraft:air")
    portal = [box([4, 0, 0], [9, 80, 3], "alu"), box([4, 0, 77], [9, 80, 3], "alu"), box([4, 74, 0], [9, 6, 80], "alu")]
    detail([WX2 + 1, G, GZ1], portal, materials=M, name="lobby portal", quiet=True)
    sign = [box([0, 2, 6], [1, 13, 68], "teal"), text("WEST GALLERY", [1, 9, 17], "white", pixel=1, facing="x", depth=1, mirror="z"),
            text("ELECTRO MODA TOYS", [1, 3, 7], "white", pixel=1, facing="x", depth=1, mirror="z")]
    detail([WX2 + 2, LEV, GZ1], sign, materials=M, name="lobby sign", quiet=True, edit=True)
    print("  fronts done")


# ---------------------------------------------------------------- the gallery floor
def bench():
    """Slatted bench, 44 long, 13 deep. The sitter looks north; the back is on the south side."""
    return [box([0, 7, 0], [44, 2, 11], "wood_l"), box([2, 0, 1], [3, 7, 9], "steel"), box([39, 0, 1], [3, 7, 9], "steel"),
            box([0, 9, 11], [44, 9, 2], "wood_l"), box([2, 0, 11], [2, 18, 1], "steel"), box([40, 0, 11], [2, 18, 1], "steel")]


def planter(rng):
    """Stone tub, 28 square, with a tree that died of the cold."""
    o = [box([0, 0, 0], [28, 9, 28], "quartz"), box([2, 7, 2], [24, 2, 24], "soil"), line([14, 9, 14], [15, 60, 13], 2.2, "bark", r2=1.0)]
    for _ in range(10):
        a, yy = rng.uniform(0, 6.283), rng.uniform(26, 58)
        o.append(line([14.5, yy, 13.5], [14.5 + 15 * math.cos(a), yy + rng.uniform(6, 16), 13.5 + 15 * math.sin(a)], 0.9, "bark", r2=0.5))
    return o


def vending(col, stock):
    """Vending machine, 16 wide, 30 high, 12 deep, front to the south."""
    o = [box([0, 0, 0], [16, 30, 12], col), box([1, 9, 11], [10, 17, 1], "black"), box([12, 12, 11], [3, 9, 1], "lgray"), box([2, 2, 11], [9, 4, 1], "black"),
         box([13, 17, 12], [1, 1, 1], "led_r"), box([1, 27, 11], [14, 2, 1], "white")]
    return o + [box([2, 10 + 4 * i, 11], [8, 3, 1], stock) for i in range(4)]


def gift(w, h, d, col, rib):
    return [box([0, 0, 0], [w, h, d], col), box([w // 2 - 1, 0, 0], [2, h, d], rib), box([0, 0, d // 2 - 1], [w, h, 2], rib), sphere([w / 2.0, h + 0.6, d / 2.0], [2, 1.2, 2], rib)]


def xmas_tree(rng):
    """A decorated fir in a red tub, about 26 across and 58 high."""
    o = [cyl([0, 0, 0], 5, 3, "red"), cyl([0, 0, 0], 2, 9, "bark")]
    tiers = ((7, 13, 20), (19, 10.5, 18), (31, 8, 15), (41, 5.5, 13))
    for (y, r, h) in tiers:
        o.append({"type": "cone", "base": [0, y, 0], "r": r, "h": h, "mat": "needle"})
    for i in range(30):
        y, r, h = tiers[i % 4]
        f, a = rng.uniform(0.08, 0.55), rng.uniform(0, 6.283)
        rr = r * (1 - f) + 0.3
        o.append(sphere([rr * math.cos(a), y + f * h, rr * math.sin(a)], 1.3, rng.choice(("red", "gold", "blue", "white", "gold", "red"))))
    o += [sphere([0, 55.5, 0], 2.2, "gold"), box([-0.5, 51, -0.5], [1, 4, 1], "gold")]
    return o


def santa(rng):
    """Santa's corner against the north wall, 96 x 46: the chair, the tree, parcels, a rope on candy cane posts and the hours."""
    o = [box([0, 0, 0], [96, 1, 46], "carpet"),
         box([38, 1, 4], [24, 8, 20], "velvet"), box([38, 9, 4], [24, 28, 5], "velvet"), box([35, 1, 4], [4, 16, 20], "gold"), box([61, 1, 4], [4, 16, 20], "gold"),
         box([36, 37, 3], [28, 4, 7], "gold"), sphere([50, 43, 6.5], 3, "gold"), box([38, 8, 22], [24, 2, 2], "fur"),
         # the hat he left on the seat
         cyl([50, 9, 15], 4.2, 2, "fur"), {"type": "cone", "base": [50, 11, 15], "r": 3.4, "h": 8, "mat": "red"}, sphere([52, 18.5, 16], 1.5, "fur"),
         group(xmas_tree(rng), move=[17, 1, 21])]
    for (x, z, w, h, d, col, rib) in ((70, 6, 12, 8, 10, "green", "gold"), (72, 18, 8, 6, 8, "blue", "white"), (82, 8, 10, 12, 10, "red", "gold"),
                                      (4, 6, 8, 6, 8, "purple", "gold"), (27, 34, 6, 5, 6, "white", "red"), (84, 22, 8, 5, 12, "yellow", "red")):
        o.append(group(gift(w, h, d, col, rib), move=[x, 1, z]))
    o.append(group(gift(8, 6, 8, "lblue", "white"), move=[66, 1, 34], rotate=[0, 25, 80], pivot=[0, 0, 0]))      # one kicked over
    for px in (3, 48, 93):
        o.append(path([[px, 0, 43.5], [px, 17, 43.5], [px + 1.5, 20, 43.5], [px + 4, 20.5, 43.5], [px + 5, 18.5, 43.5]], r=1.2, mat="candy"))
    o += [path([[3.5, 15.5, 43.5], [48.5, 15.5, 43.5]], r=0.8, mat="gold", sag=5),
          line([48.5, 15.5, 43.5], [70, 1.5, 41], 0.8, "gold")]                                                # the other rope is down
    # the hours on a stand, and cotton wool for snow
    o += [box([66, 0, 40], [2, 20, 2], "steel"), box([88, 0, 40], [2, 20, 2], "steel"), box([62, 17, 40], [32, 25, 1], "white"), box([62, 40, 40], [32, 2, 1], "red"),
          text("SANTA", [69, 33, 41], "red", pixel=1, depth=1), text("IS BACK", [65, 26, 41], "black", pixel=1, depth=1),
          text("AT 15:00", [63, 19, 41], "black", pixel=1, depth=1)]
    for _ in range(9):
        o.append(sphere([rng.uniform(4, 34), 1.5, rng.uniform(3, 14)], [rng.uniform(3, 6), 1.6, rng.uniform(3, 5)], "fur"))
    return o


def gallery():
    """Everything that stands on the gallery floor, one model: what came through the tower wall and its frost, the snow under
    the broken panes, benches, tubs, Santa's corner, the health check and the grille at the lobby end, what people dropped."""
    rng = random.Random(SEED + 651)
    ln = (WX2 - WX1 + 1) * B
    clear([WX1, G, GZ1], [WX2, G + 4, GZ2])
    o = []
    # the west end: a poster on the tower wall, crystals through it and at its foot, rime, frost that thins out along the floor
    o += [box([0, 8, 10], [1, 58, 60], "black"), {"type": "box", "at": [1, 10, 12], "size": [1, 54, 56], "mat": dict(M["poster"], **{"from": 10, "to": 64})},
          text("WINTER", [2, 50, 17], "white", pixel=2, facing="x", depth=1, mirror="z"), text("FEST", [2, 36, 25], "white", pixel=2, facing="x", depth=1, mirror="z"),
          text("DEC 1 - JAN 7", [2, 22, 14], "navy", pixel=1, facing="x", depth=1, mirror="z")]
    for (y, z, rot, n, size) in ((36, 46, -90, 9, 1.4), (15, 24, -70, 5, 0.9), (54, 62, -105, 4, 0.8)):
        o.append(group(crystals(rng, n, size), move=[1, y, z], rotate=[0, 0, rot]))
    o += [group(crystals(rng, 6, 1.0), move=[10, 0, 52]), group(crystals(rng, 4, 0.6), move=[30, 0, 20]), group(crystals(rng, 3, 0.5), move=[58, 0, 70]),
          expr([0, 0, 0], [2, 80, 80], "noise(y/6,z/6) > 0.7-0.3*smoothstep(40,0,y)", "rime", op="keep"),
          expr([0, 0, 0], [250, 4, 80], "y < 2.8*noise(x/9,z/9)-0.8+2.4*smoothstep(210,0,x)", "frost", op="keep")]
    # vending machines by the staff door, the sign over it, a fire hose cabinet
    for i, (col, stock) in enumerate((("blue", "cans"), ("red", "packs"))):
        o.append(group(vending(col, stock), rotate=[0, 180, 0], pivot=[8, 0, 6], move=[4 + i * 18, 0, 68]))
    o += [box([34, 34, 79], [44, 8, 1], "blue"), text("STAFF ONLY", [36, 35, 78], "white", pixel=1, depth=1, mirror="x"),
          box([66, 12, 77], [12, 18, 3], "red"), box([68, 14, 76], [8, 11, 1], "glass"), box([66, 26, 76], [12, 2, 1], "white")]
    # benches back to back, bins
    for bx in (gx(-55), gx(-31) - 10):
        o += [group(bench(), move=[bx, 0, 27]), group(bench(), rotate=[0, 180, 0], pivot=[22, 0, 6.5], move=[bx, 0, 40])]
    for (bx, bz) in ((gx(-55) + 52, 40), (gx(-31) - 18, 40)):
        o.append(group([op for op in parking_extra.bin_() if op.get("mat") != "snow"], move=[bx, 0, bz]))
    # under the broken panes: the snow that came in, glass, a glazing bar, the sign somebody still put out
    hx = gx(-52)
    o += [expr([hx, 0, 0], [144, 46, 76], "y < 31*exp(-pow(len(x-72,z-22)/27,2))*(0.8+0.4*noise(x/8,z/8))-1.2", "snow"),
          expr([hx, 0, 0], [144, 2, 80], "rand(x,z) > 0.93 && len(x-72,z-30) < 62", "glass", op="keep"),
          line([hx + 52, 24, 12], [hx + 104, 2, 58], 1.1, "steel"), line([hx + 30, 1.5, 50], [hx + 56, 1.5, 70], 1.0, "steel"),
          group([{"type": "prism", "points": [[0, 0], [9, 0], [4.5, 15]], "axis": "z", "from": 0, "depth": 8, "hollow": 1, "mat": "yellow"},
                 box([2, 6, 0], [5, 4, 1], "black"), box([2, 6, 7], [5, 4, 1], "black")], move=[hx + 112, 0, 58], rotate=[0, 20, 0], pivot=[0, 0, 0])]
    o += [group(planter(rng), move=[gx(-43), 0, 26]), group(planter(rng), move=[gx(-25) + 2, 0, 26])]
    o.append(group(santa(rng), move=[gx(-39), 0, 0]))
    # in front of ELECTRO: a cart somebody loaded and left, boxes on the way
    tvbox = [box([0, 0, 0], [14, 9, 4], "card"), box([0, 3, 0], [14, 3, 4], "blue"), box([1, 1, 3], [12, 7, 1], "white")]
    o += [group([parking.cart(), group(tvbox, move=[-1, 6, 1.5], rotate=[0, 0, 12], pivot=[0, 0, 0])], move=[gx(-28) + 4, 0, 44], rotate=[0, 35, 0], pivot=[0, 0, 0]),
          group(tvbox, move=[gx(-27) - 4, 0, 66], rotate=[-90, 20, 0], pivot=[0, 0, 0]), group(tvbox, move=[gx(-29), 0, 74], rotate=[-90, -40, 0], pivot=[0, 0, 0]),
          box([gx(-26), 0, 58], [8, 6, 8], "card"), box([gx(-26) + 1, 6, 59], [6, 5, 6], "white")]
    # the lobby end: the health check (its table against the north side, the queue roped off, the notice hung from the
    # ceiling, so the south side stays free to walk), and the grille that came down two thirds and stuck
    tx = gx(VX1) + 12
    o += [box([tx, 11, 6], [14, 1, 36], "white"), box([tx + 1, 0, 7], [1, 11, 1], "steel"), box([tx + 12, 0, 7], [1, 11, 1], "steel"),
          box([tx + 1, 0, 40], [1, 11, 1], "steel"), box([tx + 12, 0, 40], [1, 11, 1], "steel"),
          box([tx + 3, 12, 9], [8, 4, 6], "lblue"), box([tx + 4, 16, 10], [6, 1, 4], "white"), box([tx + 2, 12, 20], [7, 1, 9], "brown"), box([tx + 3, 13, 21], [5, 1, 7], "paper"),
          cyl([tx + 10, 12, 32], 1.3, 5, "white"), cyl([tx + 10, 17, 32], 0.7, 1.5, "blue"), cyl([tx + 5, 12, 36], 1.3, 5, "white"),
          box([tx + 3, 12, 26], [2, 3, 5], "gray"), box([tx + 3, 12, 26], [5, 2, 2], "gray")]
    o.append(group([box([0, 6, 0], [9, 1, 9], "blue"), box([0, 7, 0], [1, 9, 9], "blue")] + [box([x, 0, z], [1, 6, 1], "steel") for x in (0, 8) for z in (0, 8)],
                   move=[tx - 13, 0, 18]))
    bx = tx + 24
    o += [box([bx, 54, 14], [1, 22, 52], "yellow"), box([bx, 76, 18], [1, 4, 1], "steel"), box([bx, 76, 61], [1, 4, 1], "steel"),
          text("STOP", [bx + 1, 64, 25], "red", pixel=2, facing="x", depth=1, mirror="z"), text("HEALTH CHECK", [bx + 1, 57, 17], "black", pixel=1, facing="x", depth=1, mirror="z")]
    st = [cyl([0, 0, 0], 3, 1.5, "steel"), cyl([0, 1.5, 0], 0.9, 16, "steel"), sphere([0, 18, 0], 1.5, "steel")]
    o += [group(st, move=[tx + 34, 0, 46]), group(st, move=[tx - 4, 3, 46], rotate=[0, 0, 84], pivot=[0, 0, 0]),
          path([[tx + 34.5, 16.5, 46.5], [tx + 14.5, 5.5, 46.5], [tx + 4.5, 3.5, 46.5]], r=0.8, mat="red")]
    g0 = gx(-19) + 6
    o += [box([g0 - 2, 0, 0], [6, 80, 2], "alu"), box([g0 - 2, 0, 78], [6, 80, 2], "alu"), box([g0 - 3, 72, 0], [8, 8, 80], "alu"),
          box([g0, 35, 2], [1, 37, 76], "rgrille_z"), box([g0 - 1, 33, 2], [3, 3, 76], "steel")]
    # what people dropped
    for _ in range(26):
        x, z = rng.uniform(70, ln - 60), rng.uniform(4, 74)
        if 352 <= x <= 452 and z < 48:
            continue
        o.append(group([box([0, 0, 0], [5, 6, 2.5], "bag"), box([1, 6, 1], [3, 1.5, 0.6], "white")], move=[x, 0, z], rotate=[rng.choice((0, 0, -85)), rng.randint(0, 179), 0], op="keep"))
    for (x, z, col, open_, yaw) in ((gx(-50), 62, "red", False, 20), (gx(-34), 66, "blue", True, -30), (gx(-24) + 6, 12, "green", False, 70), (gx(-58) + 4, 30, "gray", False, 45)):
        o.append(group(parking_extra.suitcase(col, open_), move=[x, 0, z], rotate=[0, yaw, 0], pivot=[0, 0, 0], op="keep"))
    for _ in range(40):
        x, z = rng.uniform(40, ln - 20), rng.uniform(3, 76)
        o.append(group([box([0, 0, 0], [4, 1, 6], "paper")], move=[x, 0, z], rotate=[0, rng.randint(0, 179), 0], op="keep"))
    detail([WX1, G, GZ1], o, clip=[0, 0, 0, ln, 5 * B, 5 * B], materials=M, name="gallery floor")


# ---------------------------------------------------------------- overhead
STAR = ["...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", "##...##"]


def overhead():
    """From the string course up: trusses under the glass with the lamp cubes hanging from them, garlands along both walls,
    sale banners, a star, the banner over the lobby end, the stopped clock on the tower wall, icicles where the roof is open."""
    rng = random.Random(SEED + 652)
    y0 = G + 6
    yb = (TOP - 2 - y0) * B                                     # bottom chord
    clear([WX1, y0, GZ1], [VX1 - 1, TOP, GZ2])
    call("set_blocks", {"blocks": [{"x": x, "y": TOP - 3, "z": 106, "block": LANTERN if alive else "minecraft:stained_glass:0"} for x, alive in LAMPS.items()]})
    o = []
    for x in LAMPS:
        c = gx(x) + 8
        o += [box([c - 2, yb + 26, 0], [3, 4, 80], "steel"), box([c - 2, yb, 0], [3, 3, 80], "steel")]
        for k in range(4):
            o += [line([c - 0.5, yb + 2, k * 20 + 0.5], [c - 0.5, yb + 27, k * 20 + 10], 0.9, "steel"),
                  line([c - 0.5, yb + 27, k * 20 + 10], [c - 0.5, yb + 2, k * 20 + 19.5], 0.9, "steel")]
    anchors = [2] + [gx(p) + 8 for p in sorted(LAMPS)] + [gx(VX1) - 3]
    for a, b in zip(anchors, anchors[1:]):
        for z in (2.5, 77.5):
            o.append(path([[a, 86.5, z], [b, 86.5, z]], r=1.3, mat="needle", sag=13))
    for a in anchors[1:-1]:
        for z in (2, 77):
            o += [sphere([a, 86.5, z + 0.5], 2.4, "red"), box([a - 1, 79, z], [2, 6, 1], "red")]
    for x in (-56, -32):                                        # sale banners either side of the lamp
        c = gx(x) + 8
        for z in (0, 48):
            o += [box([c - 1, yb - 38, z], [2, 38, 32], "red"), box([c - 1, yb - 38, z], [2, 2, 32], "gold"),
                  text("SALE", [c + 1, yb - 15, z + 1], "white", pixel=2, facing="x", depth=1, mirror="z"), text("-50%", [c + 1, yb - 30, z + 1], "white", pixel=2, facing="x", depth=1, mirror="z"),
                  text("SALE", [c - 2, yb - 15, z + 1], "white", pixel=2, facing="x", depth=1), text("-50%", [c - 2, yb - 30, z + 1], "white", pixel=2, facing="x", depth=1)]
    c = gx(-48) + 8
    for z in (10, 56):
        o += [box([c - 1, yb - 20, z + 6], [1, 20, 1], "steel"), {"type": "sprite", "at": [c - 1, yb - 34, z], "rows": STAR, "palette": {"#": "gold"}, "facing": "x", "depth": 1, "pixel": 2}]
    # over the lobby end
    ex = gx(VX1)
    o += [box([ex - 2, 14, 6], [2, 58, 68], "green"), box([ex - 3, 14, 6], [1, 3, 68], "gold"), box([ex - 3, 69, 6], [1, 3, 68], "gold"),
          text("MERRY", [ex - 3, 46, 11], "white", pixel=3, facing="x", depth=1), text("XMAS", [ex - 3, 24, 17], "gold", pixel=3, facing="x", depth=1)]
    # the clock on the tower wall stopped at ten to four
    o += [cyl([0, 88, 40], 14, 2, "black", axis="x"), cyl([1, 88, 40], 12, 1, "white", axis="x"),
          line([2.5, 88.5, 40.5], [2.5, 86, 33.5], 0.9, "black"), line([2.5, 88.5, 40.5], [2.5, 93.5, 49.5], 0.9, "black"), box([2, 88, 40], [1, 1, 1], "red")]
    for k in range(12):
        a = k * math.pi / 6
        o.append(box([2, 88 + round(10.5 * math.cos(a)), 40 + round(10.5 * math.sin(a))], [1, 1, 1], "black"))
    o.append(expr([0, 60, 0], [3, 84, 80], "noise(y/5,z/5) > 0.6", "rime", op="keep"))
    # icicles under the kerbs of the glazing, long ones where the panes are gone
    top = (TOP + 1 - y0) * B
    for _ in range(46):
        near = rng.random() < 0.55
        x = rng.uniform(gx(-50), gx(-45)) if near else rng.uniform(4, gx(VX1) - 4)
        z = rng.choice((1.5, 1.5, 78.5)) if near else rng.choice((1.5, 78.5))
        n = rng.choice((8, 12, 18, 26, 34)) if near else rng.choice((4, 6, 9, 13))
        o.append(line([int(x) + 0.5, top - 0.5, z], [int(x) + 0.5, top - n, z], 1.1 if n > 10 else 0.9, "icicle", r2=0.4))
    detail([WX1, y0, GZ1], o, clip=[0, 0, 0, (WX2 - WX1 + 1) * B, top, 5 * B], materials=M, name="gallery overhead")


# ---------------------------------------------------------------- service corridor
def wall_door(x, f, wd, label, state="shut"):
    """A flush steel door on the corridor's south wall (the wall is at z >= wd), its name on a plate above. f = floor level."""
    tw = text_width(label)
    o = [box([x - 1, f, wd - 2], [16, 33, 2], "steel"), box([x, f, wd - 2], [14, 31, 1], "gray"), box([x + 11, f + 14, wd - 3], [2, 3, 1], "steel"),
         box([x + 6 - tw // 2, f + 35, wd - 1], [tw + 2, 7, 1], "navy"), text(label, [x + 7 - tw // 2, f + 36, wd - 2], "white", depth=1, mirror="x")]
    if state == "taped":
        o += [line([x, f + 8, wd - 2.5], [x + 14, f + 26, wd - 2.5], 0.8, "yellow"), line([x, f + 26, wd - 2.5], [x + 14, f + 8, wd - 2.5], 0.8, "yellow")]
    return o


def service():
    """Behind the lift tower: the corridor from the staff door to the receiving bay, half a storey of ramp, pipes, doors that
    stay shut, a crate that was on its way somewhere. The bay door stands open and the cold has come through it."""
    rng = random.Random(SEED + 653)
    cx1, cz1, cx2, cz2 = COR
    ln, wd = (cx2 - cx1 + 1) * B, (cz2 - cz1 + 1) * B          # 304 x 48
    f = B                                                       # the floor west of the ramp is a block higher
    r0, r1 = (RAMP[0] - cx1) * B, (RAMP[1] + 1 - cx1) * B
    clear([cx1, G, cz1], [cx2, G + 4, cz2])
    fill([BAY_DOOR, G + 1, SZ], [BAY_DOOR, G + 2, SZ], "minecraft:air")
    call("set_blocks", {"blocks": [{"x": x, "y": LEV, "z": cz1 + 1, "block": LANTERN if x == -70 else "chisel:laboratory:9"} for x in (-70, -64, -59)]})
    # the cartons that stood against this door on the bay side are gone
    detail([BAY_DOOR - 1, G + 1, SZ - 1], [cut([14, 0, 0], [20, 32, 16])], materials=M, name="bay cartons", quiet=True, edit=True)
    d0 = (BAY_DOOR - cx1) * B
    o = [{"type": "wedge", "at": [r0, 0, 0], "size": [r1 - r0, B, wd], "dir": "-x", "mat": "conc_d"},
         box([r0, B, 0], [2, 1, wd], "hazard_z"), box([r1 - 2, 0, 0], [2, 1, wd], "hazard_z"),
         # pipes and a duct under the ceiling, the cable tray
         box([0, 74, 3], [ln, 3, 3], "red"), box([0, 70, 9], [ln, 6, 6], "lgray"), box([0, 63, wd - 5], [ln, 1, 5], "gray"),
         box([0, 64, wd - 4], [ln, 1.5, 1], "black"), box([0, 64, wd - 2], [ln, 1.5, 1], "blue")]
    o += [box([k, 68, 2], [1, 12, 14], "steel") for k in range(20, ln, 48)]
    o.append(path([[150.5, 64.5, wd - 3.5], [160.5, 52.5, wd - 4.5], [166.5, 40.5, wd - 3.5]], r=0.8, mat="black"))
    # the door of the bay, pushed right back, and what followed through it
    o += [group([box([0, 0, 0], [13, 30, 1.5], "gray"), box([9, 13, -1], [1.5, 4, 3.5], "steel"), box([3, 22, 1], [7, 4, 1], "yellow")],
                move=[d0 + 1.5, f, 1], rotate=[0, 172, 0], pivot=[0, 0, 0])]
    o += [group(crystals(rng, 6, 0.9), move=[d0 + 30, f, 41]), group(crystals(rng, 4, 0.6), move=[d0 - 16, f, 8]),
          group(crystals(rng, 7, 1.2), move=[176, 46, 1], rotate=[90, 0, 0]), group(crystals(rng, 4, 0.8), move=[146, 30, 1], rotate=[70, 0, 0]),
          group(crystals(rng, 3, 0.6), move=[200, 58, 1], rotate=[110, 0, 0]),
          expr([0, f, 0], [r0, 4, wd], "y < 2.7*noise(x/9,z/9)-0.9+2.6*smoothstep(120,0,len(x-%d,z))" % (d0 + 8), "frost", op="keep"),
          expr([0, f, 0], [r0 + 16, 64, 2], "noise(x/5,y/6) > 0.66-0.24*exp(-abs(x-%d)/50)" % (d0 + 8), "rime", op="keep"),
          cut([d0 + 2, f, 0], [13, 31, 3])]                       # not across the doorway
    # doors on the south side
    o += wall_door(34, f, wd, "PLANT") + wall_door(118, f, wd, "SECURITY", "taped") + wall_door(264, 0, wd, "CLEANER")
    # a hand truck with a BOREAS crate, left where the frost began
    truck = [box([0, 0, 0], [3, 34, 1], "red"), box([13, 0, 0], [3, 34, 1], "red"), box([0, 33, 0], [16, 1.5, 1], "red"), box([0, 14, 0], [16, 1, 1], "red"),
             box([0, 0, 1], [16, 1, 9], "steel"), cyl([-1.5, 3, -2], 3, 2, "black", axis="x"), cyl([15.5, 3, -2], 3, 2, "black", axis="x")]
    o.append(group(truck + [group(yard.crate("BOREAS", 16, 14, 10), move=[0, 1, 1]), group(yard.crate("", 14, 10, 9), move=[1, 15, 1])],
                   move=[92, f, 26], rotate=[0, 25, 0], pivot=[0, 0, 0]))
    # mop and bucket, lockers, the notice board by the staff door, pallets at the dead end
    o += [box([240, 0, 30], [9, 7, 7], "yellow", hollow=1, open="top"), box([241, 1, 31], [7, 4, 5], "ice"), line([244.5, 4, 33.5], [252.5, 30, 40.5], 0.8, "wood_l"),
          sphere([244.5, 4, 33.5], [2.5, 1.5, 2.5], "lgray")]
    for i in range(3):
        lx = 284 - i * 15
        o += [box([lx, 0, wd - 11], [14, 30, 10], "lblue"), box([lx + 1, 2, wd - 12], [12, 26, 1], "blue"), box([lx + 3, 22, wd - 13], [8, 1, 1], "black"),
              box([lx + 3, 24, wd - 13], [8, 1, 1], "black"), box([lx + 11, 13, wd - 13], [1, 3, 1], "steel")]
    o += [box([224, 16, 0], [30, 20, 1], "brown"), box([223, 15, 0], [32, 1, 2], "wood"), box([223, 36, 0], [32, 1, 2], "wood")]
    for (px, py, col) in ((226, 24, "paper"), (236, 20, "yellow"), (236, 29, "paper"), (245, 22, "pink"), (246, 30, "paper")):
        o.append(box([px, py, 1], [8, 6 if col != "paper" else 9, 1], col))
    o += [group(yard.pallet(20, 16), move=[4, f, 4]), group(yard.pallet(20, 16), move=[4, f + 4, 5]), group(yard.pallet(20, 16), move=[5, f + 8, 4]),
          box([6, f + 12, 6], [14, 10, 12], "card"), box([26, f, 28], [12, 12, 14], "card"), box([28, f + 12, 30], [9, 8, 10], "card")]
    detail([cx1, G, cz1], o, clip=[0, 0, 0, ln, 5 * B, wd], materials=M, name="service corridor")
    v = Vox()                                                   # crystals root in the raised floor: lay it again
    for x in range(cx1, RAMP[0]):
        for z in range(cz1, cz2 + 1):
            v.set(x, G, z, CONC_D)
    v.flush("corridor floor")
    frame = [box([0, 0, 5], [16, 32, 6], "steel", hollow=1.5, open="z"), cut([1.5, 0, 5], [13, 30.5, 6])]
    detail([BAY_DOOR, G + 1, SZ], frame, materials=M, name="bay door frame", quiet=True)


# ---------------------------------------------------------------- shops
def room(x1, x2, floor, panels=(), alive=()):
    """Floor and ceiling lights of a unit, as normal blocks. Call it after the unit's model."""
    v = Vox(tile=64)
    for x in range(x1, x2 + 1):
        for z in range(SZ + 1, Z2):
            v.set(x, G - 1, z, floor(x, z) if callable(floor) else floor)
    v.flush("unit %d" % x1)
    if panels:      # set over another block, so that running the part again works the light out again (see stand())
        call("set_blocks", {"blocks": [{"x": p[0], "y": LEV, "z": p[1], "block": CONC_D} for p in panels]})
        call("set_blocks", {"blocks": [{"x": p[0], "y": LEV, "z": p[1], "block": LANTERN if p in alive else "chisel:laboratory:9"} for p in panels]})


def empty(x1, x2):
    """Clears a unit before its model is built: a model only replaces the blocks it touches."""
    clear([x1, G, SZ + 1], [x2, G + 4, Z2 - 1])


def tv(w=28, h=17, state="off"):
    """A flat screen looking south, hung or on a foot."""
    scr = {"off": "rubber", "crack": "rubber", "static": "static", "blue": "blue_l"}[state]
    o = [box([0, 0, 0], [w, h, 2], "black"), box([1, 1, 1], [w - 2, h - 2, 1], scr)]
    if state == "crack":
        cx, cy = w * 0.35, h * 0.45
        o += [line([cx, cy, 1.5], [w * 0.75, h * 0.85, 1.5], 0.8, "lgray"), line([cx, cy, 1.5], [w * 0.12, h * 0.9, 1.5], 0.8, "lgray"),
              line([cx, cy, 1.5], [w * 0.6, h * 0.08, 1.5], 0.8, "lgray"), line([cx, cy, 1.5], [w * 0.05, h * 0.3, 1.5], 0.8, "lgray")]
    return o


def tv_stand(state, w=28, h=17):
    return [box([w / 2.0 - 6, 0, -2], [12, 1, 7], "black"), box([w / 2.0 - 1, 1, 0], [2, 4, 2], "black"), group(tv(w, h, state), move=[0, 5, 0])]


def fridge(open_=False, rng=None):
    """Fridge freezer, 14 wide, 30 high, 12 deep, doors to the south."""
    o = [box([0, 0, 0], [14, 30, 11], "white"), box([0, 19, 11], [14, 11, 1], "quartz"), box([11, 21, 12], [1, 7, 1], "steel")]
    if open_:
        o += [cut([1, 1, 2], [12, 17, 10]), box([1, 6, 2], [12, 1, 8], "glass"), box([1, 12, 2], [12, 1, 8], "glass"),
              group([box([0, 0, 0], [14, 18, 1], "quartz"), box([1, 2, -3], [12, 1, 3], "white"), box([1, 10, -3], [12, 1, 3], "white")],
                    move=[0, 0.5, 11], rotate=[0, -105, 0], pivot=[0, 0, 0])]
    else:
        o += [box([0, 0, 11], [14, 18, 1], "quartz"), box([11, 8, 12], [1, 8, 1], "steel")]
    return o


def washer():
    """Washing machine, 12 x 14 x 12, door to the south."""
    return [box([0, 0, 0], [12, 14, 11], "white"), box([0, 0, 11], [12, 14, 1], "quartz"), cyl([6, 6, 11], 4, 1.5, "lgray", axis="z"), cyl([6, 6, 11.5], 2.8, 1.5, "tint", axis="z"),
            box([1, 11, 12], [10, 2, 1], "lgray"), box([8, 11, 12], [2, 2, 1], "black")]


def hanging(label, col="navy", tcol="yellow"):
    """A sign board hung from the ceiling, readable from both sides along z. Origin = its lower west corner; 14 high."""
    tw = text_width(label, 2)
    return [box([0, 0, 0], [tw + 6, 14, 2], col), text(label, [3, 2, 2], tcol, pixel=2, depth=1), text(label, [3, 2, -1], tcol, pixel=2, depth=1, mirror="x"),
            box([2, 14, 0], [1, 6, 1], "steel"), box([tw + 3, 14, 0], [1, 6, 1], "steel")]


def carton(rng, big=False):
    w, h, d = (rng.choice((12, 14, 16)), rng.choice((8, 10)), rng.choice((4, 6))) if big else (rng.choice((6, 8, 10)), rng.choice((4, 6, 8)), rng.choice((5, 7)))
    return [box([0, 0, 0], [w, h, d], "card"), box([0, h // 2 - 1, 0], [w, 2, d], rng.choice(("blue", "red", "white", "orange", "navy")))]


def electro():
    """ELECTRO, two bays wide: what was left after the looting. The window, the wall of screens (two still on), shelves,
    white goods along the east wall, the till, boxes dropped on the way out."""
    rng = random.Random(SEED + 654)
    x1, x2 = -39, -25
    empty(x1, x2)
    panels = [(x, z) for x in (-37, -32, -27) for z in (113, 118, 123)]
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 240 x 256
    o = []
    # the window: a plinth, one screen cracked, one flat on its face, an empty foot, price cards
    o += [box([6, 0, 4], [100, 4, 30], "white"), group(tv_stand("crack"), rotate=[0, 180, 0], pivot=[14, 0, 1], move=[12, 4, 16]),
          group(tv(30, 18, "off"), move=[52, 5, 28], rotate=[-90, 10, 0], pivot=[0, 0, 0]), box([58, 4, 22], [12, 1, 7], "black"), box([63, 5, 24], [2, 4, 2], "black")]
    o += [box([x, 4, 6], [5, 4, 1], "yellow") for x in (20, 60, 92)]
    o += [group(hanging("NEW 4K", "red", "white"), move=[30, 60, 14])]
    # the wall of screens on the west side: off, cracked, one showing snow, one a blue field
    states = ("off", "crack", "off", "static", "off", "off", "blue", "crack")
    o.append(box([0, 10, 46], [1, 62, 158], "gray"))
    for i, st in enumerate(states):
        row, col = divmod(i, 4)
        if i == 5:
            continue                                               # this one is gone: only the bracket is left
        o.append(group(tv(32, 19, st), rotate=[0, -90, 0], pivot=[0, 0, 0], move=[1, 14 + (1 - row) * 26, 52 + col * 38 + 32]))
    o += [box([1, 20, 94], [1, 6, 8], "steel"), box([0, 36, 44], [3, 4, 160], "navy"), group(hanging("TV"), move=[14, 60, 60])]
    # two rows of shelves, one pushed over
    o += [group(interior.gondola(128, 0.28, rng), move=[84, 0, 62]), group(interior.gondola(96, 0.2, rng), move=[134, 0, 76]),
          group(interior.gondola(88, 0.12, rng), move=[176, 0, 150], rotate=[0, 14, 82], pivot=[-8, 0, 0]),
          group(hanging("AUDIO"), move=[66, 60, 110]), group(hanging("PC"), move=[124, 60, 150])]
    # white goods along the east wall
    z = 58
    for kind in ("fridge", "fridge_open", "washer", "washer", "gap", "fridge", "washer", "washer", "fridge"):
        if kind == "gap":
            z += 20
            continue
        unit, wdt = (fridge(kind == "fridge_open"), 14) if kind.startswith("fridge") else (washer(), 12)
        o.append(group(unit, rotate=[0, 90, 0], pivot=[0, 0, 0], move=[W - 1, 0, z]))
        z += wdt + rng.choice((1, 2, 3))
    o.append(group(fridge(), move=[W - 22, 0, 126], rotate=[0, 30, 86], pivot=[0, 0, 0]))         # the one they did not get out
    o.append(group(hanging("HOME"), move=[196, 60, 100]))
    # the back wall: racks of boxed stock, the service desk, the stock room door
    for sx in (8, 62, 116):
        o += [box([sx, 0, D - 12], [2, 60, 2], "blue"), box([sx + 48, 0, D - 12], [2, 60, 2], "blue"), box([sx, 0, D - 2], [2, 60, 2], "blue"), box([sx + 48, 0, D - 2], [2, 60, 2], "blue")]
        for lvl in (2, 22, 42):
            o.append(box([sx, lvl, D - 12], [50, 1, 12], "orange"))
            x = sx + 3
            while x < sx + 40:
                c = carton(rng, big=True)
                if rng.random() < 0.6:
                    o.append(group(c, move=[x, lvl + 1, D - 10]))
                x += c[0]["size"][0] + rng.randint(1, 4)
    o += wall_door(196, 0, D, "STAFF")
    o += [box([172, 0, 214], [14, 15, 40], "navy"), box([171, 15, 213], [16, 1, 42], "white"), text("SERVICE", [170, 6, 220], "yellow", facing="x", depth=1),
          box([176, 16, 222], [6, 5, 8], "black"), box([177, 16, 240], [5, 1, 7], "paper")]
    # the till by the door, its drawer out
    o += [box([208, 0, 6], [30, 14, 12], "navy"), box([207, 14, 5], [32, 1, 14], "white"), box([212, 15, 8], [9, 5, 8], "black"), box([212, 15, 4], [9, 2, 4], "lgray"),
          box([213, 20, 10], [7, 6, 1], "rubber"), box([226, 15, 9], [4, 2, 6], "gray"), path([[228.5, 15.5, 9.5], [232.5, 9.5, 3.5], [233.5, 4.5, 2.5]], r=0.7, mat="black")]
    # the door leaf that came off, boxes and what fell out of them, a cart on its side
    lf = [box([0, 0, 0], [20, 48, 1.5], "alu", hollow=2, open="z"), box([2, 2, 0.4], [16, 14, 0.8], "glass")]
    o += [group(lf, move=[150, 1, 58], rotate=[-90, 25, 0], pivot=[0, 0, 0]), expr([140, 0, 20], [60, 2, 60], "rand(x,z) > 0.9 && len(x-30,z-26) < 30", "glass", op="keep")]
    for _ in range(22):
        o.append(group(carton(rng, rng.random() < 0.4), move=[rng.uniform(20, W - 30), 0, rng.uniform(34, D - 40)],
                       rotate=[rng.choice((0, 0, -90)), rng.randint(0, 179), 0], pivot=[0, 0, 0], op="keep"))
    o.append(group([parking.cart(True)], move=[112, 7, 196], rotate=[0, 60, 0], pivot=[0, 0, 0]))
    for _ in range(5):
        a = (rng.uniform(30, W - 40), rng.uniform(40, D - 50))
        o.append(path([[a[0], 0.5, a[1]], [a[0] + rng.uniform(-14, 14), 0.5, a[1] + rng.uniform(6, 16)], [a[0] + rng.uniform(-20, 20), 0.5, a[1] + rng.uniform(18, 30)]], r=0.7, mat="black", smooth=True, op="keep"))
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="electro")
    room(x1, x2, "minecraft:concrete:8", panels, alive=((-37, 118),))


def wall_shelf(length, stock, rng, mats_=("packs", "goods", "bottles")):
    """Shelving against a west wall, along z: 8 deep, 56 high, four boards. stock = share still filled."""
    o = [box([0, 0, 0], [1, 56, length], "white"), box([0, 0, 0], [8, 2, length], "lgray")]
    for lvl in (14, 28, 42):
        o.append(box([0, lvl, 0], [8, 1, length], "shelf"))
    for lvl in (2, 15, 29, 43):
        z = 1
        while z < length - 4:
            run = rng.randint(4, 12)
            if rng.random() < stock:
                o.append(box([1, lvl, z], [rng.choice((4, 5, 6)), rng.choice((4, 6, 8)), min(run, length - 1 - z)], rng.choice(mats_)))
            z += run + rng.randint(0, 4)
    return o


def east(ops, w):
    """Something drawn against a west wall, mirrored to stand against the east wall of a room w wide."""
    return [group(ops, mirror="x", pivot=[0, 0, 0], move=[w, 0, 0])]


def pharmacy():
    """The pharmacy by the lobby: emptied shelves in front, and behind the counter the place where somebody lived for a
    while: a sleeping bag, a stove, tins, a radio, the days scratched into the wall."""
    rng = random.Random(SEED + 655)
    x1, x2 = -23, -18
    empty(x1, x2)
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 96 x 256
    o = []
    # the shop: shelves along both walls, a stand knocked over, a wheelchair, what fell out of the packets
    o += [group(wall_shelf(70, 0.22, rng), move=[0, 0, 18]), group(east(wall_shelf(70, 0.15, rng), W), move=[0, 0, 18])]
    o += [group([box([0, 0, 0], [10, 26, 10], "white", hollow=1, open="z"), box([1, 8, 1], [8, 1, 8], "shelf"), box([1, 17, 1], [8, 1, 8], "shelf"), box([2, 9, 2], [5, 5, 5], "packs")],
                move=[30, 0, 52], rotate=[0, 30, 88], pivot=[0, 0, 0]),
          group(parking_extra.wheelchair(), move=[58, 0, 44], rotate=[0, 115, 0], pivot=[8, 0, 5]),
          expr([10, 0, 20], [76, 1, 70], "rand(x,z) > 0.972", "packs", op="keep"), expr([10, 0, 20], [76, 1, 70], "rand(x+31,z) > 0.985", "white", op="keep")]
    # the counter with its screen; the flap at the east end is up
    o += [box([4, 0, 96], [70, 15, 12], "white"), box([4, 0, 96], [70, 3, 1], "green"), box([3, 15, 95], [72, 1, 14], "quartz"),
          box([6, 16, 101], [66, 20, 1], "glass"), box([5, 16, 100], [1, 22, 3], "alu"), box([72, 16, 100], [1, 22, 3], "alu"), box([5, 36, 100], [68, 2, 3], "alu"),
          cut([30, 16, 100], [12, 5, 3]), box([14, 16, 97], [8, 6, 3], "black"), box([40, 16, 104], [10, 1, 5], "paper"),
          group([box([0, 0, 0], [20, 1, 12], "quartz")], move=[75, 15, 95], rotate=[0, 0, 78], pivot=[0, 0, 0]),
          text("PRESCRIPTIONS", [14, 7, 95], "green", pixel=1, depth=1, mirror="x")]
    # the dispensary: drawer cabinets on the back wall, a few pulled out, shelves, the green cross
    for i in range(5):
        cx = 6 + i * 17
        o += [box([cx, 0, D - 12], [16, 40, 12], "white")]
        for k in range(5):
            out = rng.random() < 0.3
            o += [box([cx + 1, 2 + k * 7.6, D - 13 - (6 if out else 0)], [14, 6, 1 + (6 if out else 0)], "quartz" if not out else "lgray"),
                  box([cx + 6, 4 + k * 7.6, D - 14 - (6 if out else 0)], [4, 1, 1], "steel")]
    o += [box([6, 42, D - 9], [84, 1, 9], "shelf"), box([6, 56, D - 9], [84, 1, 9], "shelf")]
    o += [box([8 + rng.randint(0, 76), 43, D - 7], [rng.choice((3, 4, 6)), rng.choice((4, 6)), 5], rng.choice(("white", "packs", "bottles"))) for _ in range(7)]
    o += [box([42, 62, D - 1], [12, 4, 1], "led_g"), box([46, 58, D - 1], [4, 12, 1], "led_g")]
    o += [group(wall_shelf(96, 0.1, rng, ("white", "packs")), move=[0, 0, 124])]
    # where somebody lived: sleeping bag and blankets, a stove and what was eaten, a radio, candles, a pack, the days on the wall
    o += [box([60, 0, 150], [22, 2, 50], "gray"), box([62, 2, 152], [18, 4, 44], "blue", round=2), box([63, 2, 188], [16, 5, 10], "white", round=2),
          box([58, 0, 204], [26, 3, 16], "red"), box([60, 3, 206], [20, 2, 12], "lgray"),
          cyl([44, 0, 160], 4, 3, "gray"), cyl([44, 3, 160], 3, 1, "black"), cyl([36, 0, 166], 2.5, 6, "red"), cyl([44, 4, 160], 3.5, 4, "steel"),
          box([40, 0, 176], [10, 6, 4], "black"), line([49.5, 6, 177.5], [54.5, 20, 177.5], 0.7, "steel"), box([42, 2, 175], [3, 2, 1], "led_g"),
          box([26, 0, 196], [14, 12, 9], "green", round=2), box([28, 12, 198], [10, 4, 5], "green", round=1), box([30, 2, 195], [6, 6, 1], "olive")]
    for (cx, cz) in ((50, 148), (54, 144), (34, 152), (30, 174), (52, 170)):
        o += [cyl([cx, 0, cz], 1.2, rng.choice((3, 4, 5)), "white"), box([cx - 0.5, 5, cz - 0.5], [1, 1, 1], "black")]
    for _ in range(14):
        o.append(cyl([rng.uniform(24, 56), 0, rng.uniform(140, 200)], 1.6, 4, rng.choice(("steel", "lgray", "red", "green")), op="keep"))
    for _ in range(6):
        o.append(cyl([rng.uniform(28, 58), 0, rng.uniform(206, 230)], 1.5, 6, rng.choice(("glass", "lblue")), op="keep"))
    for g in range(4):                                             # tallies on the east wall, in fives
        z0 = 150 + g * 14
        o += [box([W - 1, 30, z0 + 2 * k], [1, 6, 1], "black") for k in range(4 if g < 3 else 2)]
        if g < 3:
            o.append(line([W - 0.5, 30.5, z0 - 1.5], [W - 0.5, 35.5, z0 + 8.5], 0.6, "black"))
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="pharmacy")
    room(x1, x2, "minecraft:concrete:0", [(-21, 114), (-21, 121)], alive=((-21, 121),))


def bear():
    """A teddy bear sitting, about 30 wide and 34 high, looking south."""
    b, s = "minecraft:wool:12", "minecraft:concrete_powder:12"
    return [sphere([0, 10, 0], [10, 11, 9], b), sphere([0, 26, 0], 7, b), sphere([-5.5, 32, 0], 2.6, b), sphere([5.5, 32, 0], 2.6, b),
            sphere([0, 24.5, 6], [3.2, 2.6, 2.4], s), box([-0.5, 25, 8], [1, 1, 1], "black"), box([-3.5, 28, 5.5], [1, 1, 1], "black"), box([2.5, 28, 5.5], [1, 1, 1], "black"),
            sphere([0, 9, 7], [5.5, 6, 2.5], s), line([-9, 16, 2], [-15, 8, 7], 3, b), line([9, 16, 2], [15, 9, 7], 3, b),
            line([-6, 3, 5], [-10, 3, 15], 3.6, b), line([6, 3, 5], [10, 3, 15], 3.6, b), sphere([-10.5, 3.5, 17], 2.6, s), sphere([10.5, 3.5, 17], 2.6, s),
            box([-4, 19, 5], [8, 2, 3], "red"), box([-1, 14, 7], [2, 5, 1.5], "red")]


def toyland():
    """TOYLAND behind its grille: the bear in the window, blocks, a train on its loop, balloons that have come down, shelves."""
    rng = random.Random(SEED + 656)
    x1, x2 = -55, -49
    empty(x1, x2)
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 112 x 256
    cols = ("red", "yellow", "blue", "lime", "orange", "pink", "purple", "lblue")
    o = [box([4, 0, 3], [W - 8, 3, 40], "yellow"), box([4, 0, 3], [W - 8, 1, 40], "blue")]
    o.append(group(bear(), rotate=[0, 180, 0], pivot=[0, 0, 0], move=[80, 3, 26]))
    # alphabet blocks, the train, a tin robot, a rocking horse
    for i, (bx, by, bz, ch) in enumerate(((14, 3, 10, "A"), (23, 3, 12, "B"), (18, 11, 11, "C"), (34, 3, 8, "D"))):
        o += [box([bx, by, bz], [8, 8, 8], cols[i]), text(ch, [bx + 2, by + 1, bz - 1], "white", pixel=1, depth=1, mirror="x")]
    o.append(path([[12, 3.5, 30.5], [22, 3.5, 24.5], [44, 3.5, 24.5], [54, 3.5, 30.5], [44, 3.5, 37.5], [22, 3.5, 37.5]], r=0.8, mat="black", closed=True, smooth=True))
    for i, c in enumerate(("red", "green", "blue")):
        o += [box([24 + i * 8, 4, 22], [7, 5, 4], c), box([24 + i * 8 + 1, 3, 22], [2, 2, 4], "black"), box([24 + i * 8 + 4, 3, 22], [2, 2, 4], "black")]
    o += [cyl([26, 9, 24], 1, 3, "black"), box([48, 3, 6], [6, 8, 4], "lgray"), box([49, 11, 6], [4, 4, 4], "lgray"), box([50, 12, 5], [1, 1, 1], "led_r"), box([52, 12, 5], [1, 1, 1], "led_r"),
          box([46, 6, 7], [2, 5, 2], "red"), box([54, 6, 7], [2, 5, 2], "red"), line([50.5, 15, 8], [50.5, 18, 8], 0.6, "steel")]
    o += [{"type": "torus", "center": [98, 14, 14], "axis": "x", "R": 11, "r": 1, "arc": [200, 340], "mat": "red"},
          {"type": "torus", "center": [104, 14, 14], "axis": "x", "R": 11, "r": 1, "arc": [200, 340], "mat": "red"},
          box([97, 8, 6], [8, 6, 16], "wood"), box([98, 14, 6], [6, 8, 5], "wood"), box([98, 20, 3], [6, 5, 7], "wood"), box([99, 4, 8], [1.5, 5, 2], "wood"), box([103, 4, 18], [1.5, 5, 2], "wood")]
    # balloons: most have come down
    for (bx, by, bz, c) in ((66, 6, 10, "red"), (58, 6, 34, "yellow"), (92, 5, 36, "blue"), (70, 68, 20, "lime"), (30, 70, 30, "pink")):
        o += [sphere([bx, by + 2, bz], [4, 5, 4], c), line([bx + 0.5, by - 3, bz + 0.5], [bx + 2.5, max(0.5, by - 20), bz + 3.5], 0.6, "white")]
    # shelves down both walls, a cage of balls, the till, things on the floor
    o += [group(wall_shelf(170, 0.5, rng, ("goods", "goods", "packs")), move=[0, 0, 50]), group(east(wall_shelf(170, 0.4, rng, ("goods", "goods", "packs")), W), move=[0, 0, 50])]
    o += [box([44, 0, 70], [24, 22, 24], "mesh", hollow=1, open="top"), box([44, 0, 70], [24, 1, 24], "steel")]
    o += [sphere([46 + rng.uniform(2, 20), 3 + rng.uniform(0, 12), 72 + rng.uniform(2, 20)], 2.6, rng.choice(cols)) for _ in range(40)]
    o += [sphere([rng.uniform(14, W - 14), 2.5, rng.uniform(46, 200)], 2.5, rng.choice(cols), op="keep") for _ in range(16)]
    o += [box([30, 0, D - 34], [52, 14, 12], "blue"), box([29, 14, D - 35], [54, 1, 14], "yellow"), box([40, 15, D - 30], [8, 6, 6], "black"),
          text("TOYLAND", [28, 40, D - 2], "red", pixel=2, depth=1, mirror="x"), box([22, 36, D - 1], [68, 18, 1], "yellow"),
          group([box([0, 2, 0], [16, 6, 9], "red"), box([3, 8, 1], [8, 4, 7], "tint")] + [cyl([x, 2, z], 2, 1.5, "black", axis="z") for x in (3, 13) for z in (-1, 8.5)],
                move=[60, 9, 130], rotate=[0, 40, 180], pivot=[8, 4, 4.5])]
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="toyland")
    room(x1, x2, lambda x, z: "minecraft:wool:4" if (x + z) % 2 else "minecraft:wool:11", [(-52, 114), (-52, 121)])


def mannequin(coat, rng, hat=False, arm=True):
    """A shop window dummy looking south, 12 wide, about 31 high."""
    skin = "quartz"
    o = [box([2, 0, 1], [3, 14, 3], "gray"), box([7, 0, 1], [3, 14, 3], "gray"), box([1.5, 12, 0.5], [9, 12, 4], coat), box([0, 14, 1], [2, 10, 3], coat),
         box([5, 24, 1.5], [2, 2, 2], skin), sphere([6, 28.5, 2.5], 2.7, skin), box([1.5, 21, 0.5], [9, 2, 4.5], rng.choice(("red", "white", "yellow", "green")))]
    if arm:
        o.append(box([10, 14, 1], [2, 10, 3], coat))
    if hat:
        o += [cyl([6, 30, 2.5], 3.2, 1.5, "fur"), {"type": "cone", "base": [6, 31.5, 2.5], "r": 2.6, "h": 6, "mat": "red"}, sphere([7.5, 37, 3], 1.2, "fur")]
    return o


def rail(length, rng):
    """A clothes rail along z with what still hangs on it. 12 wide, 30 high."""
    o = [box([5.5, 0, 0], [1, 28, 1], "steel"), box([5.5, 0, length - 1], [1, 28, 1], "steel"), box([5.5, 27, 0], [1, 1, length], "steel"),
         box([1, 0, 0], [10, 1, 1], "steel"), box([1, 0, length - 1], [10, 1, 1], "steel")]
    z = 3
    while z < length - 4:
        if rng.random() < 0.6:
            h = rng.choice((12, 14, 17, 20))
            o += [box([1, 26 - h, z], [10, h, 2], rng.choice(("black", "gray", "red", "navy", "brown", "white", "green", "purple", "pink"))), box([5.5, 26, z], [1, 1, 2], "steel")]
        z += rng.choice((3, 3, 4, 6))
    return o


def moda():
    """MODA, shut and untouched: dummies in the windows (one of them in a Santa hat), rails, folded stacks, the changing rooms."""
    rng = random.Random(SEED + 657)
    x1, x2 = -47, -41
    empty(x1, x2)
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 112 x 256
    o = []
    for (px, coats) in ((5, ("red", "navy")), (75, ("brown", "black"))):
        o.append(box([px, 0, 3], [32, 3, 26], "white"))
        for i, c in enumerate(coats):
            fallen = px > 50 and i == 1
            m = mannequin(c, rng, hat=(px < 50 and i == 0), arm=not (px > 50 and i == 0))
            if fallen:
                o.append(group(m, move=[px + 4, 3, 28], rotate=[-86, 20, 0], pivot=[0, 0, 0]))
            else:
                o.append(group(m, rotate=[0, 180 + rng.randint(-25, 25), 0], pivot=[6, 0, 2.5], move=[px + 3 + i * 15, 3, 10 + i * 5]))
    o += [group(hanging("SALE", "red", "white"), move=[8, 58, 34]), group(hanging("-70%", "red", "white"), move=[76, 58, 34])]
    # rails, a table of folded things, shelves of stacks on both walls
    o += [group(rail(80, rng), move=[20, 0, 60]), group(rail(64, rng), move=[80, 0, 70]), group(rail(70, rng), move=[24, 0, 160]),
          box([50, 0, 100], [22, 12, 34], "wood_d"), box([49, 12, 99], [24, 1, 36], "wood")]
    for _ in range(9):
        fx, fz = 51 + rng.randint(0, 12), 101 + rng.randint(0, 26)
        for k in range(rng.randint(1, 4)):
            o.append(box([fx, 13 + k * 2, fz], [8, 2, 7], rng.choice(("navy", "white", "gray", "red", "green", "brown"))))
    for side in (0, 1):
        sh = [box([0, 0, 0], [1, 60, 150], "wood_d")] + [box([0, lvl, 0], [9, 1, 150], "wood") for lvl in (10, 24, 38, 52)]
        z = 2
        while z < 144:
            for lvl in (11, 25, 39):
                if rng.random() < 0.7:
                    for k in range(rng.randint(1, 5)):
                        sh.append(box([1, lvl + k * 2, z], [7, 2, 7], rng.choice(("navy", "white", "gray", "red", "black", "pink", "yellow", "brown"))))
            z += 10
        o.append(group(east(sh, W) if side else sh, move=[0, 0, 56]))
    # the till, the mirror, two changing rooms with their curtains
    o += [box([40, 0, D - 60], [34, 14, 10], "black"), box([39, 14, D - 61], [36, 1, 12], "wood"), box([46, 15, D - 58], [8, 5, 6], "black"),
          box([4, 0, D - 28], [1, 60, 28], "wood_d"), box([54, 0, D - 28], [1, 60, 28], "wood_d"), box([108, 0, D - 28], [1, 60, 28], "wood_d"),
          box([5, 50, D - 28], [103, 2, 1], "steel"), box([6, 4, D - 27], [46, 46, 1], {"stripes": ["red", "velvet"], "axis": "x", "size": [3, 2]}),
          box([56, 4, D - 27], [20, 46, 1], {"stripes": ["red", "velvet"], "axis": "x", "size": [3, 2]}),
          box([84, 2, D - 1], [16, 44, 1], "glass"), box([83, 1, D - 1], [18, 1, 1], "alu"), box([83, 46, D - 1], [18, 1, 1], "alu")]
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="moda")
    room(x1, x2, "minecraft:planks:5", [(-44, 114), (-44, 121)])


def shops():
    toyland()
    moda()
    pharmacy()


def stand(to=(-40.5, G, 107.5)):
    """The game works out light only where the chunks all round are loaded, and they are loaded round the player. A
    lantern set while the player stands at the station stays dark: so the player waits in the gallery while it is built.
    Returns the call that takes the player back: the save remembers where the player stands."""
    p = call("status")["players"][0]
    call("teleport", {"target": p["name"], "to": list(to), "yaw": 90, "pitch": 0})
    return {"target": p["name"], "to": [p["x"], p["y"], p["z"]], "yaw": p["yaw"], "pitch": p["pitch"]}


PARTS = {"shell": shell, "gallery": gallery, "overhead": overhead, "service": service, "electro": electro, "shops": shops, "fronts": fronts}

if __name__ == "__main__":
    back = stand()
    try:
        for n in (sys.argv[1:] or list(PARTS)):
            PARTS[n]()
    finally:
        call("teleport", back)
