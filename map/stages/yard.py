"""Stage 62: the service yard west of the megamall. A court dug into the slope behind a concrete retaining wall, the
loading dock on the mall's west wall with a receiving bay behind its open door, a trailer and a box truck that never
left, the barrier and the guard's booth at the way in from the lot.

The court is listed in terrain.CUTS, so terrain.height() is the plowed level inside it.
Run after forest.py, parking_extra.py and mall.py: python3 yard.py [part ...]
parts: cut walls dock bay trucks props gate tracks (default: all). cut removes every bit model in the court, and dock clears
what stands under its canopy, so run the parts that follow them in this order.
"""
import math
import random
import sys

import forest
import mall
import parking
import station
import terrain
import vehicles
from common import G, SEED, YARD, Vox, call, detail, fbm
from kit import B, box, cut, cyl, expr, group, line, mats, text, text_width

X1, Z1, X2, Z2 = YARD
WX, WN, WS = X1 - 1, Z1 - 1, Z2 + 1          # lines of the retaining wall: west, north, south
GATE = (Z1, 100)                             # the way in from the lot: these rows of the east side stay open
ASPHALT, CONC, CONC_D = "chisel:basalt:7", "chisel:concrete_lightgray:7", "chisel:concrete_gray:7"

M = mats(vehicles.M, {
    "seep": {"mix": [["minecraft:packed_ice", 3], ["minecraft:ice", 2], ["minecraft:snow", 1]], "scale": 2, "smooth": 2},
    "conc_d": CONC_D, "teal": "minecraft:concrete:9", "plate": "chisel:tyrian:15", "dsteel": "chisel:tyrian:0",
    "shutter": {"stripes": ["lgray", "gray"], "axis": "y", "size": [3, 1]},
    "hazard_z": {"stripes": ["yellow", "black"], "axis": "z", "size": 4},
    "hazard_x": {"stripes": ["yellow", "black"], "axis": "x", "size": 4},
    "led_r": "chisel:antiblock:1", "led_g": "chisel:antiblock:2", "led_c": "chisel:antiblock:6", "plating": "chisel:factory:13",
    "frost": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 1]], "scale": 2},
    "crystal": {"mix": [["minecraft:stained_glass:3", 3], ["minecraft:stained_glass:9", 2], ["minecraft:sea_lantern", 2], ["minecraft:packed_ice", 1]], "scale": [2, 6, 2]},
    "crystal_core": "chisel:antiblock:6",
    "hazmat": "minecraft:concrete:4", "static": "chisel:laboratory:10",
})
DOCK_Z = 101                                 # first row of the dock; it runs to the south end of the court
DOORS = ((1, 106.5, True), (2, 113.5, False))   # number, centre z, open
BAY = (-75, 104, -68, 108)                   # inside of the receiving bay behind door 1
LIFT_DOOR = (105, 107)                       # rows of the freight lift door in the bay's back wall


def court(x, z):
    return X1 <= x <= X2 and Z1 <= z <= Z2


def depth(x, z):
    """Snow on the floor of the court in eighths of a block: the wind lanes of the lot carry on into it, and the lee of
    the west and south walls fills up. None under the platform, little under the canopy."""
    if z >= DOCK_Z and x >= X2 - 2:
        return 0
    d = parking.snow_depth(x, z)
    lee = 12.0 * math.exp(-(x - X1) / 2.4) * (0.5 + 0.7 * (fbm(z / 7.0, 1.7, 2, 71) * 0.5 + 0.5))
    lee += 10.0 * math.exp(-(Z2 - z) / 2.2) * (0.5 + 0.7 * (fbm(x / 6.0, 3.3, 2, 72) * 0.5 + 0.5))
    lee += 4.0 * math.exp(-(z - Z1) / 1.5)
    d = max(d, 0.6 * d + lee)
    if z >= DOCK_Z and x >= X2 - 4:
        d *= 0.35 if x == X2 - 3 else 0.7
    return int(min(22, d + 0.5))


def snow_column(v, x, z, eighths, y=G):
    while eighths >= 8:
        v.set(x, y, z, "minecraft:snow")
        y, eighths = y + 1, eighths - 8
    if eighths > 0:
        v.set(x, y, z, "minecraft:snow_layer:%d" % (eighths - 1))


def wall():
    """The retaining wall as {(x, z): y of its top block}: level over runs of four blocks, one block above the highest
    ground behind the run."""
    tops = {}

    def run(cells, ox, oz):
        for i in range(0, len(cells), 4):
            part = cells[i:i + 4]
            t = max(G + 1, max(terrain.ground(x + ox, z + oz, planted=True) for (x, z) in part))
            for c in part:
                tops[c] = max(tops.get(c, 0), t)

    run([(x, WN) for x in range(X2, WX - 1, -1)], 0, -1)       # north, from the gate westward
    run([(WX, z) for z in range(WN, WS + 1)], -1, 0)
    run([(x, WS) for x in range(WX, X2 + 1)], 0, 1)
    return tops


