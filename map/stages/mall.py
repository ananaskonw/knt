"""Stage 61: the megamall. A long closed shopping centre behind the parking lot: panel facade with a colour band, dark shop
windows, the entrance block with its sign and a stretch of lobby behind broken glass, snow on the roof.

Only the entrance lobby can be entered; the rest is a shell.
Run: python3 mall.py [part ...]     parts: shell front lobby sign roof (default: all)
"""
import math
import random
import sys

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


PARTS = {"shell": shell, "front": front, "lobby": lobby, "sign": sign, "roof": roof}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
