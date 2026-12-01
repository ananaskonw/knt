"""Stage 30: gas station forecourt. Lot surface and snow, canopy with pump islands, pumps, price pylon, yard props.

Run: python3 station.py [part ...]     parts: lot canopy pylon extras car tracks (default: all, in that order)
The store building is store.py, its inside interior.py.

Who owns what:
  lot     the ground and the snow of the lot outside the pad (blocks G-1..G+1). It keeps away from the store and its
          yard, from the two driveways and from the four birches, whose snow it relays with edit.
  canopy  the pad volume (x -15..15, z -30..-12): concrete, markings, islands, pumps, roof, and the snow blown under it.
  pylon, extras, car   stand in the lot's snow and are built into it with edit.
  tracks  ruts and footprints cut into whatever snow lies there.
After lot run pylon, extras and tracks again; after canopy run car and tracks again.

The snow is one height field (FIELD): a few flat levels with ragged edges, never a slope decided by smooth noise.
The wind blows from the north-west, so every drift tail and every blown-in tongue points south-east.
"""
import math
import random
import sys

from common import G, GAS_LOT, SEED, STORE, call, clear, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

LX, LZ = GAS_LOT[0], GAS_LOT[1]                  # lot origin block
CAN = (-14, -29, 14, -13)                         # canopy roof, blocks
PAD = (CAN[0] - 1, CAN[1] - 1, CAN[2] + 1, CAN[3] + 1)   # concrete pad = the volume of the canopy part
CX, CZ = PAD[0], PAD[1]                           # canopy model origin block
ISLAND_Z = (-23.5, -17.5)                         # island centre lines
ISLAND_X = (-7.5, 7.5)
ROOF_Y = 76                                       # underside of the canopy deck, bits above the ground
K = 0.7                                           # wind direction in x, z is (1, K): from the north-west
# blocks of the lot that belong to somebody else
STORE_YARD = (STORE[0] - 1, STORE[1] - 3, STORE[2] + 1, STORE[3] + 4)   # store.py with sidewalk, wheel stops, back drift
DRIVEWAYS = ((-31, -8, -17, -7), (17, -8, 31, -7))
BIRCHES = ((-31, -33), (-29, -47), (31, -44), (32, -20))                # trees.py; each touches 3 x 3 blocks at the ground
STREET_LAMPS = ((-33, -9), (16, -9), (33, -9))                         # roadside.py; one block each at the ground
PYLON = (-13, -11)                                # min block of the price pylon
CAR = (-7.4, -20.6)                               # centre of the car left at pump 2

M = mats({
    "slush": {"mix": [["minecraft:concrete_powder:8", 4], ["minecraft:clay", 3], ["minecraft:snow", 2], ["minecraft:concrete_powder:12", 1]], "scale": 2},
    "grit": {"mix": [["minecraft:concrete_powder:8", 3], ["minecraft:snow", 4]], "scale": 2},
    "yellow_worn": {"mix": [["minecraft:concrete:4", 14], ["chisel:concrete_lightgray:7", 1], ["minecraft:concrete_powder:4", 2]], "scale": [3, 2, 3]},
    "white_worn": {"mix": [["minecraft:concrete:0", 8], ["minecraft:quartz_block", 3], ["minecraft:concrete_powder:0", 2]], "scale": [3, 4, 3]},
    "blue_worn": {"mix": [["minecraft:concrete:11", 9], ["minecraft:concrete_powder:11", 2]], "scale": [4, 3, 4]},
    "oil": {"mix": [["minecraft:concrete:15", 3], ["minecraft:concrete_powder:15", 2], ["minecraft:concrete_powder:7", 1]], "scale": 1},
    "dirt": "minecraft:concrete_powder:7",
    "crack": "minecraft:concrete:7",
    "tube": "minecraft:quartz_block",
})


def X(x):
    """World x (blocks, may be fractional) to lot bits."""
    return int(round((x - LX) * B))


def Z(z):
    return int(round((z - LZ) * B))


def bx(x):
    """World x to canopy model bits."""
    return int(round((x - CX) * B))


def bz(z):
    return int(round((z - CZ) * B))


# ---------------------------------------------------------------- the snow field
# Expressions of gx, gz (lot bits). Every height is a constant on some cell; edges are broken up by rand() of small cells.
_VJ = "(gz-%g*gx+6*rand(gx/3,gz/3))" % K            # across the wind, ragged
_UJ = "(gx+%g*gz+9*rand(gx/3+40,gz/3))" % K         # along the wind, ragged


def _plates(lane, seg, share, seed):
    """1 on wind slabs: lanes across the wind of width lane, cut into pieces about seg long, share of them present."""
    return "(rand(floor((%s+500*rand(floor(%s/%d),%d))/%d),floor(%s/%d)+%d)<%g)" % (_UJ, _VJ, lane, seed, seg, _VJ, lane, seed * 31, share)


_SLAB = "max(%s,%s)" % (_plates(34, 120, 0.5, 1), _plates(15, 70, 0.35, 2))
_DRIVE = "(2+%s*(3+2*%s))" % (_SLAB, _plates(22, 60, 0.3, 3))          # packed 2, wind slab 5, a second slab 7
_VERGE = "(9+2*%s)" % _plates(26, 100, 0.5, 4)
# no snow falls under the roof: its shadow, moved a little down the wind
_BX1, _BX2, _BZ1, _BZ2 = (CAN[0] - LX) * B + 14, (CAN[2] + 1 - LX) * B + 14, (CAN[1] - LZ) * B + 10, (CAN[3] + 1 - LZ) * B + 10
_IN = "min(gx-%d,(gz-%d)/%g)" % (_BX1, _BZ1, K)     # how far down the wind from where it enters the shadow
_OUT = "min(%d-gx,(%d-gz)/%g)" % (_BX2, _BZ2, K)
_LANE = "floor((gz-%g*gx+4*rand(gx/2,gz/2))/13)" % K
_TONGUE = "(8+85*pow(rand(%s,5),2.2))" % _LANE       # tongues blown in from the windward edges, a few of them long
_INJ = "(%s+5*rand(gx/2+9,gz/2))" % _IN
_PAD = ("if(%s>0 && %s>-(4+30*pow(rand(%s,6),2)), if(%s<0.4*%s,3,if(%s<0.75*%s,2,if(%s<%s,1,0))), %s)"
        % (_IN, _OUT, _LANE, _INJ, _TONGUE, _INJ, _TONGUE, _INJ, _TONGUE, _DRIVE))


def _verge_mask():
    w1, w3, e1, e3 = X(-26.8), X(-32.5), X(29.0), X(33.0)
    return "((gx<%d && gz<%d) || gx<%d || (gx>%d && gz<%d) || gx>%d || gz<%d)" % (w1, Z(-13.4), w3, e1, Z(-13.6), e3, Z(-56.6))


def _windrow(along, c, a, b, seed):
    """A plough windrow on the line c (bits), from a to b along the axis `along`: chunky lumps on 5 bit cells."""
    p, q = ("gx", "gz") if along == "z" else ("gz", "gx")
    dq = "abs(floor(%s/5)*5+2.5-%d)" % (p, c)
    hw = "(8+6*rand(%s/32,%d))" % (q, seed)
    cc = "rand(gx/5,gz/5+%d)" % (seed * 17)
    h = "if(%s<%s*0.45,15+3*floor(3*%s),if(%s<%s,9+3*floor(2.6*%s),if(%s<%s+7 && %s>0.75,6,0)))" % (dq, hw, cc, dq, hw, cc, dq, hw, cc)
    r = (c - 22, a, c + 22, b) if along == "z" else (a, c - 22, b, c + 22)
    return (r, h, 24)