def cut_out():
    """Trees out, the court emptied up to twelve blocks above the floor (branches that reach in from trees outside
    stay), asphalt, the wall, the snow that has settled since."""
    forest.remove(lambda x, z: WX - 2 <= x <= X2 and WN - 2 <= z <= WS + 2, "yard: trees out", clear=(WX, G, WN, X2, G + 12, WS))
    tops = wall()
    v = Vox()
    for x in range(WX, X2 + 1):
        for z in range(WN, WS + 1):
            top, n = terrain.column(x, z, planted=True)
            for y in range(G, top + 2):
                v.set(x, y, z, "minecraft:air")
            if court(x, z):
                v.set(x, G - 1, z, ASPHALT)
                snow_column(v, x, z, depth(x, z))
    for (x, z), t in tops.items():
        for y in range(G - 1, t + 1):
            v.set(x, y, z, CONC_D if y in (G, t) else CONC)
        v.set(x, t + 1, z, "minecraft:snow_layer:%d" % (3 + int(3.99 * (fbm(x / 5.0, z / 5.0, 2, 73) * 0.5 + 0.5))))
    v.flush("yard cut")
    print("  wall tops: north %s  west %s  south %s" % (
        sorted({tops[(x, WN)] for x in range(WX, X2 + 1)}), sorted({tops[(WX, z)] for z in range(WN, WS + 1)}),
        sorted({tops[(x, WS)] for x in range(WX, X2 + 1)})))


def floor_snow(x0, z0, nx, nz):
    """The court's snow as bit boxes for a block rectangle, the same height as the snow layers around it. Every bit model
    that stands on the floor starts with this, because a model replaces the snow layers of the blocks it touches."""
    ops = []
    for i in range(nx):
        for k in range(nz):
            n = depth(x0 + i, z0 + k) if court(x0 + i, z0 + k) else 0
            if n:
                ops.append(box([i * B, 0, k * B], [B, 2 * n, B], "snow"))
    return ops


def runs(cells, tops):
    """Splits a line of wall cells into stretches with one top level, at most eight blocks long."""
    out, cur = [], []
    for c in cells:
        if cur and (tops[c] != tops[cur[0]] or len(cur) == 8):
            out.append(cur)
            cur = []
        cur.append(c)
    if cur:
        out.append(cur)
    return out


def icefall(h, w=48):
    """A frozen seep on a wall face that looks towards +x (the wall is at x < 0): a drain pipe near the top, the sheet
    of ice below it widening downwards, a mound at the foot. h = height of the pipe above the floor."""
    c = w / 2.0
    sheet = "x < (1.4+4.2*pow(1-y/%g,1.3))*exp(-pow((z-%g)/(5+15*(1-y/%g)),2))*(0.6+0.8*noise(z/3,y/6))" % (h, c, h)
    o = [expr([0, 0, 0], [8, h, w], sheet, "seep"),
         expr([0, 0, 0], [30, 14, w], "y < 12*exp(-pow((z-%g)/15,2))*exp(-x/10)*(0.7+0.6*noise(x/3,z/3))" % c, "seep", op="keep"),
         cyl([0, h, c], 2.2, 5, "steel", axis="x", hollow=1)]
    for dz, n in ((-1.5, 9), (0.5, 14), (1.5, 6)):
        o.append(line([4.5, h - 1, c + dz], [4.5, h - 1 - n, c + dz], 0.9, "icicle", r2=0.4))
    return o


def walls():
    """Bits on the retaining wall: buttress ribs where its top steps, the fence along the top, frozen seeps."""
    rng = random.Random(SEED + 620)
    tops = wall()
    west = [(WX, z) for z in range(WN, WS + 1)]
    south = [(x, WS) for x in range(WX + 1, X2 + 1)]
    north = [(x, WN) for x in range(X2, WX, -1)]
    # ribs: on the west wall they stand in the court's first column, on the south wall in its last row
    for z in range(Z1 + 3, Z2, 4):
        h = (max(tops[(WX, z)], tops[(WX, z + 1)]) - G + 1) * B
        ops = floor_snow(X1, z, 1, 2) + [box([0, 0, 11], [4, h, 10], "conc_d"),
                                         {"type": "wedge", "at": [4, 0, 11], "size": [9, min(h, 44), 10], "dir": "-x", "mat": "conc_d"}]
        detail([X1, G, z], ops, materials=M, name="rib", quiet=True)
    for x in range(X1 + 3, X2 - 3, 4):
        h = (max(tops[(x, WS)], tops[(x + 1, WS)]) - G + 1) * B
        ops = floor_snow(x, Z2, 2, 1) + [box([11, 0, 12], [10, h, 4], "conc_d"),
                                         {"type": "wedge", "at": [11, 0, 3], "size": [10, min(h, 44), 9], "dir": "+z", "mat": "conc_d"}]
        detail([x, G, Z2], ops, materials=M, name="rib", quiet=True)
    # fence on top, one model per level stretch; it stands in the snow that lies on the coping
    n = 0
    for line_cells, along in ((west, "z"), (south, "x"), (north, "x")):
        for part in runs(line_cells, tops):
            xs, zs = [c[0] for c in part], [c[1] for c in part]
            x0, z0, ln = min(xs), min(zs), len(part) * B
            lean = rng.choice((0, 0, 0, 0, 7, -9, 16))
            f = [box([0, 0, 7], [2, 34, 2], "steel"), box([ln - 2, 0, 7], [2, 34, 2], "steel"), box([0, 32, 7.5], [ln, 1.5, 1], "steel"),
                 box([0, 3, 7.5], [ln, 1, 1], "steel"), box([2, 4, 7.5], [ln - 4, 28, 1], "mesh"),
                 expr([0, 33, 6], [ln, 4, 4], "y < 1.2+2*noise(x/5,3)", "snow")]
            snow = expr([0, 0, 0], [ln, 12, 16], "y < 5+3.5*noise((x+%d)/9,z/9)" % (x0 * 16 + z0 * 7), "snow")
            ops = [snow, group(f, rotate=[lean, 0, 0], pivot=[0, 0, 8])]
            if along == "z":
                ops = [group(ops, rotate=[0, 90, 0], pivot=[0, 0, 0], move=[0, 0, ln])]
            detail([x0, tops[part[0]] + 1, z0], ops, materials=M, name="fence", quiet=True)
            n += 1
    # seeps: west wall (looks east) and south wall (looks north)
    for z in (106, 113):
        h = (tops[(WX, z)] - G) * B - 6
        detail([X1, G, z - 1], floor_snow(X1, z - 1, 2, 3) + icefall(h), materials=M, name="seep", quiet=True)
    for x in (-91, -86):
        h = (tops[(x, WS)] - G) * B - 6
        ops = floor_snow(x - 1, Z2 - 1, 3, 2) + [group(icefall(h), rotate=[0, 90, 0], pivot=[0, 0, 0], move=[0, 0, 32])]
        detail([x - 1, G, Z2 - 1], ops, materials=M, name="seep", quiet=True)
    print("  walls: %d fence stretches" % n)


