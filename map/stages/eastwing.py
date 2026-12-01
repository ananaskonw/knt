"""Stage 67: inside the megamall, the east wing. Behind the lobby's east wall the second gallery runs under its glazed ridge
to the fire exit in the east wall. This is where the evacuation point fed people: the queue is still roped off along the
north side, NORD SPORT was emptied of everything warm and somebody pitched its display tent inside, and in the food court
at the far end the tables stand pushed together for the soup kitchen, with the camp of those who stayed in its corner.

Run after mall.py, concourse.py and court.py: python3 eastwing.py [part ...]
parts: shell gallery overhead sport food fronts (default: all). shell empties the wing, so run the others after it.
"""
import random
import sys

import parking_extra
from common import G, MALL, SEED, Vox, call, clear, detail, fill
from concourse import (BLACK, GZ1, GZ2, LANTERN, LEV, NZ, STAR, SZ, bench, carton, east, empty, fascia, fridge, gift, glass_front, hanging, mannequin,
                       notice, planter, rail, room, shut_front, stand, tile, turn, vending, wall, wall_shelf, xmas_tree)
from concourse import M as CM
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width
from mall import BASE, PANEL, TOP
from yard import CONC_D

X1, Z1, X2, Z2 = MALL
EX1, EX2 = 18, 75                   # the gallery inside: from the lobby wall to the east wall
VX2, RX1, RX2 = 22, 23, 70          # a low vestibule up to VX2; the glazed ridge of the roof lies over RX1..RX2
SPORT, FOOD = (25, 39), (41, 75)    # the two units on the south side that are dressed; x = 18..23 is shut
PARTITIONS = (24, 40)
LAMPS = {24: True, 32: False, 40: False, 48: False, 56: True, 64: False}    # cube lamps under the trusses: x, alive
HEAP = 41                           # west edge of the snow under the broken panes (they are over x = 43..48)

M = mats(CM, {
    "soot": {"mix": [["minecraft:concrete:15", 3], ["minecraft:coal_block", 1], ["none", 2]], "scale": 1},
    "ash": {"mix": ["minecraft:concrete_powder:8", "minecraft:concrete_powder:7", "minecraft:concrete_powder:0"], "scale": 1},
    "tray": "minecraft:concrete:12", "soup": "minecraft:concrete_powder:1", "brick": "minecraft:brick_block",
    "blanket": "minecraft:wool:7", "blanket_b": "minecraft:wool:11", "blanket_r": "minecraft:wool:14",
})


def ex(x):
    """Bit x of a world x in the gallery model."""
    return (x - EX1) * B


def rx(x):
    """Bit x of a world x in the model under the glass."""
    return (x - RX1) * B


def bays(a0, b0):
    """The runs between the pilasters, (x1, x2) inclusive."""
    out, a = [], a0
    for x in range(a0, b0 + 2):
        if x % 8 == 0 or x > b0:
            if x - 1 >= a:
                out.append((a, x - 1))
            a = x + 1
    return out


# ---------------------------------------------------------------- shell
def shell():
    """Normal blocks: floors, the two gallery walls, the partitions and ceilings of the units, the opening in the roof slab
    under the glazing, the opening in the lobby wall."""
    clear([EX1, G, NZ], [EX2, TOP - 1, Z2 - 1])
    v = Vox(tile=64)
    for x in range(EX1, EX2 + 1):
        pil = x % 8 == 0
        for z in range(GZ1, GZ2 + 1):
            v.set(x, G - 1, z, tile(x, z))
        for y in range(G, TOP):
            if y >= LEV or pil:
                v.set(x, y, NZ, wall(x, y))
                v.set(x, y, SZ, wall(x, y))
            elif x > 72:
                v.set(x, y, NZ, BASE if y == G else PANEL)                 # the blank wall of the end bay
            if G + 8 <= y <= G + 10 and not pil:
                v.set(x, y, NZ - 1, BLACK)
                v.set(x, y, SZ + 1, BLACK)
        for z in range(SZ + 1, Z2):
            v.set(x, LEV, z, CONC_D)                                       # ceiling of the units
        if x <= VX2 or x > RX2:
            for z in range(GZ1, GZ2 + 1):
                v.set(x, LEV, z, CONC_D)                                   # ceiling of the vestibule and of the end bay
    for x in (VX2, RX2 + 1):                                               # the ends of the gallery over them
        for z in range(GZ1, GZ2 + 1):
            for y in range(LEV + 1, TOP):
                v.set(x, y, z, PANEL)
    for px in PARTITIONS:
        for z in range(SZ + 1, Z2):
            for y in range(G, LEV):
                v.set(px, y, z, BASE if y == G else PANEL)
    v.flush("east wing shell")
    fill([RX1, TOP, GZ1], [RX2, TOP, GZ2], "minecraft:air")                # the well under the glass is open now
    fill([EX1 - 1, G, GZ1], [EX1 - 1, G + 4, GZ2], "minecraft:air")        # the way in from the lobby


# ---------------------------------------------------------------- pieces
def stanchion():
    return [cyl([0, 0, 0], 3, 1.5, "steel"), cyl([0, 1.5, 0], 0.9, 16, "steel"), sphere([0, 18, 0], 1.5, "steel")]


def wheelchair():
    """Looking north. 12 wide, 17 high, 12 deep."""
    return [cyl([0, 5.5, 7], 5.5, 1, "rubber", axis="x"), cyl([11, 5.5, 7], 5.5, 1, "rubber", axis="x"), box([1.5, 6, 2], [9, 1.5, 8], "navy"),
            box([1.5, 7.5, 9], [9, 9, 1], "navy"), box([1, 12, 3], [1, 1, 7], "steel"), box([10, 12, 3], [1, 1, 7], "steel"),
            box([1, 16, 9], [1, 1, 3], "steel"), box([10, 16, 9], [1, 1, 3], "steel"), box([1, 7, 1.5], [1, 5, 1], "steel"), box([10, 7, 1.5], [1, 5, 1], "steel"),
            box([2, 1, 0], [3, 1, 3], "steel"), box([7, 1, 0], [3, 1, 3], "steel"), cyl([2, 1.5, 1.5], 1.5, 1, "rubber", axis="x"), cyl([9, 1.5, 1.5], 1.5, 1, "rubber", axis="x")]


def atm():
    """Cash machine, 14 wide, 30 high, 10 deep, front to the south. A sheet of paper over its screen."""
    return [box([0, 0, 0], [14, 30, 9], "navy"), box([0, 24, 9], [14, 6, 1], "green"), text("ATM", [2, 25, 10], "white", pixel=1, depth=0.6),
            box([2, 14, 9], [10, 8, 1], "rubber"), box([2, 10, 9], [10, 3, 2], "lgray"), box([3, 6, 9], [8, 1, 1], "black"), box([3, 15, 10], [8, 6, 0.6], "paper")]