def _bank():
    """The heap between the driveways, where the plough leaves what it takes off the lot and the road."""
    xa, xb, zc = X(-16), X(17), Z(-8.7)
    d = "max(abs(floor(gz/6)*6+3-%d),34-min(floor(gx/6)*6+3-%d,%d-floor(gx/6)*6-3))" % (zc, xa, xb)
    cc = "rand(gx/6,gz/6+50)"
    h = "if(%s<11,13+3*floor(2.4*%s),if(%s<23,8+3*floor(2*%s),if(%s<33,4+3*floor(1.8*%s),0)))" % (d, cc, d, cc, d, cc)
    return ((xa, zc - 36, xb, zc + 36), h, 22)


def field():
    """[(rectangle in lot bits, height expression, height limit)]; the surface is the highest of them."""
    x1, z1, x2, z2 = GAS_LOT
    w, d = (x2 - x1 + 1) * B, (z2 - z1 + 1) * B
    f = [((0, 0, w, d), "if(%s,%s,%s)" % (_verge_mask(), _VERGE, _PAD), 12)]
    f.append(_windrow("z", X(-26.8), Z(-56.6), Z(-13.4), 1))
    f.append(_windrow("x", Z(-13.4), X(-32.5), X(-26.8), 2))
    f.append(_windrow("z", X(-32.5), Z(-13.4), Z(-6), 3))
    f.append(_windrow("z", X(29.0), Z(-56.6), Z(-13.6), 4))
    f.append(_windrow("x", Z(-13.6), X(29.0), X(33.0), 5))
    f.append(_windrow("z", X(33.0), Z(-13.6), Z(-6), 6))
    f.append(_windrow("x", Z(-56.6), X(-26.8), X(-13), 7))
    f.append(_windrow("x", Z(-56.6), X(14), X(29.0), 8))
    f.append(_bank())
    return [((max(r[0], 0), max(r[1], 0), min(r[2], w), min(r[3], d)), h, top) for r, h, top in f]


FIELD = field()


def snow(rect, op="add", mat="snow", ox=0, oz=0):
    """The snow field inside a block rectangle (x1, z1, x2, z2) as expr ops. ox, oz = lot bits of the model origin
    (0 when the model starts at the lot origin)."""
    ax, az, bx_, bz_ = X(rect[0]), Z(rect[1]), X(rect[2] + 1), Z(rect[3] + 1)
    ops = []
    for (r, h, top) in FIELD:
        cx1, cz1, cx2, cz2 = max(ax, r[0]), max(az, r[1]), min(bx_, r[2]), min(bz_, r[3])
        if cx1 >= cx2 or cz1 >= cz2:
            continue
        e = "y < " + h.replace("gx", "(x+%d)" % cx1).replace("gz", "(z+%d)" % cz1)
        ops.append(expr([cx1 - ox, 0, cz1 - oz], [cx2 - cx1, top, cz2 - cz1], e, mat, op=op))
    return ops


def minus(rect, holes):
    """A block rectangle without the holes, as a list of rectangles (all inclusive)."""
    rows, out = [], []
    for z in range(rect[1], rect[3] + 1):
        runs, x = [], rect[0]
        while x <= rect[2]:
            h = [k for k in holes if k[0] <= x <= k[2] and k[1] <= z <= k[3]]
            if h:
                x = max(k[2] for k in h) + 1
                continue
            e = min([rect[2]] + [k[0] - 1 for k in holes if k[1] <= z <= k[3] and k[0] > x])
            runs.append((x, e))
            x = e + 1
        rows.append(runs)
    z = rect[1]
    for i, runs in enumerate(rows):
        if i + 1 < len(rows) and rows[i + 1] == runs:
            continue
        out += [(a, z, b, rect[1] + i) for (a, b) in runs]
        z = rect[1] + i + 1
    return out


def tree_rect(t):
    return (t[0] - 1, t[1] - 1, t[0] + 1, t[1] + 1)


def tail(x1, z1, x2, z2, height, length, step=2, taper=0.6, mat="snow", op="add"):
    """The drift in the lee of an obstacle (rectangle in model bits): terraces `step` high that narrow and drop down
    the wind, with broken edges."""
    w, d = x2 - x1, z2 - z1
    s = "max(x-%g,(z-%g)/%g)" % (w, d, K)
    m = "min(x,z/%g)" % K
    side = "(%s-%g*%s)" % (m, 1 + taper, s)
    h = "%d*floor((min(%g*(1-%s/%g),%s*0.8+1)+%g*rand((x+%d)/2,(z+%d)/2))/%d)" % (step, height, s, length, side, step * 0.8, x1, z1, step)
    return expr([x1, 0, z1], [w + length, height + 1, d + int(length * K) + 1], "%s>0 && %s>0 && y<%s" % (s, side, h), mat, op=op)


def scoop(x1, z1, x2, z2, reach=4, floor_=1):
    """The hollow the wind keeps open on the windward side of an obstacle."""
    e = "len(max(%d-x,0),max(%d-z,0)) < %g+2.4*rand((x+%d)/2,(z+%d)/2)" % (reach + 1, reach + 1, reach - 1.5, x1, z1)
    return expr([x1 - reach - 1, floor_, z1 - reach - 1], [x2 - x1 + reach + 1, 14, z2 - z1 + reach + 1], e, op="cut", only="minecraft:snow")


# ---------------------------------------------------------------- lot surface
def lot():
    holes = [PAD, STORE_YARD] + list(DRIVEWAYS) + [tree_rect(t) for t in BIRCHES] + [(x, z, x, z) for (x, z) in STREET_LAMPS]
    rects = minus(GAS_LOT, holes)
    for (x1, z1, x2, z2) in rects:
        fill([x1, G - 1, z1], [x2, G - 1, z2], "chisel:basalt:7")
        clear([x1, G, z1], [x2, G + 1, z2])
    for i, r in enumerate(rects):
        detail([LX, G, LZ], snow(r), materials=M, name="lot snow %d/%d" % (i + 1, len(rects)), quiet=i % 6 != 0)
    seams()
    lot_drifts()


def lot_birches():
    """The snow round the four birches, relaid inside their own blocks: the field, a hollow to windward, a tail to lee."""
    for (tx, tz) in BIRCHES:
        r = tree_rect((tx, tz))
        ops = [box([0, 0, 0], [48, 16, 48], op="cut", only="minecraft:snow")]
        ops += snow(r, op="keep", ox=X(r[0]), oz=Z(r[1]))
        ops += [scoop(22, 22, 27, 27, reach=5), tail(22, 22, 27, 27, 8, 20, op="keep")]
        detail([r[0], G, r[1]], ops, materials=M, edit=True, name="birch snow", quiet=True)


def lot_lamps():
    """The same round the feet of the three street lamps that roadside.py sets on the lot."""
    for (lx, lz) in STREET_LAMPS:
        ops = [box([0, 0, 0], [16, 32, 16], op="cut", only="minecraft:snow")]
        ops += snow((lx, lz, lx, lz), op="keep", ox=X(lx), oz=Z(lz))
        ops.append(scoop(4, 4, 13, 13, reach=3, floor_=6))
        detail([lx, G, lz], ops, materials=M, edit=True, name="street lamp snow", quiet=True)


def seams():
    """Run after trees.py, roadside.py or store.py were built again: their models wipe the snow of the blocks they touch."""
    lot_birches()
    lot_lamps()
    lot_store()


