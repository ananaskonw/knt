"""Stage 52: the portal hall at the end of the laboratory. A cavern cut from the rock, a balcony with the control desk,
a gantry leading into the ring, the ring itself with its field, emitters, the snow that pours out of it.

Run: python3 portal.py [part ...]     parts: carve floor balcony ring gantry emitters dressing effects (default: all)
"""
import math
import random
import sys

import cave
from cave_dress import hazmat_body
from common import SEED, Vox, call, detail, fill
from kit import box, cut, cyl, expr, group, line, path, sphere, text, text_width
from lab import M as LAB_M, Y

HX, HZ, R = 22.5, 121.5, 19.0          # hall axis and radius
FY = 44                                # feet level of the hall floor
RING = (22.5, 53.5, 124.5)             # centre of the ring, its axis is z
RIN, RT = 7.0, 1.4                     # clear radius and tube radius of the ring, blocks
DECK = Y - 1                           # block level of balcony and gantry decks (feet at Y)

cave.P["hall_a"] = (HX, 50.0, HZ, R)
cave.P["hall_b"] = (HX, 52.0, HZ, R)
HALL_SEGS = [("hall_a", "hall_b", R / 6.0, 1.25)]

M = dict(LAB_M)
M.update({
    "evoid": "chisel:energizedvoidstone:0",
    "veil": {"mix": [["minecraft:stained_glass:10", 3], ["minecraft:stained_glass:2", 2], ["minecraft:stained_glass:11", 1]], "scale": 4, "smooth": 4},
    "swirl": {"select": "if(len(x-168,y-168)<26,0,if(len(x-168,y-168)<64,1,2))", "of": ["minecraft:concrete:0", "minecraft:concrete:3", "minecraft:concrete:9"]},
    "rune": "chisel:antiblock:6",
    # glare in the arms of the vortex. Concrete, lit by the lanterns right behind it: sea lantern, antiblock and
    # stained glass all carry a frame in their texture, which shows as a grid along the block edges
    "plasma": {"select": "if(noise(x/10,y/10)>0.62,1,if(noise(x/23,y/23,3)>0.72,2,0))", "of": ["minecraft:concrete:0", "minecraft:concrete:3", "minecraft:concrete:9"]},
    "deck": "chisel:technical:13",
    "coil": "minecraft:concrete:1",
})


def in_hall(x, z, r=R):
    return math.hypot(x + 0.5 - HX, z + 0.5 - HZ) < r


def carve():
    cave.carve(HALL_SEGS, ladder=False, name="hall")
    # entry from the corridor: a short lined passage through the rock
    v = Vox()
    for x in range(19, 26):
        for z in range(98, 104):
            for y in range(Y - 1, Y + 6):
                edge = x in (19, 25) or y in (Y - 1, Y + 5)
                if in_hall(x, z, R - 1.2) and not (y == Y - 1):
                    continue
                v.set(x, y, z, ("chisel:tyrian:0" if y in (Y - 1, Y + 5) or y == Y else "chisel:laboratory:0") if edge else "minecraft:air")
    v.flush("hall entry")


def floor():
    # empty the middle of the hall first, so the parts built in it can be re-run
    v = Vox()
    for x in range(int(HX - 17), int(HX + 18)):
        for z in range(int(HZ - 17), int(HZ + 18)):
            for y in range(FY, 67):
                if in_hall(x, z, 16.3 if y < 61 else (12.5 if y < 64 else 8.0)):
                    v.set(x, y, z, "minecraft:air")
    v.flush("hall clear")
    v = Vox()
    for x in range(int(HX - R - 1), int(HX + R + 2)):
        for z in range(int(HZ - R - 1), int(HZ + R + 2)):
            if not in_hall(x, z, R + 0.9):
                continue
            d = math.hypot(x + 0.5 - RING[0], z + 0.5 - RING[2])
            b = "chisel:tyrian:8" if d < 10 else ("chisel:factory:6" if d < 11 else ("chisel:tyrian:7" if (x + z) % 7 == 0 else "chisel:laboratory:7"))
            v.set(x, FY - 1, z, b)
            v.set(x, FY - 2, z, "minecraft:stone")
            v.set(x, FY - 3, z, "minecraft:stone")
    # floor lights on a circle, half of them dead
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        v.set(int(HX + 15 * math.cos(a)), FY - 1, int(HZ + 15 * math.sin(a)), "minecraft:sea_lantern" if i != 2 else "chisel:laboratory:9")
    v.flush("hall floor", updates=True)