def ride():
    """A coin ride for children: a small red car on a yellow base, looking east, its coin box behind it. 26 x 16 x 12."""
    return [box([0, 0, 0], [22, 3, 12], "yellow"), box([3, 3, 2], [16, 6, 8], "red"), cut([8, 6, 3], [6, 4, 6]), box([13, 9, 2.5], [1, 3, 7], "glass"),
            box([16, 5, 3], [3, 2, 6], "white")] + [cyl([x, 3.5, z], 2, 1, "rubber", axis="z") for x in (6, 16) for z in (1.2, 9.8)] + \
           [box([-4, 0, 4], [3, 16, 4], "blue"), box([-4, 11, 3.5], [3, 3, 0.5], "black")]


def sledge():
    """Wooden sledge, 24 long (x), 7 high, 9 wide."""
    return [box([0, 0, 0], [22, 1, 1], "steel"), box([0, 0, 8], [22, 1, 1], "steel")] + [box([x, 1, z], [1, 5, 1], "wood_l") for x in (3, 17) for z in (0, 8)] + \
           [box([1, 6, z], [20, 1, 2], "wood_l") for z in (0, 3.5, 7)] + [line([22, 0.5, 0.5], [24, 4, 0.5], 0.6, "wood_l"), line([22, 0.5, 8.5], [24, 4, 8.5], 0.6, "wood_l")]


def tent(col="orange"):
    """Dome tent, 52 x 30 x 44, its door to the north, a sleeping bag inside."""
    dome = "pow((x-26)/26,2)+pow(y/30,2)+pow((z-22)/22,2) < 1 && pow((x-26)/24.6,2)+pow(y/28.6,2)+pow((z-22)/20.6,2) > 1"
    return [expr([0, 0, 0], [52, 30, 44], dome, col), cut([17, 0, 0], [18, 17, 7]), box([17, 17, 2], [18, 1, 1], "black"),
            line([0.5, 0.5, 22], [26, 30, 22], 0.6, "black"), line([26, 30, 22], [51.5, 0.5, 22], 0.6, "black"),
            box([20, 0, 9], [11, 3, 30], "blanket_b"), box([21, 3, 32], [9, 2, 6], "white"), box([6, 0, 0], [1, 2, 1], "steel"), box([45, 0, 0], [1, 2, 1], "steel")]


def chair(col, back="s"):
    """Moulded chair on steel legs, 7 x 16.5 x 7. back: the side its back is on."""
    o = [box([0, 7, 0], [7, 1.5, 7], col)] + [box([x, 0, z], [1, 7, 1], "steel") for x in (0, 6) for z in (0, 6)]
    o.append({"s": box([0, 8.5, 6], [7, 8, 1], col), "n": box([0, 8.5, 0], [7, 8, 1], col), "e": box([6, 8.5, 0], [1, 8, 7], col), "w": box([0, 8.5, 0], [1, 8, 7], col)}[back])
    return o


def tipped(col, back, rng):
    """A chair on its back or on its side, 7 high."""
    if rng.random() < 0.5:
        return group(chair(col, back), rotate=[90, 0, 0], pivot=[0, 0, 0], move=[0, 7, 0])
    return group(chair(col, back), rotate=[0, 0, -90], pivot=[0, 0, 0], move=[0, 7, 0])


def table(top="white"):
    """Table for four on one leg, 18 square, 12.5 high."""
    return [cyl([9, 0, 9], 5, 1, "steel"), cyl([9, 1, 9], 1.3, 10, "steel"), box([0, 11, 0], [18, 1.5, 18], top)]


def seat_set(col, rng, gone=0.0, tip=0.0):
    """A table and up to four chairs round it, 34 square with the table in the middle."""
    o = [group(table(), move=[8, 0, 8])]
    for (cx, cz, back) in ((13.5, 0, "n"), (13.5, 27, "s"), (0, 13.5, "w"), (27, 13.5, "e")):
        r = rng.random()
        if r < gone:
            continue
        if r < gone + tip:
            o.append(group([tipped(col, back, rng)], move=[cx + rng.randint(-3, 3), 0, cz + rng.randint(-3, 3)]))
        else:
            o.append(group(chair(col, back), move=[cx, 0, cz]))
    return o


def bowl(x, y, z):
    return [cyl([x, y, z], 2.4, 1.6, "white"), cyl([x, y + 0.6, z], 1.6, 1, None, op="cut")]


def drum():
    """An oil drum that was the stove: 12 across, 18 high, ash and charred wood in it."""
    return [cyl([6, 0, 6], 6, 18, "rust"), cyl([6, 6, 6], 6.4, 1, "dsteel"), cyl([6, 2, 6], 5, 16, None, op="cut"), cyl([6, 2, 6], 5, 9, "ash"),
            cut([4, 3, 0], [4, 3, 2]), cut([0, 3, 4], [2, 3, 4]),
            line([4, 10, 5], [2, 23, 3], 0.8, "rubber"), line([7, 10, 7], [11, 22, 9], 0.8, "rubber"), line([6, 10, 4], [8, 20, 1], 0.7, "rubber")]