def lot_store():
    """Snow in the blocks the lot shares with the store's yard: the strips along the east and west walls and the row of
    the wheel stops. Only snow is taken out and only empty cells are filled, the store's things stay."""
    sx1, sz1, sx2, sz2 = STORE
    ox, oz = X(STORE_YARD[0]), Z(STORE_YARD[1])
    ops = []
    for x in (sx1 - 1, sx2 + 1):
        h1 = 16 if x < 0 else 32          # the condenser on the west wall keeps its own cap of snow
        ops.append(box([X(x) - ox, 0, Z(sz1) - oz], [B, 32, 2 * B], op="cut", only="minecraft:snow"))
        ops.append(box([X(x) - ox, 0, Z(sz1 + 2) - oz], [B, h1, 2 * B], op="cut", only="minecraft:snow"))
        ops.append(box([X(x) - ox, 0, Z(sz1 + 4) - oz], [B, 32, (sz2 - sz1 - 3) * B], op="cut", only="minecraft:snow"))
        ops += snow((x, sz1, x, sz2), op="keep", ox=ox, oz=oz)
    ops.append(box([0, 0, Z(sz2 + 4) - oz], [(sx2 - sx1 + 3) * B, 16, B], op="cut", only="minecraft:snow"))
    ops += snow((sx1 - 1, sz2 + 4, sx2 + 1, sz2 + 4), op="keep", ox=ox, oz=oz)
    # windward west wall: a bench of packed snow that stops short of the wall, where the wind keeps a trough open
    wx = X(sx1) - ox
    ops.append(expr([wx - 30, 0, Z(sz1) - oz], [26, 9, (sz2 - sz1 + 1) * B],
                    "x > 20*pow(rand(floor((z-%g*x+3*rand(x/2,z/2))/12),21),1.6) && y < 3*floor(1+2.2*rand(floor(z/40),22)+0.5*rand(x/3,z/3))" % K, "snow", op="keep"))
    # lee east wall: the drift in the wind shadow of the building, terraces dropping away from the wall
    ex, ez1, ez2 = X(sx2 + 1) - ox, Z(sz1) - oz, Z(sz2 + 1) - oz
    lee = ("3*floor((min(17*(1-x/70), 0.45*min(z-%g*x, %d+%g*x-z)+1)+2.4*rand((x+7)/2,z/2))/3)" % (K, ez2 - ez1, K))
    ops.append(expr([ex, 0, ez1], [B, 18, ez2 - ez1], "y < " + lee, "snow", op="keep"))
    detail([STORE_YARD[0], G, STORE_YARD[1]], ops, materials=M, edit=True, name="snow at the store")
    # the same drift where it runs out over the lot east of the wall
    far = lee.replace("x", "(x+16)")
    detail([sx2 + 2, G, sz1], [expr([0, 0, 0], [60, 18, ez2 - ez1 + 4 * B], "y < " + far, "snow", op="keep")], materials=M, edit=True, name="store lee drift")


def lot_drifts():
    """What the wind does at the plough lines, and the lumps the plough left behind."""
    rng = random.Random(SEED + 32)
    w1, e1 = X(-26.8), X(29.0)
    z1, z2 = Z(-55), Z(-14.5)
    lane = "floor((z-%g*x+4*rand(x/2,z/2+3))/11)" % K
    # in the lee of the west windrow the snow lies a step deeper; before the east windrow the wind has swept to the asphalt
    ops = [expr([w1 + 10, 0, z1], [46, 8, z2 - z1], "x < 6+34*pow(rand(%s,31),1.7) && y < 8" % lane, "snow"),
           expr([e1 - 46, 0, z1], [36, 9, z2 - z1], "x > 34-30*pow(rand(%s,33),2)" % lane, op="cut")]
    detail([LX, G, LZ], ops, materials=M, edit=True, name="lee bench, swept strip")
    # lumps that rolled off the windrows and the bank
    lumps = []
    spots = [(X(-26.8) + rng.uniform(16, 52), rng.uniform(Z(-55), Z(-15))) for _ in range(22)]
    spots += [(X(29.0) - rng.uniform(16, 44), rng.uniform(Z(-55), Z(-15))) for _ in range(16)]
    spots += [(X(-32.5) + rng.uniform(16, 40), rng.uniform(Z(-12.5), Z(-9))) for _ in range(4)]
    for (px, pz) in spots:
        a, b, h = rng.randint(3, 6), rng.randint(3, 6), rng.randint(3, 5)
        px, pz = int(px), int(pz)
        lumps.append(box([px, 0, pz], [a, h + 2, b], "snow"))
        if rng.random() < 0.6:
            lumps.append(box([px + rng.randint(0, 2), h + 2, pz + rng.randint(0, 2)], [max(2, a - 2), rng.randint(1, 3), max(2, b - 2)], "snow"))
        if rng.random() < 0.5:
            lumps.append(box([px + a, 0, pz + rng.randint(-1, 2)], [rng.randint(2, 3), rng.randint(3, 5), rng.randint(2, 3)], "snow"))
    hole = (X(PAD[0]), Z(PAD[1]), X(PAD[2] + 1), Z(PAD[3] + 1))
    lumps = [o for o in lumps if not (hole[0] - 8 < o["at"][0] < hole[2] and hole[1] - 8 < o["at"][2] < hole[3])]
    detail([LX, G, LZ], lumps, materials=M, edit=True, name="plough lumps")


# ---------------------------------------------------------------- pump
NOZZLES = ("green", "black")          # 95 and diesel


def nozzle(col, stowed=True):
    """A nozzle in its boot on the south face: coloured grip, steel spout, guard. Origin = centre of the boot, z = face."""
    if not stowed:
        return [box([-1.5, -2, 0], [3, 4, 1], "black")]
    return [box([-1.5, -2, 0], [3, 4, 1], "black"), box([-1, -1, 1], [2, 4, 2], col), box([-0.5, 3, 1], [1, 2, 1], "steel"),
            line([-0.5, -1.5, 2.5], [-0.5, -3.5, 1.5], 0.5, "steel"), box([0, -2, 3], [1, 3, 0.6], "black")]