def balcony():
    """Deck across the north end at laboratory level, rail, two stairs down, the control desk."""
    v = Vox()
    for x in range(int(HX - R - 1), int(HX + R + 2)):
        for z in range(101, 109):
            if in_hall(x, z, R + 0.6):
                v.set(x, DECK, z, "chisel:factory:6" if z == 108 else "chisel:tyrian:7")
    for x in (12, 17, 28, 33):
        for y in range(FY, DECK):
            v.set(x, y, 108, "chisel:blocksteel:2")
    v.flush("balcony deck", updates=True)
    # rail along the front edge, open at the gantry and at the stairs
    ox, oz = 8, 108
    ops = []
    for x in range(9, 37):
        if 21 <= x <= 23 or 10 <= x <= 12 or 33 <= x <= 35 or not in_hall(x, 108, R - 0.3):
            continue
        lx = (x - ox) * 16
        ops += [box([lx + 7, 16, 13], [2, 17, 2], "plate"), box([lx, 31, 13], [16, 2, 2], "plate"), box([lx, 23, 13.5], [16, 1, 1], "plate"), box([lx, 16, 12], [16, 1.5, 4], "dsteel")]
    # stairs, sixteen half steps each, running south down to the floor
    for sx in (10, 33):
        lx = (sx - ox) * 16
        ops.append({"type": "stairs", "at": [lx, -112, 16], "size": [48, 128, 128], "dir": "-z", "steps": 16, "mat": "deck"})
        for side in (lx - 2, lx + 48):
            ops.append(line([side + 1, 34, 17], [side + 1, -94, 143], 1.1, "plate"))
            for k in range(0, 9):
                ops.append(box([side, 16 - k * 16, 16 + k * 16], [2, 18, 2], "plate"))
    detail([ox, Y - 1, oz], ops, materials=M, name="balcony rail")
    # control desk on the east wing looking at the ring, status tower, chairs
    bops = []
    con = [box([0, 0, 0], [72, 13, 12], "dsteel"), group([box([0, 0, 0], [72, 1.5, 12], "plate")], move=[0, 13, 0], rotate=[-14, 0, 0], pivot=[0, 0, 12])]
    for i in range(4):
        con += [box([3 + i * 17, 15, 9], [14, 10, 2], "black"), box([4 + i * 17, 16, 8.4], [12, 8, 0.6], ("static", "screen", "cyan", "black")[i])]
    for k in range(22):
        con.append(box([3 + k * 3, 14.2 + (k % 3) * 0.4, 2 + (k % 3) * 2.2], [1.8, 0.8, 1.8], ("led_r", "led_g", "led_y", "led_b", "lgray")[k % 5]))
    con += [box([30, 15.2, 2], [8, 1, 6], "hazard"), cyl([34, 16.2, 5], 2.2, 2, "led_r")]
    bops.append(group(con, move=[4, 16, 46], rotate=[0, 180, 0], pivot=[36, 0, 6]))
    bops.append(group([box([0, 0, 0], [8, 54, 8], "dsteel"), box([1, 40, -0.6], [6, 10, 0.6], "led_r"), box([1, 28, -0.6], [6, 10, 0.6], "led_y"), box([1, 16, -0.6], [6, 10, 0.6], "black"),
                       sphere([4, 57, 4], 3.5, "led_r")], move=[84, 16, 44]))
    for i, (cx0, tip) in enumerate(((20, False), (52, True))):
        ch = [cyl([0, 0, 0], 4, 1, "black"), cyl([0, 1, 0], 0.9, 6, "steel"), box([-4, 7, -4], [8, 2, 8], "gray"), box([-4, 9, 3], [8, 9, 1.5], "gray")]
        bops.append(group(ch, move=[cx0, 20 if tip else 16, 28], rotate=[84 if tip else 0, 30 * i, 0]))
    bops.append(text("GATE CONTROL", [14, 40, 62.4], "led_y", pixel=1, depth=0.6, mirror="x"))
    detail([26, Y - 1, 104], bops, materials=M, name="control desk")
    # work lights hung under the balcony edge and on the rail
    call("set_blocks", {"blocks": [{"x": x, "y": DECK - 1, "z": 109, "block": "minecraft:end_rod:0"} for x in (15, 30)]
                                   + [{"x": x, "y": Y + 2, "z": 108, "block": "minecraft:end_rod:1"} for x in (14, 31)]})


