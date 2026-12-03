#!/usr/bin/env python3
"""The gate, the checkpoint and the approach: x=250..272, z=276..300, the ground block included.

Status: under construction.

usage: gate.py [part ...]      parts in PARTS; no argument rebuilds the whole zone from the bare ground
       gate.py pv <prop> ...   renders props alone, without the game window: /tmp/lz/pv_gate_<prop>_N.png
"""
import math
import sys

import land
from lz import B, box, call, cut, cyl, detail, expr, fill, group, line, mats, path, preview, rng, setblocks, sheet, sphere, stand, text, text_width

BOX = (250, 276, 272, 300)
# The fence builder owns the fence line with one block either side of it, but for the gate span x=255..264.
AREAS = ((250, 276, 272, 283), (255, 284, 264, 286), (250, 287, 272, 300))
FLICKER = [(256, 70, 280)]
SPARKS = []

T = "minecraft:stained_hardened_clay:%d"
MM = mats({
    # old red brick, five bits long and two high with a joint of one; every brick takes its own tone
    "bk": {"brick": {"mix": [[T % 14, 7], [T % 1, 2], [T % 6, 1], [T % 12, 0.4], ["minecraft:concrete_powder:14", 1]]},
           "mortar": "minecraft:concrete_powder:8", "size": [5, 2], "gap": 1, "bond": 0.5},
    "bk_damp": {"brick": {"mix": [[T % 12, 4], [T % 14, 3], [T % 15, 1], [T % 13, 1]]},
                "mortar": {"mix": [["minecraft:concrete_powder:7", 3], ["minecraft:concrete:13", 1]], "scale": 2},
                "size": [5, 2], "gap": 1, "bond": 0.5},
    "bk_moss": {"brick": {"mix": [[T % 13, 3], [T % 12, 2], ["minecraft:concrete:13", 2], ["minecraft:concrete_powder:5", 1]]},
                "mortar": "minecraft:concrete:13", "size": [5, 2], "gap": 1, "bond": 0.5},
    "plinth": {"mix": [["minecraft:concrete:8", 4], ["minecraft:concrete_powder:8", 2], ["minecraft:concrete_powder:7", 1]], "scale": 3, "smooth": 3},
    "plinth_wet": {"mix": [["minecraft:concrete:7", 3], ["minecraft:concrete:13", 2], ["minecraft:concrete_powder:5", 1], ["minecraft:concrete_powder:7", 2]], "scale": 2, "smooth": 2},
    "lintel": {"mix": [["minecraft:concrete:8", 5], ["minecraft:concrete_powder:8", 2], [T % 12, 0.6]], "scale": 2, "smooth": 2},
    "slab": {"mix": [["minecraft:concrete:8", 4], ["minecraft:concrete_powder:8", 3], ["minecraft:concrete:7", 1]], "scale": 4, "smooth": 4},
    "frame": {"mix": [["minecraft:concrete_powder:0", 4], ["minecraft:planks:2", 2], ["minecraft:concrete:8", 1]], "scale": 2, "smooth": 2},
    "door_paint": {"mix": [[T % 13, 5], ["minecraft:planks:1", 2], ["minecraft:concrete_powder:13", 2]], "scale": 2, "smooth": 3},
    "sheet": {"mix": [["chisel:factory:1", 3], [T % 12, 2], [T % 1, 2], ["chisel:factory:14", 1]], "scale": 3, "smooth": 3},
    "litter": {"mix": [[T % 12, 3], [T % 4, 2], [T % 1, 2], ["minecraft:concrete:12", 2], [T % 13, 1]], "scale": 1},
    "glass_dirty": "minecraft:stained_glass:8",
})


def mine(x, z):
    return any(a <= x <= c and b <= z <= d for a, b, c, d in AREAS)


def ground_block(x, z):
    """The top ground block as land.py lays it (yard inside the fence line, terrain outside)."""
    d = land.road_dist(x, z)
    if d <= 4.0:
        return land.road_block(x, z, d)
    if z <= 285:
        return land.yard_ground(x, z)
    if d <= 5.6:
        return "minecraft:gravel" if land.rnd(x, z, 14) < 0.4 else "minecraft:dirt:1" if land.rnd(x, z, 15) < 0.5 else "minecraft:grass"
    return land.ground(x, z)