def pump(number, state="dead", hose_out=None):
    """A fuel dispenser centred on x, z = 0, standing on y = 0: 14 x 30 x 10 bits and a number flag. Both long faces
    carry a display and two nozzles. state: dead, lit, smashed, open (service door), toppled.
    hose_out: -1 or 1 = that nozzle of the south face is not in its boot (the hose is drawn by the caller)."""
    face = [
        # display head: black glass, price rows, product keys, card reader with slot and keypad
        box([-6, 21, 4], [12, 7, 1], "black"),
        box([-5, 26, 5], [6, 1, 0.6], "lime" if state == "lit" else "gray"),
        box([-5, 24, 5], [6, 1, 0.6], "lime" if state == "lit" else "gray"),
        box([-5, 22, 5], [1, 1, 0.6], "green"), box([-3, 22, 5], [1, 1, 0.6], "blue"), box([-1, 22, 5], [1, 1, 0.6], "yellow"),
        box([2, 22, 5], [4, 5, 0.6], "lgray"), box([3, 25, 5.4], [2, 1, 0.6], "black"),
        box([2, 22, 5.4], [4, 2, 0.6], {"checker": ["gray", "lgray"], "size": 1}),
        # lower cabinet: door seam, lock, louvres, type plate
        box([-0.5, 2, 5], [1, 8, 0.6], "lgray"), box([1, 6, 5], [1, 1, 0.6], "black"),
        box([-6, 3, 5], [4, 3, 0.6], {"stripes": ["gray", "black"], "axis": "y", "size": 1}),
        box([3, 3, 5], [3, 2, 0.6], "steel"),
    ]
    if state == "smashed":
        face += [box([-4, 23, 4], [5, 4, 1.6], "gray"), line([-5.5, 27.5, 5.5], [0.5, 21.5, 5.5], 0.5, "lgray"), line([-1.5, 24.5, 5.5], [-5.5, 21.5, 5.5], 0.5, "lgray")]
    ops = [
        box([-7, 0, -5], [14, 2, 10], "gray"),
        box([-7, 2, -5], [14, 11, 10], "white_worn"),
        box([-7, 10, -5], [14, 1, 10], "orange"),
        box([-7, 11, -5], [14, 2, 10], "blue"),
        box([-7.5, 13, -5.5], [15, 1, 11], "steel"),
        box([-6, 14, -4], [12, 6, 8], "gray"),                      # nozzle bay
        box([-7, 14, -5], [2, 6, 10], "white"), box([5, 14, -5], [2, 6, 10], "white"),
        box([-7, 20, -5], [14, 9, 10], "white_worn"),
        box([-7, 29, -5], [14, 1, 10], "blue"),
        box([-8, 28, -6], [16, 1, 12], "steel"),
        # ends: warning sticker, hose outlet
        box([-7.6, 22, -2], [0.6, 4, 4], "red"), box([-7.6, 23, -1], [0.6, 2, 2], "white"),
        box([7, 22, -2], [0.6, 4, 4], "red"), box([7, 23, -1], [0.6, 2, 2], "white"),
    ] + face
    for k, sx in enumerate((-3.5, 3.5)):
        out = hose_out is not None and (sx > 0) == (hose_out > 0)
        ops.append(group(nozzle(NOZZLES[k], stowed=not out), move=[sx, 17, 5]))
        if not out:
            s = 1 if sx > 0 else -1
            ops.append(path([[s * 6.5, 15.5, 5.5], [s * 7.5, 8, 6.5], [s * 5.5, 3.5, 6.5], [s * 2.5, 7, 6.5], [sx, 13.5, 6.5]], r=0.75, mat="rubber", smooth=True))
    g = {"type": "group", "ops": ops, "symmetry": {"z": 0}}
    # what is not alike on both faces: the number, snow, ice
    one = [box([-3, 30, -1], [6, 7, 2], "white"), box([-3, 36, -1], [6, 1, 2], "blue"),
           text(str(number), [-1.5, 31, 1], "black", pixel=1, facing="z", depth=0.6),
           text(str(number), [-1.5, 31, -1.6], "black", pixel=1, facing="z", depth=0.6, mirror="x")]
    if state == "open":      # the service door of the south face stands open on the hydraulics
        one += [box([0, 3, 4], [6, 7, 1.6], "black"), line([2.5, 3.5, 4.5], [2.5, 9.5, 4.5], 0.5, "steel"), box([3, 4, 4.4], [2, 3, 1], "rust"),
                line([4.5, 7.5, 4.5], [5.5, 9.5, 4.5], 0.5, "red"), box([6, 2, 5], [1, 8, 6], "white_worn")]
    r = random.Random(SEED + 300 + number)
    # snow: a broken slab on the head, a crust plastered on the windward (west and north) faces, one or two icicles
    one += [box([-8, 29, -6], [r.randint(7, 11), 2, r.randint(7, 12)], "snow"), box([-6 + r.randint(0, 6), 31, -4], [r.randint(3, 5), 1, r.randint(3, 6)], "snow"),
            expr([-8, 2, -5], [1, 14, 10], "rand(y/2+%d,z/2)<0.45-y/30" % number, "snow"),
            expr([-7, 2, -6], [14, 10, 1], "rand(x/2,y/2+%d)<0.35-y/24-x/40" % number, "snow")]
    for _ in range(r.randint(1, 3)):
        px, pz = r.choice((-7.5, 7.5)), r.randint(-5, 5) + 0.5
        one.append(line([px, 28, pz], [px, 28 - r.choice((2, 3, 5)), pz], 0.6, "icicle", r2=0.4))
    whole = group([g] + one)
    if state == "toppled":
        return group([whole], rotate=[82, 0, 0], pivot=[0, 0, 5])
    return whole


# ---------------------------------------------------------------- island furniture
def scrape(x1, y1, z1, w, h, d, seed, share=0.2, mat="rust"):
    """Paint knocked off: recolours a share of the cells in a box."""
    return {"type": "expr", "op": "paint", "at": [x1, y1, z1], "size": [w, h, d], "inside": "rand(x/1.5+%d,y,z/1.5)<%g" % (seed, share), "mat": mat}


def hoop(seed, bent=False):
    """A steel hoop that guards an island end, across z, standing on y = 0. Yellow with black bands, scraped at bumper height."""
    band = {"stripes": ["yellow", "yellow", "black"], "axis": "y", "size": 3}
    ops = [cyl([0, 0, -8], 1.5, 15, band), cyl([0, 0, 8], 1.5, 15, band), line([0, 15, -8], [0, 15, 8], 1.5, "yellow"),
           cyl([0, 0, -8], 2.6, 1, "steel"), cyl([0, 0, 8], 2.6, 1, "steel"),
           scrape(-2, 5, -10, 4, 6, 20, seed, 0.35), scrape(-2, 12, -10, 4, 5, 20, seed + 5, 0.12, "steel")]
    g = group(ops)
    if bent:
        return group([g], rotate=[0, 0, -16], pivot=[0, 0, 0])
    return g


def bollard(seed, lean=0):
    ops = [cyl([0, 0, 0], 2.6, 15, {"stripes": ["yellow", "black"], "axis": "y", "size": 4}), cyl([0, 15, 0], 2.2, 1, "yellow"), cyl([0, 0, 0], 3.4, 1, "steel"),
           scrape(-3, 4, -3, 6, 7, 6, seed, 0.22), box([-2, 16, -2], [3, 1, 4], "snow")]
    return group(ops, rotate=[lean, 0, 0], pivot=[0, 0, 0]) if lean else group(ops)


def bin_(seed, lid_open=False):
    """Litter bin 8 x 15 x 8 with a hooded top, a sack showing in the slot, snow on the hood and frozen litter at its foot."""
    r = random.Random(SEED + seed)
    ops = [box([-4, 0, -4], [8, 11, 8], "gray"), box([-3, 1, 3.4], [6, 9, 0.6], {"stripes": ["gray", "lgray"], "axis": "x", "size": 1}),
           box([-4, 11, -4], [8, 1, 8], "black"), box([-4.5, 12, -4.5], [9, 3, 9], "gray"), box([-3, 12, -5], [6, 2, 10], "black"),
           box([-4.5, 15, -4.5], [9, 1, 9], "steel")]
    ops += [box([-4.5, 16, -4.5], [r.randint(5, 9), 2, r.randint(5, 9)], "snow"), box([-3, 18, -3], [r.randint(2, 4), 1, r.randint(2, 5)], "snow")]
    if lid_open:
        ops += [box([-2, 12, 4], [3, 2, 2], "paper"), box([0, 11, 5], [2, 1, 2], "red")]
    for _ in range(4):
        ops.append(box([r.randint(-8, 6), 0, r.choice((5, 6, 7))], [r.randint(1, 3), 1, r.randint(1, 2)], r.choice(("paper", "red", "card", "lblue"))))
    return group(ops)