def crate(label="BOREAS", w=26, h=18, d=18):
    """A plank crate with battens; stencil on the south face, hazard diamond on the top."""
    o = [box([0, 0, 0], [w, h, d], "wood_l")]
    for x in (0, w - 2):
        o += [box([x, 0, -0.5], [2, h, 1], "wood"), box([x, 0, d - 0.5], [2, h, 1], "wood")]
    o += [box([0, 0, -0.5], [w, 2, d + 1], "wood"), box([0, h - 2, -0.5], [w, 2, d + 1], "wood")]
    if label:
        o.append(text(label, [(w - text_width(label)) / 2.0, (h - 5) / 2.0, d - 1], "black", depth=1))
    o += [{"type": "cylinder", "base": [w / 2.0, h, d / 2.0], "r": 4.5, "h": 0.6, "sides": 4, "mat": "yellow"},
          box([w / 2.0 - 0.5, h, d / 2.0 - 2.5], [1, 1.2, 3], "black"), box([w / 2.0 - 0.5, h, d / 2.0 + 1.5], [1, 1.2, 1], "black")]
    return o


def pallet(w=20, d=16):
    o = [box([0, 3, 0], [w, 1, d], "wood_l")]
    for z in (0, d / 2.0 - 1, d - 2):
        o.append(box([0, 0, z], [w, 3, 2], "wood"))
    return o


def crystals(rng, n=6, size=1.0):
    """A cluster of six-sided ice crystals growing from the origin; the cores are full-bright."""
    o = []
    for _ in range(n):
        h, r = rng.uniform(8, 26) * size, rng.uniform(1.6, 3.2) * size
        c = [{"type": "cylinder", "base": [0, -2, 0], "r": r, "h": h, "sides": 6, "mat": "crystal"},
             {"type": "cone", "base": [0, h - 2, 0], "r": r, "h": r * 1.6, "sides": 6, "mat": "crystal"},
             {"type": "cylinder", "base": [0, -2, 0], "r": max(0.8, r - 1.2), "h": h, "sides": 6, "mat": "crystal_core"}]
        o.append(group(c, rotate=[rng.uniform(-40, 40), rng.uniform(0, 360), rng.uniform(-40, 40)], pivot=[0, 0, 0],
                       move=[rng.uniform(-5, 5) * size, 0, rng.uniform(-5, 5) * size]))
    return o


