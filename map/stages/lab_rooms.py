"""Stage 51: the six rooms off the laboratory corridor.

Room models start at the room's min corner at floor level; X runs east, Z south, bits. West rooms have their door in the east
wall, east rooms in the west wall.
Run: python3 lab_rooms.py [room ...]     rooms: wetlab specimen cells control breakroom power (default: all)
"""
import math
import random
import sys

from cave_dress import hazmat_body
from common import SEED, call, detail
from kit import box, cut, cyl, expr, group, line, path, sphere, text, text_width
from lab import DOORS, H, M, ROOMS, Y, skirting

TOP = H * 16


def dims(name):
    x1, z1, x2, z2 = ROOMS[name]
    return (x2 - x1 + 1) * 16, (z2 - z1 + 1) * 16, (DOORS[name] - z1) * 16


def build(name, ops, part=""):
    x1, z1, x2, z2 = ROOMS[name]
    return detail([x1, Y, z1], ops, materials=M, name=name + part)


def frost(w, d, amount, toward="z"):
    return expr([0, 0, 0], [w, 8, d], "y < %g*noise(x/10,z/10)-1.2 && noise(x/17,z/17+5) > 0.52" % amount, "frost", op="keep")


def stool(tipped=False):
    s = [cyl([0, 9, 0], 3.2, 1.5, "black"), cyl([0, 1, 0], 0.8, 8, "steel"), cyl([0, 0, 0], 3.5, 1, "steel")]
    return group(s, rotate=[84, 0, 0], pivot=[0, 0, 0]) if tipped else group(s)


def chair():
    return [cyl([0, 0, 0], 4, 1, "black"), cyl([0, 1, 0], 0.9, 6, "steel"), box([-4, 7, -4], [8, 2, 8], "gray"), box([-4, 9, 3], [8, 9, 1.5], "gray")]


def glassware(rng, x0, z0, w, d, y, n):
    ops = []
    cols = ("minecraft:stained_glass:9", "minecraft:stained_glass:5", "minecraft:stained_glass:6", "minecraft:stained_glass:3", "glass", "minecraft:stained_glass:1")
    for _ in range(n):
        px, pz = x0 + rng.uniform(1.5, w - 1.5), z0 + rng.uniform(1.5, d - 1.5)
        k = rng.random()
        if k < 0.4:
            ops.append(sphere([px, y + 2, pz], 2, rng.choice(cols)))
            ops.append(cyl([px, y + 3.5, pz], 0.8, 2.5, "glass"))
        elif k < 0.75:
            ops.append(cyl([px, y, pz], 1.2, rng.choice((3, 4, 6)), rng.choice(cols)))
        else:
            ops.append(box([px - 3, y, pz - 1], [6, 1, 2], "wood_l"))
            for i in range(3):
                ops.append(box([px - 2.5 + i * 2, y + 1, pz - 0.5], [1, 3, 1], rng.choice(cols)))
    return ops