def wash_stand(seed):
    """Window-wash stand: post with a towel dispenser, a bucket in its bracket with the water frozen and the squeegee
    stuck in the ice."""
    ops = [box([-1, 0, -1], [2, 26, 2], "steel"), box([-3, 0, -3], [6, 1, 6], "steel"),
           box([-4, 17, -3], [8, 7, 2], "lgray"), box([-3, 17, -3.6], [6, 1, 0.6], "black"), box([-2, 14, -3.4], [3, 3, 0.6], "paper"),
           box([-4, 24, -3], [8, 1, 3], "blue"),
           box([-4, 6, 1], [8, 1, 7], "steel"),                                         # bracket
           box([-3.5, 7, 1.5], [7, 7, 6], "lblue", hollow=1, open="top"), box([-2.5, 8, 2.5], [5, 5, 4], "ice"),
           line([0.5, 12, 4.5], [3.5, 22, 6.5], 0.6, "wood_l"), box([-1, 11.4, 3], [4, 1.6, 1], "black"),
           box([-3.5, 14, 1.5], [3, 1, 3], "snow"), box([-4, 25, -3], [5, 1, 3], "snow")]
    return group(ops)


def speaker_post(seed):
    """Intercom post: slim steel post, slanted speaker box with a grille and a call button, conduit to the ground."""
    ops = [box([-1, 0, -1], [2, 22, 2], "steel"), box([-2, 0, -2], [4, 1, 4], "gray"),
           box([-3, 20, -2], [6, 7, 4], "gray"), box([-2, 22, 1.4], [4, 4, 0.6], {"checker": ["black", "gray"], "size": 1}),
           box([-2, 21, 1.4], [1, 1, 0.6], "red"), box([-3.5, 27, -2.5], [7, 1, 5], "steel"), box([-3, 28, -2], [4, 1, 3], "snow")]
    return group(ops)


def column_kit(side):
    """What hangs on a canopy column (8 x 8, centred): fire extinguisher box, emergency stop, signs. side = 1: the
    extinguisher faces south, -1: north."""
    s = side
    zf = 4 if s > 0 else -7
    ops = [
        # extinguisher cabinet: red box, glass front with the bottle behind it, white band
        box([-3, 24, zf], [6, 12, 3], "red"), box([-2, 25, zf + (2.4 if s > 0 else 0)], [4, 8, 0.6], "glass"), box([-1, 26, zf + 1], [2, 6, 1], "red"),
        box([-3, 34, zf + (2.4 if s > 0 else 0)], [6, 1, 0.6], "white"),
        # sign above it: white plate, red ring
        box([-3, 40, zf + (0 if s > 0 else 2)], [6, 6, 1], "white"),
    ]
    ring = ["..##..", ".#..#.", "#.#..#", "#..#.#", ".#..#.", "..##.."]
    ops.append({"type": "sprite", "at": [-3, 40, zf + (0.6 if s > 0 else 1.6)], "rows": ring, "palette": {"#": "red"}, "facing": "z", "depth": 1, "pixel": 1})
    # emergency stop on the other face: yellow box, red mushroom, label plate
    zb = -6 if s > 0 else 4
    ops += [box([-2, 26, zb], [4, 5, 2], "yellow"), box([-1, 27.5, zb + (-1 if s > 0 else 2)], [2, 2, 1], "red"), box([-3, 32, zb + (1 if s > 0 else 0)], [6, 3, 1], "red"),
            box([-2, 33, zb + (0.4 if s > 0 else 1)], [4, 1, 0.6], "white")]
    return group(ops)


# ---------------------------------------------------------------- canopy with islands
PUMPS = {1: "dead", 2: "lit", 3: "smashed", 4: "dead", 5: "open", 6: "toppled", 7: "dead", 8: "lit"}


def lane_sign(a, b_, east):
    """Blade sign hung under the ceiling at an island end, origin at the ceiling; names the two pumps of the island."""
    ops = [box([0, -9, -8], [1, 8, 16], "white"), box([0, -2, -8], [1, 1, 16], "blue"),
           line([0.5, -1, -5.5], [0.5, 0, -5.5], 0.5, "steel"), line([0.5, -1, 5.5], [0.5, 0, 5.5], 0.5, "steel")]
    kw = {"mirror": "z"} if east else {}
    ops.append(text("%d %d" % (a, b_), [1 if east else -1, -8, -5], "blue", pixel=1, facing="x", depth=1, **kw))
    return group(ops)


def island(ix, iz, first, rng):
    """One pump island with all that stands on it, in canopy model bits. first = number of its west pump."""
    cxb, czb = bx(ix), bz(iz)
    k = first // 2
    ops = [
        box([cxb - 64, 0, czb - 13], [128, 5, 26], "yellow_worn", round=8, round_axis="y"),
        box([cxb - 62, 0, czb - 11], [124, 5, 22], "conc", round=7, round_axis="y"),
        box([cxb - 22, 4, czb - 11], [1, 1, 22], "lgray"), box([cxb + 22, 4, czb - 11], [1, 1, 22], "lgray"),
        # tyres have blackened the kerb at both ends
        {"type": "expr", "op": "paint", "at": [cxb - 64, 1, czb - 13], "size": [128, 4, 26], "mat": "black", "inside": "abs(x-64)>52 && rand(x/2,y,z/2+%d)<0.16" % first},
    ]
    for _ in range(5):       # chipped kerb
        ops.append(cut([cxb + rng.randint(-58, 54), 3, czb + rng.choice((-13, 11))], [rng.randint(2, 4), 2, 2]))
    for sx in (-58, 58):
        if k in (0, 3):
            ops.append(group([hoop(first + sx, bent=(k == 3 and sx > 0))], move=[cxb + sx, 5, czb]))
        else:
            ops.append(group([bollard(first + sx, lean=9 if (k == 1 and sx < 0) else 0)], move=[cxb + sx, 5, czb]))
    ops.append(group([bin_(first, lid_open=k == 2)], move=[cxb - 18, 5, czb]))
    ops.append(group([wash_stand(first)], move=[cxb + 15, 5, czb - 2]))
    ops.append(group([speaker_post(first)], move=[cxb + 25, 5, czb - 7]))
    # column: cladding with a joint, brand bands, steel head, what hangs on it
    ops += [box([cxb - 4, 0, czb - 4], [8, ROOF_Y, 8], "white"), box([cxb - 5, 5, czb - 5], [10, 11, 10], "blue"), box([cxb - 5, 16, czb - 5], [10, 2, 10], "orange"),
            box([cxb - 4, 47, czb - 4], [8, 1, 8], "lgray"), box([cxb - 6, ROOF_Y - 5, czb - 6], [12, 5, 12], "steel"),
            group([column_kit(1 if k % 2 == 0 else -1)], move=[cxb, 0, czb])]
    # downpipe on the east face with its brackets; the shoe let the meltwater run over the island and freeze there
    ops += [line([cxb + 5.5, 8.5, czb - 2.5], [cxb + 5.5, ROOF_Y, czb - 2.5], 1.1, "gray"), line([cxb + 5.5, 8.5, czb - 2.5], [cxb + 5.5, 6.5, czb + 1.5], 1.1, "gray")]
    ops += [box([cxb + 4, y, czb - 4], [3, 1, 3], "steel") for y in (24, 44, 64)]
    ops += [box([cxb + 4, 5, czb + 2], [4, 1, 9], "icicle"), box([cxb + 3, 5, czb + 6], [6, 1, 5], "icicle"), box([cxb + 3, 2, czb + 13], [6, 3, 1], "icicle"),
            line([cxb + 4.5, 2, czb + 13.5], [cxb + 4.5, 0, czb + 13.5], 0.6, "icicle"), box([cxb + 4, 6, czb + 1], [3, 2, 3], "ice")]
    # signs at both ends
    ops.append(group([lane_sign(first, first + 1, False)], move=[cxb - 63, ROOF_Y, czb]))
    ops.append(group([lane_sign(first, first + 1, True)], move=[cxb + 62, ROOF_Y, czb]))
    for j, sx in enumerate((-38, 38)):
        n = first + j
        if n == 6:           # torn off its base: the stub with the sheared pipes stays on the island
            ops += [box([cxb + sx - 7, 5, czb - 5], [14, 1, 10], "gray"), cyl([cxb + sx - 3, 6, czb], 1.2, 3, "steel"), cyl([cxb + sx + 2, 6, czb - 1], 1.2, 2, "rust"),
                    box([cxb + sx - 1, 6, czb + 2], [2, 2, 2], "red")]
        ops.append(group([pump(n, PUMPS[n], hose_out=1 if n == 2 else (-1 if n == 3 else None))], move=[cxb + sx, 5, czb]))
        if n == 3:           # its hose lies on the pad, the nozzle at the end of it
            px = cxb + sx
            ops.append(path([[px - 6.5, 20.5, czb + 5.5], [px - 7.5, 11, czb + 7.5], [px - 9.5, 6, czb + 11.5], [px - 14.5, 0.8, czb + 17.5], [px - 24.5, 0.8, czb + 22.5],
                             [px - 33.5, 0.8, czb + 19.5]], r=0.75, mat="rubber", smooth=True))
            ops += [box([px - 38, 0, czb + 18], [5, 2, 2], "green"), line([px - 38.5, 1.5, czb + 18.5], [px - 41.5, 0.5, czb + 17.5], 0.5, "steel")]
    return ops