def ring():
    """The gate: a steel torus with clamps and lit channels on a cradle, and the field inside it."""
    ox, oy, oz = 12, FY - 1, 122
    cx, cy, cz = (RING[0] - ox) * 16, (RING[1] - oy) * 16, (RING[2] - oz) * 16          # 168, 168, 40
    rin, rt = RIN * 16, RT * 16
    rc = rin + rt
    ops = [
        {"type": "torus", "center": [cx, cy, cz], "axis": "z", "R": rc, "r": rt, "mat": "dsteel"},
        {"type": "torus", "center": [cx, cy, cz - rt + 2], "axis": "z", "R": rc, "r": 3, "mat": "rune"},
        {"type": "torus", "center": [cx, cy, cz + rt - 2], "axis": "z", "R": rc, "r": 3, "mat": "rune"},
        {"type": "torus", "center": [cx, cy, cz], "axis": "z", "R": rin + 1, "r": 3.5, "mat": "plate"},
    ]
    # twelve clamps round the ring, each with a lit slot
    clamp = [box([cx - 13, cy + rin - 4, cz - rt - 4], [26, 2 * rt + 12, 2 * rt + 8], "plate"), box([cx - 9, cy + rc + rt + 2, cz - rt - 5], [18, 5, 2 * rt + 10], "dsteel"),
             box([cx - 2, cy + rin + 4, cz - rt - 5], [4, 2 * rt - 4, 1.5], "rune"), box([cx - 2, cy + rin + 4, cz + rt + 3.5], [4, 2 * rt - 4, 1.5], "rune"),
             box([cx - 13, cy + rc - 4, cz - rt - 5], [3, 8, 2 * rt + 10], "hazard"), box([cx + 10, cy + rc - 4, cz - rt - 5], [3, 8, 2 * rt + 10], "hazard")]
    ops.append({"type": "group", "ops": clamp, "radial": {"count": 12, "center": [cx, cy, cz], "axis": "z", "angle": 360, "start": 15}})
    # cradle
    ops += [{"type": "prism", "points": [[cx - 96, 0], [cx + 96, 0], [cx + 70, 34], [cx - 70, 34]], "axis": "z", "from": cz - 30, "depth": 60, "mat": "dsteel"},
            {"type": "cylinder", "op": "cut", "base": [cx, cy, cz - 32], "axis": "z", "r": rc + rt - 3, "h": 64},
            box([cx - 100, 0, cz - 36], [200, 6, 72], "plate"), box([cx - 100, 6, cz - 36], [200, 2, 72], "hazard", hollow=3, open="y")]
    for sx in (-84, -60, 60, 84):
        ops += [cyl([cx + sx, 8, cz - 31], 5, 6, "steel", axis="z"), cyl([cx + sx, 8, cz + 25], 5, 6, "steel", axis="z")]
    # restore the torus over the cradle cut, then the field
    ops.append({"type": "torus", "center": [cx, cy, cz], "axis": "z", "R": rc, "r": rt, "mat": "dsteel", "clip": [cx - 100, 0, cz - 30, cx + 100, 40, cz + 30]})
    ops.append({"type": "cylinder", "base": [cx, cy, cz - 8], "axis": "z", "r": rin + 0.5, "h": 16, "mat": "evoid"})
    # the field: animated dark matter with a three-armed vortex cut through it, so the lanterns behind glare out of the arms
    spiral = "sin(3*atan2(y-%g,x-%g)+len(x-%g,y-%g)/11-5*noise(x/40,y/40))" % (rin, rin, rin, rin)
    edge = "(0.5-0.95*exp(-len(x-%g,y-%g)/30))" % (rin, rin)
    for (z0, zs, zp) in ((cz - 12, cz - 13.5, cz - 9), (cz + 8, cz + 12, cz + 8)):
        ops.append(expr([cx - rin, cy - rin, zp], [2 * rin, 2 * rin, 1], "len(x-%g,y-%g) < %g && %s >= %s" % (rin, rin, rin - 1, spiral, edge), "plasma"))
        ops.append(expr([cx - rin, cy - rin, z0], [2 * rin, 2 * rin, 4], "len(x-%g,y-%g) < %g && %s < %s" % (rin, rin, rin, spiral, edge), "evoid"))
        ops.append(expr([cx - rin, cy - rin, zs], [2 * rin, 2 * rin, 1.5], "len(x-%g,y-%g) < %g && abs(%s-%s) < 0.1-0.05*smoothstep(40,70,len(x-%g,y-%g))" % (rin, rin, rin - 2, spiral, edge, rin, rin), "swirl"))
    detail([ox, oy, oz], ops, materials=M, name="ring")
    # light: lanterns inside the field, well inside the rim
    lan = []
    for x in range(int(RING[0] - RIN), int(RING[0] + RIN) + 1):
        for y in range(int(RING[1] - RIN), int(RING[1] + RIN) + 1):
            if math.hypot(x + 0.5 - RING[0], y + 0.5 - RING[1]) < RIN - 1.3:
                lan.append({"x": x, "y": y, "z": int(RING[2]), "block": "minecraft:sea_lantern"})
    call("set_blocks", {"blocks": lan})


