"""Stage 30: gas station forecourt. Lot surface and snow, canopy with pump islands, pumps, price pylon, yard props.

Run: python3 station.py [part ...]     parts: lot canopy pylon props tracks (default: all)
The store building is store.py, its inside interior.py.
"""
import random
import sys

from common import G, GAS_LOT, SEED, STORE, clear, detail, fill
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
    depth = ("(9+3.5*noise(gx/130,gz/130)+1.5*noise(gx/37,gz/37+7))*(1-smoothstep(-10,60,%s))"
             "+13*exp(-%s/22)*(0.5+noise(gx/31,gz/31+3))"
             "+1.6*step(0.62,noise(gx/40,gz/9+11))*smoothstep(60,20,%s)" % (inside_can, store_d, inside_can))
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


PARTS = {"lot": lot, "canopy": canopy, "pylon": pylon}

if __name__ == "__main__":
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
