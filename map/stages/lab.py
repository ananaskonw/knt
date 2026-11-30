"""Stage 50: the laboratory. Vault door in the cave, airlock, security lobby, main corridor and the shells of the six rooms.

lab_rooms.py furnishes the rooms, portal.py builds the hall at the end.
Feet level is LAB_Y, rooms are 5 high. +z leads deeper in (south).
Run: python3 lab.py [part ...]     parts: shell vault airlock lobby corridor (default: all)
"""
import math
import random
import sys

from cave import LAB_Y, P
from cave_dress import hazmat_body
from common import SEED, Vox, call, detail, fill
from kit import box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

H = 5
Y = LAB_Y
ROOMS = {                       # interior, inclusive blocks: x1, z1, x2, z2
    "airlock": (19, 28, 25, 37),
    "lobby": (13, 39, 31, 53),
    "corridor": (20, 54, 24, 96),
    "wetlab": (8, 56, 18, 67),
    "specimen": (8, 70, 18, 81),
    "cells": (8, 84, 18, 95),
    "control": (26, 56, 36, 67),
    "breakroom": (26, 70, 36, 81),
    "power": (26, 84, 36, 95),
}
DOORS = {"wetlab": 61, "specimen": 75, "cells": 89, "control": 61, "breakroom": 75, "power": 89}   # first z of the 2 wide door
VAULT = (22.0, Y + 2.6, 26.0)   # centre of the round vault opening; the facade is z = 25..27
FACADE = (14, 25, 30, 27)

WALL_LO, WALL_HI, WALL_BAND = "chisel:laboratory:0", "chisel:laboratory:2", "chisel:laboratory:1"
FLOOR, FLOOR2 = "chisel:laboratory:7", "chisel:laboratory:8"
CEIL = "chisel:laboratory:5"
STEEL, DARK = "chisel:blocksteel:2", "chisel:tyrian:0"

M = mats({
    "panel": "chisel:laboratory:0", "wallw": "chisel:laboratory:2", "ftile": "chisel:laboratory:7",
    "dsteel": "chisel:tyrian:0", "plate": "chisel:tyrian:15", "grate": "chisel:technical:13", "vent": "chisel:laboratory:4",
    "screen": "chisel:laboratory:9", "static": "chisel:laboratory:10", "console": "chisel:laboratory:15", "cyan": "chisel:antiblock:6",
    "led_r": "chisel:antiblock:1", "led_g": "chisel:antiblock:2", "led_y": "chisel:antiblock:11", "led_w": "chisel:antiblock:15", "led_b": "chisel:antiblock:4",
    "concrete": "chisel:concrete_gray:7", "rustp": "chisel:factory:14", "pipes": "chisel:technicalnew:8",
    "frost": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 1]], "scale": 2},
    "hazmat": "minecraft:concrete:4",
    "pond": {"mix": [["minecraft:ice", 5], ["minecraft:packed_ice", 2]], "scale": 5, "smooth": 4},
    "void": {"mix": [["chisel:voidstone:0", 3], ["minecraft:obsidian", 2], ["chisel:energizedvoidstone:0", 1]], "scale": 2},
})


def interior(name):
    x1, z1, x2, z2 = ROOMS[name]
    return x1, z1, x2, z2


def shell():
    """Carves every room and lines it: floor, two-tone wall panels, ceiling with light panels. Normal blocks."""
    rng = random.Random(SEED + 60)
    v = Vox()
    for name, (x1, z1, x2, z2) in ROOMS.items():
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                edge = x < x1 or x > x2 or z < z1 or z > z2
                for y in range(Y - 1, Y + H + 1):
                    if y == Y - 1:
                        b = FLOOR2 if (name in ("corridor", "airlock") and not edge and x in (x1, x2)) else FLOOR
                    elif y == Y + H:
                        b = CEIL
                    elif edge:
                        b = DARK if y == Y else (WALL_LO if y <= Y + 1 else (WALL_BAND if y == Y + 2 else WALL_HI))
                    else:
                        b = "minecraft:air"
                    if edge and (x, y, z) in v.cells and v.cells[(x, y, z)] == "minecraft:air":
                        continue        # an opening of a room placed earlier
                    v.set(x, y, z, b)
    # openings: lobby to corridor (full width), side rooms, airlock to lobby, corridor to the portal hall
    def opening(xa, xb, za, zb, h):
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                for y in range(Y, Y + h):
                    v.set(x, y, z, "minecraft:air")
    opening(20, 24, 53, 54, H)
    for name, z in DOORS.items():
        x = 19 if ROOMS[name][0] < 20 else 25
        opening(x, x, z, z + 1, 3)
    opening(21, 23, 38, 38, 4)
    opening(20, 24, 97, 97, 4)
    # observation windows from the corridor into specimen hall and control room
    for name in ("specimen", "control"):
        x = 19 if ROOMS[name][0] < 20 else 25
        for z in range(ROOMS[name][1] + 1, ROOMS[name][3]):
            if not (DOORS[name] - 1 <= z <= DOORS[name] + 2):
                for y in (Y + 1, Y + 2):
                    v.set(x, y, z, "minecraft:glass")
    # ceiling lights: most dead (grey screen panels), a few alive
    for name, (x1, z1, x2, z2) in ROOMS.items():
        for x in range(x1 + 1, x2, 3):
            for z in range(z1 + 1, z2, 4):
                alive = rng.random() < (0.42 if name in ("lobby", "corridor") else 0.3)
                v.set(x, Y + H, z, "minecraft:sea_lantern" if alive else "chisel:laboratory:9")
    v.flush("lab shell", updates=True)