def wetlab():
    name = "wetlab"
    rng = random.Random(SEED + 70)
    w, d, dz = dims(name)
    ops = skirting(name)
    # two island benches
    for bz in (52, 116):
        ops += [box([36, 0, bz], [104, 13, 16], "lgray"), box([35, 13, bz - 1], [106, 1.5, 18], "quartz"), box([38, 2, bz + 16], [100, 9, 0.6], "panel"),
                box([84, 14.5, bz + 6], [10, 22, 3], "steel"), box([60, 34, bz + 5], [58, 1.5, 6], "steel"), box([62, 35.5, bz + 6], [54, 4, 4], "bottles")]
        ops += glassware(rng, 38, bz, 44, 16, 14.5, 9)
        ops += glassware(rng, 98, bz, 40, 16, 14.5, 7)
    # microscopes, centrifuge, laptop
    for (mx, mz) in ((50, 56), (118, 122)):
        ops += [box([mx, 14.5, mz], [5, 1, 6], "black"), box([mx + 1.5, 15.5, mz + 4], [2, 7, 2], "white"), box([mx + 1, 20, mz], [3, 2.5, 5], "white"), cyl([mx + 2.5, 17, mz + 1.5], 1, 3, "black")]
    ops += [cyl([122, 14.5, 60], 5, 6, "white"), cyl([122, 20.5, 60], 4.2, 1, "gray"), box([70, 14.5, 120], [10, 0.8, 7], "gray"),
            group([box([0, 0, 0], [10, 7, 0.8], "gray"), box([1, 1, 0.8], [8, 5, 0.4], "cyan")], move=[70, 15, 120], rotate=[-15, 0, 0])]
    # wall bench with sink and cabinets along the north wall, fume hood and fridge on the west wall
    ops += [box([20, 0, 1], [120, 13, 14], "lgray"), box([19, 13, 1], [122, 1.5, 15], "quartz"), cut([64, 11, 4], [18, 3.5, 9]), box([64, 10, 4], [18, 1, 9], "steel"),
            line([73, 14.5, 3.5], [73, 20, 3.5], 0.8, "steel"), line([73, 20, 3.5], [73, 20, 7.5], 0.8, "steel"),
            box([20, 38, 1], [120, 22, 9], "lgray"), box([22, 40, 10], [116, 18, 0.6], "glass"), box([23, 41, 3], [114, 6, 6], "bottles"), box([23, 50, 3], [114, 5, 6], "boxes" if False else "card")]
    ops += glassware(rng, 22, 2, 38, 12, 14.5, 6)
    hood = [box([0, 0, 0], [14, 60, 40], "lgray"), cut([3, 16, 3], [11, 30, 34]), box([13, 30, 3], [0.8, 16, 34], "glass"), box([0, 14, 0], [15, 2, 40], "quartz"),
            box([13.4, 50, 6], [0.8, 6, 12], "hazard"), box([4, 60, 14], [8, 20, 12], "steel")]
    hood += glassware(rng, 3, 4, 10, 32, 16, 5)
    ops.append(group(hood, move=[1, 0, 70]))
    fr = [box([0, 0, 0], [14, 44, 16], "white"), cut([2, 3, 2], [12, 38, 12]), box([2, 14, 2], [11, 1, 12], "lgray"), box([2, 26, 2], [11, 1, 12], "lgray"), box([3, 15, 3], [8, 4, 10], "bottles"),
          group([box([0, 0, 0], [1.5, 40, 14], "white"), box([-1, 18, 11], [1, 8, 1.5], "steel")], move=[14, 2, 1], rotate=[0, 115, 0], pivot=[0, 0, 0])]
    ops.append(group(fr, move=[1, 0, 130]))
    # whiteboard on the south wall with the ring sketched on it
    ops += [box([40, 22, d - 2], [84, 34, 1.5], "white"), box([39, 21, d - 2.4], [86, 36, 0.8], "steel", hollow=1, open="z"), box([44, 20, d - 5], [50, 1, 3], "steel"),
            {"type": "cylinder", "base": [64, 39, d - 2.6], "axis": "z", "r": 10, "h": 0.6, "hollow": 1.5, "mat": "blue"},
            text("T -80C", [86, 46, d - 2.7], "red", pixel=1, depth=0.6, mirror="x"), text("FIELD 147%", [80, 36, d - 2.7], "black", pixel=1, depth=0.6, mirror="x"),
            text("DO NOT OPEN", [78, 25, d - 2.7], "red", pixel=1, depth=0.6, mirror="x"),
            line([75, 39, d - 2.4], [84, 39, d - 2.4], 0.6, "black"), line([54, 39, d - 2.4], [46, 30, d - 2.4], 0.6, "black")]
    # stools, biohazard bin, broken glass, a clipboard, frost
    for (sx, sz, tip) in ((46, 76, False), (70, 80, True), (104, 74, False), (60, 140, True), (96, 142, False)):
        ops.append(group([stool(tip)], move=[sx, 3.5 if tip else 0, sz], rotate=[0, rng.randint(0, 90), 0]))
    ops += [cyl([150, 0, 20], 5, 14, "yellow"), cyl([150, 14, 20], 5.4, 1.5, "red"), box([147.5, 5, 24.6], [5, 5, 0.6], "black")]
    ops.append(expr([30, 0, 70], [120, 1, 46], "rand(x,z) > 0.93", "glass", op="keep"))
    ops.append(group([box([0, 0, 0], [6, 0.8, 8], "brown"), box([0.5, 0.8, 0.5], [5, 0.4, 7], "paper")], move=[126, 0, 92], rotate=[0, 25, 0]))
    ops.append(frost(w, d, 4.5))
    build(name, ops)