def dock():
    """The loading dock: platform along the mall wall with steps, door 1 shut and door 2 two thirds open, seals, bumpers
    and levellers, the canopy with its snow, the numbers above it, the staff door."""
    rng = random.Random(SEED + 621)
    x0, nz = X2 - 4, Z2 - DOCK_Z + 1         # model: five blocks of canopy and platform, then the wall block
    L = nz * B
    v = Vox()
    for z in range(DOCK_Z, Z2 + 1):
        for y in range(G, mall.TOP + 2):     # the mall wall as its shell stage leaves it, so the doors can be cut again
            v.set(X2 + 1, y, z, mall.wall_block(X2 + 1, y, z % 8 == 5))
        for x in range(x0 - 1, X2 + 1):      # everything under and of the canopy is rebuilt; no snow under the platform
            for y in range(G + 5 if x < x0 else G, G + 9):
                v.set(x, y, z, "minecraft:air")
    v.flush("dock clear")
    ops = floor_snow(x0, DOCK_Z, 2, nz)
    ops += [box([32, 0, 16], [48, 16, L - 16], "conc"), box([31, 12, 16], [1.5, 4, L - 16], "steel"), box([32, 15, 16], [4, 1, L - 16], "hazard_z"),
            {"type": "stairs", "at": [42, 0, 0], "size": [38, 16, 16], "dir": "+z", "steps": 3, "mat": "conc"},
            line([43, 0, 1.5], [43, 17, 1.5], 0.8, "steel"), line([43, 17, 1.5], [43, 33, 17.5], 0.8, "steel"), line([43, 16, 17.5], [43, 33, 17.5], 0.8, "steel")]
    for num, zc, is_open in DOORS:
        c = (zc - DOCK_Z) * B
        a = c - 24                           # the opening: 48 wide, 48 high, on the platform
        if is_open:
            ops += [cut([80, 16, a], [16, 48, 48]), box([86, 48, a], [2, 16, 48], "shutter"), box([85, 46, a], [4, 2.5, 48], "steel")]
        else:
            ops += [cut([80, 16, a], [10, 48, 48]), box([86, 16, a], [2, 48, 48], "shutter"), box([85, 16, a], [4, 2.5, 48], "steel")]
        ops += [box([83, 16, a - 2], [5, 50, 2], "steel"), box([83, 16, a + 48], [5, 50, 2], "steel"),
                box([77, 16, a - 6], [3, 54, 5], "rubber"), box([77, 16, a + 49], [3, 54, 5], "rubber"), box([77, 64, a - 6], [3, 6, 60], "rubber"),
                box([28, 5, a + 4], [4, 9, 6], "rubber"), box([28, 5, a + 38], [4, 9, 6], "rubber"),
                box([32, 16, a + 6], [26, 1, 36], "plate"), box([56, 16, a + 6], [2, 1, 36], "hazard_z"),
                box([79, 98, c - 9], [1, 21, 18], "yellow"), text(str(num), [78.4, 101, c - 4.5], "black", pixel=3, facing="x", depth=1)]
    # staff door between the two, a conduit along the wall, a dead lamp over door 1 (the live one over door 2 is an end rod)
    sd = (110 - DOCK_Z) * B + 1              # the staff door is the block at z = 110
    ops += [cut([80, 16, sd], [2, 31, 14]), box([81.5, 16, sd], [1.5, 31, 14], "gray"), box([81, 16, sd], [0.6, 5, 14], "steel"), box([80.5, 30, sd + 2], [1, 2.5, 2.5], "steel"),
            box([79.4, 50, sd + 1], [0.8, 7, 12], "white"), text("STAFF", [79, 51, sd + 2], "black", pixel=0.5, facing="x", depth=0.6),
            line([79.4, 74.5, 0], [79.4, 74.5, L], 0.6, "steel")]
    for num, zc, is_open in DOORS:           # a lamp over each door: the live one is an end rod, set below
        if not is_open:
            c = (zc - DOCK_Z) * B
            ops += [cyl([56, 68, c], 1.3, 12, "lgray"), box([54, 67, c - 2], [4, 1.5, 4], "gray")]
    # canopy: a steel deck that falls away from the wall, beams, tie rods, fascia in the mall's colour, snow, icicles
    deck = "3+x*0.05"
    ops += [expr([-2, 80, -4], [82, 12, L + 8], "y >= %s && y < 2+%s+step(2,mod(z,4))" % (deck, deck), "alu"),
            box([-3.5, 79, -4], [2, 9, L + 8], "teal"), box([-3.8, 82, -4], [1, 3, L + 8], "red")]
    for zb in range(6, L, 46):
        ops += [expr([0, 80, zb], [80, 8, 3], "y < 0.2+%s" % deck, "steel"), line([10, 85, zb + 1.5], [79.5, 124, zb + 1.5], 0.7, "steel")]
    ops.append(expr([-2, 80, -4], [82, 24, L + 8], "y >= %s && y < 3+%s+(2+7*smoothstep(0,60,x))*(0.55+0.7*noise(x/9,z/9))" % (deck, deck), "snow", op="keep"))
    for _ in range(nz * 2):
        iz = rng.randint(-3, L + 2) + 0.5
        n = rng.choice((3, 5, 7, 10, 14, 19))
        ops.append(line([-2.5, 80, iz], [-2.5, 80 - n, iz], 1.0 if n > 9 else 0.8, "icicle", r2=0.4))
    detail([x0, G, DOCK_Z], ops, materials=M, name="dock", edit=True)
    call("set_blocks", {"blocks": [{"x": X2 - 1, "y": G + 4, "z": int(zc), "block": "minecraft:end_rod:0"} for num, zc, is_open in DOORS if is_open]})