def reset():
    """Takes away everything this script built and lays its ground back. Trees and plants of land.py stay."""
    for x1, z1, x2, z2 in AREAS:
        call("replace_blocks", {"from": [x1, 63, z1], "to": [x2, 84, z2],
                                "map": {"chiselsandbits:*": "minecraft:air", "minecraft:sea_lantern": "minecraft:air"}})
    for x, y, z in [f[:3] for f in FLICKER]:
        fill((x, y, z), (x, y, z), "minecraft:air")
    setblocks([(x, 63, z, ground_block(x, z)) for x in range(BOX[0], BOX[2] + 1) for z in range(BOX[1], BOX[3] + 1) if mine(x, z)])


GREEN = {"minecraft:tallgrass": "minecraft:air", "minecraft:double_plant": "minecraft:air", "minecraft:deadbush": "minecraft:air",
         "minecraft:brown_mushroom": "minecraft:air", "minecraft:red_mushroom": "minecraft:air", "minecraft:carpet": "minecraft:air",
         "minecraft:leaves": "minecraft:air", "minecraft:leaves2": "minecraft:air"}


def put(name, origin, ops, room, materials=None, edit=True):
    """Builds one model. origin = the world block whose min corner is the model's zero; room = (x1, y1, z1, x2, y2, z2),
    the world blocks the model may touch: plants and twigs are taken out of them first and the model is clipped to them."""
    x1, y1, z1, x2, y2, z2 = room
    for x in (x1, x2):
        for z in (z1, z2):
            assert mine(x, z), "%s reaches out of the zone at %d, %d" % (name, x, z)
    call("replace_blocks", {"from": [x1, y1, z1], "to": [x2, y2, z2], "map": GREEN})
    clip = [(x1 - origin[0]) * B, (y1 - origin[1]) * B, (z1 - origin[2]) * B,
            (x2 + 1 - origin[0]) * B, (y2 + 1 - origin[1]) * B, (z2 + 1 - origin[2]) * B]
    return detail(origin, ops, materials=materials or MM, clip=clip, edit=edit, name=name)


# ------------------------------------------------------------------------------------------------ the booth
# Model origin (265, 64, 277): x 0..96 east, z 0..112 south, y 0 is the top of the ground.
BOOTH = (265, 64, 277)
W0, E1, N0, S1 = 2, 94, 2, 110      # outer faces of the brickwork
WT = 6                              # five of brick and one of plaster
FL = 4                              # top of the floor
SILL, HEAD, EAVES = 18, 36, 52
DOOR = (9, 27)                      # in the west wall, along z
WIN_W = (74, 100)                   # in the west wall, along z
WIN_S = (33, 63)                    # in the south wall, along x
WIN_N = (18, 44)                    # in the north wall, along x


def onwall(ops, side, u0, v0=0):
    """Places ops drawn in a wall frame: u to the right as seen from OUTSIDE, v up, w towards the viewer; the outer
    face of the brick is w = 0 and the room begins at w = -WT. u0 = distance of the frame's origin from the wall's
    left end (seen from outside): the west wall's left end is north, the south wall's is west, the north wall's is
    east, the east wall's is south."""
    turn, at = {"s": (0, [W0 + u0, v0, S1]), "w": (90, [W0, v0, N0 + u0]), "n": (180, [E1 - u0, v0, N0]), "e": (-90, [E1, v0, S1 - u0])}[side]
    return group(ops, rotate=[0, turn, 0], move=at)