def tank(state, rng, label):
    """Specimen cylinder standing on y = 0, centred on x, z = 0. state: full, empty, broken."""
    ops = [cyl([0, 0, 0], 14, 7, "dsteel"), cyl([0, 7, 0], 12.5, 1, "led_g" if state != "broken" else "gray"), cyl([0, 58, 0], 14, 8, "dsteel"),
           cyl([0, 66, 0], 4, TOP - 66, "steel"), cyl([6, 66, 4], 1.5, TOP - 66, "gray"), box([-6, 2, 13.4], [12, 4, 0.8], "black"),
           text(label, [-5.5, 2.5, 14], "led_y", pixel=1, depth=0.6)]
    if state == "full":
        ops += [cyl([0, 8, 0], 12, 50, "glass", hollow=1.2), cyl([0, 8, 0], 10.8, 46, "minecraft:stained_glass:5")]
        body = [{"type": "path", "points": [[0, 14, 0], [1, 24, 1], [-1, 34, 0], [0, 44, -1]], "r": 3.6, "r2": 2.2, "smooth": True, "mat": "void"}, sphere([0, 47, -1], 4, "void")]
        for i in range(rng.randint(3, 6)):
            a = rng.uniform(0, 6.283)
            yy = rng.uniform(22, 42)
            body.append({"type": "path", "points": [[0, yy, 0], [5 * math.cos(a), yy - 4, 5 * math.sin(a)], [8 * math.cos(a), yy - 12, 8 * math.sin(a)]], "r": 1.0, "smooth": True, "mat": "void"})
        ops += body
    elif state == "empty":
        ops += [cyl([0, 8, 0], 12, 50, "glass", hollow=1.2), cyl([0, 8, 0], 10.8, 9, "minecraft:stained_glass:5")]
    else:
        ops += [cyl([0, 8, 0], 12, 50, "glass", hollow=1.2),
                {"type": "expr", "op": "cut", "at": [-13, 12, -13], "size": [26, 46, 26], "inside": "z > 6-0.35*(y-10)+5*noise(x/4,y/4) || y > 28+9*noise(x/3,z/3)"},
                cyl([0, 8, 0], 10.8, 3, "minecraft:stained_glass:5")]
    return ops


def specimen():
    name = "specimen"
    rng = random.Random(SEED + 71)
    w, d, dz = dims(name)
    ops = skirting(name)
    spots = [(32, 34, "full", "S-01"), (32, 96, "full", "S-02"), (32, 158, "empty", "S-03"), (88, 34, "full", "S-04"), (88, 96, "broken", "S-05"), (88, 158, "full", "S-06")]
    for (tx, tz, st, lab) in spots:
        ops.append(group(tank(st, rng, lab), move=[tx, 0, tz], rotate=[0, -90, 0]))
        ops.append(path([[tx + 10.5, 1, tz + 0.5], [tx + 30.5, 0.8, tz + rng.uniform(-10, 10)], [150.5, 0.8, 100 + rng.uniform(-30, 30)]], r=0.9, mat=rng.choice(("rubber", "rubber", "yellow")), smooth=True))
    # what came out of S-05: frozen fluid over the floor, shards, a dark trail to the door
    ops.append(expr([70, 0, 70], [80, 2, 60], "y < 1.6 && len((x-30)/1.4,z-28) < 20+8*noise(x/7,z/7)", "minecraft:stained_glass:5", op="keep"))
    ops.append(expr([80, 0, 78], [70, 3, 50], "rand(x,z) > 0.9 && len(x-20,z-20) < 26", "glass", op="keep"))
    ops.append(path([[100, 1.2, 104], [118, 1.2, 96], [140, 1.2, dz + 10], [w - 4, 1.2, dz + 16]], r=2.2, mat="void", smooth=True, clip=[0, 0, 0, w, 3, d]))
    for (a, b) in (((112, 98), (120, 80)), ((128, 98), (134, 120)), ((146, 92), (156, 78))):
        ops.append(path([[a[0], 1.2, a[1]], [(a[0] + b[0]) / 2 + 3, 1.2, (a[1] + b[1]) / 2], [b[0], 1.2, b[1]]], r=1.2, mat="void", smooth=True, clip=[0, 0, 0, w, 3, d]))
    # monitoring console under the corridor window, readouts
    con = [box([0, 0, 0], [12, 14, 60], "dsteel"), group([box([0, 0, 0], [12, 1.5, 60], "plate")], move=[0, 14, 0], rotate=[0, 0, -18], pivot=[12, 0, 0]),
           box([10, 20, 4], [2, 12, 22], "black"), box([9.4, 21, 5], [0.6, 10, 20], "static"), box([10, 20, 32], [2, 12, 22], "black"), box([9.4, 21, 33], [0.6, 10, 20], "screen")]
    for i in range(14):
        con.append(box([2 + (i % 2) * 4, 16.5 - (i % 2) * 1.2, 4 + i * 4], [2, 0.8, 2], ("led_r", "led_g", "led_y", "led_b")[i % 4]))
    ops.append(group(con, move=[w - 14, 0, 20]))
    ops.append(group(chair(), move=[w - 30, 0, 44], rotate=[0, 70, 0]))
    ops.append(text("BIOHAZARD 4", [1, 50, 60], "led_y", pixel=1, facing="x", depth=0.8, mirror="z"))
    ops.append(frost(w, d, 4))
    build(name, ops)