def outlet(w, name, col, tcol, kind):
    """One counter of the food court, w wide, looking north: the counter front at z = 0, the kitchen behind it 56 deep, the
    name on a bulkhead over the counter, a gap with its flap up at the east end. kind: soup, pizza, noodle or ice."""
    cw = w - 24
    third = (w - 8) // 3
    o = [box([0, 0, 0], [cw, 15, 12], col), box([-1, 15, -1], [cw + 1, 1.5, 14], "quartz"), box([0, 4, -1], [cw, 1, 1], "steel"), box([cw, 15, 0], [1.5, 20, 12], "quartz"),
         box([-4, 56, -4], [w + 8, 24, 8], col), box([-4, 56, -5], [w + 8, 2, 1], tcol), text(name, [(w - text_width(name, 2)) // 2, 64, -5], tcol, pixel=2, depth=1, mirror="x"),
         box([0, 0, 44], [w - 20, 15, 12], "steel"), box([0, 15, 43], [w - 20, 1, 13], "alu"), box([8, 46, 38], [56, 10, 18], "alu"),
         group(fridge(False), rotate=[0, 180, 0], pivot=[7, 0, 6], move=[w - 17, 0, 44]),
         box([cw - 16, 16.5, 3], [8, 5, 6], "black"), box([cw - 15, 21.5, 4], [6, 3, 1], "lgray")]
    for k in range(3):
        bx = 4 + k * third
        o += [box([bx, 58, 55], [third - 4, 18, 1], "black"), box([bx + 2, 61, 54], [10, 12, 1], tcol)] + [box([bx + 15, 62 + r * 4, 54], [third - 24, 1, 1], "white") for r in range(3)]
    if kind == "soup":
        for i, px in enumerate((14, 40, 66)):
            o += [cyl([px, 16.5, 6], 5, 8, "steel"), cyl([px, 18, 6], 4, 7, None, op="cut"), box([px - 7, 21, 5], [2, 1, 2], "black"), box([px + 5, 21, 5], [2, 1, 2], "black")]
            if i < 2:
                o.append(cyl([px, 18, 6], 4, 3 - i, "soup"))
        o += [line([40, 20, 6], [47, 31, 9], 0.5, "steel"), cyl([92, 16.5, 4], 5.2, 0.8, "steel"), box([14, 16.5, 46], [20, 7, 9], "card"), box([38, 16.5, 47], [16, 5, 8], "card")]
        o += [cyl([bx, 16.5 + k * 1.2, bz], 2.4, 1.2, "white") for (bx, bz, n) in ((82, 4, 7), (88, 8, 4), (82, 10, 2)) for k in range(n)]
        c0 = cw // 2 - 28
        o += [box([c0, 38, -3], [56, 16, 1], "card"), box([c0 + 3, 54, -3], [1, 2, 1], "gray"), box([c0 + 52, 54, -3], [1, 2, 1], "gray"),
              text("SOUP + BREAD", [c0 + 5, 47, -4], "black", pixel=1, depth=1, mirror="x"), text("1 PER PERSON", [c0 + 5, 40, -4], "red", pixel=1, depth=1, mirror="x")]
    elif kind == "pizza":
        o += [box([18, 16, 34], [44, 28, 22], "brick"), box([32, 20, 33], [20, 10, 1], "black"), cyl([42, 30, 33], 10, 1, "black", axis="z"),
              line([6, 17, 8], [34, 18, 3], 0.6, "wood_l"), box([32, 16.5, 0], [9, 1, 9], "wood_l")]
        o += [box([60 + (k % 2), 16.5 + k * 1.5, 1], [10, 1.5, 10], "card") for k in range(6)]
    elif kind == "noodle":
        for px in (16, 36, 56):
            o += [cyl([px, 16, 50], 5, 2.5, "black"), cyl([px, 17, 50], 4, 2, None, op="cut")]
        for px in range(14, w - 10, 26):
            o += [sphere([px, 50, -9], [3.5, 4, 3.5], "red"), box([px - 1, 54, -10], [2, 2, 2], "gold"), box([px - 0.5, 44.5, -9.5], [1, 2, 1], "gold")]
        o += [cyl([70, 16.5, 4], 1.5, 4, "black"), cyl([64, 16.5, 5], 1.5, 4, "red")] + [cyl([20, 16.5 + k * 1.2, 5], 2.6, 1.2, "white") for k in range(5)]
    else:
        o += [box([8, 16.5, 0], [64, 9, 12], "glass", hollow=1), line([cw - 30, 17, 6], [cw - 30, 33, 6], 0.8, "sand", r2=5), sphere([cw - 30, 36, 6], 5, "pink"),
              sphere([cw - 29, 42, 6], 4, "white")]
        o += [box([11 + k * 10, 17.5, 2], [8, 4, 8], c) for k, c in enumerate(("pink", "white", "brown", "lime", "yellow", "pink"))]
    return o


# ---------------------------------------------------------------- gallery
def gallery():
    """Everything that stands on the gallery floor, one model: the board in the vestibule, the queue roped off along the north
    side, benches, the snow under the broken panes, the tree, a cash machine, the fire exit at the end, what people dropped."""
    rng = random.Random(SEED + 671)
    ln = (EX2 - EX1 + 1) * B                                    # 928
    clear([EX1, G, GZ1], [EX2, G + 4, GZ2])
    o = []
    # the lobby end: the housing of the grille, which went up and stayed up, and the board that sent people on
    o += [box([14, 0, 0], [6, 80, 2], "alu"), box([14, 0, 78], [6, 80, 2], "alu"), box([13, 70, 0], [8, 10, 80], "alu"),
          box([44, 0, 10], [1.5, 6, 1.5], "wood_d"), box([44, 0, 36], [1.5, 6, 1.5], "wood_d"), box([44, 6, 8], [1.5, 34, 32], "black"), box([44, 6, 8], [1.5, 1.5, 32], "wood_d"),
          text("HOT", [43, 30, 13], "white", pixel=2, facing="x", depth=1), text("MEALS", [43, 22, 14], "white", pixel=1, facing="x", depth=1),
          text("12 + 18", [43, 13, 10], "yellow", pixel=1, facing="x", depth=1), box([43, 10, 12], [1, 1, 24], "white")]
    # the queue for the meals along the north side: posts and ropes, two posts down, the sign at its end, a wheelchair left in it
    posts, down = [ex(24) + 8 + k * 32 for k in range(9)], (3, 6)
    for k, px in enumerate(posts):
        if k in down:
            o.append(group(stanchion(), move=[px + 8, 3, 30 if k == 3 else 21], rotate=[0, 0, 84], pivot=[0, 0, 0]))
            continue
        o.append(group(stanchion(), move=[px, 0, 26]))
        if k + 1 < len(posts):
            if k + 1 in down:
                o.append(path([[px + 0.5, 16.5, 26.5], [px + 5, 3, 27.5], [px + 15, 0.8, 31]], r=0.8, mat="red"))
            else:
                o.append(path([[px + 0.5, 16.5, 26.5], [px + 32.5, 16.5, 26.5]], r=0.8, mat="red", sag=3))
    qx = ex(24) - 6
    o += [box([qx, 0, 15], [1, 26, 1], "steel"), cyl([qx + 0.5, 0, 15.5], 3, 1, "steel"), box([qx, 26, 3], [1, 16, 25], "white"),
          text("QUEUE", [qx - 1, 34, 6], "red", pixel=1, facing="x", depth=1), text("HERE", [qx - 1, 28, 8], "black", pixel=1, facing="x", depth=1),
          group(wheelchair(), rotate=[0, 90, 0], pivot=[6, 0, 6], move=[ex(30), 0, 7]), line([ex(27), 1, 6], [ex(27) + 30, 1, 14], 0.6, "alu"),
          box([ex(27) + 28, 0, 12], [4, 2, 4], "gray")]
    o += bowl(ex(32) + 4, 0, 12) + bowl(ex(36), 0, 20) + bowl(ex(38) + 6, 0, 8)
    # benches back to back and a bin, between the queue and the shop fronts
    bx = ex(34)
    o += [group(bench(), move=[bx, 0, 32]), group(bench(), rotate=[0, 180, 0], pivot=[22, 0, 6.5], move=[bx, 0, 45]),
          group([op for op in parking_extra.bin_() if op.get("mat") != "snow"], move=[bx + 54, 0, 44])]
    # under the broken panes: the snow that came in, glass, a glazing bar, the sign somebody still put out
    hx = ex(HEAP)
    o += [expr([hx, 0, 0], [144, 46, 76], "y < 31*exp(-pow(len(x-72,z-22)/27,2))*(0.8+0.4*noise(x/8,z/8))-1.2", "snow"),
          expr([hx, 0, 0], [144, 2, 80], "rand(x,z) > 0.93 && len(x-72,z-30) < 62", "glass", op="keep"),
          line([hx + 52, 24, 12], [hx + 104, 2, 58], 1.1, "steel"), line([hx + 30, 1.5, 50], [hx + 56, 1.5, 70], 1.0, "steel"),
          group([{"type": "prism", "points": [[0, 0], [9, 0], [4.5, 15]], "axis": "z", "from": 0, "depth": 8, "hollow": 1, "mat": "yellow"},
                 box([2, 6, 0], [5, 4, 1], "black"), box([2, 6, 7], [5, 4, 1], "black")], move=[hx + 14, 0, 60], rotate=[0, -25, 0], pivot=[0, 0, 0]),
          group(atm(), move=[ex(49) + 4, 0, 0])]
    # an island down the middle of the far half: tubs, and the tree with what lay under it
    o += [group(planter(rng), move=[ex(53), 0, 26]), group(planter(rng), move=[ex(65) + 4, 0, 26]), group(xmas_tree(rng), move=[ex(60), 0, 40])]
    for (px, pz, w, h, d, col, rib) in ((-22, 30, 8, 6, 8, "red", "gold"), (-20, 44, 6, 5, 7, "green", "red"), (15, 48, 9, 5, 6, "blue", "white"), (14, 26, 7, 8, 7, "gold", "red"),
                                        (-12, 54, 7, 4, 7, "white", "red")):
        o.append(group(gift(w, h, d, col, rib), move=[ex(60) + px, 0, pz]))
    o.append(group(ride(), move=[ex(67), 0, 3]))
    # the end bay: the fire exit and the snow that found its way under the door, a drinks machine, the hose cabinet
    e0 = ex(EX2 + 1)                                            # the east wall's face
    o += [box([e0 - 3, 0, 33], [3, 41, 2], "steel"), box([e0 - 3, 0, 61], [3, 41, 2], "steel"), box([e0 - 3, 39, 33], [3, 2, 30], "steel"), box([e0 - 2, 0, 35], [2, 39, 26], "dsteel"),
          box([e0 - 3, 17, 37], [1, 2, 22], "steel"), box([e0 - 2, 44, 40], [2, 9, 18], "led_g"), text("EXIT", [e0 - 3, 46, 42], "white", pixel=1, facing="x", depth=1),
          expr([e0 - 34, 0, 26], [32, 12, 44], "y < 9*exp(-(31-x)/9)*(0.5+0.7*noise(z/5,1))-0.8", "snow"),
          group(vending("red", "cans"), move=[ex(73) + 6, 0, 0]), box([ex(74) + 10, 12, 0], [12, 18, 3], "red"), box([ex(74) + 12, 14, 3], [8, 11, 1], "glass"),
          box([ex(74) + 10, 26, 3], [12, 2, 1], "white")]
    # what people dropped
    def free(x, z):
        return not (hx - 4 <= x <= hx + 148 and z < 54) and not (ex(52) <= x <= ex(68) and 20 < z < 60)
    for _ in range(30):
        x, z = rng.uniform(70, ln - 40), rng.uniform(4, 74)
        if free(x, z):
            o.append(group([box([0, 0, 0], [5, 6, 2.5], "bag"), box([1, 6, 1], [3, 1.5, 0.6], "white")], move=[x, 0, z], rotate=[rng.choice((0, 0, -85)), rng.randint(0, 179), 0], op="keep"))
    for (x, z, col, open_, yaw) in ((ex(26), 62, "blue", False, 20), (ex(45), 66, "red", True, -30), (ex(56) + 6, 8, "gray", False, 70), (ex(70), 60, "green", False, 45)):
        o.append(group(parking_extra.suitcase(col, open_), move=[x, 0, z], rotate=[0, yaw, 0], pivot=[0, 0, 0], op="keep"))
    for _ in range(44):
        x, z = rng.uniform(30, ln - 20), rng.uniform(3, 76)
        if free(x, z):
            o.append(group([box([0, 0, 0], [4, 1, 6], "paper")], move=[x, 0, z], rotate=[0, rng.randint(0, 179), 0], op="keep"))
    for (x, z) in ((ex(43), 70), (ex(52) + 4, 66), (ex(58), 72), (ex(66) + 8, 68)):
        o += [group([box([0, 0, 0], [10, 0.8, 7], "tray")], move=[x, 0, z], rotate=[0, rng.randint(0, 60), 0], pivot=[0, 0, 0], op="keep")] + bowl(x + 14, 0, z - 4)
    detail([EX1, G, GZ1], o, clip=[0, 0, 0, ln, 5 * B, 5 * B], materials=M, name="east gallery floor")


# ---------------------------------------------------------------- overhead
def overhead():
    """From the string course up: trusses under the glass with the lamp cubes hanging from them, garlands along both walls,
    stars, the banner over the lobby end, the board that counted the days at the other, the letters over the food court,
    icicles where the roof is open."""
    rng = random.Random(SEED + 672)
    y0 = G + 6
    yb = (TOP - 2 - y0) * B                                     # bottom chord
    ln = (RX2 - RX1 + 1) * B                                    # 768
    clear([RX1, y0, GZ1], [RX2, TOP, GZ2])
    call("set_blocks", {"blocks": [{"x": x, "y": TOP - 3, "z": 106, "block": LANTERN if alive else "minecraft:stained_glass:0"} for x, alive in LAMPS.items()]})
    o = []
    for x in LAMPS:
        c = rx(x) + 8
        o += [box([c - 2, yb + 26, 0], [3, 4, 80], "steel"), box([c - 2, yb, 0], [3, 3, 80], "steel")]
        for k in range(4):
            o += [line([c - 0.5, yb + 2, k * 20 + 0.5], [c - 0.5, yb + 27, k * 20 + 10], 0.9, "steel"),
                  line([c - 0.5, yb + 27, k * 20 + 10], [c - 0.5, yb + 2, k * 20 + 19.5], 0.9, "steel")]
    anchors = [3] + [rx(p) + 8 for p in sorted(LAMPS)] + [ln - 3]
    for a, b in zip(anchors, anchors[1:]):
        for z in (2.5, 77.5):
            o.append(path([[a, 86.5, z], [b, 86.5, z]], r=1.3, mat="needle", sag=13))
    for a in anchors[1:-1]:
        for z in (2, 77):
            o += [sphere([a, 86.5, z + 0.5], 2.4, "red"), box([a - 1, 79, z], [2, 6, 1], "gold")]
    for x in (32, 40, 64):                                      # stars either side of the lamp
        c = rx(x) + 8
        for z in (10, 56):
            o += [box([c - 1, yb - 20, z + 6], [1, 20, 1], "steel"), {"type": "sprite", "at": [c - 1, yb - 34, z], "rows": STAR, "palette": {"#": "gold"}, "facing": "x", "depth": 1, "pixel": 2}]
    # over the lobby end, and what hangs on the wall at the other end: the board that counted the days
    o += [box([0, 14, 6], [2, 58, 68], "red"), box([2, 14, 6], [1, 3, 68], "gold"), box([2, 69, 6], [1, 3, 68], "gold"),
          text("HAPPY", [2, 46, 11], "white", pixel=3, facing="x", depth=1, mirror="z"), text("NEW YEAR", [2, 26, 9], "gold", pixel=2, facing="x", depth=1, mirror="z"),
          box([ln - 2, 12, 9], [2, 62, 62], "green"), box([ln - 3, 12, 9], [1, 2, 62], "gold"), box([ln - 3, 72, 9], [1, 2, 62], "gold"),
          text("XMAS IN", [ln - 3, 59, 13], "white", pixel=2, facing="x", depth=1), text("12", [ln - 3, 31, 22], "gold", pixel=5, facing="x", depth=1),
          text("DAYS", [ln - 3, 17, 25], "white", pixel=2, facing="x", depth=1)]
    # the letters over the food court on the south wall; only the first word still glows
    f0 = rx(57) - 58
    o += [box([f0 - 6, 5, 79], [129, 21, 1], "navy"), text("COURT", [f0, 8, 78], "gray", pixel=3, depth=1, mirror="x"), text("FOOD", [f0 + 72, 8, 78], "amber", pixel=3, depth=1, mirror="x")]
    # icicles under the kerbs of the glazing, long ones where the panes are gone
    top = (TOP + 1 - y0) * B
    for _ in range(54):
        near = rng.random() < 0.5
        x = rng.uniform(rx(43), rx(48)) if near else rng.uniform(4, ln - 4)
        z = rng.choice((1.5, 1.5, 78.5)) if near else rng.choice((1.5, 78.5))
        n = rng.choice((8, 12, 18, 26, 34)) if near else rng.choice((4, 6, 9, 13))
        o.append(line([int(x) + 0.5, top - 0.5, z], [int(x) + 0.5, top - n, z], 1.1 if n > 10 else 0.9, "icicle", r2=0.4))
    detail([RX1, y0, GZ1], o, clip=[0, 0, 0, ln, top, 5 * B], materials=M, name="east gallery overhead")


# ---------------------------------------------------------------- NORD SPORT
def sport():
    """NORD SPORT, looted of everything warm: bare dummies, an empty ski wall, sledges nobody wanted to carry, the display
    tent pitched in the middle of the shop with a stove in front of it, the service counter at the back."""
    rng = random.Random(SEED + 673)
    x1, x2 = SPORT
    empty(x1, x2)
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 240 x 256
    o = []
    # behind the windows: three stages, the dummies stripped, one down, a sledge with its price still on it
    o += [box([4, 0, 3], [32, 3, 26], "white"), box([76, 0, 3], [32, 3, 26], "white"), box([134, 0, 3], [100, 3, 26], "white"),
          group(mannequin("quartz", rng), rotate=[0, 190, 0], pivot=[6, 0, 2.5], move=[14, 3, 12]),
          group(mannequin("quartz", rng, arm=False), move=[150, 3, 27], rotate=[-86, 15, 0], pivot=[0, 0, 0]),
          box([196, 3, 14], [4, 1, 4], "steel"), box([197.5, 4, 15.5], [1, 22, 1], "steel"), box([214, 3, 12], [4, 1, 4], "steel"), box([215.5, 4, 13.5], [1, 22, 1], "steel"),
          group(sledge(), move=[80, 3, 10]), box([92, 10, 12], [5, 4, 0.6], "yellow"),
          expr([128, 3, 0], [112, 2, 34], "rand(x,z) > 0.9", "glass", op="keep"),
          group(hanging("NEW SEASON", "red", "white"), move=[142, 58, 32]), group(hanging("-30%", "red", "white"), move=[8, 58, 32])]
    # the ski wall on the west side: the rack, what is left in it, the sticks; snowboards on the back wall
    o += [box([0, 0, 52], [2, 60, 130], "wood_d"), box([2, 6, 52], [3, 2, 130], "steel"), box([2, 40, 52], [3, 2, 130], "steel"),
          text("SKI", [2, 50, 104], "white", pixel=3, facing="x", depth=1, mirror="z")]
    for k, z in enumerate(range(56, 178, 8)):
        if k in (1, 6, 7, 12):
            col = ("red", "blue", "yellow", "white")[k % 4]
            o += [box([2, 0, z], [1.5, 46, 3], col), box([3, 46, z], [1.5, 2, 3], col), box([3.5, 20, z], [1, 4, 3], "black")]
        if k in (3, 10):
            o += [line([3, 0.5, z + 1], [3, 36, z + 1], 0.5, "black"), cyl([3, 3, z + 1], 1.6, 0.6, "black")]
    o += [group([box([0, 0, 0], [1.5, 44, 3], "lime"), box([1, 44, 0], [1.5, 2, 3], "lime")], move=[14, 1.5, 150], rotate=[0, 0, -88], pivot=[0, 0, 0])]
    for k, col in ((0, "purple"), (2, "orange"), (3, "cyan")):
        o += [box([18 + k * 13, 4, D - 2], [9, 46, 2], col, round=3), box([18 + k * 13, 24, D - 3], [9, 3, 1], "black")]
    o.append(text("ALL GONE", [74, 34, D - 1], "spray", pixel=2, depth=1, mirror="x"))
    # shelves of boot boxes on the east wall, two rails with what nobody wanted, a table
    o += [group(east(wall_shelf(150, 0.2, rng, ("card", "boxes", "white")), W), move=[0, 0, 50]), group(rail(70, rng), move=[60, 0, 56]),
          group(rail(56, rng), move=[176, 0, 60]), box([92, 0, 60], [26, 12, 40], "wood_d"), box([91, 12, 59], [28, 1, 42], "wood")]
    for _ in range(5):
        fx, fz = 93 + rng.randint(0, 16), 61 + rng.randint(0, 30)
        o.append(box([fx, 13, fz], [8, 2, 7], rng.choice(("navy", "white", "gray", "red"))))
    # the camp: the tent, a stove and a pot, tins, the ground sheets of cardboard, a second sledge loaded and left
    o += [group(tent(), move=[96, 0, 126]), box([84, 0, 118], [76, 0.6, 12], "card"), cyl([118, 0.6, 112], 2.5, 3, "blue"), cyl([118, 3.6, 112], 3, 0.6, "steel"),
          cyl([118, 4.2, 112], 2.6, 3, "steel"), cyl([118, 5, 112], 2, 2.4, None, op="cut"), box([130, 0.6, 108], [5, 7, 5], "lgray"), box([131, 7.6, 109], [3, 1, 3], "amber"),
          group(sledge(), move=[160, 0, 150], rotate=[0, 25, 0], pivot=[0, 0, 0]), box([166, 7, 152], [12, 6, 8], "olive"), box([164, 7, 160], [10, 4, 5], "card")]
    for _ in range(9):
        o.append(cyl([rng.uniform(100, 150), 0.6, rng.uniform(104, 122)], 1.2, 2.2, "cans", op="keep"))
    # the kayak under the ceiling, the counter and the ski service behind it
    o += [sphere([120, 70, 190], [44, 5, 7], "red"), cut([106, 72, 186], [16, 4, 8]), box([92, 74, 190], [1, 6, 1], "steel"), box([148, 74, 190], [1, 6, 1], "steel"),
          box([150, 0, 204], [74, 15, 12], "red"), box([149, 15, 203], [76, 1.5, 14], "wood"), box([200, 16.5, 207], [9, 6, 7], "black"), box([201, 22.5, 208], [7, 3, 1], "lgray"),
          box([146, 22, D - 2], [84, 34, 2], "pegboard"), text("SKI SERVICE", [156, 60, D - 1], "navy", pixel=2, depth=1, mirror="x"),
          box([150, 0, D - 16], [70, 14, 14], "wood_d"), box([149, 14, D - 17], [72, 1.5, 15], "wood"), box([196, 15.5, D - 12], [10, 5, 6], "dsteel"),
          box([160, 15.5, D - 14], [3, 30, 3], "blue"), box([166, 15.5, D - 13], [22, 1.5, 3], "yellow")]
    for (tx, th) in ((152, 12), (160, 9), (168, 14), (178, 8), (186, 11), (214, 13), (222, 9)):
        o.append(box([tx, 44 - th, D - 3], [2, th, 1], rng.choice(("steel", "red", "black"))))
    for _ in range(14):
        c = carton(rng, big=rng.random() < 0.3)
        o.append(group(c, move=[rng.uniform(12, 220), 0, rng.uniform(36, 236)], rotate=[0, rng.randint(0, 179), 0], pivot=[0, 0, 0], op="keep"))
    for _ in range(26):
        o.append(group([box([0, 0, 0], [4, 1, 6], "paper")], move=[rng.uniform(8, 228), 0, rng.uniform(4, 246)], rotate=[0, rng.randint(0, 179), 0], op="keep"))
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="nord sport")
    room(x1, x2, "minecraft:wool:7", [(28, 114), (36, 114), (28, 121), (36, 121)], [(36, 121)])


# ---------------------------------------------------------------- food court
OUTLETS = ((8, "BURGER BOX", "red", "yellow", "soup"), (146, "PIZZA + PASTA", "green", "white", "pizza"), (284, "NOODLE BAR", "black", "red", "noodle"),
           (422, "POLAR ICE", "lblue", "white", "ice"))


def food():
    """The food court, open to the gallery between the pilasters: four counters along the back wall, the first one turned
    into the soup kitchen with its queue; seats, the tables pushed together in the middle; and in the east corner, behind a
    wall of tables, the camp of those who stayed, with the drum they burnt the furniture in."""
    rng = random.Random(SEED + 674)
    x1, x2 = FOOD
    empty(x1, x2)
    W, D = (x2 - x1 + 1) * B, (Z2 - SZ - 1) * B                   # 560 x 256
    o = []
    for cx in (112, 240, 368, 496):                             # columns in line with the pilasters of the gallery
        o += [box([cx, 0, 112], [16, 80, 16], "conc"), box([cx - 1, 0, 111], [18, 3, 18], "gray")]
    # the counters, the walls between their kitchens, the back door behind the second one
    for (ox, name, col, tcol, kind) in OUTLETS:
        o.append(group(outlet(130, name, col, tcol, kind), move=[ox, 0, 200]))
    for wx in (0, 138, 276, 414, 552):
        o.append(box([wx, 0, 196], [8, 80, 60], "panelw"))
    o += [box([150, 0, D - 2], [26, 38, 2], "dsteel"), box([153, 17, D - 3], [20, 2, 1], "steel"), box([154, 41, D - 2], [18, 8, 2], "led_g"),
          text("EXIT", [156, 43, D - 3], "white", pixel=1, depth=1, mirror="x")]
    # the queue to the soup, roped off along the west wall
    qz = [12 + k * 34 for k in range(6)]
    for k, z in enumerate(qz):
        o.append(group(stanchion(), move=[44, 0, z]))
        if k + 1 < len(qz) and k != 2:
            o.append(path([[44.5, 16.5, z + 0.5], [44.5, 16.5, z + 34.5]], r=0.8, mat="red", sag=3))
    # seats in order on the west side, what order is left of it
    for (sx, sz, col) in ((58, 20, "orange"), (58, 84, "green"), (58, 148, "orange"), (140, 20, "green"), (140, 84, "orange"), (140, 148, "green"), (330, 14, "orange"), (328, 150, "green")):
        o.append(group(seat_set(col, rng, gone=0.25, tip=0.2), move=[sx, 0, sz]))
    # the soup kitchen's tables: two rows of six pushed together, what stood on them when the last meal was over
    for z0 in (48, 140):
        for i in range(6):
            tx = 196 + i * 18
            o.append(group(table(), move=[tx, 0, z0]))
            for (cz, back) in ((z0 - 8, "n"), (z0 + 19, "s")):
                r = rng.random()
                if r < 0.62:
                    o.append(group(chair(rng.choice(("orange", "green")), back), move=[tx + 5.5 + rng.randint(-1, 1), 0, cz]))
                elif r < 0.75:
                    o.append(group([tipped("orange", back, rng)], move=[tx + 4, 0, cz + (-9 if back == "n" else 3)]))
            for _ in range(rng.randint(1, 3)):
                px, pz = tx + rng.uniform(3, 15), z0 + rng.uniform(3, 15)
                kind = rng.random()
                if kind < 0.55:
                    o += bowl(px, 12.5, pz) + [box([px + 3, 12.5, pz - 1], [0.6, 0.5, 4], "steel")]
                elif kind < 0.8:
                    o.append(cyl([px, 12.5, pz], 1.1, 2.4, rng.choice(("white", "red", "blue", "yellow"))))
                else:
                    o.append(box([px - 2, 12.5, pz - 1], [5, 2, 3], "brown"))
        o.append(box([200, 12.5, z0 + 5], [10, 0.8, 7], "tray"))
    # tray stations at the columns
    for cx in (112, 368):
        o += [box([cx + 1, 0, 128], [14, 22, 9], "wood_d"), box([cx + 3, 14, 137], [10, 5, 0.6], "black"), box([cx + 2, 22, 129], [10, 0.8, 7], "tray"), box([cx + 3, 22.8, 129.5], [10, 0.8, 7], "tray")]
    # the camp in the east corner: a wall of tables on their sides, two tiers where it faces the hall
    for i in range(7):
        bz = 10 + i * 23
        o.append(group(table(), rotate=[0, 0, -90], pivot=[0, 0, 0], move=[404 + rng.randint(-3, 3), 18, bz]))
        if i in (1, 2, 4):
            o.append(group(table(), rotate=[0, 0, -90], pivot=[0, 0, 0], move=[406 + rng.randint(-2, 2), 36, bz + rng.randint(-4, 4)]))
    for (cx, cz, col) in ((396, 40, "orange"), (394, 96, "green"), (397, 150, "orange")):
        o.append(group([tipped(col, "s", rng)], move=[cx, 18.5, cz]))
    o += [group(drum(), move=[462, 0, 70]), expr([428, 79, 36], [80, 1, 80], "len(x-40,z-40) < 24+12*noise(x/4,z/4)", "soot", op="keep"),
          group(chair("orange", "w"), move=[446, 0, 72]), group(chair("green", "n"), move=[466, 0, 52]), group(chair("orange", "s"), move=[464, 0, 92]),
          box([484, 0, 60], [8, 9, 12], "olive"), cyl([488, 9, 66], 2.6, 4, "dsteel"), box([486, 13, 65.5], [4, 1.5, 1], "black")]
    # where they slept, along the east wall, a way left free between the beds and the column; a crate, tins; the days
    # somebody counted on the wall
    for i, (bz, col) in enumerate(((14, "blanket_b"), (50, "blanket_r"), (86, "blanket"))):
        o += [box([537, 0, bz], [15, 3, 30], "sheet"), box([538, 3, bz + 8], [13, 2, 20], col), box([540, 3, bz + 1], [9, 2, 5], "white")]
    o += [box([498, 0, 20], [14, 10, 10], "wood_l"), box([499, 10, 21], [12, 1, 8], "card"), box([430, 0, 14], [20, 8, 14], "card"), box([432, 8, 16], [12, 6, 10], "card")]
    for _ in range(26):
        o.append(cyl([rng.uniform(424, 516), 0, rng.uniform(16, 108)], 1.2, 2.2, "cans", op="keep"))
    for g in range(7):
        z0 = 24 + g * 11
        o += [box([W - 1, 30, z0 + k * 2], [1, 6, 1], "rubber") for k in range(4 if g < 6 else 2)]
        if g < 6:
            o.append(line([W - 0.5, 30.5, z0 - 0.5], [W - 0.5, 35.5, z0 + 7.5], 0.5, "rubber"))
    # what they burnt: planks, half a pallet; and the fire exit in the east wall
    for _ in range(12):
        o.append(group([box([0, 0, 0], [18, 1.5, 3], "wood")], move=[rng.uniform(424, 452), rng.choice((0, 1.5, 3)), rng.uniform(118, 150)], rotate=[0, rng.randint(-20, 20), 0], pivot=[0, 0, 0], op="keep"))
    o += [box([426, 0, 156], [20, 2, 3], "wood_l"), box([426, 0, 166], [20, 2, 3], "wood_l"), box([426, 2, 156], [3, 1.5, 13], "wood_l"), box([434, 2, 156], [3, 1.5, 13], "wood_l"),
          box([W - 3, 0, 129], [3, 41, 2], "steel"), box([W - 3, 0, 157], [3, 41, 2], "steel"), box([W - 3, 39, 129], [3, 2, 30], "steel"), box([W - 2, 0, 131], [2, 39, 26], "dsteel"),
          box([W - 3, 17, 133], [1, 2, 22], "steel"), box([W - 2, 44, 136], [2, 9, 18], "led_g"), text("EXIT", [W - 3, 46, 138], "white", pixel=1, facing="x", depth=1)]
    # on the floor of the hall
    for _ in range(60):
        x, z = rng.uniform(10, 400), rng.uniform(6, 190)
        o.append(group([box([0, 0, 0], [4, 1, 6], "paper")], move=[x, 0, z], rotate=[0, rng.randint(0, 179), 0], op="keep"))
    for _ in range(14):
        x, z = rng.uniform(50, 400), rng.uniform(6, 190)
        o += [group([box([0, 0, 0], [10, 0.8, 7], "tray")], move=[x, 0, z], rotate=[0, rng.randint(0, 80), 0], pivot=[0, 0, 0], op="keep")]
    for _ in range(18):
        o.append(cyl([rng.uniform(50, 400), 0, rng.uniform(6, 190)], 1.1, 2.4, rng.choice(("white", "red", "white")), op="keep"))
    detail([x1, G, SZ + 1], o, clip=[0, 0, 0, W, 5 * B, D], materials=M, name="food court")
    panels = [(x, z) for z in (113, 119) for x in (44, 52, 60, 68)] + [(45, 124), (54, 124), (63, 124), (71, 124)]
    room(x1, x2, lambda x, z: "minecraft:concrete:0" if (x // 2 + z // 2) % 2 else "minecraft:concrete:8", panels, [(52, 119), (45, 124), (63, 124)])


# ---------------------------------------------------------------- shop fronts
def travel_front(w):
    """SUN TRAVEL on the north side: only a window deep, and the posters behind the glass still promise the sun."""
    o = fascia(w, "SUN TRAVEL", "orange", "white")
    o += [box([0, 0, 8], [3, 64, 5], "alu"), box([w - 3, 0, 8], [3, 64, 5], "alu"), box([0, 61, 8], [w, 3, 5], "alu"), box([3, 0, 9], [w - 6, 5, 3], "gray"),
          box([3, 5, 10], [w - 6, 56, 1.5], "glass"), box([3, 5, 2], [w - 6, 56, 1], "white")]
    for i, (head, sky, sub) in enumerate((("FLY SOUTH", "lblue", "7 NIGHTS"), ("LAST MINUTE", "orange", "ALL INCL"))):
        px = 7 + i * 52
        o += [box([px, 12, 3], [46, 44, 1], sky), box([px, 12, 3], [46, 8, 1], "sand"), box([px, 20, 3], [46, 6, 1], "blue"), cyl([px + 35, 44, 3], 5, 1.4, "yellow", axis="z"),
              line([px + 10, 14, 4], [px + 13, 36, 4], 1.0, "brown"), text(head, [px + 2, 48, 4], "white", pixel=1, depth=0.6), text(sub, [px + 2, 13, 4], "navy", pixel=1, depth=0.6)]
        for (dx, dy) in ((-8, -3), (-6, 3), (8, -3), (7, 3), (0, 5)):
            o.append(line([px + 13, 36, 4], [px + 13 + dx, 36 + dy, 4], 0.8, "green"))
    return o


def side_entrance(w):
    """The side entrance from inside (its recess in the facade is at x = 44..48): a pair of doors with a chain through
    the handles, the sign that still glows over them, and on the wall beside them the plan of the mall."""
    a, b = 64, w - 2
    lw = (b - a) / 2.0
    o = [box([0, 0, 4], [w, 80, 8], "panelw"), box([0, 0, 12], [a - 3, 3, 1], "gray"), cut([a, 0, 4], [b - a, 54, 8]),
         box([a - 3, 0, 5], [3, 57, 9], "alu"), box([b, 0, 5], [2, 57, 9], "alu"), box([a - 3, 54, 5], [b - a + 5, 3, 9], "alu"), box([a, 0, 5], [b - a, 54, 1], "black")]
    for i in (0, 1):
        x0 = a + i * lw
        o += [box([x0, 0, 9], [lw, 54, 1.5], "alu", hollow=2, open="z"), box([x0 + 2, 2, 9.4], [lw - 4, 50, 0.8], "glassd"),
              box([x0 + (lw - 4 if i == 0 else 2.5), 22, 10.5], [1.5, 10, 2.5], "steel")]
    o += [path([[a + lw - 3.5, 28, 13.5], [a + lw, 24, 14.2], [a + lw + 3.5, 28, 13.5]], r=0.7, mat="dsteel"), box([a + lw - 1.5, 20, 13.5], [3, 4, 1.5], "gold"),
          box([a + 8, 60, 12], [b - a - 16, 10, 1.5], "led_g"), text("EXIT", [a + (b - a - 15) // 2, 62, 13.5], "white", pixel=1, depth=0.6)]
    o += notice(a + 5, 30, 10.4)
    # the plan: the block of the mall, the two galleries, the court, a red dot
    o += [box([6, 16, 12], [48, 44, 1], "navy"), box([5, 15, 12], [50, 1, 1.5], "alu"), box([5, 60, 12], [50, 1, 1.5], "alu"), text("MEGAMALL", [14, 52, 13], "white", pixel=1, depth=0.6),
          box([10, 28, 13], [40, 14, 0.6], "lgray"), box([12, 36, 13.2], [36, 2, 0.6], "white"), box([27, 30, 13.2], [6, 6, 0.6], "teal"), box([40, 36, 13.4], [2, 2, 0.6], "red"),
          text("YOU ARE HERE", [7, 20, 13], "red", pixel=1, depth=0.6)]
    return o


NORTH = ((18, 23, "PRESS", "navy", "white", {"notes": 1}),
         (25, 31, "BARBER", "black", "white", {"mark": True}),
         (33, 39, "SUN TRAVEL", None, None, {}),
         (41, 47, "SIDE", None, None, {}),
         (49, 55, "CITY BANK", "green", "white", {"notes": 2}),
         (57, 63, "DRY CLEAN", "blue", "white", {"torn": True}),
         (65, 71, "PETS", "yellow", "black", {"mark": True, "notes": 1}))


def fronts():
    """The unit fronts in the two wall rows, five blocks high: shutters on the north side, with the travel agent's window
    and the side entrance among them; on the south side a shut unit, then NORD SPORT's two bays. Open door leaves reach
    into the rows beside the wall, so the fronts are added (edit) to what stands there: run this part last."""
    rng = random.Random(SEED + 670)
    for (a, b) in bays(EX1, EX2):
        if a <= 72:
            fill([a, G, NZ], [b, G + 4, NZ], "minecraft:air")
        if b < PARTITIONS[1]:
            fill([a, G, SZ], [b, G + 4, SZ], "minecraft:air")
    for (a, b, name, col, tcol, opt) in NORTH:
        w = (b - a + 1) * B
        ops = travel_front(w) if name == "SUN TRAVEL" else side_entrance(w) if name == "SIDE" else shut_front(w, name, col, tcol, rng, **opt)
        detail([a, G, NZ], ops, clip=[0, 0, 0, w, 5 * B, 2 * B], materials=M, name="front " + name.lower(), quiet=True, edit=True)
    south = {
        (18, 23): shut_front(96, "PHONES", "gray", "lime", rng, notes=1),
        (25, 31): glass_front(112, "NORD SPORT", "red", "white", rng, door=(40, 72), leaf=(95, None), stickers=((6, 30, "SALE", "red"),)),
        (33, 39): glass_front(112, "SKI + OUTDOOR", "red", "white", rng, smash=((58, 30, 24), (22, 22, 9))),
    }
    for (a, b), ops in south.items():
        w = (b - a + 1) * B
        detail([a, G, SZ], turn(ops, w), clip=[0, 0, -B, w, 5 * B, B], materials=M, name="front %d" % a, quiet=True, edit=True)
    # the frame of the way into the lobby with its sign on the lobby side
    fill([EX1 - 1, G, GZ1], [EX1 - 1, G + 4, GZ2], "minecraft:air")
    portal = [box([3, 0, 0], [9, 80, 3], "alu"), box([3, 0, 77], [9, 80, 3], "alu"), box([3, 74, 0], [9, 6, 80], "alu")]
    detail([EX1 - 1, G, GZ1], portal, materials=M, name="lobby portal", quiet=True)
    sign = [box([15, 2, 6], [1, 13, 68], "teal"), text("EAST GALLERY", [14, 9, 17], "white", pixel=1, facing="x", depth=1),
            text("SPORT  FOOD COURT", [14, 3, 7], "white", pixel=1, facing="x", depth=1)]
    detail([EX1 - 2, LEV, GZ1], sign, materials=M, name="lobby sign", quiet=True, edit=True)
    print("  fronts done")


PARTS = {"shell": shell, "gallery": gallery, "overhead": overhead, "sport": sport, "food": food, "fronts": fronts}

if __name__ == "__main__":
    back = stand((46.5, G, 106.5))
    try:
        for n in (sys.argv[1:] or list(PARTS)):
            PARTS[n]()
    finally:
        call("teleport", back)
