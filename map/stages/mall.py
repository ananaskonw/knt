"""Stage 61: the megamall. A long closed shopping centre behind the parking lot: panel facade with a colour band, dark shop
windows, the entrance block with its sign and a stretch of lobby behind broken glass, snow on the roof.

Only the entrance lobby can be entered here; the rest is a shell. yard.py adds the loading dock and its bay on the west
side, concourse.py the west wing behind the lobby's west wall.
Run: python3 mall.py [part ...]     parts: shell front lobby sign roof roofworks sides (default: all)
"""
import math
import random
import sys

import terrain
from common import G, LOT, MALL, SEED, Vox, call, clear, detail, fbm, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

X1, Z1, X2, Z2 = MALL
TOP = G + 14                      # roof slab level of the main body
EX1, EX2, EZ1 = -17, 17, 97       # entrance block: x range and its front line
ETOP = G + 19
WALK = (97, 100)                  # sidewalk rows in front of the facade
M = mats({
    "glassd": "minecraft:stained_glass:15", "panelw": "chisel:concrete_white:7", "teal": "minecraft:concrete:9",
    "shutter": {"stripes": ["lgray", "gray"], "axis": "y", "size": [3, 1]},
    "floor": {"brick": {"mix": [["quartz", 5], ["white", 3], ["lgray", 2]]}, "mortar": "gray", "size": [16, 16], "gap": 1, "bond": 0, "plane": "floor"},
    "soil": "minecraft:dirt:1", "bark": "minecraft:log2:1", "neon": "chisel:antiblock:1", "neon_w": "chisel:antiblock:15",
    "bag": {"mix": ["red", "white", "yellow", "lblue", "pink", "lime"], "scale": [6, 8, 6]},
    "mast": {"stripes": ["red", "white"], "axis": "y", "size": 32},
    # faded paint: mottled, but without holes, which a 3 x 5 pixel letter does not survive
    "paint": {"mix": [["minecraft:concrete_powder:9", 3], ["minecraft:stained_hardened_clay:9", 1]], "scale": 1},
})

PANEL, PILASTER, BASE, BAND, STRIPE = "chisel:concrete_white:7", "chisel:concrete_lightgray:7", "chisel:concrete_gray:7", "minecraft:concrete:9", "minecraft:concrete:14"
SHOPS = [(-70, -52), (-40, -24), (24, 40), (52, 70)]           # window runs in the north wall
DOORS2 = (-46, 46)                                             # side entrances


def wall_block(x, y, pil):
    if y == G:
        return BASE
    if y in (G + 10, G + 11):
        return STRIPE if y == G + 10 else BAND
    if y >= TOP:
        return BASE
    return PILASTER if pil else PANEL


def shell():
    clear([X1, G, WALK[0]], [X2, ETOP + 8, Z2])
    v = Vox(tile=64)
    for x in range(X1, X2 + 1):
        for z in range(Z1, Z2 + 1):
            edge = x in (X1, X2) or z in (Z1, Z2)
            v.set(x, G - 1, z, "chisel:concrete_lightgray:7")
            v.set(x, TOP, z, "chisel:concrete_gray:7")
            if edge:
                pil = (x % 8 == 0) if z in (Z1, Z2) else (z % 8 == 5)
                for y in range(G, TOP + 2):
                    v.set(x, y, z, wall_block(x, y, pil))
    # shop windows: dark glass with a black backing, between the pilasters
    for (a, b) in SHOPS:
        for x in range(a, b + 1):
            if x % 8 == 0:
                continue
            for y in range(G + 1, G + 5):
                v.set(x, y, Z1, "minecraft:stained_glass:15")
                v.set(x, y, Z1 + 1, "minecraft:concrete:15")
    # side entrances: recess with a dark door
    for dx in DOORS2:
        for x in range(dx - 2, dx + 3):
            for y in range(G, G + 5):
                v.set(x, y, Z1, "minecraft:air" if y < G + 4 and abs(x - dx) < 2 else PILASTER)
                v.set(x, y, Z1 + 1, "minecraft:concrete:15" if abs(x - dx) < 2 and y < G + 4 else PANEL)
    # entrance block: taller, standing forward on four columns, open front
    for x in range(EX1, EX2 + 1):
        for z in range(EZ1, Z1 + 10):
            side = x in (EX1, EX2)
            v.set(x, ETOP, z, "chisel:concrete_gray:7")
            v.set(x, G - 1, z, "chisel:laboratory:6")
            for y in range(G, ETOP):
                if z >= Z1 and side:
                    v.set(x, y, z, wall_block(x, y - 5 if y > G + 9 else y, False) if y < G + 10 or y > G + 14 else PANEL)
                elif z == Z1 + 9:
                    v.set(x, y, z, PANEL if y > G else BASE)             # back wall of the lobby
                elif z < Z1 and y >= G + 10:
                    v.set(x, y, z, PANEL if not side and z != EZ1 else (BAND if y in (G + 10, G + 11) else PANEL))
                elif z == Z1 and not side:
                    v.set(x, y, z, "minecraft:air")                         # the main wall is open here
                elif z > Z1 and not side:
                    v.set(x, y, z, "minecraft:air")
            if z > Z1:
                v.set(x, G + 10, z, "chisel:concrete_gray:7")              # lobby ceiling
    for cx in (EX1, -6, 6, EX2):
        for y in range(G, G + 10):
            v.set(cx, y, EZ1, "chisel:concrete_lightgray:7")
    # sidewalk
    for x in range(X1, X2 + 1):
        for z in range(WALK[0], WALK[1] + 1):
            v.set(x, G - 1, z, "chisel:concrete_lightgray:7")
    v.flush("mall shell", updates=False)