def cells():
    name = "cells"
    rng = random.Random(SEED + 72)
    w, d, dz = dims(name)
    ops = skirting(name)
    depth = 84                        # cells take the west part
    for i in range(3):
        z0 = i * 64
        ops.append(box([0, 0, z0 + 60], [depth, TOP, 4], "dsteel") if i < 2 else box([0, 0, d - 4], [depth, TOP, 4], "dsteel"))
        # front: steel frame, armoured glass, door opening
        ops.append(box([depth - 4, 0, z0], [4, TOP, 60 if i < 2 else 64], "dsteel"))
        ops.append(cut([depth - 4, 16, z0 + 4], [4, 30, 26]))
        ops.append(box([depth - 3, 16, z0 + 4], [2, 30, 26], "glass"))
        ops.append(cut([depth - 4, 0, z0 + 36], [4, 40, 18]))
        ops.append(box([depth - 5, 44, z0 + 38], [1, 6, 14], "black"))
        ops.append(text("C-%d" % (i + 1), [depth - 5.6, 45, z0 + 39.5], "led_y", pixel=1, facing="x", depth=0.6, mirror="z"))
        door = [box([0, 0, 0], [3, 40, 18], "plate"), box([-0.6, 22, 5], [0.6, 6, 8], "tint"), box([-1, 10, 0], [1, 2, 18], "dsteel"), box([-1, 30, 0], [1, 2, 18], "dsteel"),
                box([-1.5, 17, 13], [1.5, 6, 3], "steel")]
        if i == 0:
            ops.append(group(door, move=[depth - 3.5, 0, z0 + 36], rotate=[0, -70, 0], pivot=[0, 0, 0]))
        elif i == 1:     # torn out, lying bent in the room
            ops.append(group(door, move=[depth + 30, 2, z0 + 20], rotate=[8, 30, 84], pivot=[0, 0, 0]))
            for k in range(4):
                ops.append({"type": "line", "op": "cut", "from": [depth - 3.5, 30 - k * 3, z0 + 6], "to": [depth - 3.5, 20 - k * 3, z0 + 28], "r": 0.8})
        else:
            ops.append(group(door, move=[depth - 3.5, 0, z0 + 36]))
            ops.append(expr([depth - 6, 20, z0 + 6], [3, 16, 20], "noise(z/3,y/3) > 0.6", "void", op="keep"))
        # inside: cot, pan, drain
        ops += [box([4, 6, z0 + 4], [36, 2, 14], "lgray"), box([4, 8, z0 + 4], [36, 2, 14], "white" if i != 1 else "blood_dry"), box([4, 0, z0 + 4], [2, 6, 2], "steel"), box([38, 0, z0 + 4], [2, 6, 2], "steel"),
                box([4, 0, z0 + 16], [2, 6, 2], "steel"), box([38, 0, z0 + 16], [2, 6, 2], "steel"), cyl([12, 0, z0 + 48], 4, 7, "steel"), box([58, 0, z0 + 28], [6, 0.6, 6], "grate")]
    # tally marks scratched in cell 1, gouges in cell 2
    for k in range(17):
        ops.append(box([1, 30 + (k // 9) * 9, 8 + (k % 9) * 2 + (k % 9) // 5 * 2], [0.6, 6, 0.8], "gray"))
    for k in range(5):
        ops.append({"type": "line", "op": "keep", "from": [1.3, 44 - k * 3, 70], "to": [1.3, 22 - k * 3, 96], "r": 0.7, "mat": "black"})
    # the room: restraint chair, drip stand, guard desk, tray of instruments, a little blood
    rc = [box([0, 6, 0], [12, 3, 14], "dsteel"), box([0, 9, 11], [12, 22, 3], "dsteel"), box([-2, 12, 2], [2, 2, 12], "dsteel"), box([12, 12, 2], [2, 2, 12], "dsteel"),
          box([4, 0, 5], [4, 6, 4], "steel"), box([-1, 0, -1], [14, 1.5, 16], "plate"), box([-2.5, 13.5, 6], [3, 1, 3], "brown"), box([11.5, 13.5, 6], [3, 1, 3], "brown"),
          box([0, 22, 10.4], [12, 2, 1], "brown")]
    ops.append(group(rc, move=[112, 0, 60], rotate=[0, 90, 0]))
    ops += [cyl([140, 0, 52], 3, 1, "steel"), line([140.5, 1, 52.5], [140.5, 40, 52.5], 0.8, "steel"), box([138, 38, 51], [5, 1, 3], "steel"), box([139, 30, 51.5], [3, 7, 2], "minecraft:stained_glass:14"),
            box([120, 0, 100], [16, 12, 10], "steel"), box([119, 12, 99], [18, 1, 12], "plate"), box([122, 13, 101], [10, 0.6, 3], "steel"), box([124, 13, 106], [2, 0.6, 4], "red")]
    desk = [box([0, 12, 0], [44, 1.5, 14], "plate"), box([0, 0, 0], [2, 12, 14], "dsteel"), box([42, 0, 0], [2, 12, 14], "dsteel"), box([6, 13.5, 2], [12, 9, 2], "black"),
            box([7, 14.5, 4], [10, 7, 0.6], "static"), box([24, 13.5, 4], [10, 0.8, 5], "black")]
    ops.append(group(desk, move=[w - 50, 0, d - 20]))
    ops.append(group(chair(), move=[w - 30, 4, d - 34], rotate=[86, 20, 0]))
    ops.append(expr([100, 0, 50], [50, 1, 40], "noise(x/3,z/3) > 0.62 && len(x-22,z-18) < 15", "blood_dry", op="keep"))
    ops.append(frost(w, d, 5))
    build(name, ops)


def rack(rng):
    ops = [box([0, 0, 0], [14, 44, 13], "black"), box([13.4, 2, 1], [0.6, 40, 11], "tint")]
    for yy in range(4, 40, 3):
        ops.append(box([13, yy, 2], [0.6, 1, 9], {"mix": [["led_g", 3], ["black", 4], ["led_y", 1], ["led_r", 1], ["led_b", 1]], "scale": [1, 1, 1], "seed": rng.randint(0, 999)}))
    ops.append(path([[7, 44, 6], [7, 60, 6], [2, TOP - 4, 6]], r=1.2, mat="rubber", smooth=True))
    return ops


def control():
    name = "control"
    rng = random.Random(SEED + 73)
    w, d, dz = dims(name)
    ops = skirting(name)
    for i in range(7):       # server racks along the east wall
        ops.append(group(rack(rng), move=[w - 1, 0, 14 + i * 16 + 13], rotate=[0, 180, 0], pivot=[0, 0, 0]))
    # the big board on the north wall: status of the ring
    ops += [box([24, 14, 1], [112, 56, 2], "black"), box([23, 13, 0.6], [114, 58, 2.6], "dsteel", hollow=1.5, open="z")]
    ops += [{"type": "cylinder", "base": [58, 44, 3], "axis": "z", "r": 17, "h": 0.6, "hollow": 3, "mat": "cyan"},
            {"type": "cylinder", "base": [58, 44, 3], "axis": "z", "r": 11, "h": 0.6, "mat": {"mix": [["chisel:antiblock:5", 3], ["chisel:antiblock:13", 2], ["led_w", 1]], "scale": 2}},
            text("GATE OPEN", [82, 58, 3], "led_r", pixel=1, depth=0.6), text("FIELD 147%", [82, 50, 3], "led_y", pixel=1, depth=0.6),
            text("TEMP -81C", [82, 42, 3], "cyan", pixel=1, depth=0.6), text("SEAL LOST", [82, 34, 3], "led_r", pixel=1, depth=0.6),
            text("EVACUATE", [30, 18, 3], "led_r", pixel=2, depth=0.6)]
    for i in range(9):
        ops.append(box([84 + i * 4, 18, 3], [3, rng.randint(2, 12), 0.6], ("led_g", "led_y", "led_r")[min(2, i // 3)]))
    # two rows of consoles facing the board
    for row, zz in enumerate((60, 110)):
        for i in range(3):
            cx0 = 26 + i * 38
            con = [box([0, 0, 0], [32, 13, 12], "dsteel"), group([box([0, 0, 0], [32, 1.5, 12], "plate")], move=[0, 13, 0], rotate=[14, 0, 0], pivot=[0, 0, 0]),
                   box([3, 16, 0], [12, 10, 2], "black"), box([4, 17, 2], [10, 8, 0.6], ("static", "screen", "cyan", "black")[(i + row) % 4]),
                   box([17, 16, 0], [12, 10, 2], "black"), box([18, 17, 2], [10, 8, 0.6], ("screen", "black", "static")[(i + 2 * row) % 3])]
            for k in range(10):
                con.append(box([3 + k * 2.6, 14.6 + (k % 3) * 0.3, 5 + (k % 3) * 2], [1.6, 0.8, 1.6], ("led_r", "led_g", "led_y", "led_b", "lgray")[k % 5]))
            ops.append(group(con, move=[cx0, 0, zz]))
            if (i + row) % 3 != 1:
                ops.append(group(chair(), move=[cx0 + 16, 0, zz + 24], rotate=[0, rng.randint(150, 210), 0]))
            else:
                ops.append(group(chair(), move=[cx0 + 10, 4, zz + 30], rotate=[84, rng.randint(0, 90), 0]))
    # shutdown switch under a smashed cover, a mug, printouts spilling to the floor, the alarm beacon
    ops += [box([70, 15.5, 62], [8, 1, 8], "hazard"), cyl([74, 16.5, 66], 2.5, 2, "led_r"), box([69, 15.5, 61], [10, 6, 10], "glass", hollow=0.8, open="top"),
            text("SCRAM", [64.5, 9, 72.4], "led_y", pixel=1, depth=0.6), cyl([40, 15, 66], 1.6, 3, "white"),
            path([[110.5, 15, 118.5], [112.5, 10, 126.5], [108.5, 1, 132.5], [100.5, 0.8, 150.5], [112.5, 0.8, 166.5]], r=1.6, mat="paper", smooth=True, clip=[0, 0, 0, w, 16, d]),
            cyl([w // 2, TOP - 5, d // 2], 4, 3, "dsteel"), sphere([w // 2, TOP - 6, d // 2], 3.4, "led_r")]
    ops.append(group(hazmat_body(), move=[30, 0, 150], rotate=[0, -20, 0]))
    ops.append(frost(w, d, 3.5))
    build(name, ops)


def breakroom():
    name = "breakroom"
    rng = random.Random(SEED + 74)
    w, d, dz = dims(name)
    ops = skirting(name)
    # bunks on the east wall
    for i, bz in enumerate((10, 70)):
        for lvl in (5, 31):
            ops += [box([w - 34, lvl, bz], [32, 2, 46], "dsteel"), box([w - 33, lvl + 2, bz + 1], [30, 3, 44], "white"), box([w - 32, lvl + 5, bz + 2], [14, 2.5, 9], "quartz"),
                    box([w - 33, lvl + 5, bz + 16], [30, 1.5, 29], ("blue", "green", "red", "gray")[(i * 2 + lvl) % 4])]
        for (px, pz) in ((w - 35, bz), (w - 3, bz), (w - 35, bz + 44), (w - 3, bz + 44)):
            ops.append(box([px, 0, pz], [2, 52, 2], "dsteel"))
        for yy in range(8, 50, 7):
            ops.append(box([w - 36, yy, bz + 44], [1, 1.5, 2], "steel"))
    ops.append(expr([w - 33, 10, 72 + 16], [30, 5, 28], "y < 4.5*sin(3.14*x/30)*smoothstep(0,6,z)", "green"))       # someone still under the blanket
    # table with the last meal and a card game, benches
    ops += [box([40, 12, 60], [44, 1.5, 28], "wood_l"), box([42, 0, 62], [2, 12, 2], "steel"), box([80, 0, 62], [2, 12, 2], "steel"), box([42, 0, 84], [2, 12, 2], "steel"), box([80, 0, 84], [2, 12, 2], "steel"),
            box([40, 6, 50], [44, 1.5, 7], "wood_l"), box([40, 6, 91], [44, 1.5, 7], "wood_l")]
    for _ in range(9):
        ops.append(group([box([0, 0, 0], [2, 0.5, 3], rng.choice(("white", "red", "white")))], move=[rng.uniform(46, 76), 13.5, rng.uniform(64, 82)], rotate=[0, rng.randint(0, 179), 0]))
    for (cx0, cz0, col) in ((50, 66, "red"), (58, 78, "lgray"), (72, 70, "blue"), (66, 64, "lgray")):
        ops.append(cyl([cx0, 13.5, cz0], 1.3, 3, col))
    ops += [box([62, 13.5, 76], [8, 0.8, 6], "lgray"), cyl([44, 13.5, 82], 1, 4, "yellow"), box([43.5, 17.5, 81.5], [1, 1, 1], "led_y")]
    # kitchenette on the north wall, vending machine, fridge pushed against the door from inside
    ops += [box([8, 0, 1], [70, 13, 13], "lgray"), box([7, 13, 1], [72, 1.5, 14], "quartz"), box([12, 14.5, 3], [12, 8, 9], "white"), box([13, 16, 12], [9, 5, 0.6], "black"),
            box([30, 14.5, 3], [7, 10, 8], "black"), cyl([44, 14.5, 7], 1.6, 6, "white"), cyl([49, 14.5, 8], 1.6, 4, "white"), box([8, 38, 1], [70, 16, 9], "lgray"), box([56, 14.5, 4], [14, 2, 8], "steel")]
    vm = [box([0, 0, 0], [20, 50, 14], "black"), box([2, 14, 14], [11, 32, 0.6], "screen"), box([3, 16, 13], [9, 28, 1], "goods"), box([15, 24, 14], [3, 8, 0.6], "lgray"),
          box([3, 4, 14], [12, 6, 0.6], "gray"), text("SNACKS", [1.5, 46.5, 14.2], "led_y", pixel=1, depth=0.6)]
    ops.append(group(vm, move=[86, 0, 1]))
    fr = [box([0, 0, 0], [16, 40, 14], "white"), box([16, 6, 2], [0.8, 12, 1.5], "steel"), box([16, 24, 2], [0.8, 10, 1.5], "steel")]
    ops.append(group(fr, move=[4, 0, dz + 2], rotate=[0, 0, 0]))
    ops.append(group([box([0, 12, 0], [36, 1.5, 16], "wood_l"), box([1, 0, 1], [2, 12, 2], "steel"), box([33, 0, 1], [2, 12, 2], "steel"), box([1, 0, 13], [2, 12, 2], "steel"), box([33, 0, 13], [2, 12, 2], "steel")],
                     move=[6, 0, dz + 22], rotate=[0, 12, 78], pivot=[0, 0, 0]))
    # sofa and a dead screen on the south wall, lockers, pin board
    ops += [box([30, 0, d - 18], [48, 7, 16], "blue"), box([30, 7, d - 6], [48, 11, 4], "blue"), box([28, 0, d - 18], [4, 12, 16], "blue"), box([76, 0, d - 18], [4, 12, 16], "blue"),
            box([90, 20, d - 2], [34, 20, 1.5], "black"), box([91, 21, d - 2.6], [32, 18, 0.6], "tint")]
    ops += [box([1, 22, 40], [1, 20, 30], "wood_l")] + [box([1.8, 24 + rng.randint(0, 14), 42 + rng.randint(0, 24)], [0.5, rng.choice((3, 4)), rng.choice((3, 5))], rng.choice(("paper", "yellow", "lblue", "pink"))) for _ in range(12)]
    # written across the west wall
    ops.append(text("IT CAME", [1, 52, 106], "black", pixel=2, facing="x", depth=0.8, mirror="z"))
    ops.append(text("WITH THE COLD", [1, 40, 60], "black", pixel=2, facing="x", depth=0.8, mirror="z"))
    for k in range(12):
        ops.append(box([1, 26, 122 + k * 2 + (k // 5) * 2], [0.6, 6, 0.8], "black"))
    ops.append(text("DAY", [1, 27, 152], "black", pixel=1, facing="x", depth=0.6, mirror="z"))
    for _ in range(14):
        ops.append(cyl([rng.uniform(20, 120), 1.3, rng.uniform(100, 150)], 1.3, 3, rng.choice(("red", "lgray", "green")), axis=rng.choice(("x", "z"))))
    ops.append(frost(w, d, 3))
    build(name, ops)


def power():
    name = "power"
    rng = random.Random(SEED + 75)
    w, d, dz = dims(name)
    ops = skirting(name)
    # two cryogen tanks lying along z on saddles
    for i, tx in enumerate((70, 124)):
        ops += [cyl([tx, 26, 20], 19, 130, "plate", axis="z"), sphere([tx, 26, 20], [19, 19, 8], "plate"), sphere([tx, 26, 150], [19, 19, 8], "plate"),
                cyl([tx, 26, 50], 19.8, 3, "dsteel", axis="z"), cyl([tx, 26, 118], 19.8, 3, "dsteel", axis="z"), box([tx - 16, 0, 46], [32, 10, 8], "dsteel"), box([tx - 16, 0, 116], [32, 10, 8], "dsteel"),
                cyl([tx, 45, 84], 3, TOP - 45, "steel"), {"type": "torus", "center": [tx, 50, 84], "axis": "y", "R": 6, "r": 1.2, "mat": "red"},
                box([tx - 4, 30, 18.4 - 9], [8, 8, 1], "white"), text("LN2" if i == 0 else "HE", [tx - 5.5 if i == 0 else tx - 3.5, 20, 10.6], "black", pixel=1, depth=0.6, mirror="x")]
        ops.append(expr([tx - 20, 26, 20], [40, 24, 130], "len(x-20,y) > 18.6 && len(x-20,y) < 21.5+3*noise(x/7,z/9) && noise(x/9,z/9) > 0.35", "frost"))
    # pipes along the west wall and out through the south wall to the hall
    for (py, pr, col) in ((60, 4, "steel"), (48, 3, "lblue"), (38, 2.5, "red")):
        ops.append(cyl([8, py, 0], pr, d, col, axis="z"))
        for zz in range(20, d, 44):
            ops.append(cyl([8, py, zz], pr + 1.2, 2, "dsteel", axis="z"))
    ops += [cyl([8, 60, 84], 4, 62, "steel", axis="x"), cyl([8, 48, 84], 3, 116, "lblue", axis="x")]
    # the burst: a split in the blue line, a fan of ice across the floor and up the wall
    ops.append({"type": "expr", "op": "cut", "at": [4, 44, 120], "size": [8, 8, 10], "inside": "x > 3+2*noise(z/2,y/2)"})
    ops.append(expr([0, 0, 96], [70, 52, 70], "len(x-8,(y-48)*0.8,z-28) < 9+16*noise(x/9,y/9,z/9) || y < (20-0.33*len(x-8,z-28))*(0.4+noise(x/8,z/8))", "frost", op="keep"))
    ops.append(expr([0, 0, 96], [70, 30, 70], "y < 3 && len(x-8,z-28) < 44+9*noise(x/7,z/7)", "pond", op="keep"))
    for _ in range(26):
        px, pz = rng.uniform(4, 14), rng.uniform(100, 150)
        n = rng.choice((5, 8, 12, 17, 24))
        ops.append(line([int(px) + 0.5, 44, int(pz) + 0.5], [int(px) + 0.5, 44 - n, int(pz) + 0.5], 1.1, "icicle", r2=0.4))
    # switchgear along the north wall, compressor with fan grilles on the east wall
    for i in range(4):
        ops += [box([40 + i * 26, 0, 1], [24, 52, 10], "lgray"), box([42 + i * 26, 30, 11], [8, 8, 0.6], "black"), box([43 + i * 26, 31, 11.4], [2, 2, 0.6], ("led_g", "led_r", "led_y", "black")[i]),
                box([54 + i * 26, 30, 11], [6, 14, 0.6], "gray"), box([44 + i * 26, 8, 11], [16, 12, 0.6], "hazard" if i % 2 else "yellow")]
    comp = [box([0, 0, 0], [16, 48, 64], "dsteel"), box([-0.6, 0, 0], [0.8, 16, 16], "chisel:technical:4"), box([-0.6, 16, 16], [0.8, 16, 16], "chisel:technical:6"),
            box([-0.6, 0, 32], [0.8, 16, 16], "chisel:technical:14"), box([-0.6, 16, 48], [0.8, 16, 16], "chisel:technical:4"), box([-1, 34, 8], [1, 8, 48], "vent")]
    ops.append(group(comp, move=[w - 17, 0, 96]))
    # floor grating over a pipe trench in the middle, drums, a tool cart
    ops += [box([36, 0, 164], [100, 1.5, 22], "grate"), box([34, 0, 162], [104, 1.5, 26], "hazard", hollow=2, open="y")]
    for i, (dx, dzz, col) in enumerate(((150, 60, "lblue"), (160, 68, "lblue"), (150, 78, "yellow"))):
        ops += [cyl([dx, 0, dzz], 4.5, 14, col), cyl([dx, 4, dzz], 4.9, 1, "gray"), cyl([dx, 10, dzz], 4.9, 1, "gray")]
    ops += [box([30, 8, 40], [20, 1, 12], "red"), box([30, 2, 40], [20, 1, 12], "red"), box([30, 0, 40], [1.5, 16, 1.5], "steel"), box([48.5, 0, 40], [1.5, 16, 1.5], "steel"),
            box([33, 9, 42], [8, 2, 3], "steel"), box([43, 9, 46], [3, 3, 3], "yellow")]
    ops.append(text("CRYO PLANT", [w - 1.8, 56, 20], "led_y", pixel=1, facing="x", depth=0.8))
    ops.append(frost(w, d, 7))
    build(name, ops)


FUNCS = {"wetlab": wetlab, "specimen": specimen, "cells": cells, "control": control, "breakroom": breakroom, "power": power}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(FUNCS)):
        FUNCS[n]()