def gantry():
    """Walkway from the balcony straight into the ring."""
    v = Vox()
    for z in range(109, 124):
        for x in range(21, 24):
            v.set(x, DECK, z, "chisel:technical:13")
    for z in (112, 117, 122):
        for y in range(FY, DECK):
            v.set(21, y, z, "chisel:blocksteel:2")
            v.set(23, y, z, "chisel:blocksteel:2")
    v.flush("gantry deck", updates=True)
    ops = []
    ln = 15 * 16
    for side in (-2, 48):
        ops += [box([side, 15, 0], [2, 2, ln], "plate"), box([side + 0.5, 7, 0], [1, 1, ln], "plate")]
        for zz in range(0, ln, 32):
            ops.append(box([side, 0, zz], [2, 16, 2], "plate"))
    ops += [box([0, 0, 0], [3, 0.8, ln], "hazard"), box([45, 0, 0], [3, 0.8, ln], "hazard")]
    # frost and blown snow on the deck, thick at the ring end; icicles under it
    ops.append(expr([0, 0, 0], [48, 20, ln], "y < (1+15*smoothstep(60,%d,z))*(0.3+noise(x/9,z/9))-1" % ln, "frost"))
    rng = random.Random(SEED + 80)
    for _ in range(60):
        px, pz = rng.uniform(0, 48), rng.uniform(40, ln)
        n = rng.choice((4, 6, 9, 13, 18, 26))
        ops.append(line([int(px) + 0.5, -16, int(pz) + 0.5], [int(px) + 0.5, -16 - n, int(pz) + 0.5], 1.0, "icicle", r2=0.4))
    # two who did not make it back
    ops.append(group(hazmat_body(), move=[30, 1, 150], rotate=[0, 100, 0]))
    ops.append(expr([18, 0, 140], [24, 9, 40], "y < 5+3*noise(x/5,z/5)-0.012*len(x-12,z-20)*len(x-12,z-20)", "frost"))
    detail([21, Y, 109], ops, materials=M, name="gantry")