def roof_ice(rng, X1, X2, Z1, Z2, y):
    """Icicles under the fascia in clusters, most of them on the lee sides where the meltwater runs off.
    Returns (ops, [(x, z)] under the big ones)."""
    ops, under = [], []
    for side, n in (("s", 46), ("e", 26), ("n", 14), ("w", 8)):
        for _ in range(n):
            t = rng.random()
            big = rng.choice((4, 5, 6, 8, 9, 11, 14, 18))
            for j in range(rng.randint(1, 4)):
                off = j * rng.choice((1, 2)) * rng.choice((-1, 1))
                ln = big if j == 0 else max(2, big - abs(off) * rng.randint(1, 3) - rng.randint(0, 2))
                if side in "sn":
                    px, pz = int(X1 - 2 + t * (X2 - X1 + 4)) + off + 0.5, (Z2 + 1.5 if side == "s" else Z1 - 1.5)
                else:
                    px, pz = (X2 + 1.5 if side == "e" else X1 - 1.5), int(Z1 - 2 + t * (Z2 - Z1 + 4)) + off + 0.5
                ops.append(line([px, y, pz], [px, y - ln, pz], 1.0 if ln > 8 else 0.75, "icicle", r2=0.4))
                if j == 0 and big >= 11 and side in "se":
                    under.append((px, pz))
    return ops, under