def bay():
    """The receiving bay behind the open door: racking, crates for downstairs, the freight lift at the back and what came
    up in it. It stays clear of the mall's north wall and the black backing of its shop windows (z = 101, 102)."""
    rng = random.Random(SEED + 622)
    bx1, bz1, bx2, bz2 = BAY
    v = Vox()
    for x in range(bx1, bx2 + 2):
        for z in range(bz1 - 1, bz2 + 2):
            shell = x == bx2 + 1 or z in (bz1 - 1, bz2 + 1)
            v.set(x, G, z, CONC_D)
            v.set(x, G + 5, z, "chisel:factory:13")
            for y in range(G + 1, G + 5):
                doorway = x == bx2 + 1 and LIFT_DOOR[0] <= z <= LIFT_DOOR[1] and y <= G + 3     # lift.py builds the shaft behind it
                v.set(x, y, z, (CONC_D if y == G + 1 else CONC) if shell and not doorway else "minecraft:air")
    v.flush("bay shell")
    nx, nz = (bx2 - bx1 + 1) * B, (bz2 - bz1 + 1) * B          # 128 x 80; the door is in the west wall at z = 16..64
    c = nz / 2.0
    ops = [box([0, 0, 13], [nx - 8, 1, 2], "yellow"), box([0, 0, nz - 15], [nx - 8, 1, 2], "yellow")]
    # freight lift in the back wall: hazard frame, two leaves forced apart wide enough to squeeze through, sign, beacon, keypad
    ops += [box([nx - 3, 0, c - 30], [3, 54, 60], "hazard_z"), box([nx - 2, 0, c - 24], [2, 48, 48], "dsteel"),
            box([nx - 3.5, 0, c - 24], [1.5, 48, 23.5], "plate"), box([nx - 3.5, 0, c + 0.5], [1.5, 48, 23.5], "plate"),
            box([nx - 4, 20, c - 22], [0.6, 2, 19], "hazard_z"), box([nx - 4, 20, c + 3], [0.6, 2, 19], "hazard_z"),
            {"type": "prism", "op": "cut", "points": [[c - 7, 0], [c + 7, 0], [c + 6, 31], [c, 45], [c - 6, 31]], "axis": "x", "from": nx - 4, "depth": 4},
            box([nx - 3.4, 56, c - 28], [0.8, 7, 56], "black"), text("BOREAS B3", [nx - 3.6, 57, c - 17.5], "yellow", facing="x", depth=0.6),
            box([nx - 5, 64, c - 2], [4, 4, 4], "led_r"), box([nx - 3.6, 22, nz - 8], [1, 7, 5], "black"), box([nx - 4, 27, nz - 7], [0.6, 1, 1], "led_r"),
            box([nx - 4, 23, nz - 7], [0.6, 3, 3], "lgray")]
    # what grew through the gap, and the frost it brought
    ops += [group(crystals(rng, 7, 0.9), move=[nx - 10, 0, c - 15]), group(crystals(rng, 4, 0.55), move=[nx - 22, 0, c - 12]),
            group(crystals(rng, 3, 0.45), move=[nx - 16, 0, c + 12]),
            expr([0, 0, 0], [nx, 3, nz], "y < 2.6*noise(x/9,z/9)-0.9+1.6*smoothstep(%d,%d,x)" % (nx - 70, nx), "frost", op="keep"),
            expr([nx - 4, 0, 4], [1, 50, nz - 8], "noise(y/6,z/6) > 0.55-0.3*smoothstep(30,0,y)", "frost", op="keep")]
    # racking on the north wall with crates on two levels, cartons on the south wall, a desk by the door
    rack = [box([x, 0, z], [2, 58, 2], "blue") for x in (10, 58, 106) for z in (0, 12)]
    rack += [box([10, y, z], [98, 2, 1.5], "orange") for y in (26, 54) for z in (0, 12.5)] + [box([12, 28, 1], [94, 1, 12], "wood_l")]
    ops += rack + [group(crate("BOREAS", 26, 18, 11), move=[14, 0, 1]), group(crate("BOREAS", 26, 18, 11), move=[62, 0, 1]),
                   group(crate("BOREAS", 26, 18, 11), move=[16, 29, 1]), group(crate("BOREAS", 22, 14, 11), move=[64, 29, 1]),
                   group(crate("", 20, 16, 11), move=[88, 29, 1])]
    for i in range(8):
        w, h, d = rng.choice((10, 12, 14)), rng.choice((8, 10, 12)), rng.choice((8, 10))
        ops.append(box([34 + (i % 4) * 16 + rng.uniform(-1, 1), (i // 4) * 12, nz - 1 - d], [w, h, d], "card"))
    ops += [box([4, 12, nz - 11], [20, 1.5, 10], "wood_d"), box([4, 0, nz - 11], [1.5, 12, 10], "steel"), box([22.5, 0, nz - 11], [1.5, 12, 10], "steel"),
            box([9, 13.5, nz - 9], [6, 0.6, 7], "white"), box([17, 13.5, nz - 9], [3, 5, 3], "gray")]
    # the last delivery: a pallet with a crate in the way, one more on its side and split open
    ops += [group(pallet(30, 20) + [group(crate(), move=[2, 4, 1])], move=[40, 0, c - 14]),
            group(crate("BOREAS", 24, 16, 16), move=[80, 0, c + 14], rotate=[0, 28, 90], pivot=[0, 0, 0]),
            group(crystals(rng, 4, 0.5), move=[88, 0, c + 8])]
    ops.append(cut([nx - 22, 1, c - 5], [22, 30, 10]))            # the way to the gap stays free of crystals and rime
    detail([bx1, G + 1, bz1], ops, materials=M, name="bay")


def place(ops, ln, wd, cx, cz, yaw, name, margin=2, drift=6.0, extra=None):
    """Puts a model (nose at x = 0, size ln x wd bits) with its centre on world x, z, turned yaw degrees clockwise from
    nose-west. The court's snow is rebuilt from bits under it and banked up on the west side; what already stands in the
    touched blocks is kept."""
    rad = math.radians(yaw)
    hx = (abs(math.cos(rad)) * ln + abs(math.sin(rad)) * wd) / 2.0
    hz = (abs(math.sin(rad)) * ln + abs(math.cos(rad)) * wd) / 2.0
    x1, z1 = int(math.floor(cx - hx / B)) - margin, int(math.floor(cz - hz / B)) - margin
    x2, z2 = int(math.floor(cx + hx / B)) + margin, int(math.floor(cz + hz / B)) + margin
    x1, z1, x2, z2 = max(x1, X1), max(z1, Z1), min(x2, X2), min(z2, Z2)
    nx, nz = x2 - x1 + 1, z2 - z1 + 1
    lx, lz = (cx - x1) * B, (cz - z1) * B
    snow = floor_snow(x1, z1, nx, nz)
    if drift:
        w, n1, n2 = lx - hx, lz - hz, lz + hz
        snow.append(expr([0, 0, 0], [nx * B, 16, nz * B], "y < %g*exp(-max(0,%g-x)/7)*step(x,%g)*smoothstep(%g,%g,z)*smoothstep(%g,%g,z)*(0.5+noise(z/7,3))"
                         % (drift * 1.6, w, w + 4, n1 - 8, n1 + 2, n2 + 8, n2 - 2), "snow", op="keep"))
    model = [group(ops, move=[lx - ln / 2.0, 0, lz - wd / 2.0], rotate=[0, yaw, 0], pivot=[ln / 2.0, 0, wd / 2.0])]
    detail([x1, G, z1], snow + model + (extra or []), materials=M, name=name, quiet=True, edit=True)


def trailer(rng):
    """Refrigerated semi-trailer standing on its landing gear, no tractor. Nose at x = 0, doors at x = ln."""
    ln, wd = 204, 40
    o = [box([0, 19, 2], [ln, 3, wd - 4], "black"), box([0, 22, 0], [ln, 46, wd], "white"), box([0, 22, -0.5], [ln, 5, wd + 1], "blue"),
         box([0, 66, 0], [ln, 2, wd], "lgray")]
    for x in range(12, ln - 4, 12):
        o += [box([x, 27, -0.5], [1, 39, 1], "lgray"), box([x, 27, wd - 0.5], [1, 39, 1], "lgray")]
    # refrigeration unit on the nose, landing gear, kingpin plate
    o += [box([-7, 34, 6], [7, 30, wd - 12], "lgray", round=1), box([-8, 40, 10], [1, 16, wd - 20], "black"), box([-8, 58, 10], [1, 3, 8], "blue"),
          box([44, 0, 6], [3, 19, 3], "steel"), box([44, 0, wd - 9], [3, 19, 3], "steel"), box([42, 0, 4], [7, 2, 7], "steel"), box([42, 0, wd - 11], [7, 2, 7], "steel"),
          line([45.5, 12.5, 8], [45.5, 12.5, wd - 8], 0.7, "steel"), box([10, 17, 10], [22, 2, wd - 20], "steel")]
    vehicles.wheels(o, (158, 178), wd, r=8, arch=False)
    o += [box([190, 6, 2], [1, 12, 9], "rubber"), box([190, 6, wd - 11], [1, 12, 9], "rubber"), box([ln - 2, 8, 2], [2, 3, wd - 4], "steel"),
          box([ln - 2, 11, 6], [2, 8, 2], "steel"), box([ln - 2, 11, wd - 8], [2, 8, 2], "steel"), box([ln - 1, 19, 2], [1, 3, 5], "red"), box([ln - 1, 19, wd - 7], [1, 3, 5], "red"),
          box([ln - 1, 23, wd / 2.0 - 0.5], [1, 43, 1], "gray")]
    for z in (8, 16, wd - 16, wd - 8):
        o.append(box([ln, 24, z], [1, 41, 1], "steel"))
    for z, kw in ((0, {"mirror": "x"}), (wd - 1, {})):
        o += [text("BOREAL", [56, 42, z], "blue", pixel=4, depth=1, **kw), text("COLD CHAIN LOGISTICS", [62, 33, z], "gray", depth=1, **kw)]
    c = wd / 2.0 + 2
    o.append(expr([-8, 68, -2], [ln + 10, 13, wd + 4], "y < 4.5+5*noise(x/13,z/13)-0.014*(z-%g)*(z-%g)" % (c, c), "snow", op="keep"))
    for _ in range(30):
        ix, n = rng.randint(2, ln - 3) + 0.5, rng.choice((3, 4, 6, 9))
        o.append(line([ix, 67, rng.choice((-0.5, wd + 0.5))], [ix, 67 - n, rng.choice((-0.5, wd + 0.5))], 0.8, "icicle", r2=0.4))
    return o, ln, wd


def box_truck(rng):
    """Unmarked grey box truck, driver's door and the rear open, two crates still inside. Nose at x = 0."""
    ln, wd = 118, 36
    o = [box([4, 8, 5], [ln - 6, 4, wd - 10], "black"), box([0, 10, 1], [24, 30, wd - 2], "gray", round=3),
         box([-0.5, 24, 4], [1.5, 12, wd - 8], "glassd"), box([1, 24, 4], [1, 12, wd - 8], "black"),
         box([6, 25, 0.5], [12, 10, 1.5], "glassd"), box([-1.5, 9, 1], [2.5, 4, wd - 2], "black"),
         box([-0.5, 14, 3], [1, 3, 5], "glow"), box([-0.5, 14, wd - 8], [1, 3, 5], "glow"),
         # the body: open at the back, dark inside, roller door run up under the roof
         box([26, 12, 0], [ln - 26, 46, wd], "lgray", hollow=1.5, open="x"), box([26, 12, 0], [1.5, 46, wd], "lgray"), box([27.5, 13.5, 1.5], [ln - 29, 1, wd - 3], "gray"),
         box([ln - 14, 54, 1.5], [14, 2, wd - 3], "shutter"), box([ln - 1.5, 12, 0], [1.5, 2, wd], "steel"), box([ln, 8, 4], [3, 2, wd - 8], "steel"),
         group(crate("BOREAS", 22, 16, 16), move=[ln - 44, 14.5, 4]), group(crate("BOREAS", 22, 16, 16), move=[ln - 30, 14.5, 19], rotate=[0, 12, 0]),
         # hazard plate and number on both sides
         box([52, 30, -0.5], [19, 9, 1], "orange"), text("1977", [54, 32, -0.5], "black", depth=1, mirror="x"),
         box([52, 30, wd - 0.5], [19, 9, 1], "orange"), text("1977", [54, 32, wd - 0.5], "black", depth=1),
         # driver's door (south side when the nose points west) swung open, the seat behind it
         cut([5, 12, wd - 3], [13, 23, 3]), box([6, 12, wd - 12], [10, 9, 9], "seat"), box([14, 12, wd - 12], [2, 17, 9], "seat"),
         group([box([0, 0, 0], [13, 23, 1.5], "gray"), box([2, 13, -0.3], [9, 8, 2], "glassd")], move=[5, 12, wd - 1.5], rotate=[0, 68, 0], pivot=[0, 0, 0])]
    vehicles.wheels(o, (15, 92), wd, r=7.5)
    o += [expr([26, 58, 0], [ln - 26, 9, wd], "y < 2.5+4*noise(x/11,z/11)-0.012*(z-18)*(z-18)", "snow", op="keep"),
          expr([0, 40, 1], [24, 6, wd - 2], "y < 1.5+2.5*noise(x/5,z/5)", "snow", op="keep")]
    return o, ln, wd


def trucks():
    rng = random.Random(SEED + 623)
    ops, ln, wd = trailer(rng)
    place(ops, ln, wd, X2 - 2.25 - ln / 32.0, [d[1] for d in DOORS if not d[2]][0], 0, "trailer", drift=9)
    # the box truck stopped on its way out, short of the barrier; a crate lies where it slid off the tail
    ops, ln, wd = box_truck(rng)
    place(ops, ln, wd, -87.3, 99.6, 138, "box truck", drift=5,
          extra=[group(crate("BOREAS", 22, 16, 16), move=[26, 3, 96], rotate=[14, 40, 0], pivot=[0, 0, 0])])


def dumpster(col, lid_open):
    """A wheeled skip, 36 x 22 x 22 bits; its lid is hinged along the far (z = 22) side."""
    o = [box([0, 4, 0], [36, 17, 22], col, hollow=1.5, open="top"), box([-1, 19, -1], [38, 2, 24], col), box([4, 9, -0.6], [28, 6, 0.8], "white")]
    for x in (2, 31):
        for z in (2, 17):
            o.append(cyl([x + 1.5, 2, z + 1.5], 2, 2.5, "rubber", axis="z"))
    lid = [box([-1, 0, -24], [38, 1.5, 24], "black")]
    if lid_open:
        o += [group(lid, move=[0, 21, 23], rotate=[100, 0, 0], pivot=[0, 0, 0]),
              expr([1.5, 12, 1.5], [33, 12, 19], "y < 5+4*noise(x/5,z/5)", {"mix": ["black", "black", "card", "lgray", "blue"], "scale": [5, 4, 5]})]
    else:
        o += [group(lid, move=[0, 21, 23]), expr([-1, 22.5, -1], [38, 8, 24], "y < 2.5+3*noise(x/7,z/7)", "snow")]
    return o


def cone(tipped=False):
    c = [box([-3, 0, -3], [6, 1, 6], "orange"), {"type": "cone", "base": [0, 1, 0], "r": 2.2, "h": 9, "mat": "orange"}, cyl([0, 4, 0], 1.6, 1.5, "white")]
    return group(c, rotate=[0, 0, 86], pivot=[0, 0, 0], move=[0, 2, 0]) if tipped else group(c)


def props():
    """What stands about in the court: skips under the south wall, pallets, gas bottles, a grit bin, cones, a drum."""
    rng = random.Random(SEED + 624)
    # skips against the south wall, half snowed in
    x0, z0 = -91, Z2 - 2
    ops = floor_snow(x0, z0, 7, 3)
    ops += [group(dumpster("green", False), move=[6, 0, 22]), group(dumpster("blue", True), move=[50, 0, 20], rotate=[0, -7, 0]),
            box([92, 0, 30], [10, 9, 8], "card"), box([96, 9, 31], [8, 7, 7], "card"), group([box([0, 0, 0], [14, 11, 9], "card")], move=[88, 0, 14], rotate=[0, 30, 0])]
    ops.append(expr([0, 0, 0], [7 * B, 30, 3 * B], "y < 30*smoothstep(26,48,z)*(0.5+0.5*noise(x/9,z/9))+2*%d-22" % 6, "snow", op="keep"))
    detail([x0, G, z0], ops, materials=M, name="skips", edit=True)
    # pallets stacked by the steps, gas bottles in a cage on the north wall, the yellow grit bin, cones, a drum
    x0, z0 = -84, Z1
    ops = floor_snow(x0, z0, 4, 3)
    cage = [box([0, 0, 0], [30, 30, 14], "mesh", hollow=1, open="z"), box([0, 0, 0], [30, 30, 14], "steel", hollow=1, open="top"),
            box([0, 0, 0], [30, 1.5, 14], "steel"), box([0, 30, 0], [30, 1.5, 14], "steel")]
    for i, col in enumerate(("red", "red", "lgray", "blue", "lgray")):
        cage += [cyl([4 + i * 5.5, 1.5, 6], 2.3, 20, col), cyl([4 + i * 5.5, 21.5, 6], 1, 3, "steel")]
    ops += [group(cage, move=[4, 0, 1]), box([42, 0, 2], [16, 11, 11], "yellow", round=1), box([41, 11, 1], [18, 2.5, 13], "yellow", round=1),
            text("GRIT", [43, 4, 12], "black", depth=1)]
    detail([x0, G, z0], ops, materials=M, name="cage and grit", edit=True)
    x0, z0 = -83, DOCK_Z - 1
    ops = floor_snow(x0, z0, 3, 4)
    for i in range(6):
        ops.append(group(pallet(), move=[4 + rng.uniform(-1, 1), i * 4, 20 + rng.uniform(-1, 1)], rotate=[0, rng.uniform(-6, 6), 0]))
    ops += [group(pallet(), move=[8, 0, 44], rotate=[62, 0, 0], pivot=[0, 0, 16]),
            group([cyl([0, 0, 0], 4.5, 14, "blue"), cyl([0, 13.4, 0], 4.5, 0.6, "gray"), cyl([0, 4, 0], 4.7, 1, "gray"), cyl([0, 9, 0], 4.7, 1, "gray")], move=[38, 0, 8]),
            group([cone()], move=[30, 0, 30]), group([cone(True)], move=[40, 0, 50])]
    detail([x0, G, z0], ops, materials=M, name="pallets", edit=True)


def gate():
    """The way in from the lot: barrier down across it, the guard's booth, the sign."""
    # booth against the north wall: 3 x 3 blocks, windows to the east and south, door in the south side standing open
    x0, z0 = X2 - 5, Z1
    w = 44
    booth = [box([0, 0, 0], [w, 40, w], "white", hollow=1.5), box([0, 0, 0], [w, 9, w], "lgray", hollow=1.5), box([0, 0, 0], [w, 1, w], "gray"),
             cut([w - 1.5, 16, 5], [1.5, 16, w - 10]), box([w - 1, 16, 5], [1, 16, w - 10], "glass"),
             cut([5, 16, w - 1.5], [16, 16, 1.5]), box([5, 16, w - 1], [16, 16, 1], "glass"),
             cut([26, 1, w - 1.5], [13, 31, 1.5]),
             group([box([0, 0, 0], [13, 31, 1.5], "lgray"), box([2, 15, -0.2], [9, 12, 1.9], "glass")], move=[26, 1, w - 1.5], rotate=[0, -70, 0], pivot=[0, 0, 0]),
             box([-2, 40, -2], [w + 4, 2.5, w + 4], "gray"),
             # inside: desk under the east window, monitor, mug, chair, heater
             box([w - 13, 13, 4], [11, 1.5, w - 12], "wood_d"), box([w - 9, 14.5, 12], [1.5, 8, 10], "black"), box([w - 9.6, 15.5, 13], [0.6, 6, 8], "static"),
             cyl([w - 6, 14.5, 28], 1.2, 2.5, "red"), box([w - 24, 0, 14], [7, 8, 7], "black"), box([w - 24, 8, 14], [1.5, 9, 7], "black"),
             box([3, 2, 3], [4, 10, 12], "lgray"), box([2.6, 4, 4], [0.6, 6, 10], "orange"),
             text("SECURITY", [6, 34, w], "black", depth=1), box([4, 33, w - 0.5], [35, 7, 1], "yellow"),
             expr([-2, 42.5, -2], [w + 4, 9, w + 4], "y < 3+4*noise(x/8,z/8)", "snow")]
    ops = floor_snow(x0, z0, 3, 3) + [group(booth, move=[2, 0, 0])]
    detail([x0, G, z0], ops, materials=M, name="booth", edit=True)
    # barrier: cabinet on the north side, the arm down across the opening, a stop disc in the middle
    x0, z0 = X2, GATE[0]
    n = (GATE[1] - GATE[0] + 1) * B
    arm = {"stripes": ["red", "white"], "axis": "z", "size": 8}
    ops = floor_snow(x0, z0, 1, GATE[1] - GATE[0] + 1)
    ops += [box([4, 0, 2], [8, 20, 8], "orange", round=1), box([5, 20, 3], [6, 1.5, 6], "gray"), box([6.5, 15, 8], [3, 3, n - 12], arm),
            box([6, 14, n - 5], [4, 5, 1.5], "steel"), box([7, 0, n - 4.5], [2, 15, 2], "steel"),
            cyl([6, 16.5, n / 2.0], 4.5, 1, "red", axis="x"), box([5.6, 16, n / 2.0 - 3], [0.6, 1.2, 6], "white"),
            expr([6, 18, 10], [4, 3, n - 14], "y < 1+1.6*noise(z/5,2)", "snow"), expr([4, 21.5, 2], [8, 4, 8], "y < 1.5+2*noise(x/3,z/3)", "snow")]
    detail([x0, G, z0], ops, materials=M, name="barrier", edit=True)
    # sign on two posts in front of the north wall, facing the court
    x0, z0 = -89, Z1
    sign = [box([3, 0, 5], [1.5, 30, 1.5], "steel"), box([53, 0, 5], [1.5, 30, 1.5], "steel"), box([0, 16, 6.5], [58, 17, 1], "blue"),
            text("DELIVERIES", [9, 25, 7.5], "white", depth=1), text("REPORT TO SECURITY", [4, 18, 7.5], "white", pixel=0.75, depth=1)]
    detail([x0, G, z0], floor_snow(x0, z0, 4, 1) + sign, materials=M, name="sign", edit=True)


def tracks():
    """What the last minutes left in the snow: the box truck's ruts from door 1, the driver's steps to the booth and
    somebody's from the booth to the dock steps. Only snow is cut, whatever else stands in the way stays whole."""
    x0, z0, nx, nz = X1 + 4, Z1 + 1, 15, 14

    def L(p):
        return ((p[0] - x0) * B, (p[1] - z0) * B)

    ops = [dict(o, op="keep") for o in floor_snow(x0, z0, nx, nz)]
    n_snow = len(ops)
    axle = [(-80.6, 106.5), (-84.0, 106.4), (-87.4, 105.2), (-89.2, 103.4), (-89.1, 101.9)]
    for side in (-0.95, 0.95):
        pts = []
        for i, (x, z) in enumerate(axle):
            (ax, az), (bx, bz) = axle[max(0, i - 1)], axle[min(len(axle) - 1, i + 1)]
            d = math.hypot(bx - ax, bz - az)
            pts.append(L((x - side * (bz - az) / d, z + side * (bx - ax) / d)))
        ops.append({"type": "path", "op": "cut", "points": [[px, 2.5, pz] for (px, pz) in pts], "r": 2.6, "smooth": True})
    walks = [[(-85.7, 96.3), (-83.6, 96.9), (-81.6, 97.0), (-80.1, 96.4)], [(-79.7, 96.5), (-79.3, 98.4), (-78.4, 99.9), (-77.5, 100.8)]]
    for i, w in enumerate(walks):
        ops += station.prints([L(p) for p in w], stride=9, seed=40 + i)
    for o in ops[n_snow:]:
        o["only"] = "snow"
    detail([x0, G, z0], ops, materials=M, name="tracks", edit=True)


PARTS = {"cut": cut_out, "walls": walls, "dock": dock, "bay": bay, "trucks": trucks, "props": props, "gate": gate, "tracks": tracks}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