def emitter(tilt=None):
    ops = [box([-10, 0, -10], [20, 6, 20], "dsteel"), box([-8, 6, -8], [16, 3, 16], "hazard"), cyl([0, 9, 0], 5, 130, "plate"), cyl([0, 20, 0], 7, 6, "dsteel"),
           cyl([0, 110, 0], 7, 6, "dsteel"), cyl([0, 139, 0], 3, 14, "steel"), sphere([0, 158, 0], 7.5, "rune")]
    for i in range(9):
        ops.append({"type": "torus", "center": [0, 34 + i * 8, 0], "axis": "y", "R": 8.5, "r": 2.2, "mat": "coil"})
    for a in range(0, 360, 90):
        ops.append(line([9 * math.cos(math.radians(a)), 6, 9 * math.sin(math.radians(a))], [5 * math.cos(math.radians(a)), 30, 5 * math.sin(math.radians(a))], 1.2, "steel"))
    return group(ops, rotate=tilt, pivot=[0, 0, 0]) if tilt else group(ops)


def emitters():
    spots = [(-12.5, -3.0, None), (12.5, -3.0, None), (-10.5, 8.5, None), (10.5, 8.5, [0, 30, 74]), (-7.0, -12.5, [-6, 0, 4]), (7.0, -12.5, None)]
    for i, (dx, dz, tilt) in enumerate(spots):
        px, pz = RING[0] + dx, RING[2] + dz
        bx0, bz0 = int(math.floor(px)) - 5, int(math.floor(pz)) - 5
        ops = [group([emitter(tilt)], move=[(px - bx0) * 16, 0, (pz - bz0) * 16])]
        if not tilt or abs(tilt[2]) < 30:
            # cable from the tip to the ring, sagging
            tip = [(px - bx0) * 16, 158, (pz - bz0) * 16]
            a = math.atan2(-dz * 0.1, -dx)
            tx, ty, tz = RING[0] + dx / abs(dx) * (RIN + RT) * 0.82, RING[1] + 4.6 * (1 if i % 2 else 0.6), RING[2] + (0.9 if dz > 0 else -0.9)
            end = [(tx - bx0) * 16, (ty - FY) * 16, (tz - bz0) * 16]
            mid = [(tip[0] + end[0]) / 2, min(tip[1], end[1]) - 14, (tip[2] + end[2]) / 2]
            ops.append(path([tip, mid, end], r=1.3, mat="rubber", smooth=True))
        detail([bx0, FY, bz0], ops, materials=M, name="emitter %d" % i, quiet=True)
    print("  emitters done")