def vault():
    """Concrete facade in the antechamber with the round vault door rolled aside."""
    x1, z1, x2, z2 = FACADE
    y1, y2 = Y - 2, Y + 8
    fill([x1, y1, z1], [x2, y2, z2], "chisel:concrete_gray:7")
    fill([x1, Y - 1, z1 - 4], [x2, Y - 1, z1 - 1], "chisel:concrete_gray:7")          # apron slab in front
    ox, oy, oz = x1, y1, z1 - 4
    cx, cy = (VAULT[0] - ox) * 16, (VAULT[1] - oy) * 16
    zf = 4 * 16                                                              # front face of the facade in model bits
    depth = (z2 - z1 + 1) * 16
    ops = [
        cut([0, (Y - oy) * 16, 0], [(x2 - x1 + 1) * 16, 6, zf]),
        {"type": "cylinder", "op": "cut", "base": [cx, cy, zf - 2], "axis": "z", "r": 40, "h": depth + 4},
        # steel collar, hazard ring, bolts
        {"type": "cylinder", "base": [cx, cy, zf - 5], "axis": "z", "r": 50, "h": 9, "hollow": 10, "mat": "dsteel"},
        {"type": "cylinder", "base": [cx, cy, zf - 6], "axis": "z", "r": 46, "h": 1, "hollow": 4, "mat": "hazard"},
        {"type": "cylinder", "base": [cx, cy, zf + 4], "axis": "z", "r": 41, "h": depth - 4, "hollow": 2, "mat": "plate"},
    ]
    for a in range(0, 360, 30):
        ops.append({"type": "cylinder", "base": [cx + 47 * math.cos(math.radians(a)), cy + 47 * math.sin(math.radians(a)), zf - 7], "axis": "z", "r": 1.6, "h": 2, "mat": "plate"})
    # flat sill through the opening
    ops.append(box([cx - 26, (Y - oy) * 16 - 2, zf - 8], [52, 6, depth + 16], "plate"))
    ops.append(box([cx - 26, (Y - oy) * 16 + 4, zf - 8], [52, 1, depth + 16], "grate"))
    # the door: a toothed steel disc, rolled east along its track
    door = [{"type": "cylinder", "base": [0, 0, 0], "axis": "z", "r": 44, "h": 12, "mat": "dsteel"},
            {"type": "cylinder", "base": [0, 0, -2], "axis": "z", "r": 36, "h": 2, "mat": "plate"},
            {"type": "cylinder", "base": [0, 0, -3], "axis": "z", "r": 30, "h": 1, "hollow": 3, "mat": "hazard"},
            {"type": "cylinder", "base": [0, 0, -5], "axis": "z", "r": 9, "h": 3, "mat": "plate"},
            {"type": "torus", "center": [0, 0, -8], "axis": "z", "R": 13, "r": 1.6, "mat": "steel"}]
    for a in range(0, 360, 60):
        door.append(line([0, 0, -7.5], [13 * math.cos(math.radians(a)), 13 * math.sin(math.radians(a)), -7.5], 1.1, "steel"))
    for a in range(0, 360, 24):
        door.append(group([box([44, -4, 1], [6, 8, 10], "dsteel")], rotate=[0, 0, a], pivot=[0, 0, 0]))
    door.append(text("B3", [-7, -24, -3.5], "yellow", pixel=2, depth=1, mirror="x"))
    ops.append(group(door, move=[cx + 92, cy + 2, zf - 16], rotate=[0, 0, 17]))
    # track, stops, the rack the door ran on
    ops.append(box([cx - 50, (Y - oy) * 16 - 2, zf - 18], [196, 4, 14], "dsteel"))
    ops.append(box([cx - 50, (Y - oy) * 16 + 2, zf - 16], [196, 2, 3], {"stripes": ["plate", "dsteel"], "axis": "x", "size": 3}))
    ops.append(box([cx + 140, (Y - oy) * 16, zf - 18], [8, 30, 14], "hazard"))
    # sign, keypad, lamps, conduits up into the rock
    name = "BOREAS"
    tw = text_width(name, 3)
    ops.append(box([cx - tw // 2 - 6, cy + 58, zf - 2], [tw + 12, 23, 2], "dsteel"))
    ops.append(text(name, [cx - tw // 2, cy + 62, zf - 3], "led_w", pixel=3, depth=1, mirror="x"))
    ops.append(text("SUBLEVEL B3", [cx - 22, cy + 52, zf - 1], "yellow", pixel=1, depth=1, mirror="x"))
    ops.append(group([box([0, 0, 0], [10, 16, 3], "dsteel"), box([1, 9, -0.6], [8, 5, 0.6], "static"), box([2, 2, -0.6], [6, 6, 0.6], {"checker": ["lgray", "black"], "size": 2}),
                      box([8, 13, -0.6], [1, 1, 0.6], "led_r")], move=[cx - 70, (Y - oy) * 16 + 18, zf - 3]))
    for sx in (-62, 62):
        ops.append(box([cx + sx - 4, cy + 40, zf - 6], [8, 8, 6], "dsteel"))
        ops.append(sphere([cx + sx, cy + 44, zf - 7], 3, "led_r"))
        ops.append(line([cx + sx + 0.5, cy + 48, zf - 2.5], [cx + sx + 0.5, (y2 - oy + 1) * 16, zf - 2.5], 1.2, "steel"))
    # dark veins have grown across the concrete and into the opening; frost on the sill
    for i in range(14):
        a0 = random.Random(SEED + 61 + i).uniform(0, 6.283)
        r0 = random.Random(SEED + 71 + i).uniform(60, 100)
        pts = [[cx + 36 * math.cos(a0), cy + 36 * math.sin(a0), zf + 6], [cx + 46 * math.cos(a0 + 0.2), cy + 46 * math.sin(a0 + 0.2), zf - 1.5],
               [cx + r0 * math.cos(a0 + 0.5), cy + r0 * math.sin(a0 + 0.5), zf - 1.5]]
        ops.append({"type": "path", "points": pts, "r": 1.2, "r2": 0.5, "smooth": True, "mat": "void", "clip": [0, 8, 0, (x2 - x1 + 1) * 16, (y2 - y1 + 1) * 16, zf + 40]})
    ops.append(expr([cx - 40, (Y - oy) * 16, zf - 40], [80, 8, 40 + depth], "y < 1+5*noise(x/9,z/9)-0.05*abs(x-40) && noise(x/5,z/5) > 0.35", "frost", op="keep"))
    detail([ox, oy, oz], ops, materials=M, edit=True, name="vault")
    call("set_blocks", {"blocks": [{"x": 17, "y": Y + 6, "z": 24, "block": "minecraft:redstone_torch:5"}, {"x": 27, "y": Y + 6, "z": 24, "block": "minecraft:end_rod:0"}]})


def room_detail(name, ops, edit=False):
    x1, z1, x2, z2 = ROOMS[name]
    return detail([x1, Y, z1], ops, materials=M, name=name, edit=edit)


def skirting(name):
    """Steel kick strip and ceiling cornice round a room, plus corner posts."""
    x1, z1, x2, z2 = ROOMS[name]
    w, d = (x2 - x1 + 1) * 16, (z2 - z1 + 1) * 16
    return [box([0, 0, 0], [w, 3, d], "plate", hollow=1, open="y"), box([0, H * 16 - 3, 0], [w, 3, d], "dsteel", hollow=2, open="y")]


def airlock():
    """Decontamination lock: grated floor, spray bars, hazard chevrons, the inner blast door stuck half open."""
    name = "airlock"
    x1, z1, x2, z2 = ROOMS[name]
    w, d = (x2 - x1 + 1) * 16, (z2 - z1 + 1) * 16
    ops = skirting(name)
    ops.append(box([16, 0, 8], [w - 32, 1.5, d - 16], "grate"))
    ops.append(box([14, 0, 6], [w - 28, 1.5, d - 12], "hazard", hollow=2, open="y"))
    for zz in range(24, d - 8, 40):          # spray rings
        ops.append(box([2, 4, zz], [3, H * 16 - 8, 3], "steel"))
        ops.append(box([w - 5, 4, zz], [3, H * 16 - 8, 3], "steel"))
        ops.append(box([2, H * 16 - 7, zz], [w - 4, 3, 3], "steel"))
        for xx in range(12, w - 8, 12):
            ops.append(cyl([xx, H * 16 - 9, zz + 1.5], 1.2, 2, "plate"))
        for yy in range(12, 60, 12):
            ops.append(cyl([5, yy, zz + 1.5], 1.2, 2, "plate", axis="x"))
            ops.append(cyl([w - 7, yy, zz + 1.5], 1.2, 2, "plate", axis="x"))
    ops.append(text("DECON", [w - 1.6, 44, 60], "led_y", pixel=2, facing="x", depth=1))
    ops.append(text("STAND CLEAR", [1, 40, 54], "red", pixel=1, facing="x", depth=1, mirror="z"))
    # suits on hooks, one fallen; a boot print trail in frost
    for i, zz in enumerate((d - 60, d - 44, d - 28)):
        ops.append(box([1, 52, zz], [3, 2, 2], "steel"))
        if i != 1:
            ops.append(box([1, 22, zz - 4], [4, 30, 10], "hazmat"))
            ops.append(sphere([4, 56, zz + 1], 4, "hazmat"))
            ops.append(box([5, 54, zz - 1], [2.5, 3, 4], "tint"))
    ops.append(group(hazmat_body(), move=[30, 1.5, d - 40], rotate=[0, 70, 0]))
    ops.append(expr([0, 0, 0], [w, 6, d], "y < 1.5+4*noise(x/8,z/8)*smoothstep(0,%d,z)-1 && noise(x/4,z/4) > 0.4" % d, "frost", op="keep"))
    room_detail(name, ops)
    # inner blast door (z = 38): two leaves, the east one jammed two thirds open
    dz = z2 + 1
    leaf = [box([0, 0, 2], [24, 64, 12], "dsteel"), box([2, 6, 1], [20, 52, 1], "plate"), box([0, 28, 0.4], [24, 8, 1], "hazard"), box([18, 30, -1], [3, 4, 2], "steel")]
    dops = [group(leaf, move=[-4, 0, 0]), group(leaf, move=[40, 0, 0]), box([-16, 62, 1], [80, 6, 14], "dsteel"), box([-16, 62, 0], [80, 1, 1], "led_r")]
    detail([21, Y, dz], dops, materials=M, name="blast door")


def lobby():
    """Security lobby: desk barricade, lockers, scanner arch, emblem on the wall, the first signs of the fight."""
    name = "lobby"
    rng = random.Random(SEED + 62)
    x1, z1, x2, z2 = ROOMS[name]
    w, d = (x2 - x1 + 1) * 16, (z2 - z1 + 1) * 16
    ops = skirting(name)
    # floor guide lines to the corridor, hazard threshold
    cxm = w // 2
    ops.append(box([cxm - 40, 0, 4], [1, 0.6, d - 8], "yellow"))
    ops.append(box([cxm + 39, 0, 4], [1, 0.6, d - 8], "yellow"))
    ops.append(box([cxm - 40, 0, d - 6], [80, 0.6, 5], "hazard"))
    # emblem and name on the west wall
    ops.append({"type": "cylinder", "base": [1, 46, d // 2], "axis": "x", "r": 16, "h": 1, "hollow": 3, "mat": "cyan"})
    for a in range(0, 180, 30):
        ops.append(line([1.5, 46 - 13 * math.cos(math.radians(a)), d // 2 - 13 * math.sin(math.radians(a))],
                        [1.5, 46 + 13 * math.cos(math.radians(a)), d // 2 + 13 * math.sin(math.radians(a))], 0.8, "cyan"))
    ops.append(text("BOREAS", [1, 20, d // 2 - 34], "dsteel", pixel=3, facing="x", depth=1, mirror="z"))
    ops.append(text("DEEP FIELD RESEARCH", [1, 13, d // 2 - 37], "gray", pixel=1, facing="x", depth=1, mirror="z"))
    # security desk turned on its side as a barricade across the corridor mouth, with a second desk and cabinets piled on
    desk = [box([0, 0, 0], [70, 15, 14], "dsteel"), box([-1, 15, -1], [72, 2, 16], "plate"), box([4, 3, 14], [62, 9, 0.6], "panel")]
    ops.append(group(desk, move=[cxm - 46, 0, d - 52], rotate=[78, 8, 0], pivot=[0, 0, 14]))
    ops.append(group(desk, move=[cxm + 6, 0, d - 60], rotate=[0, -24, 80], pivot=[0, 0, 0]))
    cab = [box([0, 0, 0], [12, 30, 10], "lgray"), box([1, 2, 10], [10, 8, 0.6], "gray"), box([1, 11, 10], [10, 8, 0.6], "gray"), box([1, 20, 10], [10, 8, 0.6], "gray")]
    ops.append(group(cab, move=[cxm - 62, 0, d - 40], rotate=[0, 30, 86], pivot=[0, 0, 0]))
    ops.append(group(cab, move=[cxm + 48, 0, d - 44], rotate=[-84, -18, 0], pivot=[0, 0, 0]))
    # monitors and keyboard thrown on the floor behind it, chairs
    for (mx, mz, ry, st) in ((cxm - 30, d - 34, 30, "static"), (cxm + 20, d - 30, -50, "black"), (cxm - 4, d - 22, 10, "black")):
        ops.append(group([box([0, 0, 0], [12, 9, 2], "black"), box([1, 1, -0.5], [10, 7, 0.6], st), box([5, -3, 0], [2, 3, 2], "black"), box([2, -4, -2], [8, 1, 6], "black")],
                         move=[mx, 4.5, mz], rotate=[70, ry, 0]))
    chair = [cyl([0, 0, 0], 4, 1, "black"), cyl([0, 1, 0], 0.9, 6, "steel"), box([-4, 7, -4], [8, 2, 8], "gray"), box([-4, 9, 3], [8, 9, 1.5], "gray")]
    ops.append(group(chair, move=[cxm - 70, 0, d - 80]))
    ops.append(group(chair, move=[cxm + 30, 4, d - 18], rotate=[84, 60, 0]))
    # scanner arch at the airlock side, one upright bent
    ops.append(box([cxm - 30, 0, 26], [5, 40, 12], "lgray"))
    ops.append(group([box([0, 0, 0], [5, 40, 12], "lgray")], move=[cxm + 25, 0, 26], rotate=[0, 0, -9], pivot=[0, 0, 0]))
    ops.append(box([cxm - 30, 40, 26], [58, 5, 12], "lgray"))
    ops.append(box([cxm - 28, 41, 25.4], [10, 3, 0.6], "led_r"))
    # lockers along the east wall, doors hanging; benches
    for i in range(7):
        lx = w - 12
        lz = 20 + i * 14
        ops.append(box([lx, 0, lz], [11, 34, 13], "lblue", hollow=1, open="-x") if False else box([lx, 0, lz], [11, 34, 13], "lblue"))
        ops.append(box([lx - 0.6, 2, lz + 1], [0.6, 30, 11], "blue"))
        if i in (1, 4, 5):
            ops.append(cut([lx - 1, 2, lz + 1], [9, 30, 11]))
            ops.append(group([box([0, 0, 0], [0.8, 30, 11], "blue")], move=[lx - 0.6, 2, lz + 1], rotate=[0, 60 + 25 * i, 0], pivot=[0, 0, 0]))
            ops.append(box([lx + 2, 4, lz + 3], [6, 12, 7], "hazmat" if i != 4 else "gray"))
    for bz in (30, 92):
        ops.append(box([w - 40, 6, bz], [16, 1.5, 44], "wood_l"))
        ops.append(box([w - 38, 0, bz + 4], [2, 6, 2], "steel"))
        ops.append(box([w - 38, 0, bz + 38], [2, 6, 2], "steel"))
        ops.append(box([w - 28, 0, bz + 4], [2, 6, 2], "steel"))
        ops.append(box([w - 28, 0, bz + 38], [2, 6, 2], "steel"))
    # west wall: evacuation plan, notice board, extinguisher, water cooler on its side
    ops.append(box([1, 24, 20], [1, 18, 26], "white"))
    ops.append(box([1.5, 26, 22], [0.8, 14, 22], {"mix": [["lgray", 4], ["red", 1], ["green", 1], ["white", 3]], "scale": [1, 2, 3]}))
    ops.append(text("EXIT", [1.6, 43.5, 26], "green", pixel=1, facing="x", depth=0.8, mirror="z"))
    ops.append(cyl([4, 10, d - 30], 2.5, 12, "red"))
    ops.append(box([3, 22, d - 31], [3, 3, 2], "black"))
    ops.append(group([box([0, 0, 0], [9, 22, 9], "white"), cyl([4.5, 22, 4.5], 4, 10, "minecraft:stained_glass:3")], move=[20, 4.5, 60], rotate=[0, 20, 88]))
    # spent casings, papers, a body, blood by the barricade (a little), claw gouges in the floor
    for _ in range(40):
        ops.append(group([box([0, 0, 0], [0.8, 0.8, 2], "minecraft:gold_block")], move=[rng.uniform(cxm - 50, cxm + 50), 0, rng.uniform(d - 46, d - 8)], rotate=[0, rng.randint(0, 179), 0]))
    for _ in range(30):
        ops.append(group([box([0, 0, 0], [4, 0.6, 3], "paper")], move=[rng.uniform(10, w - 44), 0, rng.uniform(16, d - 10)], rotate=[0, rng.randint(0, 179), 0]))
    ops.append(group(hazmat_body(), move=[cxm + 14, 0, d - 24], rotate=[0, 200, 0]))
    ops.append(expr([cxm - 4, 0, d - 34], [34, 1, 26], "noise(x/3,z/3) > 0.5 && len(x-17,z-13) < 11+4*noise(x/5,z/5)", "blood_dry", op="keep"))
    for k in range(3):
        ops.append({"type": "line", "op": "cut", "from": [cxm - 20 + k * 3, 0, 44], "to": [cxm - 8 + k * 3, 0, 72], "r": 0.8})
    ops.append(expr([0, 0, 0], [w, 5, d], "y < 3.4*noise(x/11,z/11)*smoothstep(%d,%d,z)-1 && noise(x/4,z/4) > 0.45" % (d // 3, d), "frost", op="keep"))
    # reception counter under the emblem, with a glass screen and dead monitors
    rc = [box([0, 0, 0], [14, 16, 100], "dsteel"), box([-1, 16, -1], [17, 2, 102], "quartz"), box([14, 3, 4], [0.8, 10, 92], "panel"), box([12, 18, 10], [1.5, 22, 80], "glass"),
          box([12, 18, 8], [2, 24, 2], "plate"), box([12, 18, 90], [2, 24, 2], "plate"), box([2, 18, 20], [8, 9, 12], "black"), box([2, 18, 60], [8, 9, 12], "black"),
          box([10, 19.5, 21], [0.6, 6, 10], "static"), box([4, 18, 40], [6, 1, 10], "black"), cyl([8, 18, 84], 1.5, 3, "white")]
    ops.append(group(rc, move=[34, 0, 70]))
    ops.append(group(chair, move=[22, 0, 110], rotate=[0, 90, 0]))
    # a model of the gate under glass, the way visitors were shown it
    case = [box([0, 0, 0], [26, 14, 26], "dsteel"), box([-1, 14, -1], [28, 1.5, 28], "plate"), box([0, 15.5, 0], [26, 24, 26], "glass", hollow=1),
            {"type": "torus", "center": [13, 27, 13], "axis": "z", "R": 8, "r": 1.6, "mat": "dsteel"}, {"type": "cylinder", "base": [13, 27, 12.5], "axis": "z", "r": 6.4, "h": 1, "mat": "cyan"},
            box([3, 15.5, 9], [20, 4, 8], "plate"), box([4, 4, 26], [18, 6, 0.6], "black"), text("GATE", [5.5, 4.5, 26.4], "led_y", pixel=1, depth=0.6)]
    for (ex, ez) in ((4, 4), (22, 4), (4, 22), (22, 22)):
        case += [cyl([ex, 15.5, ez], 0.9, 12, "plate"), sphere([ex, 28.5, ez], 1.3, "cyan")]
    ops.append(group(case, move=[86, 0, 84], rotate=[0, 90, 0], pivot=[13, 0, 13]))
    # waiting seats along the north wall, one row torn loose
    for i in range(5):
        seat = [box([0, 7, 0], [11, 2, 11], "lblue"), box([0, 9, 9], [11, 11, 2], "lblue"), box([4.5, 0, 4], [2, 7, 2], "steel")]
        ops.append(group(seat, move=[196 + i * 13, 0, 5]))
    ops.append(box([196, 5, 9], [65, 2, 2], "steel"))
    ops.append(group([box([0, 7, 0], [11, 2, 11], "lblue"), box([0, 9, 9], [11, 11, 2], "lblue"), box([13, 7, 0], [11, 2, 11], "lblue"), box([13, 9, 9], [11, 11, 2], "lblue"), box([0, 5, 4], [24, 2, 2], "steel")],
                     move=[214, 6, 40], rotate=[80, 25, 0], pivot=[0, 0, 0]))
    # way-finding sign hung at the corridor mouth, emblem set in the floor
    ops += [box([cxm - 44, 58, d - 22], [88, 12, 2], "black"), line([cxm - 30.5, 70, d - 21], [cxm - 30.5, 78, d - 21], 0.8, "steel"), line([cxm + 30.5, 70, d - 21], [cxm + 30.5, 78, d - 21], 0.8, "steel"),
            text("< LABS", [cxm - 40, 61.5, d - 22.6], "led_y", pixel=1, depth=0.6, mirror="x"), text("GATE", [cxm - 8, 61.5, d - 22.6], "led_r", pixel=1, depth=0.6, mirror="x"),
            text("CREW >", [cxm + 18, 61.5, d - 22.6], "led_y", pixel=1, depth=0.6, mirror="x")]
    ops += [{"type": "cylinder", "base": [cxm, 0, 100], "axis": "y", "r": 30, "h": 0.6, "hollow": 3, "mat": "cyan"}, {"type": "cylinder", "base": [cxm, 0, 100], "axis": "y", "r": 21, "h": 0.6, "hollow": 1.5, "mat": "dsteel"}]
    for a in range(0, 180, 45):
        ops.append(line([cxm - 20 * math.cos(math.radians(a)), 0.3, 100 - 20 * math.sin(math.radians(a))], [cxm + 20 * math.cos(math.radians(a)), 0.3, 100 + 20 * math.sin(math.radians(a))], 0.75, "dsteel"))
    # a stretcher on its side by the airlock door, a dead plant, cables down from the ceiling, shot marks on the east wall
    st = [box([0, 9, 0], [40, 1.5, 14], "white"), box([0, 7, 0], [40, 2, 14], "steel", hollow=1, open="y"), box([4, 10.5, 2], [10, 1.5, 10], "lblue"), box([18, 9.6, -0.5], [2, 1.5, 15], "brown")]
    for (wx, wz) in ((2, 1), (36, 1), (2, 11), (36, 11)):
        st += [box([wx, 1.5, wz], [1.5, 6, 1.5], "steel"), cyl([wx + 0.7, 1.5, wz - 0.5], 1.5, 2.5, "black", axis="z")]
    ops.append(group(st, move=[cxm + 30, 7, 30], rotate=[84, 20, 0], pivot=[0, 0, 0]))
    ops += [cyl([w - 60, 0, 12], 6, 10, "quartz"), cyl([w - 60, 9, 12], 5, 1.5, "brown")]
    for i in range(7):
        a = i * 0.9
        ops.append(line([w - 60, 10, 12], [w - 60 + 10 * math.cos(a), 26 + (i % 3) * 5, 12 + 8 * math.sin(a)], 0.9, "brown", r2=0.5))
    for (hx, hz, n) in ((cxm - 40, 60, 34), (cxm + 52, 150, 22), (60, 190, 40)):
        ops.append(path([[hx + 0.5, 80, hz + 0.5], [hx + 3.5, 80 - n * 0.6, hz + 2.5], [hx - 1.5, 80 - n, hz + 4.5]], r=0.8, mat="rubber", smooth=True))
    for _ in range(26):
        ops.append(box([w - 1.2, rng.uniform(18, 50), rng.uniform(150, 228)], [1.2, 1.4, 1.4], "black"))
    room_detail(name, ops)
    # the gouges go into the floor blocks
    detail([x1, Y - 1, z1], [{"type": "line", "op": "cut", "from": [cxm - 20 + k * 3 + 0.5, 15.5, 44.5], "to": [cxm - 8 + k * 3 + 0.5, 15.5, 72.5], "r": 0.8} for k in range(3)],
           materials=M, edit=True, name="gouges")


def corridor():
    """Main corridor: pipe and cable runs under the ceiling, door frames with signs, emergency strips, frost thickening towards the hall."""
    name = "corridor"
    rng = random.Random(SEED + 63)
    x1, z1, x2, z2 = ROOMS[name]
    w, d = (x2 - x1 + 1) * 16, (z2 - z1 + 1) * 16
    half = d // 2
    for part, (za, zb) in enumerate(((0, half), (half, d))):
        ops = []
        ln = zb - za
        # runs under the ceiling
        ops.append(box([4, 70, 0], [8, 6, ln], "pipes"))
        ops.append(cyl([20, 73, 0], 3, ln, "steel", axis="z"))
        ops.append(cyl([27, 74, 0], 2, ln, "red", axis="z"))
        ops.append(box([w - 16, 72, 0], [12, 1, ln], "dsteel"))
        for zz in range(0, ln, 3):
            ops.append(box([w - 16, 73, zz], [12, 1, 1], "dsteel"))
        for k, col in enumerate(("cable", "yellow", "blue", "cable")):
            ops.append(path([[w - 14.5 + k * 3, 74.5, 0.5], [w - 14.5 + k * 3, 74.5, ln - 0.5]], r=0.9, mat="rubber" if col == "cable" else col))
        for zz in range(8, ln, 48):
            ops.append(box([2, 68, zz], [w - 4, 2, 2], "dsteel"))
            ops.append(box([18, 66, zz], [1.5, 4, 1.5], "dsteel"))
        # kick strips, emergency floor strip, wall rail
        ops.append(box([0, 0, 0], [1, 3, ln], "plate"))
        ops.append(box([w - 1, 0, 0], [1, 3, ln], "plate"))
        ops.append(box([15, 0, 0], [1, 0.6, ln], "led_g" if part == 0 else "led_r"))
        ops.append(box([w - 16, 0, 0], [1, 0.6, ln], "led_g" if part == 0 else "led_r"))
        ops.append(box([0, 28, 0], [1, 2, ln], "steel"))
        ops.append(box([w - 1, 28, 0], [1, 2, ln], "steel"))
        # frost and snow drifting in from the hall end, deeper the further in
        zoff = za
        ops.append(expr([0, 0, 0], [w, 22, ln],
                        "y < (0.6+13*smoothstep(%d,%d,z+%d))*(0.35+noise(x/9,(z+%d)/9))+7*smoothstep(%d,%d,z+%d)*(smoothstep(22,0,x)+smoothstep(%d,%d,x))-2"
                        % (d // 5, d, zoff, zoff, d // 2, d, zoff, w - 22, w), "frost", op="keep"))
        # icicles from the pipe runs in the far half
        if part == 1:
            for _ in range(70):
                px, pz = rng.uniform(4, w - 4), rng.uniform(ln * 0.15, ln)
                n = rng.choice((3, 4, 6, 8, 11, 15))
                ops.append(line([int(px) + 0.5, 68, int(pz) + 0.5], [int(px) + 0.5, 68 - n, int(pz) + 0.5], 0.9 if n > 6 else 0.75, "icicle", r2=0.4))
        # dark veins along the walls, more of them deeper in
        for i in range(10 + part * 22):
            side = rng.choice((0.8, w - 0.8))
            zs = rng.uniform(0, ln - 30)
            ys = rng.uniform(4, 60)
            pts = [[side, ys, zs]]
            for k in range(1, 5):
                pts.append([side, max(2, min(76, ys + rng.uniform(-12, 12) * k / 2)), zs + k * rng.uniform(5, 11)])
            ops.append({"type": "path", "points": pts, "r": 1.1, "r2": 0.5, "smooth": True, "mat": "void"})
        detail([x1, Y, z1 + za // 16], ops, materials=M, name="corridor %d" % part)
    # door frames and signs for the six rooms
    labels = {"wetlab": "LAB 1", "specimen": "SPECIMENS", "cells": "HOLDING", "control": "CONTROL", "breakroom": "CREW", "power": "CRYO PLANT"}
    for name2, z in DOORS.items():
        west = ROOMS[name2][0] < 20
        x = 19 if west else 25
        ops = [box([0, 0, -2], [16, 50, 36], "dsteel", hollow=2, open="x"), cut([0, 0, 0], [16, 48, 32]),
               box([2 if west else 12, 48, -2], [2, 9, 36], "dsteel")]
        tw = text_width(labels[name2], 1)
        face = 16.2 if west else -1.2
        ops.append(box([15.6 if west else -0.4, 50, 16 - tw // 2 - 2], [0.8, 8, tw + 4], "black"))
        ops.append(text(labels[name2], [face - (0.6 if west else 0), 51.5, 16 - tw // 2], "led_y", pixel=1, facing="x", depth=0.8, **({"mirror": "z"} if west else {})))
        # sliding leaf: open, half open or torn out
        state = {"wetlab": 26, "specimen": 14, "cells": None, "control": 30, "breakroom": 4, "power": 20}[name2]
        if state is not None:
            ops.append(box([6, 0, state], [4, 48, 30], "plate"))
            ops.append(box([5.4 if west else 10, 20, state + 4], [0.6, 12, 8], "tint"))
        detail([x, Y, z], ops, materials=M, name="door " + name2, quiet=True)
    print("  doors done")


PARTS = {"shell": shell, "vault": vault, "airlock": airlock, "lobby": lobby, "corridor": corridor}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