def window(w, h, key, whole=()):
    """A wooden window in a hole w wide and h high, wall frame, origin at the hole's lower left corner on the outer
    face. Four lights; what is left of the glass sits in their corners. whole = lights that kept their pane."""
    rg = rng("gate window", key)
    m, ty = w // 2, h - 7
    ops = [{"type": "box", "at": [0, 0, -4], "size": [w, h, 2], "hollow": 2, "open": "z", "mat": "frame"},
           box([m - 1, 2, -4], [2, h - 4, 2], "frame"), box([2, ty, -4], [w - 4, 1, 2], "frame"),
           box([-1, -2, -WT - 3], [w + 2, 2, WT + 2], "frame"),          # the sill board inside
           box([-2, -2, -1], [w + 4, 2, 2], "lintel")]                   # the sill outside
    lights = [(2, 2, m - 1, ty), (m + 1, 2, w - 2, ty), (2, ty + 1, m - 1, h - 2), (m + 1, ty + 1, w - 2, h - 2)]
    for i, (a, b, c, d) in enumerate(lights):
        if i in whole:                                                   # a pane that held, cracked across
            ops.append(box([a, b, -3], [c - a, d - b, 1], "glass_dirty"))
            ops.append(line([a + 0.5, b + rg.randint(1, 3) + 0.5, -2.5], [c - 0.5, d - rg.randint(1, 2) - 0.5, -2.5], 0.45, op="cut"))
            continue
        for cx, cy in ((a, b), (c, b), (a, d), (c, d)):
            if rg.random() < 0.62:
                sx, sy = (1 if cx == a else -1), (1 if cy == b else -1)
                lw, lh = rg.randint(2, min(6, c - a - 2)), rg.randint(2, min(7, d - b - 1))
                ops.append({"type": "prism", "axis": "z", "from": -3, "depth": 1, "mat": "glass" if rg.random() < 0.7 else "glass_dirty",
                            "points": [[cx, cy], [cx + sx * lw, cy], [cx + sx * rg.randint(0, 1), cy + sy * lh], [cx, cy + sy * lh]]})
    for k in range(rg.randint(3, 5)):                                    # glass on the sill board
        ops.append(box([rg.randint(1, w - 3), 0, -WT - 3 + rg.randint(0, 3)], [rg.randint(1, 2), 1, 1], "glass"))
    return ops


def booth_door():
    """The door leaf, 16 wide and 31 high, of boards with a ledge and a brace on its inner side. Hinge edge at x = 0,
    the leaf runs along +x, its outer side is z = 2."""
    ops = [box([0, 0, 0], [16, 31, 2], "door_paint"), box([1, 4, -1], [14, 3, 1], "wood"), box([1, 24, -1], [14, 3, 1], "wood"),
           line([2.5, 7.5, -0.5], [13.5, 23.5, -0.5], 1.2, "wood", clip=[0, 7, -1, 16, 24, 0]),
           box([12, 14, 2], [2, 4, 1], "iron_d"), box([12, 15, 3], [2, 1, 1], "iron_d"),          # handle
           box([-1, 5, 0], [3, 2, 3], "rust_d"), box([-1, 25, 0], [3, 2, 3], "rust_d")]           # hinge straps
    for x in (5, 10):                                                    # gaps between the boards
        ops.append(cut([x, 0, 1.01], [0.98, 31, 1.2]))
    return ops


def booth_shell():
    ops = [box([1, 0, 1], [94, 3, 110], "conc"),
           {"type": "box", "at": [W0, 3, N0], "size": [E1 - W0, EAVES - 3, S1 - N0], "hollow": 5, "open": "y", "mat": "bk"},
           {"type": "box", "at": [1, 0, 1], "size": [94, 6, 110], "hollow": 1, "open": "y", "mat": "plinth"},
           # damp climbs from the ground: darker brick, then moss on the plinth and the first courses
           expr([0, 0, 0], [96, 30, 112], "y < 9 + 7*noise(x/11, z/11) + 9*smoothstep(60, 110, z)*smoothstep(40, 0, x)", "bk_damp", op="paint"),
           ]
    return ops


PROPS = {"shell": lambda: booth_shell()}
PARTS = {"reset": reset}

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "pv":
        for n in args[1:]:
            print(preview(PROPS[n](), "gate_" + n, views=("iso", "iso3", "left"), materials=MM))
    else:
        stand()
        for n in args or list(PARTS):
            PARTS[n]()