def dressing():
    """Snow pouring out of the ring over the cradle and the floor, ice on the ring, frozen debris, veins on the walls."""
    rng = random.Random(SEED + 81)
    ox, oz = 10, 106
    cx, cz = (RING[0] - ox) * 16, (RING[2] - oz) * 16
    ops = [expr([0, 0, 0], [(35 - ox) * 16, 46, cz + 40],
                "y < (44*exp(-max(0,%g-z)/52)+6*exp(-max(0,%g-z)/150))*exp(-(x-%g)*(x-%g)/9000)*(0.75+0.5*noise(x/23,z/23))+2*noise(x/7,z/7)-1.5" % (cz - 10, cz - 10, cx, cx), "frost", op="keep")]
    detail([ox, FY, oz], ops, materials=M, edit=True, name="snow fan")
    # icicles and rime on the ring
    rox, roy, roz = 12, FY - 1, 122
    rcx, rcy, rcz = (RING[0] - rox) * 16, (RING[1] - roy) * 16, (RING[2] - roz) * 16
    iops = []
    for _ in range(90):
        a = rng.uniform(0.1, 3.04)
        rr = (RIN + rng.choice((-0.05, 2 * RT + 0.05))) * 16
        if rr < RIN * 16:
            px, py = rcx + rr * math.cos(a), rcy + rr * math.sin(a)
        else:
            a = rng.uniform(3.4, 6.0)
            px, py = rcx + rr * math.cos(a), rcy + rr * math.sin(a)
        n = rng.choice((5, 8, 12, 17, 24, 34))
        pz = rcz + rng.uniform(-RT * 12, RT * 12)
        iops.append({"type": "line", "op": "keep", "from": [int(px) + 0.5, py, int(pz) + 0.5], "to": [int(px) + 0.5, py - n, int(pz) + 0.5], "r": 1.2 if n > 10 else 0.9, "r2": 0.4, "mat": "icicle"})
    iops.append({"type": "expr", "op": "keep", "at": [rcx - 160, rcy, rcz - 30], "size": [320, 170, 60],
                 "inside": "abs(len(x-160,y)-%g) < %g && len(len(x-160,y)-%g,z-30) > %g && len(len(x-160,y)-%g,z-30) < %g+3*noise(x/9,z/5) && noise(x/11,y/11) > 0.3"
                 % ((RIN + RT) * 16, RT * 16 + 5, (RIN + RT) * 16, RT * 16, (RIN + RT) * 16, RT * 16 + 1.5), "mat": "frost"})
    detail([rox, roy, roz], iops, materials=M, edit=True, name="ring ice")
    # crates and a toppled trolley by the stairs, another figure at the foot of the west stair
    d = []
    for (px, pz, s, ry) in ((13.0, 119.5, 14, 10), (14.2, 120.6, 10, 40), (31.5, 119.0, 12, -20), (30.0, 111.0, 16, 5)):
        d.append(group([box([0, 0, 0], [s, s - 3, s], "lgray"), box([0, s - 5, 0], [s, 1, s], "hazard"), box([2, 2, s], [s - 4, 4, 0.6], "white")], move=[(px - 8) * 16, 0, (pz - 108) * 16], rotate=[0, ry, 0]))
    d.append(group(hazmat_body(), move=[(11.5 - 8) * 16, 0, (118.6 - 108) * 16], rotate=[0, -60, 0]))
    d.append(group([box([0, 6, 0], [26, 1.5, 14], "plate"), box([0, 0, 0], [2, 16, 2], "steel"), box([24, 0, 0], [2, 16, 2], "steel"), box([0, 0, 12], [2, 6, 2], "steel"), box([24, 0, 12], [2, 6, 2], "steel"),
                    cyl([1, -1, 1], 1.6, 1.5, "black", axis="x"), cyl([25, -1, 13], 1.6, 1.5, "black", axis="x")], move=[(27.0 - 8) * 16, 6, (114.0 - 108) * 16], rotate=[0, 25, 80]))
    detail([8, FY, 108], d, materials=M, name="hall props")


def effects():
    """Command blocks under the floor keep particles running at the ring. Remove the redstone blocks next to them to stop it."""
    cmds = [
        "particle portal %g %g %g 3.2 3.2 0.25 0.7 26 force" % (RING[0], RING[1], RING[2] - 0.7),
        "particle snowshovel %g %g %g 2.6 1.6 0.5 0.07 5 force" % (RING[0], RING[1] - 3.5, RING[2] - 1.5),
        "particle endRod %g %g %g 3 3 0.1 0.015 1 force" % (RING[0], RING[1], RING[2] - 0.8),
    ]
    blocks = []
    for i, c in enumerate(cmds):
        x = 21 + i
        blocks.append({"x": x, "y": FY - 4, "z": 119, "block": "minecraft:repeating_command_block",
                       "nbt": "{Command:\"%s\",auto:0b,TrackOutput:0b}" % c})
    call("set_blocks", {"blocks": blocks})
    fill([21, FY - 4, 118], [23, FY - 4, 118], "minecraft:redstone_block", updates=True)
    print("  effects armed")


PARTS = {"carve": carve, "floor": floor, "balcony": balcony, "ring": ring, "gantry": gantry, "emitters": emitters, "dressing": dressing, "effects": effects}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