def canopy():
    rng = random.Random(SEED + 30)
    x1, z1, x2, z2 = CAN
    clear([PAD[0], G, PAD[1]], [PAD[2], G + 8, PAD[3]])
    fill([PAD[0], G - 1, PAD[1]], [PAD[2], G - 1, PAD[3]], "chisel:concrete_lightgray:7")
    pad_paint()
    X1, X2, Z1, Z2 = bx(x1), bx(x2 + 1), bz(z1), bz(z2 + 1)
    W, D = X2 - X1, Z2 - Z1
    ops = []
    # deck, fascia band, trim
    ops.append(box([X1, ROOF_Y, Z1], [W, 20, D], "white"))
    ops.append(box([X1 - 2, ROOF_Y - 2, Z1 - 2], [W + 4, 24, D + 4], "blue", hollow=3, open="y"))
    ops.append(box([X1 - 3, ROOF_Y - 2, Z1 - 3], [W + 6, 3, D + 6], "orange", hollow=1, open="y"))
    ops.append(box([X1 - 3, ROOF_Y + 20, Z1 - 3], [W + 6, 2, D + 6], "steel", hollow=4, open="y"))
    # fascia panels: a joint every two blocks, streaks of dirt under the coping
    joint, streak = "minecraft:stained_hardened_clay:11", "minecraft:concrete_powder:11"
    for i in range(30, W, 32):
        ops += [box([X1 + i, ROOF_Y + 1, Z2 + 1], [1, 19, 1], joint, op="paint"), box([X1 + i, ROOF_Y + 1, Z1 - 2], [1, 19, 1], joint, op="paint")]
    for i in range(22, D, 32):
        ops += [box([X1 - 2, ROOF_Y + 1, Z1 + i], [1, 19, 1], joint, op="paint"), box([X2 + 1, ROOF_Y + 1, Z1 + i], [1, 19, 1], joint, op="paint")]
    for _ in range(90):
        ln = rng.choice((3, 4, 5, 7, 9, 13))
        if rng.random() < 0.63:
            ops.append(box([X1 + rng.randint(0, W - 1), ROOF_Y + 20 - ln, rng.choice((Z1 - 2, Z2 + 1))], [1, ln, 1], streak, op="paint"))
        else:
            ops.append(box([rng.choice((X1 - 2, X2 + 1)), ROOF_Y + 20 - ln, Z1 + rng.randint(0, D - 1)], [1, ln, 1], streak, op="paint"))
    # ceiling panel seams
    for i in range(1, 8):
        ops.append(box([X1 + i * W // 8, ROOF_Y, Z1 + 2], [1, 1, D - 4], "lgray"))
    for i in range(1, 4):
        ops.append(box([X1 + 2, ROOF_Y, Z1 + i * D // 4], [W - 4, 1, 1], "lgray"))
    # brand lettering on all four faces; the east face has lost a letter and shows where it was
    name = "POLAR"
    tw = text_width(name, 3)
    ops.append(text(name, [X1 + (W - tw) // 2, ROOF_Y + 4, Z2 + 2], "white", pixel=3, facing="z", depth=1))
    ops.append(text(name, [X1 + (W - tw) // 2, ROOF_Y + 4, Z1 - 3], "white", pixel=3, facing="z", depth=1, mirror="x"))
    ops.append(text(name, [X1 - 3, ROOF_Y + 4, Z1 + (D - tw) // 2], "white", pixel=3, facing="x", depth=1))
    ops.append(text(name, [X2 + 1, ROOF_Y + 4, Z1 + (D - tw) // 2], joint, pixel=3, facing="x", depth=1, mirror="z", op="paint"))
    ops.append(text("P LAR", [X2 + 2, ROOF_Y + 4, Z1 + (D - tw) // 2], "white", pixel=3, facing="x", depth=1, mirror="z"))
    # snowflake logo next to the name on the long faces
    flake = ["..#.#..", "#..#..#", ".#.#.#.", "..###..", ".#.#.#.", "#..#..#", "..#.#.."]
    for zz, mir in ((Z2 + 2, None), (Z1 - 3, "x")):
        o = {"type": "sprite", "at": [X1 + (W - tw) // 2 - 22, ROOF_Y + 3, zz], "rows": flake, "palette": {"#": "white"}, "facing": "z", "depth": 1, "pixel": 2}
        if mir:
            o["mirror"] = mir
            o["at"][0] = X1 + (W + tw) // 2 + 8
        ops.append(o)
    # one panel of the south face has come down: the frame of the deck shows, the panel lies under it
    hx = X2 - 70
    ops += [cut([hx, ROOF_Y + 1, Z2], [32, 19, 2]), box([hx, ROOF_Y + 1, Z2 - 1], [32, 19, 1], "black"),
            box([hx, ROOF_Y + 10, Z2], [32, 1, 1], "steel"), line([hx + 0.5, ROOF_Y + 1.5, Z2 + 0.5], [hx + 15.5, ROOF_Y + 19.5, Z2 + 0.5], 0.5, "steel"),
            line([hx + 15.5, ROOF_Y + 19.5, Z2 + 0.5], [hx + 31.5, ROOF_Y + 1.5, Z2 + 0.5], 0.5, "steel"), box([hx + 15, ROOF_Y + 1, Z2], [1, 19, 1], "steel"),
            group([box([0, 0, 0], [32, 1, 19], "blue"), box([0, 0, 17], [32, 1, 2], "orange"), box([3, 1, 2], [13, 1, 9], "snow"), box([20, 1, 8], [9, 1, 7], "snow")],
                  move=[hx + 5, 0, Z2 - 13], rotate=[0, 11, 0])]
    # light fixtures in the ceiling: steel frame and diffuser. Two still burn (real sea lanterns sit in the deck above),
    # one has lost its diffuser and shows the tubes, one hangs by a single end
    lights = []
    for ix in range(4):
        for iz in range(2):
            fx, fz = X1 + W * (2 * ix + 1) // 8, Z1 + D * (2 * iz + 1) // 4
            lit = (ix, iz) in ((1, 1), (3, 0))
            f = [box([-13, -1, -7], [26, 2, 14], "steel")]
            if (ix, iz) == (0, 1):
                f += [box([-11, -1, -5], [22, 1, 10], "black"), box([-10, -1, -3], [20, 1, 1], "tube"), box([-10, -1, 2], [20, 1, 1], "tube")]
            else:
                f.append(box([-11, -1, -5], [22, 2, 10], "lamp" if lit else "lgray"))
            if (ix, iz) == (2, 0):
                ops += [box([fx - 13, ROOF_Y, fz - 7], [26, 1, 14], "black"), line([fx + 10.5, ROOF_Y, fz + 0.5], [fx + 10.5, ROOF_Y - 9, fz + 0.5], 0.5, "black"),
                        group(f, move=[fx, ROOF_Y, fz], rotate=[0, 0, 24], pivot=[-13, 0, 0])]
            else:
                ops.append(group(f, move=[fx, ROOF_Y, fz]))
            if lit:
                lights.append((fx, fz))
    # a ceiling panel has dropped out over the north lane: black hole, cables, the panel on the ground
    cxh, czh = X1 + W * 5 // 8 + 6, Z1 + 8
    ops += [box([cxh, ROOF_Y, czh], [40, 2, 26], "black"), box([cxh + 4, ROOF_Y, czh + 6], [30, 2, 2], "steel")]
    for (dx, dz, ln) in ((7, 4, 9), (19, 15, 15), (31, 9, 6), (25, 21, 11)):
        ops.append(line([cxh + dx + 0.5, ROOF_Y, czh + dz + 0.5], [cxh + dx + 0.5 + ln * 0.2, ROOF_Y - ln, czh + dz + 0.5], 0.5, "black"))
    ops.append(group([box([0, 0, 0], [40, 1, 26], "white"), box([0, 0, 12], [40, 1, 1], "lgray")], move=[cxh - 9, 0, czh + 6], rotate=[0, 28, 0]))
    # fire suppression: a red main over each island row with a nozzle above every pump
    for iz in ISLAND_Z:
        pz = bz(iz) - 9.5
        ops.append(line([X1 + 10, ROOF_Y - 2.5, pz], [X2 - 10, ROOF_Y - 2.5, pz], 0.75, "red"))
        for hx_ in range(X1 + 30, X2 - 10, 60):
            ops.append(box([hx_, ROOF_Y - 2, pz - 1.5], [1, 2, 3], "steel"))
        for ix in ISLAND_X:
            for sx in (-38, 38):
                ops += [line([bx(ix) + sx + 0.5, ROOF_Y - 3, pz], [bx(ix) + sx + 0.5, ROOF_Y - 6, pz], 0.5, "red"), box([bx(ix) + sx - 1, ROOF_Y - 7, pz - 1.5], [3, 1, 3], "steel")]
    # clearance bars under the west and east edges; the east one hangs by one chain
    bar = [box([0, 0, 0], [2, 3, 150], {"stripes": ["yellow", "black"], "axis": "z", "size": 6})]
    ops.append(group(bar + [line([0.5, 3, 10.5], [0.5, 10, 10.5], 0.5, "steel"), line([0.5, 3, 139.5], [0.5, 10, 139.5], 0.5, "steel")], move=[X1 - 1, ROOF_Y - 12, Z1 + 60]))
    ops.append(group(bar + [line([0.5, 3, 10.5], [0.5, 10, 10.5], 0.5, "steel")], move=[X2 - 1, ROOF_Y - 12, Z1 + 60], rotate=[15, 0, 0], pivot=[0, 10, 10]))
    ops.append(line([X2 - 0.5, ROOF_Y - 2, Z1 + 199.5], [X2 - 0.5, ROOF_Y - 9, Z1 + 199.5], 0.5, "steel"))
    # camera under the south-west corner, looking at the pumps
    ops += [line([X1 + 6.5, ROOF_Y, Z2 - 8.5], [X1 + 6.5, ROOF_Y - 4, Z2 - 8.5], 0.75, "steel"),
            group([box([-2, -2, -4], [4, 4, 8], "white"), box([-1, -1, -5], [2, 2, 1], "black"), box([-2.5, 2, -4.5], [5, 1, 9], "lgray")],
                  move=[X1 + 6.5, ROOF_Y - 6, Z2 - 8.5], rotate=[-20, 50, 0], pivot=[0, 0, 0])]
    # islands
    number = 1
    for iz in ISLAND_Z:
        for ix in ISLAND_X:
            ops += island(ix, iz, number, rng)
            number += 2
    # fill points of the tanks: four lids in a row, one left open
    for i, col in enumerate(("red", "blue", "yellow", "green")):
        lx, lz = 52 + i * 24, 274
        ops += [cyl([lx, 0, lz], 7, 1, "gray"), cyl([lx, 0, lz], 5.5, 1, "black" if i == 2 else "iron")]
        if i == 2:
            ops += [cyl([lx, 0, lz], 2, 2, "steel"), group([cyl([0, 0, 0], 5.5, 1, "iron"), cyl([0, 1, 0], 2, 0.6, col)], move=[lx + 9, 1, lz + 6], rotate=[0, 0, 8])]
        else:
            ops += [cyl([lx, 0.4, lz], 2, 1, col), box([lx - 4, 0.4, lz - 0.5], [1, 1, 1], "black"), box([lx + 3, 0.4, lz - 0.5], [1, 1, 1], "black")]
    # wind slab on the roof: swept back from the windward edges, a broken cornice over the lee edges
    slab = ("y < 7+2*%s && x-8 > 3+18*pow(rand(z/9,1),2.5) && z-8 > 3+18*pow(rand(x/9,2),2.5)"
            " && x-8 < %d+9*pow(rand(z/11,3),1.5) && z-8 < %d+9*pow(rand(x/11,4),1.5)"
            " && (y >= 2 || (x > 5 && z > 5 && x < %d && z < %d))" % (_plates(26, 90, 0.5, 6).replace("gx", "x").replace("gz", "z"), W - 2, D - 2, W + 11, D + 11))
    ops.append(expr([X1 - 8, ROOF_Y + 20, Z1 - 8], [W + 18, 10, D + 18], slab, "snow", op="keep"))
    ice, under = roof_ice(random.Random(SEED + 38), X1, X2, Z1, Z2, ROOF_Y - 2)
    ops += ice
    detail([CX, G, CZ], ops, materials=M, name="canopy")
    # real light sources above the two live fixtures
    for fx, fz in lights:
        wx, wz = CX + int(fx // B), CZ + int(fz // B)
        fill([wx, G + 5, wz], [wx, G + 5, wz], "minecraft:sea_lantern", updates=True)
    pad_snow()


def pad_paint():
    """Joints, cracks, wheel dirt, oil and the frame round the tank lids, painted into the top of the pad blocks."""
    rng = random.Random(SEED + 35)
    w, d = (PAD[2] - PAD[0] + 1) * B, (PAD[3] - PAD[1] + 1) * B
    ops = []
    for i in range(24, w, 64):
        ops.append(box([i, 15, 0], [1, 1, d], "gray", op="paint"))
    for k in range(24, d, 64):
        ops.append(box([0, 15, k], [w, 1, 1], "gray", op="paint"))
    # the lanes the wheels took along the islands
    for iz in ISLAND_Z:
        c = bz(iz)
        ops.append({"type": "expr", "op": "paint", "at": [0, 15, c - 42], "size": [w, 1, 84], "mat": "dirt",
                    "inside": "min(abs(abs(z-42)-24),abs(abs(z-42)-38))<1.5 && rand(x/6,z/3)<0.55"})
    # cracks: short straight pieces that change direction
    for (sx, sz, n) in ((70, 40, 9), (300, 250, 8), (420, 90, 10), (180, 150, 7), (230, 30, 6)):
        px, pz, a = sx, sz, rng.uniform(0, 6.28)
        for _ in range(n):
            a += rng.uniform(-0.9, 0.9)
            st = rng.randint(6, 14)
            qx, qz = min(w - 2, max(1, px + int(math.cos(a) * st))), min(d - 2, max(1, pz + int(math.sin(a) * st)))
            ops.append(line([px + 0.5, 15.5, pz + 0.5], [qx + 0.5, 15.5, qz + 0.5], 0.5, "crack", op="paint"))
            px, pz = qx, qz
    # oil: where an engine dripped while its car stood at the pump, with the trail it left driving off
    for (sx, sz, a) in ((bx(-9.6), bz(-21.4), 0.2), (bx(5.4), bz(-26.0), 3.3), (bx(9.3), bz(-15.2), 0.1)):
        for _ in range(5):
            ops.append({"type": "cylinder", "op": "paint", "base": [sx + rng.randint(-5, 5), 15, sz + rng.randint(-3, 3)], "axis": "y", "r": rng.choice((2, 2.5, 3.5, 4.5)), "h": 1, "mat": "oil"})
        px, pz = sx, sz
        for j in range(6):
            px, pz = px + math.cos(a) * rng.randint(6, 11), pz + math.sin(a) * rng.randint(6, 11) + rng.uniform(-1, 1)
            ops.append(box([int(px), 15, int(pz)], [rng.choice((1, 1, 2)), 1, 1], "oil", op="paint"))
    # yellow frame round the fill points, worn
    ops.append({"type": "expr", "op": "paint", "at": [38, 15, 260], "size": [100, 1, 28], "mat": "yellow",
                "inside": "(x<2 || x>=98 || z<2 || z>=26) && rand(x/3,z/3+5)<0.7"})
    detail([PAD[0], G - 1, PAD[1]], ops, materials=M, edit=True, name="pad markings")


def pad_snow():
    """What lies on the pad: glare ice from the downpipes, the tongues of the snow field, drift tails in the lee of the
    islands and the car, dirty slush along the pumps, ice mounds under the big icicles, lumps of the cornice."""
    rng = random.Random(SEED + 37)
    under = roof_ice(random.Random(SEED + 38), bx(CAN[0]), bx(CAN[2] + 1), bz(CAN[1]), bz(CAN[3] + 1), ROOF_Y - 2)[1]
    ops = []
    for iz in ISLAND_Z:
        for ix in ISLAND_X:
            cxb, czb = bx(ix), bz(iz)
            fan = [(1, 0), (8, 0), (13, 6), (21, 9), (24, 17), (17, 25), (20, 33), (9, 30), (3, 36), (-4, 27), (-9, 29), (-11, 18), (-5, 11), (-3, 4)]
            pts = [[cxb + 5 + px + rng.randint(-2, 2), czb + 13 + pz + (rng.randint(-2, 2) if pz else 0)] for (px, pz) in fan]
            ops.append({"type": "prism", "axis": "y", "points": pts, "from": 0, "depth": 1, "mat": "icicle", "op": "keep"})
            ops.append(box([cxb + 3, 0, czb + 13], [6, 2, 3], "ice", op="keep"))
    # a sheet of glare ice in the north lane, where the meltwater of the roof ran together
    sheet = [(0, 6), (9, 0), (22, 3), (31, 0), (44, 8), (41, 17), (52, 24), (38, 29), (27, 25), (16, 31), (6, 24), (-3, 15)]
    ops.append({"type": "prism", "axis": "y", "points": [[bx(-1.5) + px, bz(-28.2) + pz] for (px, pz) in sheet], "from": 0, "depth": 1, "mat": "icicle", "op": "keep"})
    ops += snow(PAD, op="keep", ox=X(CX), oz=Z(CZ))
    for iz in ISLAND_Z:
        for ix in ISLAND_X:
            cxb, czb = bx(ix), bz(iz)
            ops.append(tail(cxb - 64, czb - 13, cxb + 64, czb + 13, 5, 34, op="keep"))
            track = "min(abs(abs(z-46)-24),abs(abs(z-46)-37))<1.5 && rand(x/9,7)<0.8"
            ops.append(expr([cxb - 70, 0, czb - 46], [140, 1, 92], "abs(z-46)>15 && !(%s) && rand(x/4,z/4+%d)<0.85-(abs(z-46)-13)/34" % (track, cxb), "slush", op="keep"))
    cx_, cz_ = bx(CAR[0]), bz(CAR[1])
    ops.append(tail(cx_ - 33, cz_ - 14, cx_ + 33, cz_ + 14, 4, 30, op="keep"))
    for (px, pz) in under:
        ops += [box([px - 1.5, 0, pz - 1.5], [3, 1, 3], "ice", op="keep"), box([px - 0.5, 1, pz - 0.5], [1, rng.randint(1, 2), 1], "ice", op="keep")]
    # pieces of the cornice that came down along the south edge
    for _ in range(7):
        px, pz, a = rng.randint(30, 440), bz(CAN[3] + 1) + rng.randint(3, 9), rng.randint(3, 6)
        ops += [box([px, 0, pz], [a, rng.randint(2, 4), rng.randint(3, 5)], "snow", op="keep"), box([px + a + 1, 0, pz + rng.randint(-2, 2)], [2, 2, 2], "snow", op="keep")]
    detail([CX, G, CZ], ops, materials=M, edit=True, name="pad snow")


PARTS = {"lot": lot, "canopy": canopy, "seams": seams}

if __name__ == "__main__":
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
