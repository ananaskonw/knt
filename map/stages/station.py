"""Stage 30: gas station forecourt. Lot surface and snow, canopy with pump islands, pumps, price pylon, yard props.

Run: python3 station.py [part ...]     parts: lot canopy pylon props tracks (default: all)
The store building is store.py, its inside interior.py.
"""
import math
import random
import sys

from common import G, GAS_LOT, SEED, STORE, call, clear, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

LX, LZ = GAS_LOT[0], GAS_LOT[1]                  # lot origin block
CAN = (-14, -29, 14, -13)                         # canopy roof, blocks
CX, CZ = CAN[0] - 1, CAN[1] - 1                   # canopy model origin block
ISLAND_Z = (-23.5, -17.5)                         # island centre lines
ISLAND_X = (-7.5, 7.5)
ROOF_Y = 76                                       # underside of the canopy deck, bits above the ground


def bx(x):
    """World x (blocks, may be fractional) to canopy model bits."""
    return int(round((x - CX) * B))


def bz(z):
    return int(round((z - CZ) * B))


# ---------------------------------------------------------------- lot surface
def lot():
    x1, z1, x2, z2 = GAS_LOT
    clear([x1, G, z1], [x2, G + 14, z2])
    fill([x1, G - 1, z1], [x2, G - 1, z2], "chisel:basalt:7")
    fill([CAN[0] - 1, G - 1, CAN[1] - 1], [CAN[2] + 1, G - 1, CAN[3] + 1], "chisel:concrete_lightgray:7")   # concrete pad under the canopy
    # snow sheet over the whole lot, thin under the canopy, piled against the store's windward walls
    w, d = (x2 - x1 + 1) * B, (z2 - z1 + 1) * B
    cx1, cx2 = (CAN[0] - LX) * B, (CAN[2] + 1 - LX) * B
    cz1, cz2 = (CAN[1] - LZ) * B, (CAN[3] + 1 - LZ) * B
    sx1, sx2 = (STORE[0] - LX) * B, (STORE[2] + 1 - LX) * B
    sz1, sz2 = (STORE[1] - LZ) * B, (STORE[3] + 1 - LZ) * B
    inside_can = "min((gx-%d)*0.45,%d-gx,(gz-%d)*0.7,%d-gz)" % (cx1, cx2, cz1, cz2)
    store_d = "len(max(%d-gx,0,gx-%d),max(%d-gz,0,gz-%d))" % (sx1, sx2, sz1, sz2)
    door_x = (1.5 - LX) * B
    # no drift against the front of the store, and a trodden path from the forecourt to the door
    front = "(1-smoothstep(%d,%d,gz))" % (sz2 - 30, sz2 + 4)
    path_ = "(1-0.8*exp(-(gx-%g)*(gx-%g)/1800)*smoothstep(%d,%d,gz)*(1-smoothstep(%d,%d,gz)))" % (door_x, door_x, sz2 - 6, sz2 + 16, sz2 + 100, sz2 + 140)
    depth = ("(9+3.5*noise(gx/130,gz/130)+1.5*noise(gx/37,gz/37+7))*(1-smoothstep(-10,60,%s))*%s"
             "+13*exp(-%s/22)*(0.5+noise(gx/31,gz/31+3))*%s"
             "+1.6*step(0.62,noise(gx/40,gz/9+11))*smoothstep(60,20,%s)" % (inside_can, path_, store_d, front, inside_can))
    step_x = 23 * B
    for ox in range(0, w, step_x):
        sw = min(step_x, w - ox)
        ops = [expr([0, 0, 0], [sw, 30, d], "y < " + depth.replace("gx", "(x+%d)" % ox).replace("gz", "z"), "snow")]
        detail([x1 + ox // B, G, z1], ops, materials=mats(), name="lot snow %d" % ox)


# ---------------------------------------------------------------- pump
def pump(number, toppled=False, hose_down=False, dead_screen=True):
    """A fuel dispenser centred on x, z = 0, standing on y = 0. 14 x 30 x 10 bits. Both long faces are alike."""
    screen = "black"
    ops = [
        box([-7, 0, -5], [14, 2, 10], "gray"),
        box([-7, 2, -5], [14, 12, 10], "white"),
        box([-7, 10, -5], [14, 2, 10], "blue"),
        box([-7, 5, -5], [14, 1, 10], "orange"),
        box([-6, 14, -4], [12, 6, 8], "gray"),
        box([-7, 14, -5], [2, 6, 10], "white"),
        box([5, 14, -5], [2, 6, 10], "white"),
        box([-7, 20, -5], [14, 9, 10], "white"),
        box([-7, 29, -5], [14, 1, 10], "blue"),
        box([-8, 28, -6], [16, 1, 12], "steel"),
        # display and keypad on the south face, mirrored to the north face below
        box([-5, 22, 4], [10, 5, 1], screen),
        box([-4, 24, 5], [3, 2, 0.6], "green" if not dead_screen else "gray"),
        box([1, 23, 5], [3, 1, 0.6], "lgray"),
        box([-5, 15, 4], [3, 4, 1], "black"),          # nozzle holsters
        box([2, 15, 4], [3, 4, 1], "black"),
        box([-1, 16, 4], [2, 2, 1], "lgray"),          # card reader
        box([-5, 6, 5], [10, 3, 0.6], "lgray"),        # label plate
        # number flag
        box([-3, 30, -1], [6, 7, 2], "white"),
        box([-3, 36, -1], [6, 1, 2], "blue"),
    ]
    ops.append(text(str(number), [-1.5, 31, 1], "black", pixel=1, facing="z", depth=0.6))
    if hose_down:
        ops.append(path([[-3.5, 17.5, 5.5], [-6.5, 8, 7.5], [-9.5, 0.8, 12.5], [-18.5, 0.8, 16.5], [-27.5, 0.8, 13.5]], r=0.8, mat="rubber", smooth=True))
        ops.append(box([-31, 0, 12], [4, 2, 3], "green"))
    else:
        ops.append(path([[-3.5, 17.5, 5.5], [-6.5, 9, 6.5], [-4.5, 4.5, 6.5], [-1.5, 8, 6.5], [-3.5, 15.5, 5.5]], r=0.8, mat="rubber", smooth=True))
        ops.append(box([-5, 16, 5], [3, 3, 2], "green"))
    ops.append(path([[3.5, 17.5, 5.5], [6.5, 9, 6.5], [4.5, 4.5, 6.5], [1.5, 8, 6.5], [3.5, 15.5, 5.5]], r=0.8, mat="rubber", smooth=True))
    ops.append(box([2, 16, 5], [3, 3, 2], "black"))
    g = {"type": "group", "ops": ops, "symmetry": {"z": 0}}
    if toppled:
        return group([g], rotate=[82, 0, 0], pivot=[0, 0, 5])
    return g


# ---------------------------------------------------------------- canopy with islands
def canopy():
    rng = random.Random(SEED + 30)
    x1, z1, x2, z2 = CAN
    clear([x1 - 1, G, z1 - 1], [x2 + 1, G + 8, z2 + 1])
    X1, X2, Z1, Z2 = bx(x1), bx(x2 + 1), bz(z1), bz(z2 + 1)
    W, D = X2 - X1, Z2 - Z1
    ops = []
    # deck, fascia band, trim
    ops.append(box([X1, ROOF_Y, Z1], [W, 20, D], "white"))
    ops.append(box([X1 - 2, ROOF_Y - 2, Z1 - 2], [W + 4, 24, D + 4], "blue", hollow=3, open="y"))
    ops.append(box([X1 - 3, ROOF_Y - 2, Z1 - 3], [W + 6, 3, D + 6], "orange", hollow=1, open="y"))
    ops.append(box([X1 - 3, ROOF_Y + 20, Z1 - 3], [W + 6, 2, D + 6], "steel", hollow=4, open="y"))
    # ceiling panel seams
    for i in range(1, 8):
        ops.append(box([X1 + i * W // 8, ROOF_Y, Z1 + 2], [1, 1, D - 4], "lgray"))
    for i in range(1, 4):
        ops.append(box([X1 + 2, ROOF_Y, Z1 + i * D // 4], [W - 4, 1, 1], "lgray"))
    # brand lettering on all four faces
    name = "POLAR"
    tw = text_width(name, 3)
    ops.append(text(name, [X1 + (W - tw) // 2, ROOF_Y + 4, Z2 + 2], "white", pixel=3, facing="z", depth=1))
    ops.append(text(name, [X1 + (W - tw) // 2, ROOF_Y + 4, Z1 - 3], "white", pixel=3, facing="z", depth=1, mirror="x"))
    ops.append(text(name, [X1 - 3, ROOF_Y + 4, Z1 + (D - tw) // 2], "white", pixel=3, facing="x", depth=1))
    ops.append(text(name, [X2 + 2, ROOF_Y + 4, Z1 + (D - tw) // 2], "white", pixel=3, facing="x", depth=1, mirror="z"))
    # snowflake logo next to the name on the long faces
    flake = ["..#.#..", "#..#..#", ".#.#.#.", "..###..", ".#.#.#.", "#..#..#", "..#.#.."]
    for zz, mir in ((Z2 + 2, None), (Z1 - 3, "x")):
        o = {"type": "sprite", "at": [X1 + (W - tw) // 2 - 22, ROOF_Y + 3, zz], "rows": flake, "palette": {"#": "white"}, "facing": "z", "depth": 1, "pixel": 2}
        if mir:
            o["mirror"] = mir
            o["at"][0] = X1 + (W + tw) // 2 + 8
        ops.append(o)
    # light fixtures in the ceiling: recessed frames, two of them still lit (real sea lanterns sit in the deck above)
    lights = []
    for ix in range(4):
        for iz in range(2):
            fx = X1 + W * (2 * ix + 1) // 8
            fz = Z1 + D * (2 * iz + 1) // 4
            lit = (ix, iz) in ((1, 1), (3, 0))
            ops.append(box([fx - 13, ROOF_Y - 1, fz - 7], [26, 2, 14], "steel"))
            ops.append(box([fx - 11, ROOF_Y - 1, fz - 5], [22, 2, 10], "lamp" if lit else "lgray"))
            if lit:
                lights.append((fx, fz))
    # columns on the islands
    for ix in ISLAND_X:
        for iz in ISLAND_Z:
            cxb, czb = bx(ix), bz(iz)
            ops.append(box([cxb - 4, 0, czb - 4], [8, ROOF_Y, 8], "white"))
            ops.append(box([cxb - 5, 4, czb - 5], [10, 12, 10], "blue"))
            ops.append(box([cxb - 5, 16, czb - 5], [10, 2, 10], "orange"))
            ops.append(box([cxb - 6, ROOF_Y - 5, czb - 6], [12, 5, 12], "steel"))
            ops.append(line([cxb + 4.5, 0.5, czb + 4.5], [cxb + 4.5, ROOF_Y, czb + 4.5], 1.1, "gray"))   # downpipe
    # snow load on the roof and the cornice hanging over the edge
    sn = ("y < (6+5*noise((x+%d)/60,z/60)+3*noise(x/17,z/17))*smoothstep(-1,16,min(x,%d-x,z,%d-z))+2" % (X1, W + 8, D + 8))
    ops.append(expr([X1 - 4, ROOF_Y + 22, Z1 - 4], [W + 8, 20, D + 8], sn, "snow"))
    ops.append(expr([X1 - 5, ROOF_Y + 16, Z1 - 5], [W + 10, 7, D + 10],
                    "noise(x/9,z/9) > 0.5 && y > 3-4*noise(x/5,z/5) && min(x,%d-x,z,%d-z) < 3" % (W + 10, D + 10), "snow"))
    # icicles under the fascia
    for _ in range(170):
        side = rng.randint(0, 3)
        t = rng.random()
        n = rng.choice((3, 4, 5, 6, 8, 10, 13, 17))
        if side == 0:
            px, pz = X1 - 2 + t * (W + 4), Z2 + 1.5
        elif side == 1:
            px, pz = X1 - 2 + t * (W + 4), Z1 - 1.5
        elif side == 2:
            px, pz = X1 - 1.5, Z1 - 2 + t * (D + 4)
        else:
            px, pz = X2 + 1.5, Z1 - 2 + t * (D + 4)
        px, pz = int(px) + 0.5, int(pz) + 0.5
        ops.append(line([px, ROOF_Y - 2, pz], [px, ROOF_Y - 2 - n, pz], 1.0 if n > 7 else 0.75, "icicle", r2=0.4))
    # islands
    number = 1
    for iz in ISLAND_Z:
        for ix in ISLAND_X:
            cxb, czb = bx(ix), bz(iz)
            isl = [
                box([cxb - 64, 0, czb - 13], [128, 5, 26], "yellow", round=8, round_axis="y"),
                box([cxb - 62, 0, czb - 11], [124, 5, 22], "conc", round=7, round_axis="y"),
            ]
            for sx in (-58, 58):
                isl.append(cyl([cxb + sx, 5, czb], 2.6, 15, {"stripes": ["yellow", "black"], "axis": "y", "size": 4}))
                isl.append(sphere([cxb + sx, 20, czb], 2.6, "yellow"))
            # bin, squeegee bucket and towel box at the column
            isl.append(box([cxb - 16, 5, czb - 4], [8, 14, 8], "gray"))
            isl.append(box([cxb - 17, 19, czb - 5], [10, 2, 10], "black"))
            isl.append(cyl([cxb + 11, 5, czb - 5], 3, 6, "lblue", hollow=1))
            isl.append(line([cxb + 12.5, 6, czb - 4.5], [cxb + 14.5, 15, czb - 6.5], 0.75, "wood_l"))
            isl.append(box([cxb - 3, 40, czb + 4], [6, 8, 3], "lgray"))
            ops += isl
            for k, sx in enumerate((-38, 38)):
                wrecked = number in (3, 6)
                p = pump(number, toppled=(number == 6), hose_down=(number == 3))
                ops.append(group([p], move=[cxb + sx, 5 if not wrecked or number == 3 else 5, czb]))
                number += 1
    detail([CX, G, CZ], ops, materials=mats(), name="canopy")
    # real light sources above the two live fixtures
    for fx, fz in lights:
        wx, wz = CX + int(fx // B), CZ + int(fz // B)
        fill([wx, G + 5, wz], [wx, G + 5, wz], "minecraft:sea_lantern", updates=True)


# ---------------------------------------------------------------- price pylon by the road
def pylon():
    ox, oz = -13, -12
    H = 150
    ops = [
        box([5, 0, 6], [6, H - 10, 6], "steel"),
        box([5, 0, 52], [6, H - 10, 6], "steel"),
        box([3, 0, 4], [10, 6, 10], "conc"),
        box([3, 0, 50], [10, 6, 10], "conc"),
        box([3, 56, 2], [10, H - 56, 60], "blue"),
        box([2, 56, 1], [12, 2, 62], "steel"),
        box([2, H - 2, 1], [12, 2, 62], "steel"),
        box([2, 112, 1], [12, 2, 62], "orange"),
    ]
    rows = (("95", "1.39"), ("98", "1.52"), ("DT", "1.44"))
    for face_x, mir in ((2, None), (13, "z")):
        kw = {"mirror": mir} if mir else {}
        ops.append(text("POLAR", [face_x, 120, 8], "white", pixel=3, facing="x", depth=1, **kw))
        ops.append(text("24H", [face_x, 138, 22], "orange", pixel=2, facing="x", depth=1, **kw))
        for i, (label, price) in enumerate(rows):
            y = 96 - i * 13
            ops.append(box([face_x, y - 2, 5], [1, 12, 54], "black"))
            lz, pz = (7, 22) if not mir else (48, 12)
            ops.append(text(label, [face_x - (1 if not mir else -1) * 0, y + 2, lz], "white", pixel=1, facing="x", depth=1.2, **kw))
            if i != 1:     # the middle price has lost its digits
                ops.append(text(price, [face_x, y, pz], "yellow", pixel=2, facing="x", depth=1.2, **kw))
            else:
                ops.append(text(price[:2], [face_x, y, pz if not mir else pz + 16], "yellow", pixel=2, facing="x", depth=1.2, **kw))
    ops.append(expr([0, H, 0], [16, 12, 64], "y < 4+4*noise(x/7,z/11)-0.25*abs(x-8)", "snow"))
    rng = random.Random(SEED + 31)
    for _ in range(26):
        pz = rng.randint(2, 61) + 0.5
        px = rng.choice((2.5, 13.5))
        ops.append(line([px, 56, pz], [px, 56 - rng.choice((3, 4, 6, 9, 12)), pz], 0.8, "icicle", r2=0.4))
    detail([ox, G, oz], ops, materials=mats(), name="pylon")


def extras():
    """Pad markings and stains, tank covers and vents, the air tower, lot lamps, a car left at the pumps."""
    rng = random.Random(SEED + 35)
    # joints, oil and tank lids are painted into the top of the pad blocks
    px1, pz1 = CAN[0] - 1, CAN[1] - 1
    w, d = (CAN[2] - CAN[0] + 3) * B, (CAN[3] - CAN[1] + 3) * B
    ops = []
    for i in range(0, w, 64):
        ops.append({"type": "box", "op": "paint", "at": [i, 15, 0], "size": [1, 1, d], "mat": "gray"})
    for k in range(0, d, 64):
        ops.append({"type": "box", "op": "paint", "at": [0, 15, k], "size": [w, 1, 1], "mat": "gray"})
    ops.append({"type": "expr", "op": "paint", "at": [0, 15, 0], "size": [w, 1, d], "mat": "black",
                "inside": "noise(x/9,z/9) > 0.74 && min(abs(z-%d),abs(z-%d)) < 40" % (bz(-20.5), bz(-26.5))})
    ops.append({"type": "expr", "op": "paint", "at": [0, 15, 0], "size": [w, 1, d], "mat": "minecraft:concrete_powder:7",
                "inside": "noise(x/23,z/7+9) > 0.68"})
    for i, col in enumerate(("red", "blue", "yellow", "green")):
        ops.append({"type": "cylinder", "op": "paint", "base": [26 + i * 22, 15, d - 30], "axis": "y", "r": 6, "h": 1, "mat": "gray"})
        ops.append({"type": "cylinder", "op": "paint", "base": [26 + i * 22, 15, d - 30], "axis": "y", "r": 4, "h": 1, "mat": col})
    ops.append({"type": "box", "op": "paint", "at": [w // 2 - 12, 15, d // 2 - 5], "size": [24, 1, 10], "mat": {"stripes": ["gray", "black"], "axis": "x", "size": 2}})
    detail([px1, G - 1, pz1], ops, materials=mats(), edit=True, name="pad markings")
    # tank vents by the west edge, air tower by the east edge
    v = [box([0, 0, 0], [30, 4, 8], "conc")]
    for i in range(3):
        v += [cyl([5 + i * 10, 4, 4], 1.4, 50 + i * 4, "steel"), cyl([5 + i * 10, 54 + i * 4, 4], 2.6, 3, "gray"), box([3.5 + i * 10, 20, 2.4], [3, 4, 0.6], ("red", "blue", "yellow")[i])]
    v.append(expr([-4, 0, -4], [38, 10, 16], "y < 6+3*noise(x/7,z/7)", "snow", op="keep"))
    detail([GAS_LOT[0] + 1, G, -42], v, materials=mats(), name="tank vents")
    air = [box([0, 0, 0], [10, 26, 8], "lblue"), box([-1, 26, -1], [12, 3, 10], "blue"), box([1, 14, 8], [8, 8, 0.6], "black"), cyl([5, 8, 8], 2.2, 1, "steel", axis="z"),
           path([[2.5, 12, 8.5], [-3.5, 4, 11.5], [-9.5, 1, 9.5], [-12.5, 1, 3.5]], r=0.8, mat="rubber", smooth=True), text("AIR", [0.5, 27.2, 9], "white", pixel=1, depth=0.7),
           expr([-1, 29, -1], [12, 6, 10], "y < 2+3*noise(x/4,z/4)", "snow")]
    detail([GAS_LOT[2] - 3, G, -36], [group(air, move=[14, 0, 10])], materials=mats(), name="air tower")
    # a hatchback left at pump 2 with the nozzle still in the filler, driver's door open
    from parking import M as PM, car, lamp
    cops, ln, wd = car("hatch", "green", rng, snow=0, door=True)
    cx, cz = -7.4, -20.6
    ox, oz = int(cx) - 4, int(cz) - 3
    model = [group(cops, move=[(cx - ox) * B - ln / 2.0, 0, (cz - oz) * B - wd / 2.0]),
             path([[(cx - ox) * B + ln / 2.0 - 10.5, 9.5, (cz - oz) * B - wd / 2.0 - 0.5], [(cx - ox) * B + ln / 2.0 - 14.5, 3, (cz - oz) * B - wd / 2.0 - 12.5],
                   [(-5.1 - ox) * B + 3.5, 14, (-22.7 - oz) * B + 2.5]], r=0.8, mat="rubber", smooth=True)]
    detail([ox, G, oz], model, materials=PM, name="car at the pump")
    # two lot lamps, one alive
    lit = []
    for (lx, lz, state) in ((-30, -52, "dead"), (30, -50, "ok")):
        detail([lx - 6, G, lz - 6], [group([lamp(state, rng)], move=[6 * B + 8, 0, 6 * B + 8])], materials=PM, name="lot lamp", quiet=True)
        if state == "ok":
            lit += [{"x": lx - 2, "y": G + 9, "z": lz, "block": "minecraft:end_rod:0"}, {"x": lx + 1, "y": G + 9, "z": lz, "block": "minecraft:end_rod:0"}]
    call("set_blocks", {"blocks": lit})


def prints(points, stride=11, depth=3, seed=0):
    """Footprints along a polyline given in model bits (x, z): cut ops, left and right alternating."""
    rng = random.Random(SEED + 36 + seed)
    ops = []
    k = 0
    for (ax, az), (bx_, bz_) in zip(points, points[1:]):
        ln = math.hypot(bx_ - ax, bz_ - az)
        n = max(1, int(ln / stride))
        ang = math.degrees(math.atan2(bz_ - az, bx_ - ax))
        for i in range(n):
            t = (i + 0.5) / n
            side = 1 if k % 2 else -1
            px = ax + (bx_ - ax) * t - side * 2.6 * math.sin(math.radians(ang)) + rng.uniform(-0.6, 0.6)
            pz = az + (bz_ - az) * t + side * 2.6 * math.cos(math.radians(ang)) + rng.uniform(-0.6, 0.6)
            ops.append({"type": "box", "op": "cut", "at": [px - 3, 1, pz - 1.5], "size": [6, 14, 3], "round": 1, "rotate": ang, "clip": [-4, -1, -3, 4, depth + 20, 3]})
            k += 1
    return ops


def tracks():
    """Wheel ruts from the west driveway to the pumps and footprints across the lot snow."""
    x1, z1 = GAS_LOT[0], GAS_LOT[1]

    def L(x, z):
        return ((x - x1) * B, (z - z1) * B)

    ops = []
    for off in (-0.8, 0.8):
        pts = [(-24 + off, -6.5), (-24.5 + off, -11), (-22 + off * 0.8, -16), (-17, -20.6 + off), (-11, -20.6 + off)]
        ops.append({"type": "path", "op": "cut", "points": [[L(x, z)[0], 2.5, L(x, z)[1]] for (x, z) in pts], "r": 2.6, "smooth": True})
    # from the car to the door, from the road to the door, and one line running for the trees in the east
    walks = [[(-6.0, -22.6), (-4.0, -28.0), (-1.0, -33.0), (1.2, -37.4)], [(12.0, -7.5), (9.0, -13.0), (6.0, -30.5), (2.2, -37.3)], [(1.8, -37.2), (10.0, -34.0), (22.0, -33.0), (33.0, -29.5)]]
    for i, w in enumerate(walks):
        ops += prints([L(x, z) for (x, z) in w], stride=10 if i < 2 else 15, seed=i)
    detail([x1, G, z1], ops, materials=mats(), edit=True, name="tracks")
    # where the runner fell: a red scarf in the snow at the edge of the lot
    detail([32, G, -31], [path([[2.5, 8, 4.5], [8.5, 9, 7.5], [14.5, 8.5, 5.5], [20.5, 9.5, 9.5]], r=1.1, mat="red", smooth=True)], materials=mats(), name="scarf")


PARTS = {"lot": lot, "canopy": canopy, "pylon": pylon, "extras": extras, "tracks": tracks}

if __name__ == "__main__":
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
