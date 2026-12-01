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
PYLON = (-13, -11)                                # min block of the price pylon
CAR = (-7.4, -20.6)                               # centre of the car left at pump 2

M = mats({
    "slush": {"mix": [["minecraft:concrete_powder:8", 4], ["minecraft:clay", 3], ["minecraft:snow", 2], ["minecraft:concrete_powder:12", 1]], "scale": 2},
    "grit": {"mix": [["minecraft:concrete_powder:8", 3], ["minecraft:snow", 4]], "scale": 2},
    "yellow_worn": {"mix": [["minecraft:concrete:4", 9], ["chisel:concrete_lightgray:7", 2], ["minecraft:concrete_powder:4", 2]], "scale": [3, 2, 3]},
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
    xa, xb, zc = X(-16), X(17), Z(-9.0)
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
    holes = [PAD, STORE_YARD] + list(DRIVEWAYS) + [tree_rect(t) for t in BIRCHES]
    rects = minus(GAS_LOT, holes)
    for (x1, z1, x2, z2) in rects:
        fill([x1, G - 1, z1], [x2, G - 1, z2], "chisel:basalt:7")
        clear([x1, G, z1], [x2, G + 1, z2])
    for i, r in enumerate(rects):
        detail([LX, G, LZ], snow(r), materials=M, name="lot snow %d/%d" % (i + 1, len(rects)), quiet=i % 6 != 0)


PARTS = {"lot": lot}

if __name__ == "__main__":
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