def front():
    """Curtain wall of the entrance (part of it smashed), revolving door, tenant lettering, side doors chained, snow along the wall."""
    rng = random.Random(SEED + 96)
    # glass wall at the main wall line, x from EX1+1 to EX2-1, 9 high
    w = (EX2 - EX1 - 1) * B
    ops = []
    zf = 6
    for i in range(0, w, 48):
        ops.append(box([i, 0, zf], [2, 144, 3], "alu"))
    ops += [box([0, 142, zf], [w, 3, 3], "alu"), box([0, 60, zf], [w, 2, 3], "alu"), box([0, 104, zf], [w, 2, 3], "alu"), box([2, 0, zf + 0.5], [w - 4, 142, 2], "glassd")]
    cxm = w // 2
    # smashed bays left of the doors
    for (bx, by, r) in ((cxm - 120, 30, 30), (cxm - 150, 70, 22), (cxm + 110, 36, 18)):
        ops.append({"type": "expr", "op": "cut", "at": [bx - 40, 0, zf], "size": [80, 110, 3], "inside": "len(x-40,(y-%d)*0.8) < %d+9*noise(x/5,y/5)" % (by, r)})
    # door opening with the revolving drum, side leaves
    ops.append(cut([cxm - 56, 0, zf], [112, 50, 3]))
    ops += [box([cxm - 58, 0, zf - 1], [2, 52, 5], "alu"), box([cxm + 56, 0, zf - 1], [2, 52, 5], "alu"), box([cxm - 58, 50, zf - 1], [116, 3, 5], "alu")]
    ops += [cyl([cxm, 0, zf + 2], 24, 48, "glass", hollow=2, arc=[20, 160]), cyl([cxm, 0, zf + 2], 24, 48, "glass", hollow=2, arc=[200, 340]),
            cyl([cxm, 48, zf + 2], 25, 3, "alu"), cyl([cxm, 0, zf + 2], 1.5, 48, "alu")]
    for a in (25, 115, 205, 295):
        ops.append(group([box([0, 2, -1], [21, 44, 2], "glass"), box([0, 0, -1.5], [21, 2, 3], "alu"), box([0, 46, -1.5], [21, 2, 3], "alu")], move=[cxm, 0, zf + 2], rotate=[0, a, 0], pivot=[0, 0, 0]))
    for sx in (cxm - 54, cxm + 30):
        ops.append(group([box([0, 0, 0], [24, 48, 1.5], "alu", hollow=2, open="z"), box([2, 2, 0.4], [20, 44, 0.8], "glass"), box([18, 20, -1.5], [1.5, 8, 4], "steel")],
                         move=[sx, 0, zf], rotate=[0, 35 if sx < cxm else 0, 0], pivot=[0, 0, 0]))
    ops.append(expr([0, 0, zf - 30], [w, 2, 60], "rand(x,z) > 0.93 && len((x-%d)/3,z-30) < 46" % (cxm - 120), "glass", op="keep"))
    detail([EX1 + 1, G, Z1], ops, materials=M, name="entrance glass")
    # tenant lettering on the band of the long wall, side entrances
    names = {-61: "CINEMA", -32: "ELECTRO", 32: "SPORT + KIDS", 61: "FOOD COURT"}
    for cx, t in names.items():
        tw = text_width(t, 4)
        o = [text(t, [0, 0, 14.6], ("neon_w" if cx != -32 else "yellow"), pixel=4, depth=1.5, mirror="x")]
        if cx == -61:      # one letter hangs by a corner
            o = [text("CIN", [text_width("EMA ", 4) + 4, 0, 14.6], "neon_w", pixel=4, depth=1.5, mirror="x"), text("MA", [0, 0, 14.6], "neon_w", pixel=4, depth=1.5, mirror="x"),
                 group([text("E", [0, 0, 0], "neon_w", pixel=4, depth=1.5, mirror="x")], move=[text_width("MA ", 4), -9, 13.6], rotate=[0, 0, 24], pivot=[6, 20, 0])]
        detail([cx - tw // 32 - 1, G + 6, Z1 - 1], [group(o, move=[8, 4, 0])], materials=M, name="tenant", quiet=True)
    for dx in DOORS2:
        o = [box([-8, 64, -24], [80, 4, 40], "gray"), box([-8, 68, -24], [80, 2, 40], "teal"), expr([-8, 70, -24], [80, 9, 40], "y < 4+4*noise(x/9,z/9)", "snow"),
             box([0, 0, 14], [31, 62, 2], "alu", hollow=2, open="z"), box([33, 0, 14], [31, 62, 2], "alu", hollow=2, open="z"), box([2, 2, 14.5], [27, 58, 1], "glassd"), box([35, 2, 14.5], [27, 58, 1], "glassd"),
             {"type": "path", "points": [[26.5, 30.5, 13.5], [32.5, 26, 12.5], [38.5, 30.5, 13.5]], "r": 0.9, "mat": "steel"}, box([30.5, 23, 11.5], [4, 4, 2], "gray"),
             box([8, 34, 13.4], [18, 12, 0.6], "white"), text("CLOSED", [9, 38, 12.8], "red", pixel=1, depth=0.7, mirror="x")]
        for _ in range(16):
            pz, px = -23.5, rng.randint(-7, 71) + 0.5
            o.append(line([px, 64, pz], [px, 64 - rng.choice((3, 5, 8, 12)), pz], 0.8, "icicle", r2=0.4))
        detail([dx - 2, G, Z1 - 1], o, materials=M, name="side door", quiet=True)
    # snow blown against the foot of the wall and over the sidewalk, in tiles
    for x0 in range(X1, X2 + 1, 32):
        nx = min(32, X2 + 1 - x0)
        ops = [expr([0, 0, 0], [nx * B, 30, 4 * B],
                    "y < (5+4*noise((x+%d)/37,z/21))*(1-0.8*smoothstep(%d,%d,abs(x+%d)))+20*exp(-(64-z)/9)*(0.3+noise((x+%d)/29,5))*(1-smoothstep(%d,%d,abs(x+%d)))"
                    % (x0 * 16, 9 * 16, 4 * 16, x0 * 16, x0 * 16, 13 * 16, 5 * 16, x0 * 16), "snow")]
        detail([x0, G, WALK[0]], ops, materials=M, name="walk snow", quiet=True)
    print("  front done")


def lobby():
    """What can be seen through the entrance: tiled hall, planters with dead trees, benches, a kiosk, the directory, shutters down at the back."""
    rng = random.Random(SEED + 97)
    ox, oz = EX1 + 1, Z1 + 1
    w, d = (EX2 - EX1 - 1) * B, 8 * B
    ops = []
    # shutters across the back wall, a service door, the directory board
    ops += [box([8, 0, d - 2], [w - 16, 70, 2], "shutter"), box([w // 2 - 20, 0, d - 3], [40, 4, 1], "yellow"),
            box([w // 2 - 60, 80, d - 2], [120, 40, 1.5], "black"), text("MEGAMALL", [w // 2 - 46, 104, d - 2.8], "neon_w", pixel=3, depth=0.8),
            text("LEVEL 1  FASHION  FOOD", [w // 2 - 43, 94, d - 2.8], "white", pixel=1, depth=0.8), text("LEVEL 2  CINEMA  KIDS", [w // 2 - 41, 87, d - 2.8], "white", pixel=1, depth=0.8),
            text("ALL STORES CLOSED", [w // 2 - 33, 81, d - 2.8], "neon", pixel=1, depth=0.8)]
    # planters
    for px in (70, w - 100):
        ops += [box([px, 0, 40], [30, 9, 30], "quartz"), box([px + 2, 7, 42], [26, 2, 26], "soil"), line([px + 15, 9, 55], [px + 16, 60, 54], 2.2, "bark", r2=1.2)]
        for _ in range(9):
            a, yy = rng.uniform(0, 6.283), rng.uniform(30, 58)
            ops.append(line([px + 15.5, yy, 54.5], [px + 15.5 + 16 * math.cos(a), yy + rng.uniform(8, 20), 54.5 + 16 * math.sin(a)], 1.0, "bark", r2=0.5))
    # benches, kiosk, a fallen stanchion line, bags, a pushchair on its side
    for bx in (140, w - 190):
        ops += [box([bx, 7, 30], [44, 2, 12], "wood_l"), box([bx + 2, 0, 31], [3, 7, 10], "steel"), box([bx + 39, 0, 31], [3, 7, 10], "steel"), box([bx, 9, 40], [44, 9, 2], "wood_l")]
    kiosk = [box([0, 0, 0], [40, 16, 24], "teal"), box([-1, 16, -1], [42, 2, 26], "quartz"), box([0, 44, 0], [40, 6, 24], "teal"), box([1, 18, 1], [2, 26, 2], "steel"), box([37, 18, 1], [2, 26, 2], "steel"),
             text("COFFEE", [8.5, 45, -0.8], "white", pixel=1, depth=0.7, mirror="x"), cyl([8, 18, 8], 2, 5, "white"), box([20, 18, 6], [10, 8, 8], "black")]
    ops.append(group(kiosk, move=[w // 2 + 70, 0, 50]))
    for i in range(5):
        px = w // 2 - 60 + i * 28
        tip = i in (1, 3)
        st = [cyl([0, 0, 0], 3, 1.5, "steel"), cyl([0, 1.5, 0], 0.9, 16, "steel"), sphere([0, 18, 0], 1.5, "steel")]
        ops.append(group(st, move=[px, 3 if tip else 0, 24], rotate=[0, 0, 84] if tip else None, pivot=[0, 0, 0]))
        if i < 4 and not tip and i != 2:
            ops.append(path([[px + 0.5, 16.5, 24.5], [px + 28.5, 16.5, 24.5]], r=0.8, mat="red", sag=3))
    for _ in range(14):
        ops.append(group([box([0, 0, 0], [5, 6, 2.5], "bag"), box([1, 6, 1], [3, 1.5, 0.6], "white")], move=[rng.uniform(20, w - 30), 0, rng.uniform(10, d - 20)], rotate=[rng.choice((0, 0, 85)), rng.randint(0, 179), 0]))
    ops.append(group([box([0, 6, 0], [12, 8, 8], "blue", hollow=1, open="top"), line([12.5, 12, 0.5], [16.5, 18, 0.5], 0.7, "steel"), line([12.5, 12, 7.5], [16.5, 18, 7.5], 0.7, "steel"),
                      cyl([2, 2, -0.5], 2, 1, "black", axis="z"), cyl([10, 2, -0.5], 2, 1, "black", axis="z"), cyl([2, 2, 7.5], 2, 1, "black", axis="z"), cyl([10, 2, 7.5], 2, 1, "black", axis="z")],
                     move=[w // 2 - 20, 4, 70], rotate=[82, 30, 0], pivot=[0, 0, 0]))
    # snow drifted in through the smashed bays and the doors
    ops.append(expr([0, 0, 0], [w, 26, d], "y < 22*exp(-z/22)*(0.35+noise(x/27,2))*(0.3+0.7*smoothstep(%d,%d,abs(x-%d)-40))+3*noise(x/9,z/9)*exp(-z/50)-1" % (160, 60, w // 2 - 120), "snow", op="keep"))
    detail([ox, G, oz], ops, materials=M, name="lobby")
    # a bag on its side dips under the floor, and a model replaces every block it touches: lay the tiles again
    fill([EX1 + 1, G - 1, Z1 + 1], [EX2 - 1, G - 1, Z1 + 8], "chisel:laboratory:6")
    # dead light panels in the lobby ceiling, one flickering survivor
    call("set_blocks", {"blocks": [{"x": x, "y": G + 10, "z": Z1 + 4, "block": "minecraft:sea_lantern" if x == 6 else "chisel:laboratory:9"} for x in range(-12, 13, 6)]})


def sign():
    """MEGAMALL in big letters over the entrance, lit in parts, two letters gone."""
    rng = random.Random(SEED + 98)
    px = 8
    name = "MEGAMALL"
    total = text_width(name, px)
    ox = -(total // 32) - 1
    start = (0 - ox) * B - total // 2 + 8
    ops = [box([start - 16, -6, 12], [total + 32, 56, 4], "gray")]
    for i, ch in enumerate(name):
        # facing north: the string is mirrored as a whole, so letter i sits at the mirrored slot
        slot = len(name) - 1 - i
        lx = start + slot * 4 * px
        mat = "neon" if i not in (2, 5) else "black"
        if i == 3:          # the second M has dropped and leans against the canopy edge
            ops.append(group([text(ch, [0, 0, 0], "gray", pixel=px, depth=5, mirror="x")], move=[lx + 6, -38, 2], rotate=[0, 0, -31], pivot=[12, 0, 0]))
            ops.append(box([lx + 2, 4, 11], [3, 3, 2], "steel"))
            ops.append(box([lx + 18, 30, 11], [3, 3, 2], "steel"))
            continue
        ops.append(text(ch, [lx, 0, 7], mat, pixel=px, depth=5, mirror="x"))
    ops.append(expr([start - 16, 50, 6], [total + 32, 10, 12], "y < 3+4*noise(x/11,z/5)", "snow"))
    for _ in range(40):
        ix = rng.randint(start - 14, start + total + 12) + 0.5
        ops.append(line([ix, -6, 9.5], [ix, -6 - rng.choice((4, 6, 9, 13, 18)), 9.5], 0.9, "icicle", r2=0.4))
    detail([ox, G + 12, EZ1 - 1], ops, materials=M, name="mall sign letters")
    # canopy lights under the entrance block and the canopy edge trim
    call("set_blocks", {"blocks": [{"x": x, "y": G + 9, "z": EZ1 + 2, "block": "minecraft:end_rod:0"} for x in (-11, 11)]})


def roof():
    """Snow on the roofs (layers), plant on top, icicles along the eaves."""
    rng = random.Random(SEED + 99)
    v = Vox(tile=64)
    for x in range(X1 + 1, X2):
        for z in range(Z1 + 1, Z2):
            inside_entry = EX1 < x < EX2 and z < Z1 + 9
            y = ETOP + 1 if inside_entry else TOP + 1
            n = 3 + int(3.5 * (fbm(x / 21.0, z / 21.0, 3, 77) * 0.5 + 0.5)) + (2 if z > Z2 - 4 or x < X1 + 4 else 0)
            v.set(x, y, z, "minecraft:snow_layer:%d" % (min(8, n) - 1))
    for x in range(EX1, EX2 + 1):
        for z in range(EZ1, Z1 + 1):
            v.set(x, ETOP + 1, z, "minecraft:snow_layer:%d" % rng.randint(2, 5))
    # rooftop units: grey boxes with fan tops
    for (ux, uz) in ((-60, 112), (-36, 118), (30, 110), (56, 117), (-10, 120), (12, 120)):
        for dx in range(4):
            for dz in range(3):
                v.set(ux + dx, TOP + 1, uz + dz, "chisel:factory:13")
                v.set(ux + dx, TOP + 2, uz + dz, "chisel:technical:4" if (dx + dz) % 2 == 0 else "chisel:factory:13")
                v.set(ux + dx, TOP + 3, uz + dz, "minecraft:snow_layer:%d" % rng.randint(1, 4))
    v.flush("mall roof", updates=False)
    # icicles along the north eave, in tiles
    for x0 in range(X1, X2 + 1, 32):
        nx = min(32, X2 + 1 - x0)
        ops = []
        for _ in range(nx * 2):
            ix = rng.randint(0, nx * B - 1) + 0.5
            if EX1 * 16 - 8 < x0 * 16 + ix < EX2 * 16 + 24:
                continue
            n = rng.choice((4, 6, 8, 11, 15, 20, 28))
            ops.append(line([ix, 32, 14.5], [ix, 32 - n, 14.5], 1.1 if n > 10 else 0.8, "icicle", r2=0.4))
        ops.append(expr([0, 32, 6], [nx * B, 8, 12], "y < 2+3*noise((x+%d)/9,z/4) && z > 4-2*noise((x+%d)/7,1)" % (x0 * 16, x0 * 16), "snow"))
        detail([x0, TOP - 1, Z1 - 1], ops, materials=M, name="eave", quiet=True)
    print("  roof done")


def roof_snow(x0, z0, nx, nz):
    """The roof's snow as bit boxes, as deep as the snow layers that roof() lays. Models standing on the roof start with it."""
    ops = []
    for i in range(nx):
        for k in range(nz):
            x, z = x0 + i, z0 + k
            n = 3 + int(3.5 * (fbm(x / 21.0, z / 21.0, 3, 77) * 0.5 + 0.5)) + (2 if z > Z2 - 4 or x < X1 + 4 else 0)
            ops.append(box([i * B, 0, k * B], [B, 2 * min(8, n), B], "snow"))
    return ops


def ground_bits(x0, z0, nx, nz):
    """The thin snow at the foot of the outer walls as bit boxes, for models that stand in it."""
    ops = []
    for i in range(nx):
        for k in range(nz):
            top, n = terrain.column(x0 + i, z0 + k)
            if top == G and n:
                ops.append(box([i * B, 0, k * B], [B, 2 * n, B], "snow"))
    return ops


def air_unit(rng):
    """Roof top air handling unit, 60 x 30 x 36 bits: louvres, two fans, snow."""
    return [box([2, 0, 3], [3, 4, 30], "steel"), box([55, 0, 3], [3, 4, 30], "steel"), box([0, 4, 0], [60, 26, 36], "lgray", round=1),
            box([-0.5, 9, 4], [1, 16, 28], "shutter"), box([8, 8, -0.5], [20, 18, 1], "shutter"), box([34, 10, -0.5], [18, 14, 1], "gray"),
            box([8, 8, 35.5], [44, 18, 1], "shutter"),
            cyl([16, 30, 18], 10, 2, "gray"), cyl([16, 30, 18], 8.5, 2.5, "black"), cyl([44, 30, 18], 10, 2, "gray"), cyl([44, 30, 18], 8.5, 2.5, "black"),
            expr([0, 30, 0], [60, 8, 36], "y < 2+3.5*noise(x/7,z/7)", "snow", op="keep")]


def vent():
    return [cyl([8, 0, 8], 2.2, 16, "lgray"), cyl([8, 15, 8], 5, 2.5, "gray"), sphere([8, 18, 8], [5, 2.5, 5], "snow")]


def roofworks():
    """What breaks the flat roof line in long shots: glazed ridges over the concourse on both wings, air handling units
    with a duct, vents, the stair hut with a dish, the mast with its red lamp."""
    rng = random.Random(SEED + 197)
    y0 = TOP + 1
    wings = ((-70, -23), (23, 70))
    v = Vox(tile=64)
    # a dark well under the glass. Not over the west gallery (x = -61..-23): concourse.py opens the slab there
    for (a, b) in ((-70, -62), wings[1]):
        for x in range(a, b + 1):
            for z in range(104, 109):
                v.set(x, TOP, z, "minecraft:concrete:15")
    # stair hut on the back of the roof
    for x in range(-24, -21):
        for z in range(122, 125):
            for y in range(y0, y0 + 4):
                v.set(x, y, z, "chisel:concrete_gray:7" if y == y0 + 3 else PANEL)
            v.set(x, y0 + 4, z, "minecraft:snow_layer:%d" % rng.randint(3, 6))
    v.flush("roof works", updates=False)
    S = "5+30*(1-abs(z-40)/40)"
    for wi, (a, b) in enumerate(wings):
        x = a
        while x <= b:
            n = min(16, b - x + 1)
            ln = n * B
            ops = [box([0, 0, 0], [ln, 5, 3], "gray"), box([0, 0, 77], [ln, 5, 3], "gray"),
                   {"type": "roof", "at": [0, 5, 0], "size": [ln, 30, 80], "style": "gable", "ridge": "x", "thickness": 2, "mat": "glass"},
                   box([0, 33, 39], [ln, 2.5, 2], "steel")]
            for k in range(0, ln, 32):
                ops.append({"type": "roof", "at": [k, 5, 0], "size": [2, 31, 80], "style": "gable", "ridge": "x", "thickness": 3, "mat": "steel"})
            if x == a:
                ops += [box([0, 0, 0], [3, 5, 80], "gray"), {"type": "prism", "points": [[0, 5], [80, 5], [40, 35]], "axis": "x", "from": 0, "depth": 2, "mat": "glass"}]
            if x + n > b:
                ops += [box([ln - 3, 0, 0], [3, 5, 80], "gray"), {"type": "prism", "points": [[0, 5], [80, 5], [40, 35]], "axis": "x", "from": ln - 2, "depth": 2, "mat": "glass"}]
            ops.append(expr([0, 0, 0], [ln, 46, 80], "y >= %s && y < %s+1.5+3.5*noise((x+%d)/9,z/9) && noise((x+%d)/21,z/15) > 0.36" % (S, S, x * 16, x * 16), "snow", op="keep"))
            if (x - a) // 16 == 1:                             # panes that gave way under the snow
                ops.append({"type": "expr", "op": "cut", "at": [70, 5, 6], "size": [70, 34, 34], "inside": "noise(x/6,z/6) > 0.52 && y > 2"})
            detail([x, y0, 104], ops, materials=M, name="skylight", quiet=True)
            x += n
    # air handling units; the western one feeds a duct that runs along the roof and turns down into it
    for (ux, uz, rot) in ((-50, 120, 0), (20, 115, 90), (41, 121, 0)):
        ops = roof_snow(ux - 1, uz - 1, 6, 5) + [group(air_unit(rng), move=[18, 4, 22], rotate=[0, rot, 0])]
        detail([ux - 1, y0, uz - 1], ops, materials=M, name="air unit", quiet=True)
    ops = roof_snow(-45, 121, 14, 2)
    ops += [box([0, 12, 8], [200, 12, 14], "alu"), box([200, 0, 8], [12, 24, 14], "alu"), expr([0, 24, 8], [212, 6, 14], "y < 1.5+2.5*noise(x/9,z/5)", "snow")]
    ops += [box([k, 0, 7], [2, 12, 16], "steel") for k in range(20, 200, 44)] + [box([k, 11.5, 7.5], [1, 13, 15], "steel") for k in range(40, 200, 40)]
    detail([-45, y0, 121], ops, materials=M, name="duct", quiet=True)
    for (vx, vz) in ((-64, 118), (-40, 112), (-30, 123), (-12, 114), (2, 123), (10, 113), (34, 118), (50, 112), (62, 123), (70, 114), (-70, 112), (26, 124)):
        detail([vx, y0, vz], roof_snow(vx, vz, 1, 1) + vent(), materials=M, name="vent", quiet=True)
    # the hut's door (north side), its lamp, the dish on its roof
    ops = roof_snow(-24, 121, 3, 1) + [box([18, 0, 14], [13, 31, 2], "gray"), box([17, 0, 13.5], [1.5, 33, 2.5], "steel"), box([30.5, 0, 13.5], [1.5, 33, 2.5], "steel"),
                                       box([17, 31, 13.5], [15, 1.5, 2.5], "steel"), box([27, 15, 13], [2, 2, 1], "steel"), box([22, 36, 13], [5, 3, 3], "lgray")]
    detail([-24, y0, 121], ops, materials=M, name="hut door", quiet=True)
    dish = [cyl([8, 0, 8], 1.2, 10, "steel"), {"type": "revolve", "base": [8, 12, 8], "axis": "x", "profile": [[0, 0], [5, 1], [8.5, 3.5]], "hollow": 1, "mat": "white"},
            line([8, 12, 8], [13, 12, 8], 0.7, "steel"), expr([0, 0, 0], [48, 6, 48], "y < 2+3*noise(x/8,z/8)", "snow", op="keep")]
    detail([-24, y0 + 4, 122], [group(dish, move=[14, 0, 14], rotate=[0, 35, 0], pivot=[8, 0, 8])], materials=M, name="dish", quiet=True)
    # mast: three legs in aviation red and white, rings and bracing, panel antennas, a dish, the red lamp
    H, c = 256, 24
    ops = roof_snow(65, 120, 3, 3) + [box([4, 0, 4], [40, 5, 40], "conc")]
    def leg(i, h):
        r, a = 14 - 11.0 * h / H, math.radians(90 + 120 * i)
        return [c + r * math.cos(a), h, c + r * math.sin(a)]
    for i in range(3):
        ops.append(line(leg(i, 5), leg(i, H), 1.1, "mast"))
        for h in range(5, H, 32):
            ops += [line(leg(i, h), leg((i + 1) % 3, h), 0.8, "mast"), line(leg(i, h), leg((i + 1) % 3, min(H, h + 32)), 0.8, "mast")]
        p = leg(i, 226)
        ops.append(box([p[0] + (p[0] - c) * 0.6 - 1, 214, p[2] + (p[2] - c) * 0.6 - 1.5], [2, 22, 3], "white"))
    ops += [cyl([c + 6, 150, c], 7, 2, "white", axis="x"), box([c - 2, H, c - 2], [4, 4, 4], "neon"), line([c, H + 4, c], [c, H + 22, c], 0.7, "steel")]
    detail([65, y0, 120], ops, materials=M, name="mast")
    print("  roof works done")


def exit_door(sign="EXIT"):
    """Steel fire door for a wall that looks towards +x (the wall is at x < 0): 26 wide, 38 high, with step, sign and lamp."""
    return [box([0, 0, 2], [10, 3, 28], "conc"), box([0, 3, 3], [1.5, 38, 26], "gray"), box([0, 3, 2], [2, 39, 1.5], "steel"), box([0, 3, 28.5], [2, 39, 1.5], "steel"),
            box([0, 41, 2], [2, 1.5, 28], "steel"), box([1.5, 20, 6], [1, 1.5, 20], "steel"), box([1.5, 3, 15.5], [0.6, 38, 1], "black"),
            box([0, 44, 7], [1, 7, 17], "green"), text(sign, [1, 45, 8], "white", facing="x", depth=1, mirror="z"),
            box([0, 53, 14], [3, 3, 4], "lgray"), box([3, 53.5, 14.5], [1, 2, 3], "black")]


def downpipe(h):
    return [box([1, 6, 6], [3, h - 6, 3], "gray"), box([1, 2, 6], [6, 4, 3], "gray")] + [box([0, y, 5.5], [1.5, 1.5, 4], "steel") for y in range(20, h, 48)] + \
           [expr([0, 0, 0], [14, 9, 16], "y < 7*exp(-len(x-6,z-7.5)/4)*(0.7+0.6*noise(x/3,z/3))", "icicle", op="keep"),
            line([6.5, 3, 7.5], [6.5, 0, 7.5], 0.9, "icicle")]


def louvre(w=40):
    return [box([0, 0, 0], [1.5, 22, w], "steel"), box([0.5, 2, 2], [1.5, 18, w - 4], "shutter")]


def cage_ladder(h):
    """Fixed ladder with safety hoops on a wall that looks towards +x; fits in one column of blocks."""
    o = [box([3, 0, 4], [1, h, 1], "steel"), box([3, 0, 11], [1, h, 1], "steel")]
    o += [box([3, y, 5], [1, 1, 6], "steel") for y in range(4, h, 5)]
    o += [box([0, y, z], [3, 1, 1], "steel") for y in range(20, h, 48) for z in (4, 11)]
    for y in range(44, h, 16):
        o.append({"type": "cylinder", "base": [8.5, y, 8], "r": 7, "h": 1, "hollow": 1, "mat": "steel"})
    o += [box([15, 44, 7.5], [1, h - 44, 1], "steel"), box([9.5, 44, 1], [1, h - 44, 1], "steel"), box([9.5, 44, 14], [1, h - 44, 1], "steel")]
    return o


def sides():
    """The east and the back wall: fire doors, a caged ladder to the roof, downpipes with ice at their feet, louvres, and
    what is left of a painted advertisement."""
    hw = (TOP + 2 - G) * B                                      # wall height in bits
    ex, sz = X2 + 1, Z2 + 1                                     # the column and the row the pieces stand in
    v = Vox(tile=64)
    for (x, z) in [(ex, z) for z in range(Z1, Z2 + 1)] + [(x, sz) for x in range(X1, X2 + 1)]:
        top, n = terrain.column(x, z)
        for y in range(G, TOP + 4):
            v.set(x, y, z, "minecraft:snow_layer:%d" % (n - 1) if y == top and n else "minecraft:air")
    v.flush("sides clear", updates=False)
    # east wall
    for z in (106, 118):
        detail([ex, G, z], ground_bits(ex, z, 1, 2) + exit_door(), materials=M, name="exit", quiet=True, edit=True)
    detail([ex, G, 123], ground_bits(ex, 123, 1, 1) + cage_ladder(hw + 14), materials=M, name="ladder", quiet=True, edit=True)
    for z in (102, 125):
        detail([ex, G, z], ground_bits(ex, z, 1, 1) + downpipe(hw - 8), materials=M, name="downpipe", quiet=True, edit=True)
    for z in (103, 111, 119):
        detail([ex, G + 8, z], louvre(), materials=M, name="louvre", quiet=True, edit=True)
    for row, s in enumerate(("EVERYTHING UNDER", "ONE ROOF")):
        w = text_width(s, 4)
        z0 = 103 + (16 * B - w) // 2 // B
        detail([ex, G + 6 - row * 2, z0], [text(s, [0, 4, 0], "paint", pixel=4, facing="x", depth=1, mirror="z")], materials=M, name="paint", quiet=True, edit=True)
    # back wall: the same pieces turned to look south

    def south(ops, w):
        return [group(ops, rotate=[0, 90, 0], pivot=[0, 0, 0], move=[w, 0, 0])]

    for x in (-50, 0, 50):
        detail([x, G, sz], ground_bits(x, sz, 2, 1) + south(exit_door(), 32), materials=M, name="exit", quiet=True, edit=True)
    for x in (-72, -24, 24, 72):
        detail([x, G, sz], ground_bits(x, sz, 1, 1) + south(downpipe(hw - 8), 16), materials=M, name="downpipe", quiet=True, edit=True)
    for x in (-62, -38, -12, 12, 36, 60):
        detail([x, G + 8, sz], south(louvre(), 40), materials=M, name="louvre", quiet=True, edit=True)
    print("  sides done")


PARTS = {"shell": shell, "front": front, "lobby": lobby, "sign": sign, "roof": roof, "roofworks": roofworks, "sides": sides}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
