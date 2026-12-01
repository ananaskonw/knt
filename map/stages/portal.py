"""Stage 52: the gate hall at the end of the laboratory. A test chamber, not a cathedral: a concrete lined room with a
mezzanine at laboratory level, and on the floor below it the gate: a doorway three blocks wide and four high in a frame
of bolted segments, fed by a capacitor bank and a transformer, cooled from the cryo plant, served by a sample cart on
rails and a monorail hoist. Something came through it: ice grows out of the aperture, a trail of rime leads to the
mezzanine, over a flattened railing and into the freight tunnel.

Run: python3 portal.py [part ...]
parts: shell balcony gate plant floor story lights effects (default: all, in this order)
shell fills the old cavern with stone and empties the chamber, so the other parts have to follow it. The other parts
stamp their own blocks; story edits what stands there and lights sets the real light blocks, so run both again after
any other part. Keep bit models out of x = 10..15, z = 103..107 above the deck: lift.py cuts its rock there.
"""
import random
import sys

import cave
from cave_dress import hazmat_body
from common import SEED, Vox, call, detail, fill
from kit import box, cyl, expr, group, line, mats, path, text, text_width

Y = cave.LAB_Y                         # feet level of the laboratory and of the mezzanine
X0, X1, Z0, Z1 = 10, 36, 103, 132      # wall blocks of the chamber; inside it is x = 11..35, z = 104..131
FY, DECK, CEIL = 46, Y - 1, 57         # feet level of the gate floor, deck block of the mezzanine, ceiling block
BZ = 108                               # southern row of the mezzanine
GX, GZ = 22.5, 124.5                   # the gate: centre line of the aperture and middle of the frame
AW, AH, FT, FD = 3.0, 4.0, 1.25, 2.0   # aperture clear width and height, frame thickness and depth, blocks
SILL = FY + 0.25
RING = (GX, SILL + AH / 2.0, GZ)       # centre of the aperture (tools/plan.py reads RING, HX, HZ and R)
HX, HZ, R = 23.5, 118.0, 14.0          # middle of the chamber and half its size
OLD = (2, 40, 43, 68, 142)             # x1, y1, x2, y2, z2 of the cavern this stage used to carve
RIBS = (112.5, 116.5, 120.5, 124.5, 128.5)   # steel ribs on the long walls and beams under the ceiling, centre lines

CONC, CONC_D, STONE, TYR = "chisel:concrete_lightgray:7", "chisel:concrete_gray:7", "minecraft:stone", "chisel:tyrian:7"

M = mats({
    "dsteel": "chisel:tyrian:0", "plate": "chisel:tyrian:15", "grate": "chisel:technical:13", "deck": TYR,
    "copper": "chisel:blockcopper:2", "hazmat": "minecraft:concrete:4", "clc": CONC, "cdk": CONC_D,
    "screen": "chisel:laboratory:9", "static": "chisel:laboratory:10",
    "led_r": "chisel:antiblock:1", "led_g": "chisel:antiblock:2", "led_y": "chisel:antiblock:11", "led_w": "chisel:antiblock:15",
    "frost": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 1]], "scale": 2},
    "rime": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 2], ["none", 2]], "scale": 1},
    "crystal": {"mix": [["minecraft:stained_glass:3", 3], ["minecraft:stained_glass:9", 2], ["minecraft:packed_ice", 2]], "scale": [2, 6, 2]},
    "soot": {"mix": [["minecraft:concrete:15", 3], ["minecraft:coal_block", 1], ["none", 2]], "scale": 1},
    "strata": cave.STRATA,
    # cast concrete lining: panels with dark joints and two rows of form tie holes. _x runs along x, _z along z
    "panels_x": {"brick": {"mix": [[CONC, 7], ["minecraft:concrete:8", 1]]}, "mortar": CONC_D, "size": [63, 43], "gap": 1, "bond": 0, "plane": "wall", "along": "x"},
    "panels_z": {"brick": {"mix": [[CONC, 7], ["minecraft:concrete:8", 1]]}, "mortar": CONC_D, "size": [63, 43], "gap": 1, "bond": 0, "plane": "wall", "along": "z"},
    "lining_x": {"select": "(mod(x+4096,32)>=15 && mod(x+4096,32)<17 && mod(y+4096,44)>=20 && mod(y+4096,44)<22)", "of": ["panels_x", "gray"]},
    "lining_z": {"select": "(mod(z+4096,32)>=15 && mod(z+4096,32)<17 && mod(y+4096,44)>=20 && mod(y+4096,44)<22)", "of": ["panels_z", "gray"]},
    # the painted dado: flaking, most of all near the floor
    "paint": "minecraft:stained_hardened_clay:9",
    "dado_x": {"select": "rand(floor(x/3),floor(y/2),3) < if(y<5,0.5,0.07)", "of": ["paint", "lining_x"]},
    "dado_z": {"select": "rand(floor(z/3),floor(y/2),4) < if(y<5,0.5,0.07)", "of": ["paint", "lining_z"]},
    "slabs": {"brick": {"mix": [[CONC_D, 6], ["minecraft:concrete:7", 1]]}, "mortar": "minecraft:concrete:15", "size": [47, 47], "gap": 1, "bond": 0, "plane": "floor"},
    "stripe": {"select": "mod(floor((x+z+4096)/3),2)", "of": ["yellow", "black"]},
    "stripe_y": {"select": "mod(floor((x+y+4096)/3),2)", "of": ["yellow", "black"]},
    "stripe_zy": {"select": "mod(floor((z+y+4096)/3),2)", "of": ["yellow", "black"]},
    # paint on the floor, worn by boots and wheels
    "worn_stripe": {"select": "rand(floor(x/2),floor(z/2),5) < 0.22", "of": ["stripe", "slabs"]},
    "worn_yellow": {"select": "rand(floor(x/2),floor(z/2),6) < 0.3", "of": ["yellow", "slabs"]},
    "worn_white": {"select": "rand(floor(x/2),floor(z/2),7) < 0.35", "of": ["white", "slabs"]},
    "rail_y": {"mix": [["minecraft:concrete:4", 9], ["minecraft:concrete:7", 1]], "scale": 1},
    "mesh": {"checker": ["plate", "none"], "size": 1},
    "windings": {"stripes": ["copper", "black"], "axis": "y", "size": [2, 1]},
    "cans": {"stripes": ["lgray", "lgray", "blue"], "axis": "y", "size": [5, 3, 2]},
    "sheds": {"stripes": ["brown", "white"], "axis": "y", "size": [1, 1]},
})


class Mod(object):
    """One bit model addressed in world blocks (fractions allowed): positions are turned into bits from the origin."""

    def __init__(self, x, y, z):
        self.o, self.ops = (x, y, z), []

    def p(self, x, y, z):
        return [(x - self.o[0]) * 16.0, (y - self.o[1]) * 16.0, (z - self.o[2]) * 16.0]

    def box(self, a, b, mat=None, **kw):
        """A box from corner a to corner b."""
        self.ops.append(box(self.p(*a), [(b[i] - a[i]) * 16.0 for i in range(3)], mat, **kw))

    def line(self, a, b, r, mat, **kw):
        self.ops.append(line(self.p(*a), self.p(*b), r, mat, **kw))

    def path(self, points, r, mat, **kw):
        self.ops.append(path([self.p(*q) for q in points], r, mat, **kw))

    def cyl(self, base, r, h, mat, axis="y", **kw):
        self.ops.append(cyl(self.p(*base), r, h, mat, axis=axis, **kw))

    def prism(self, points, axis, start, depth, mat=None, **kw):
        """points: world pairs in the plane across the axis (z: x,y; y: x,z; x: z,y). start, depth: blocks along it."""
        i, j = {"z": (0, 1), "y": (0, 2), "x": (2, 1)}[axis]
        k = {"z": 2, "y": 1, "x": 0}[axis]
        o = {"type": "prism", "points": [[(u - self.o[i]) * 16.0, (w - self.o[j]) * 16.0] for (u, w) in points], "axis": axis,
             "from": (start - self.o[k]) * 16.0, "depth": depth * 16.0}
        if mat:
            o["mat"] = mat
        o.update(kw)
        self.ops.append(o)

    def expr(self, a, b, inside, mat=None, **kw):
        """inside is written in bits from corner a."""
        self.ops.append(expr(self.p(*a), [(b[i] - a[i]) * 16.0 for i in range(3)], inside, mat, **kw))

    def put(self, ops, x, y, z, rotate=None, **kw):
        """A list of ops in bits, with their own origin set down at a world position."""
        self.ops.append(group(ops, move=self.p(x, y, z), rotate=rotate, pivot=[0, 0, 0], **kw))

    def add(self, *ops):
        self.ops.extend(ops)

    def build(self, name, edit=True):
        o = self.o
        return detail(list(o), self.ops, materials=M, edit=edit, name=name, vars={"wx": o[0] * 16, "wy": o[1] * 16, "wz": o[2] * 16})


def h_beam(m, a, b, mat="gray", w=6, d=6):
    """A rolled H section from a to b (world blocks, centre line), along one axis; w across the flanges, d over them."""
    ax = [i for i in range(3) if a[i] != b[i]][0]
    hw, hd = w / 32.0, d / 32.0
    if ax == 1:                       # column: flanges face x
        for dx in (-hd, hd - 1 / 16.0):
            m.box([a[0] + dx, a[1], a[2] - hw], [a[0] + dx + 1 / 16.0, b[1], a[2] + hw], mat)
        m.box([a[0] - hd, a[1], a[2] - 1 / 16.0], [a[0] + hd, b[1], a[2] + 1 / 16.0], mat)
    else:                             # beam: flanges top and bottom
        side = [0, 0, 0]
        side[2 - ax] = hw
        web = [0, 0, 0]
        web[2 - ax] = 1 / 16.0
        for dy in (-hd, hd - 1 / 16.0):
            m.box([a[0] - side[0], a[1] + dy, a[2] - side[2]], [b[0] + side[0], a[1] + dy + 1 / 16.0, b[2] + side[2]], mat)
        m.box([a[0] - web[0], a[1] - hd, a[2] - web[2]], [b[0] + web[0], a[1] + hd, b[2] + web[2]], mat)


def bolts(points, size=1.5, h=1.5, mat="black"):
    """Bolt heads as little boxes; points in bits, centre of the base."""
    return [box([px - size / 2.0, py, pz - size / 2.0], [size, h, size], mat) for (px, py, pz) in points]


# ---------------------------------------------------------------- shell
def in_rock(x, z):
    """The corner by the freight tunnel, where the lining was never finished: lift.py cuts its rock through there."""
    return (x <= 15 and z <= BZ) or (x == X0 and z <= 110)


def shell():
    """Stone into the old cavern, then the chamber: a box of concrete with the corner at the tunnel mouth left as rock."""
    fill([X0, OLD[1], 104], [OLD[2], OLD[3], 110], STONE)             # west of x = 10 these rows belong to lift.py
    fill([OLD[0], OLD[1], 111], [OLD[2], OLD[3], OLD[4]], STONE)
    v = Vox()
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            inside = X0 < x < X1 and Z0 < z < Z1
            for y in range(FY - 1, CEIL + 1):
                if z == Z0 and 19 <= x <= 25 and y >= DECK:
                    continue                                          # the passage from the corridor
                if inside and FY <= y < CEIL:
                    v.set(x, y, z, "minecraft:air")
                elif in_rock(x, z) and y >= FY:
                    v.set(x, y, z, STONE)
                else:
                    v.set(x, y, z, CONC_D if y == FY - 1 else CONC)
    for z in range(104, BZ):                                          # the way in from the tunnel mouth
        v.set(X0, DECK, z, TYR)
        for y in range(Y, Y + 4):
            v.set(X0, y, z, "minecraft:air")
    v.flush("chamber")
    rock()
    lining()
    paving()


def rock():
    """The unlined corner: faces hewn back in small steps, the strata of the cave painted on."""
    m = Mod(X0, FY, Z0)
    cell = "floor((%s+%d)/4)"
    for a, b, inside in (
            ([X0, FY, 104], [X0 + 1, CEIL, 111], "x > 15 - 6*rand(%s,%s,1)" % (cell % ("y", 0), cell % ("z", 0))),          # west wall
            ([11, FY, Z0], [16, CEIL, Z0 + 1], "z > 15 - 6*rand(%s,%s,2)" % (cell % ("x", 0), cell % ("y", 0))),            # north wall
            ([11, CEIL, 104], [16, CEIL + 1, BZ + 1], "y < 7*rand(%s,%s,3)" % (cell % ("x", 0), cell % ("z", 0))),           # ceiling
            ([X0, Y + 4, 104], [X0 + 1, Y + 5, BZ], "y < 9*rand(%s,%s,4)" % (cell % ("x", 0), cell % ("z", 0))),             # head of the mouth
            ([X0, Y, BZ], [X0 + 1, Y + 5, BZ + 1], "z < 8*rand(%s,%s,5)" % (cell % ("x", 0), cell % ("y", 0)))):             # its south jamb
        m.expr(a, b, inside, op="cut")
    for a, b in (([X0, FY, Z0], [X0 + 1, CEIL + 1, 111]), ([11, FY, Z0], [16, CEIL + 1, Z0 + 1]), ([11, CEIL, 104], [16, CEIL + 1, BZ + 1])):
        m.box(a, b, "strata", op="paint", only="minecraft:stone:0")
    m.build("rock corner", edit=True)


def lining():
    """Walls as cast panels with tie holes and a flaking dado, steel ribs on the long walls, beams under the ceiling."""
    for name, a, b, mat in (
            ("west wall", [X0, FY, 111], [X0 + 1, CEIL, Z1], "z"), ("east wall", [X1, FY, Z0 + 1], [X1 + 1, CEIL, Z1], "z"),
            ("south wall", [X0 + 1, FY, Z1], [X1, CEIL, Z1 + 1], "x"), ("north wall a", [16, FY, Z0], [19, CEIL, Z0 + 1], "x"),
            ("north wall b", [19, FY, Z0], [26, DECK, Z0 + 1], "x"), ("north wall c", [26, FY, Z0], [X1, CEIL, Z0 + 1], "x")):
        m = Mod(a[0], FY, a[2])
        m.box(a, b, "lining_" + mat)
        m.box(a, [b[0], FY + 1.5, b[2]], "dado_" + mat)
        m.box([a[0], FY + 1.5, a[2]], [b[0], FY + 1.5625, b[2]], "gray")
        m.build(name, edit=False)
    m = Mod(X0 + 1, FY, Z0 + 1)
    for zc in RIBS:
        for x, sx in ((X0 + 1, 1), (X1, -1)):
            xc = x + sx * 3 / 16.0
            h_beam(m, [xc, FY, zc], [xc, CEIL - 0.5, zc])
            m.box([xc - 0.3125, FY, zc - 0.3125], [xc + 0.3125, FY + 0.0625, zc + 0.3125], "plate")
            m.put(bolts([(sx * 3.5, 1, dz) for dz in (-3.5, 3.5)]), xc, FY, zc)
        h_beam(m, [X0 + 1, CEIL - 0.25, zc], [X1, CEIL - 0.25, zc], d=8)
    m.build("ribs")


def paving():
    """The floor as slabs with joints; on it the paint: the striped field zone, the hoist's set-down bay, and the covered
    cable trenches from the gate to the mezzanine column and to the transformer."""
    m = Mod(X0 + 1, FY - 1, Z0 + 1)
    top = FY - 0.0625
    m.box([X0 + 1, FY - 1, Z0 + 1], [X1, FY, Z1], "slabs")
    x1, x2, z1, z2 = ZONE
    for a, b in (([x1, top, z1], [x2, FY, z1 + 0.25]), ([x1, top, z2 - 0.25], [x2, FY, z2]), ([x1, top, z1], [x1 + 0.25, FY, z2]), ([x2 - 0.25, top, z1], [x2, FY, z2])):
        m.box(a, b, "worn_stripe")
    for i, word in enumerate(("FIELD", "ZONE")):                      # read by someone walking up from the north
        q = m.p(19.6, top, 118.6 + i * 0.8)
        m.add(text(word, [q[0] - text_width(word, 2) / 2.0, q[1], q[2]], "worn_white", pixel=2, facing="y", depth=1, rotate=180))
    bx1, bx2, bz1, bz2 = BAY
    for a, b in (([bx1, top, bz1], [bx2, FY, bz1 + 0.125]), ([bx1, top, bz2 - 0.125], [bx2, FY, bz2]), ([bx1, top, bz1], [bx1 + 0.125, FY, bz2]), ([bx2 - 0.125, top, bz1], [bx2, FY, bz2])):
        m.box(a, b, "worn_yellow")
    m.expr([bx1, top, bz1], [bx2, FY, bz2], "mod(x+z,16) < 2", "worn_yellow")
    for a, b in (([26.5, top, 109.0], [27.0, FY, 124.25]), ([25.25, top, 124.25], [31.5, FY, 124.75])):
        m.box([a[0] - 0.0625, top, a[2] - 0.0625], [b[0] + 0.0625, FY, b[2] + 0.0625], "gray")
        m.box(a, b, "grate")
    m.box([30.0, top, 116.0], [30.5, FY, 116.5], "gray")              # floor drain
    m.box([30.0625, top, 116.0625], [30.4375, FY, 116.4375], "grate")
    m.build("paving", edit=False)


ZONE = (17.5, 27.5, 120.0, 128.5)      # the striped rectangle round the gate: x1, x2, z1, z2
BAY = (14.0, 17.5, 109.5, 113.0)       # where the hoist sets its load down


# ---------------------------------------------------------------- mezzanine
RAIL_Z = BZ + 0.6875                   # centre line of the railing on the front edge


def rail_run(m, x1, x2, posts):
    """A straight piece of railing: posts, top rail, knee rail, toe board."""
    for x in posts:
        m.box([x - 0.0625, Y, RAIL_Z - 0.0625], [x + 0.0625, Y + 1.0625, RAIL_Z + 0.0625], "rail_y")
        m.box([x - 0.125, Y, RAIL_Z - 0.125], [x + 0.125, Y + 0.0625, RAIL_Z + 0.125], "plate")
    m.box([x1, Y + 1.0, RAIL_Z - 0.0625], [x2, Y + 1.125, RAIL_Z + 0.0625], "rail_y")
    m.box([x1, Y + 0.5, RAIL_Z - 0.0625], [x2, Y + 0.5625, RAIL_Z + 0.0625], "rail_y")
    m.box([x1, Y, RAIL_Z + 0.125], [x2, Y + 0.1875, RAIL_Z + 0.1875], "gray")


def balcony():
    """The mezzanine at laboratory level across the north end: deck on joists and four columns, railing, the stair down
    along the west wall, the blast screen with the control desk behind it. Empties x = 11..35, z = 104..108 and the stair."""
    fill([X0 + 1, DECK, 104], [X1 - 1, DECK, BZ], TYR)
    fill([X0, DECK, 104], [X0, DECK, BZ - 1], TYR)
    m = Mod(X0 + 1, FY, 104)
    # front row of the deck with its striped nosing, the girder under it, joists, ledger, columns
    m.box([13, DECK, BZ], [X1, Y, BZ + 1], "deck")
    m.box([13, Y - 0.0625, BZ + 0.5], [X1, Y, BZ + 1], "stripe")
    m.box([X0 + 1, Y - 0.0625, BZ + 0.75], [13, Y, BZ + 1], "plate")
    h_beam(m, [X0 + 1, DECK - 0.375, BZ + 0.75], [X1, DECK - 0.375, BZ + 0.75], d=12)
    for x in (13.5, 16.5, 19.5, 22.5, 25.5, 28.5, 31.5, 34.5):
        h_beam(m, [x, DECK - 0.25, 104], [x, DECK - 0.25, BZ + 0.5625], w=4, d=8)
    m.box([X0 + 1, DECK - 0.5, 104], [X1, DECK, 104.125], "gray")
    for x in COLUMNS:
        h_beam(m, [x, FY, BZ + 0.75], [x, DECK - 0.75, BZ + 0.75])
        m.box([x - 0.3125, FY, BZ + 0.4375], [x + 0.3125, FY + 0.0625, BZ + 1.0625], "plate")
        m.put(bolts([(dx, 1, dz) for dx in (-3.5, 3.5) for dz in (-3.5, 3.5)]), x, FY, BZ + 0.75)
        m.box([x - 0.25, DECK - 0.8125, BZ + 0.5], [x + 0.25, DECK - 0.75, BZ + 1], "plate")
    m.build("deck steel")

    m = Mod(X0 + 1, Y, 104)
    rail_run(m, 13.0, 14.0, (13.0625, 13.9375))
    rail_run(m, 20.0, 27.0, (20.0625, 21.5, 23.0, 24.5, 26.0, 26.9375))
    # the hoist's gate in the railing: two heavier posts and two chains
    for x in (14.0625, 16.9375):
        m.box([x - 0.09375, Y, RAIL_Z - 0.09375], [x + 0.09375, Y + 1.125, RAIL_Z + 0.09375], "stripe_y")
    for h, sag in ((1.0, 3), (0.5, 4)):
        m.path([[14.125, Y + h, RAIL_Z], [16.875, Y + h, RAIL_Z]], 0.5, "black", sag=sag)
    # the railing that was flattened from outside: the middle post lies on the deck, the rails torn off it
    m.line([18.5, Y, RAIL_Z], [18.45, Y + 0.3, 107.7], 1.0, "rail_y")
    m.line([17.0, Y + 1.06, RAIL_Z], [18.3, Y + 0.42, 107.85], 1.0, "rail_y")
    m.line([17.0, Y + 0.53, RAIL_Z], [18.6, Y + 0.12, 107.6], 0.75, "rail_y")
    m.line([20.0, Y + 1.06, RAIL_Z], [19.1, Y + 0.72, 108.25], 1.0, "rail_y")
    m.line([20.0, Y + 0.53, RAIL_Z], [19.3, Y + 0.2, 108.9], 0.75, "rail_y")
    m.put([box([0, 0, 0], [26, 1, 3], "gray")], 17.3, Y, 107.1, rotate=-22)
    m.box([18.4, Y, RAIL_Z - 0.125], [18.6, Y + 0.0625, RAIL_Z + 0.125], "plate")
    m.build("railing")
    stair()
    screen()
    desk()


COLUMNS = (13.5, 19.5, 25.5, 31.5)     # under the front girder of the mezzanine


def stair():
    """Twelve half steps down along the west wall, open treads on two stringers, a handrail on the open side."""
    m = Mod(X0 + 1, FY, BZ + 1)
    x1, x2, z1, n = 11.0, 13.0, BZ + 1.0, 12
    m.add({"type": "stairs", "at": m.p(x1 + 0.125, FY, z1), "size": [(x2 - x1 - 0.25) * 16, n * 8, n * 8], "dir": "-z", "steps": n, "open": True, "mat": "grate"})
    for x in (x1 + 0.09, x2 - 0.09):
        m.line([x, Y - 0.3, z1], [x, FY - 0.05, z1 + n / 2.0 - 0.25], 1.5, "gray")
    xr = x2 - 0.0625
    for k in range(0, n + 1, 3):
        zz = min(z1 + k / 2.0 + 0.125, z1 + n / 2.0 - 0.1)
        base = Y - k / 2.0
        m.box([xr - 0.0625, base - 0.4, zz - 0.0625], [xr + 0.0625, base + 1.0625, zz + 0.0625], "rail_y")
    for h, r in ((1.06, 1.0), (0.55, 0.75)):
        m.line([xr, Y + h, z1], [xr, FY + h, z1 + n / 2.0], r, "rail_y")
    m.line([x1 + 0.16, Y + 1.0, z1], [x1 + 0.16, FY + 1.0, z1 + n / 2.0], 1.0, "rail_y")          # on the wall side
    m.build("stair")


def screen():
    """The blast screen on the east wing: plate below, thick glass above, posts braced back to the deck."""
    m = Mod(27, Y, 104)
    x1, x2, zc = 27.0, 35.9375, BZ + 0.625
    m.box([x1, Y, zc - 0.1875], [x2, Y + 0.75, zc + 0.1875], "gray")
    m.box([x1, Y + 0.5, zc + 0.1875], [x2, Y + 0.75, zc + 0.25], "stripe_y")
    m.box([x1, Y + 0.75, zc - 0.0625], [x2, Y + 2.75, zc + 0.0625], "glass")
    m.box([x1, Y + 2.75, zc - 0.1875], [x2, Y + 3.0, zc + 0.1875], "gray")
    for i in range(5):
        x = x1 + i * (x2 - x1 - 0.25) / 4.0
        m.box([x, Y, zc - 0.1875], [x + 0.25, Y + 3.0, zc + 0.1875], "plate")
        m.line([x + 0.125, Y + 1.6, zc - 0.2], [x + 0.125, Y + 0.05, zc - 1.2], 1.0, "plate")
        m.put(bolts([(2, 0, -3), (2, 0, 3)]), x, Y + 3.0, zc)
    m.build("blast screen")


def desk():
    """Control desk behind the screen: the operator sat north of it and looked over it at the gate. Four monitors, a key
    field, the stop button under its guard; three equipment cabinets on the north wall."""
    rng = random.Random(SEED + 521)
    m = Mod(27, Y, 104)
    x1, x2, z1, z2 = 28.5, 33.0, 106.25, 107.25
    m.box([x1, Y, z1 + 0.25], [x2, Y + 0.8125, z2], "gray")
    for x in (x1 + 0.5, x1 + 2.75):                                   # knee holes
        m.box([x, Y, z1 + 0.25], [x + 1.25, Y + 0.6875, z2 - 0.25], op="cut")
    m.box([x1, Y + 0.8125, z1], [x2, Y + 0.875, z2], "plate")
    m.box([x1, Y + 0.875, z2 - 0.375], [x2, Y + 1.625, z2], "gray")
    for i, face in enumerate(("static", "black", "screen", "static")):
        x = x1 + 0.125 + i * 1.09
        m.box([x, Y + 0.9375, z2 - 0.4375], [x + 0.9375, Y + 1.5625, z2 - 0.375], "black")
        m.box([x + 0.0625, Y + 1.0, z2 - 0.5], [x + 0.875, Y + 1.5, z2 - 0.4375], face)
    q = m.p(x1, Y + 0.875, z1)
    keys = []
    for i in range(22):
        for j in range(3):
            if rng.random() < 0.12:
                continue
            keys.append(box([q[0] + 3 + i * 3, q[1], q[2] + 2 + j * 3], [2, 1, 2], rng.choice(("lgray", "lgray", "lgray", "black", "led_g", "led_y", "white"))))
    m.add(*keys)
    m.box([x2 - 0.5, Y + 0.875, z1 + 0.0625], [x2 - 0.125, Y + 0.9375, z1 + 0.4375], "yellow")
    m.cyl([x2 - 0.3125, Y + 0.9375, z1 + 0.25], 2, 2, "led_r")
    m.box([x1 + 2.0, Y + 0.875, z1 + 0.0625], [x1 + 2.5, Y + 0.9, z1 + 0.5], "paper")
    m.cyl([x1 + 1.5, Y + 0.875, z1 + 0.6], 1.5, 3, "white")
    # a chair on its back
    chair = [box([0, 6, 0], [8, 1.5, 8], "black"), box([0, 7.5, 7], [8, 9, 1.5], "black"), cyl([4, 1, 4], 0.8, 5, "plate"),
             box([0.5, 0, 3.5], [7, 1, 1], "plate"), box([3.5, 0, 0.5], [1, 1, 7], "plate")]
    m.put(chair, 30.2, Y + 0.5, 105.9, rotate=[100, 30, 0])
    # cabinets on the north wall, one door hanging open
    for i in range(3):
        cx = 30.75 + i * 1.3125
        m.box([cx, Y, 104], [cx + 1.25, Y + 2.375, 104.5625], "gray")
        m.box([cx + 0.0625, Y + 0.125, 104.5625], [cx + 1.1875, Y + 2.25, 104.625], "black" if i == 1 else "lgray")
        if i == 1:
            m.box([cx + 1.1875, Y + 0.125, 104.5625], [cx + 1.25, Y + 2.25, 105.6], "lgray")
        c = m.p(cx, Y, 104.625)
        for r in range(9):
            for k in range(6):
                if i != 1 and rng.random() < 0.7:
                    m.add(box([c[0] + 3 + k * 2.5, c[1] + 26 - r * 2.5 + (8 if i == 2 else 0), c[2]], [1, 1, 0.5],
                              rng.choice(("led_g", "led_g", "led_y", "black", "black", "led_r"))))
        m.box([cx + 0.1875, Y + 0.3, 104.625], [cx + 1.0625, Y + 0.9, 104.6875], "grate" if i != 1 else "black")
    m.add(text("GATE CONTROL", m.p(27.6, Y + 2.8, 104.0), "black", depth=1))
    m.build("control desk")


# ---------------------------------------------------------------- the gate
XL, XR = GX - AW / 2.0, GX + AW / 2.0                  # jambs of the aperture
ZN, ZS = GZ - FD / 2.0, GZ + FD / 2.0                  # north and south face of the frame
TOP = SILL + AH + FT                                   # top of the lintel
RAILS = (GX - 0.5, GX + 0.5)                           # centre lines of the cart track
EMITTERS = {(20, FY + 1): 1, (20, FY + 3): 1, (24, FY + 1): 1, (24, FY + 3): 0}   # light bars inside the posts: x, y: alive
# The field is a sheet two bits thick. Rows tear sideways, two gratings beat against each other, single cells flicker.
M["field"] = {"select": "if((floor(y)==41 || floor(y)==23) && rand(floor(x/5),y,9) > 0.3, 6,"
                        "if(rand(floor(x/2),y,5) > 0.988, 5,"
                        "if(rand(floor(y/3),2) > 0.8 && mod(x+7*floor(y/3),41) < 26, if(rand(floor(x/3),floor(y/3),8) > 0.5, 2, 3),"
                        "if(rand(floor(y/7),3) > 0.5 && (mod(x,5) < 1) != (mod(x+floor(y/7),6) < 1), 3,"
                        "if(rand(floor(x/2),y,6) > 0.92, 4, if(rand(floor(x/4),floor(y/2),7) > 0.62, 1, 0))))))",
              "of": ["minecraft:concrete:15", "minecraft:obsidian", "minecraft:concrete:10", "minecraft:concrete:11", "minecraft:concrete:7",
                     "minecraft:concrete:0", "minecraft:concrete:3"]}
M["slats"] = {"stripes": ["dsteel", "none"], "axis": "y", "size": [2, 1]}
M["windings_x"] = {"stripes": ["copper", "black"], "axis": "x", "size": [2, 1]}


def collar(m, a, b, axis):
    """A bolted flange pair round a frame segment: a plate three bits proud of the box a..b, nuts on both faces along
    the north, south and outer ledges. axis: the direction the bolts point."""
    e = 0.1875
    if axis == "y":
        n = int(round((b[0] - a[0]) * 4))
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / float(n)
            for z in (a[2] - e / 2, b[2] + e / 2):
                m.box([x - 0.0625, a[1] - 0.09375, z - 0.0625], [x + 0.0625, b[1] + 0.09375, z + 0.0625], "black")
        xo = a[0] - e / 2 if a[0] < GX else b[0] + e / 2
        for i in range(1, 8):
            z = a[2] + (b[2] - a[2]) * i / 8.0
            m.box([xo - 0.0625, a[1] - 0.09375, z - 0.0625], [xo + 0.0625, b[1] + 0.09375, z + 0.0625], "black")
        m.box([a[0] - (e if a[0] < GX else 0), a[1], a[2] - e], [b[0] + (e if a[0] > GX else 0), b[1], b[2] + e], "plate")       # over the shanks
    else:
        for i in range(5):
            y = a[1] + 0.125 + i * 0.25
            for z in (a[2] - e / 2, b[2] + e / 2):
                m.box([a[0] - 0.09375, y - 0.0625, z - 0.0625], [b[0] + 0.09375, y + 0.0625, z + 0.0625], "black")
        for i in range(1, 8):
            z = a[2] + (b[2] - a[2]) * i / 8.0
            m.box([a[0] - 0.09375, b[1] + e / 2 - 0.0625, z - 0.0625], [b[0] + 0.09375, b[1] + e / 2 + 0.0625, z + 0.0625], "black")
        m.box([a[0], a[1], a[2] - e], [b[0], b[1] + e, b[2] + e], "plate")


def gate():
    """The frame: two posts of two segments each, two corner pieces and a lintel, flat sided, flanged and bolted, on
    skid plates anchored to the floor. Windings show in the jambs, cooling jackets sit on the outer sides, the east
    post has lost a cover. Then the field. Empties x = 18..27, z = 122..127 up to the lintel."""
    m = Mod(19, FY, 122)
    xo1, xo2, ch = XL - FT, XR + FT, 1.0
    outer = [(xo1, FY), (xo2, FY), (xo2, TOP - ch), (xo2 - ch, TOP), (xo1 + ch, TOP), (xo1, TOP - ch)]
    yk = SILL + AH - 0.4
    inner = [(XL, SILL), (XR, SILL), (XR, yk), (XR - 0.4, SILL + AH), (XL + 0.4, SILL + AH), (XL, yk)]
    m.prism(outer, "z", ZN, FD, "gray")
    m.prism(inner, "z", ZN - 0.25, FD + 0.5, op="cut")
    # windings behind slots in the jambs and under the lintel
    for xa, xb in ((XL - 0.125, XL), (XR, XR + 0.125)):
        for ya, yb in ((FY + 0.5, FY + 1.75), (FY + 2.375, yk - 0.25)):
            m.box([xa, ya, ZN + 0.375], [xb, yb, ZS - 0.375], "windings")
    m.box([XL + 0.75, SILL + AH, ZN + 0.375], [XR - 0.75, SILL + AH + 0.125, ZS - 0.375], "windings_x")
    # covers, plates and stencils on both faces; the east post's lower cover is off and the windings lie bare
    for zf, zt, sgn in ((ZN - 0.0625, ZN, -1), (ZS, ZS + 0.0625, 1)):
        for xa in (xo1, XR):
            for k, (ya, yb) in enumerate(((FY + 0.5, FY + 1.75), (FY + 2.375, yk - 0.25))):
                if xa == XR and k == 0 and sgn < 0:
                    m.box([xa + 0.1875, ya, ZN], [xa + FT - 0.1875, yb, ZN + 0.25], "windings")
                    m.box([xa + 0.1875, ya, ZN], [xa + FT - 0.1875, ya + 0.125, ZN + 0.25], "black")
                    continue
                m.box([xa + 0.1875, ya, zf], [xa + FT - 0.1875, yb, zt], "lgray")
                for bx in (xa + 0.25, xa + FT - 0.3125):
                    for by in (ya + 0.0625, yb - 0.125):
                        m.box([bx, by, zf - 0.03125 * (1 - sgn)], [bx + 0.0625, by + 0.0625, zt + 0.03125 * (1 + sgn)], "black")
                m.box([xa + 0.4375, yb - 0.5, zf], [xa + 0.8125, yb - 0.1875, zt], "yellow" if k else "stripe_y")
        m.box([XL + 0.5, SILL + AH + 0.25, zf], [XR - 0.5, TOP - 0.25, zt], "lgray")
    q = m.p(GX, SILL + AH + 0.4375, ZN - 0.0625)
    m.add(text("GATE 2", [q[0] - 11.5, q[1], q[2]], "black", depth=1, mirror="x"))
    # flanges between the segments
    for xa, xb in ((xo1, XL), (XR, xo2)):
        for yc in (FY + 2.0625, yk):
            collar(m, [xa, yc - 0.1875, ZN], [xb, yc + 0.1875, ZS], "y")
    for xc in (XL + 0.4, XR - 0.4):
        collar(m, [xc - 0.1875, SILL + AH, ZN], [xc + 0.1875, TOP, ZS], "x")
    # skids, anchors, gussets
    for xa, xb in ((xo1 - 0.375, XL), (XR, xo2 + 0.375)):
        m.box([xa, FY, ZN - 0.5], [xb, FY + 0.125, ZS + 0.5], "plate")
        for x in (xa + 0.125, xb - 0.1875):
            for z in (ZN - 0.375, ZS + 0.3125):
                m.box([x, FY + 0.125, z], [x + 0.125, FY + 0.25, z + 0.125], "black")
        for x in (xa + 0.5, xb - 0.5625):
            for za, zb in ((ZN - 0.4375, ZN), (ZS + 0.4375, ZS)):
                m.prism([(za, FY + 0.125), (zb, FY + 0.125), (zb, FY + 0.9)], "x", x, 0.125, "plate")
    # the sill between the posts: striped edges, slots for the rails
    m.box([XL, FY, ZN - 0.125], [XR, SILL, ZS + 0.125], "plate")
    for za, zb in ((ZN - 0.125, ZN + 0.0625), (ZS - 0.0625, ZS + 0.125)):
        m.box([XL, SILL - 0.0625, za], [XR, SILL, zb], "stripe")
    for x in RAILS:
        m.box([x - 0.125, FY, ZN - 0.25], [x + 0.125, SILL, ZS + 0.25], op="cut")
    # cooling jackets on the outer sides, strapped
    for xa, xb in ((xo1 - 0.3125, xo1), (xo2, xo2 + 0.3125)):
        for ya, yb in ((FY + 0.5, FY + 1.75), (FY + 2.375, yk - 0.25)):
            m.box([xa, ya, ZN + 0.25], [xb, yb, ZS - 0.25], "white")
            for y in (ya + 0.125, yb - 0.1875):
                m.box([xa - 0.0625, y, ZN + 0.1875], [xb, y + 0.0625, ZS - 0.1875], "gray")
    m.box([XL + 0.6, TOP, ZN + 0.25], [XR - 0.6, TOP + 0.25, ZS - 0.25], "white")
    # lifting lugs and the three terminals on the lintel
    for x in (XL - 0.2, XR - 0.15):
        m.box([x, TOP, GZ - 0.25], [x + 0.125, TOP + 0.375, GZ + 0.25], "plate")
        m.box([x - 0.01, TOP + 0.125, GZ - 0.0625], [x + 0.14, TOP + 0.25, GZ + 0.0625], op="cut")
    for z in BUS_Z:
        m.box([BUS_X - 0.125, TOP, z - 0.125], [BUS_X + 0.125, TOP + 0.6, z + 0.125], "sheds")
        m.box([BUS_X - 0.0625, TOP + 0.6, z - 0.0625], [BUS_X + 0.0625, TOP + 0.75, z + 0.0625], "copper")
    # grilles over the light bars in the posts
    for (x, y) in EMITTERS:
        xa = XL if x < GX else XR - 0.0625
        m.box([xa, y + 0.125, GZ - 0.4375], [xa + 0.0625, y + 0.875, GZ + 0.4375], "slats")
    m.prism(inner, "z", GZ - 0.0625, 0.125, "field")
    m.build("gate", edit=False)


BUS_X, BUS_Z = XR + 0.125, (GZ - 0.5, GZ, GZ + 0.5)   # where the busbars land on the lintel's east shoulder


# ---------------------------------------------------------------- power, cooling, hoist
RACKS = ((109.75, "C1"), (113.25, "C2"), (117.0, "C3"))   # capacitor racks on the east wall: first z, label
RACK_X = (33.25, 35.5)
TANK = (32.5, 35.25, 122.75, 125.25)                    # transformer tank: x1, x2, z1, z2
BUS_Y = TOP + 1.0                                        # level of the busbars between gate and transformer
TRAY_Y, PIPE_X = FY + 7.5, 35.4375
HOIST_X = 15.5
M["fins"] = {"stripes": ["gray", "none"], "axis": "x", "size": [1, 1]}
M["hung"] = "minecraft:planks:1"


def crate(w=22, h=16, d=18, label="BOREAS"):
    """A plank crate with battens, stencilled on the north face. Bits, origin at its low corner."""
    o = [box([0, 0, 0], [w, h, d], "wood_l")]
    for x in (0, w - 2):
        o += [box([x, 0, -0.5], [2, h, 1], "wood"), box([x, 0, d - 0.5], [2, h, 1], "wood")]
    o += [box([0, 0, -0.5], [w, 2, d + 1], "wood"), box([0, h - 2, -0.5], [w, 2, d + 1], "wood")]
    if label and text_width(label) < w - 5:
        o.append(text(label, [(w - text_width(label)) / 2.0, (h - 5) / 2.0, 0], "black", depth=1, mirror="x"))
    return o


def rack(m, z0, label, burst):
    """One capacitor rack: three shelves of twelve cans, linked along each row, a mesh guard on the aisle side."""
    x1, x2 = RACK_X
    z1 = z0 + 2.5
    for x in (x1, x2 - 0.125):
        for z in (z0, z1 - 0.125):
            m.box([x, FY, z], [x + 0.125, FY + 4.25, z + 0.125], "gray")
    for k in range(3):
        y = FY + 0.25 + k * 1.25
        m.box([x1, y - 0.0625, z0], [x2, y, z1], "plate")
        q = m.p(x1, y, z0)
        for i in range(3):
            for j in range(4):
                if burst and k == 2 and (i, j) in ((0, 1), (1, 1), (0, 2)):
                    m.add(box([q[0] + 3 + i * 11, q[1], q[2] + 3 + j * 9], [9, 6 + 2 * j, 6], "black"))       # what is left of a can
                    continue
                m.add(box([q[0] + 3 + i * 11, q[1], q[2] + 3 + j * 9], [8, 14, 6], "cans"))
                for t in (1.5, 5.5):
                    m.add(box([q[0] + 3 + i * 11 + t, q[1] + 14, q[2] + 5 + j * 9], [1, 2, 2], "copper"))
        for j in range(4):
            if not (burst and k == 2 and j in (1, 2)):
                m.add(box([q[0] + 4, q[1] + 16, q[2] + 5.5 + j * 9], [31, 1, 1], "copper"))
    m.box([x1, FY + 4.1875, z0], [x2, FY + 4.25, z1], "plate")
    if burst:                                                         # the guard blown off its hinges, leaning on the next rack
        m.put([box([0, 0, 0], [1, 56, 38], "mesh"), box([0, 0, 0], [1, 56, 1.5], "gray"), box([0, 0, 36.5], [1, 56, 1.5], "gray"),
               box([0, 54.5, 0], [1, 1.5, 38], "gray")], x1 - 0.55, FY, z0 + 2.3, rotate=[0, 0, 14])
    else:
        m.box([x1 - 0.0625, FY + 0.25, z0 + 0.125], [x1, FY + 4.0, z1 - 0.125], "mesh")
        m.box([x1 - 0.0625, FY + 0.25, z0 + 0.0625], [x1, FY + 4.0, z0 + 0.1875], "gray")
        m.box([x1 - 0.0625, FY + 0.25, z1 - 0.1875], [x1, FY + 4.0, z1 - 0.0625], "gray")
    q = m.p(x1 - 0.0625, FY + 4.25, z0 + 0.8)
    m.add(box([q[0], q[1], q[2] - 2], [1, 9, 13], "yellow"), text(label, [q[0], q[1] + 2, q[2] + 1], "black", facing="x", depth=1))
    # collector on post insulators
    for z in (z0 + 0.5, z1 - 0.625):
        m.box([34.3125, FY + 4.25, z], [34.4375, FY + 4.5, z + 0.125], "sheds")


def plant():
    """Along the east wall: three capacitor racks (C2 burst), the transformer in its cage, the busbars from there to
    the lintel, the cable tray with its drops, the coolant pipes from the frame round the back and up to the wall
    sleeve towards the cryo plant. Over the west side the monorail hoist with a crate still on the hook."""
    m = Mod(33, FY, 109)
    for i, (z0, label) in enumerate(RACKS):
        rack(m, z0, label, i == 1)
    m.box([34.3125, FY + 4.5, RACKS[0][0] + 0.25], [34.4375, FY + 4.625, RACKS[2][0] + 2.25], "copper")
    m.build("capacitor racks")

    # transformer: tank on skids, radiator banks, conservator, three bushings; a cage with its door ajar
    m = Mod(31, FY, 121)
    x1, x2, z1, z2 = TANK
    for x in (x1 + 0.25, x2 - 0.5):
        m.box([x, FY, z1 - 0.125], [x + 0.25, FY + 0.25, z2 + 0.125], "black")
    m.box([x1, FY + 0.25, z1], [x2, FY + 2.5, z2], "gray")
    for y in (FY + 0.875, FY + 1.75):
        m.box([x1 - 0.0625, y, z1 - 0.0625], [x2 + 0.0625, y + 0.0625, z2 + 0.0625], "black")
    m.box([x1 - 0.0625, FY + 2.5, z1 - 0.0625], [x2 + 0.0625, FY + 2.625, z2 + 0.0625], "plate")
    for za, zb in ((z1 - 0.4375, z1), (z2, z2 + 0.4375)):
        m.box([x1 + 0.25, FY + 0.5, za], [x2 - 0.25, FY + 2.25, zb], "fins")
        m.box([x1 + 0.25, FY + 2.125, za], [x2 - 0.25, FY + 2.25, zb], "gray")
    m.cyl([x1 + 0.5, FY + 3.25, z1 + 0.5], 5, 28, "gray", axis="x")
    for x in (x1 + 0.75, x1 + 1.875):
        m.box([x, FY + 2.625, z1 + 0.4375], [x + 0.125, FY + 3.0, z1 + 0.5625], "plate")
    for i in range(3):
        m.cyl([x1 + 0.6 + i * 0.75, FY + 2.625, z1 + 1.25], 2.5, 13, "sheds")
        m.cyl([x1 + 0.6 + i * 0.75, FY + 2.625 + 13 / 16.0, z1 + 1.25], 1, 2, "copper")
    m.box([x2 - 0.75, FY + 1.0, z1 - 0.5], [x2 - 0.25, FY + 1.5, z1 - 0.4375], "yellow")
    cx1, cx2, cz1, cz2 = 31.75, X1, 121.5, 126.0
    for x, z in ((cx1, cz1), (cx1, cz2 - 0.125), (cx1, 123.0), (cx1, 124.5), (33.75, cz1), (X1 - 0.125, cz1), (33.75, cz2 - 0.125), (X1 - 0.125, cz2 - 0.125)):
        m.box([x, FY, z], [x + 0.125, FY + 3.25, z + 0.125], "gray")
    for z in (cz1, cz2 - 0.125):
        m.box([cx1, FY + 0.125, z + 0.03125], [cx2, FY + 3.125, z + 0.09375], "mesh")
        for y in (FY + 0.0625, FY + 1.625, FY + 3.125):
            m.box([cx1, y, z], [cx2, y + 0.125, z + 0.125], "gray")
    for za, zb in ((cz1, 123.0), (124.625, cz2)):
        m.box([cx1 + 0.03125, FY + 0.125, za], [cx1 + 0.09375, FY + 3.125, zb], "mesh")
        for y in (FY + 0.0625, FY + 1.625, FY + 3.125):
            m.box([cx1, y, za], [cx1 + 0.125, y + 0.125, zb], "gray")
    door = [box([0, 2, 0], [1, 48, 24], "mesh"), box([0, 0, 0], [2, 52, 2], "gray"), box([0, 0, 24], [2, 52, 2], "gray"), box([0, 0, 0], [2, 2, 26], "gray"),
            box([0, 50, 0], [2, 2, 26], "gray"), box([-1, 22, 6], [1, 11, 15], "yellow"), text("20KV", [-1, 25, 6], "black", facing="x", depth=1)]
    m.put(door, cx1, FY + 0.0625, 123.125, rotate=-38)
    m.build("transformer")

    # busbars: three flats from the lintel terminals out to the transformer, hung from the beam over the gate.
    # The northern one arced through at the gate end: a gap, the stub bent down.
    m = Mod(24, FY, 122)
    ty = TOP + 0.75
    for i, z in enumerate(BUS_Z):
        xa = BUS_X + (2.3 if i == 0 else 0)
        m.box([xa, BUS_Y, z - 0.0625], [x1 + 0.5, BUS_Y + 0.1875, z + 0.0625], "copper")
        if i:
            m.box([BUS_X - 0.0625, ty, z - 0.0625], [BUS_X + 0.0625, BUS_Y + 0.1875, z + 0.0625], "copper")
        else:
            m.line([BUS_X, ty, z], [BUS_X + 0.9, ty + 0.1, z - 0.3], 1.0, "copper")
            m.line([xa, BUS_Y + 0.09, z], [xa - 0.5, BUS_Y - 0.45, z + 0.05], 1.0, "copper")
        m.box([x1 + 0.4375, FY + 2.75, z - 0.0625], [x1 + 0.5625, BUS_Y + 0.1875, z + 0.0625], "copper")
        m.box([x1 + 0.375, FY + 2.625, z - 0.125], [x1 + 0.625, FY + 2.875, z + 0.125], "sheds")
    for x in (27.5, 30.5):
        m.box([x - 0.0625, BUS_Y - 0.3125, GZ - 0.75], [x + 0.0625, BUS_Y - 0.1875, GZ + 0.75], "gray")
        for z in BUS_Z:
            m.box([x - 0.0625, BUS_Y - 0.1875, z - 0.0625], [x + 0.0625, BUS_Y, z + 0.0625], "sheds")
        for z in (GZ - 0.6875, GZ + 0.625):
            m.box([x - 0.03125, BUS_Y - 0.3125, z], [x + 0.03125, CEIL - 0.5, z + 0.0625], "black")
    m.build("busbars")

    # the high voltage side: from the bushings up to the collector bar over the racks
    m = Mod(33, FY, 109)
    for i in range(3):
        m.path([[x1 + 0.6 + i * 0.75, FY + 3.55, z1 + 1.25], [34.375, FY + 4.6, RACKS[2][0] + 2.2]], 0.6, "black", sag=4 + 2 * i)
    # cable tray on brackets off the ribs, the cables on it, drops to the racks, the transformer and the desk cabinets
    ta, tb = 34.9375, 35.5625
    m.box([ta, TRAY_Y, 104.25], [ta + 0.0625, TRAY_Y + 0.1875, Z1], "gray")
    m.box([tb - 0.0625, TRAY_Y, 104.25], [tb, TRAY_Y + 0.1875, Z1], "gray")
    m.add(box(m.p(ta, TRAY_Y, 104.25), [10, 1, 1], "gray", array={"count": int((Z1 - 104.25) * 2), "step": [0, 0, 8]}))
    for k, (x, col) in enumerate(((35.05, "black"), (35.17, "black"), (35.29, "red"), (35.38, "black"), (35.47, "blue"))):
        m.box([x, TRAY_Y + 0.0625, 104.3 + 0.2 * (k % 2)], [x + 0.0625, TRAY_Y + 0.125, Z1 - 0.2 - 0.9 * (k % 3)], col)
    for zc in RIBS:
        m.box([ta, TRAY_Y - 0.125, zc - 0.0625], [X1 - 0.375, TRAY_Y, zc + 0.0625], "plate")
        m.line([ta + 0.1, TRAY_Y - 0.1, zc], [X1 - 0.4, TRAY_Y - 0.6, zc], 0.75, "plate")
    for z, y in ((RACKS[0][0] + 1.2, FY + 4.25), (RACKS[1][0] + 1.2, FY + 4.25), (RACKS[2][0] + 1.2, FY + 4.25), (z1 + 2.0, FY + 2.625)):
        m.box([35.125, y, z], [35.25, TRAY_Y, z + 0.125], "black")
    m.box([34.2, TRAY_Y + 0.25, 104.125], [ta + 0.0625, TRAY_Y + 0.4375, 104.3125], "gray")
    m.box([34.2, Y + 2.375, 104.125], [34.3875, TRAY_Y + 0.4375, 104.3125], "gray")
    # coolant: supply and return, one above the other along the wall, clamped at every rib, into the north wall
    for k, col in enumerate(("lblue", "lgray")):
        y = FY + 9.2 + k * 0.35
        m.line([PIPE_X, y, 104.0], [PIPE_X, y, 126.3 + k * 0.3], 1.5, col)
        m.line([PIPE_X, y, 126.3 + k * 0.3], [PIPE_X, FY + 0.3, 126.3 + k * 0.3], 1.5, col)
        m.box([PIPE_X - 0.125, y - 0.125, 104.0], [PIPE_X + 0.125, y + 0.125, 104.0625], "plate")
    for zc in RIBS:
        m.box([PIPE_X - 0.125, FY + 9.0, zc - 0.0625], [X1 - 0.375, FY + 9.75, zc + 0.0625], "plate")
    m.build("tray and pipes")

    # the same two pipes along the floor behind the gate, with risers to the jackets of both posts
    m = Mod(19, FY, 125)
    for k, col in enumerate(("lblue", "lgray")):
        z = 126.3 + k * 0.3
        m.line([19.3 + k * 0.3, FY + 0.3, z], [PIPE_X, FY + 0.3, z], 1.5, col)
        for xp in (XL - FT - 0.16, XR + FT + 0.16):
            xq = xp + (k * 0.3 if xp < GX else -k * 0.3) - (0.29 if xp < GX else -0.29)
            m.line([xq, FY + 0.3, z], [xq, FY + 3.2 - k * 1.9, z], 1.5, col)
            m.line([xq, FY + 3.2 - k * 1.9, z], [xq, FY + 3.2 - k * 1.9, ZS - 0.3], 1.5, col)
            m.put([box([-2.5, 0, -0.5], [5, 1, 1], "red"), box([-0.5, 0, -2.5], [1, 1, 5], "red"), box([-0.5, -2, -0.5], [1, 2, 1], "black")], xq, FY + 0.95, z + 0.15)
    for x in range(20, 35, 2):
        m.box([x + 0.4, FY, 126.15], [x + 0.5, FY + 0.19, 126.75], "gray")
    m.build("coolant run")

    # monorail hoist: beam on rock bolts and under the ceiling beams, trolley, chain, a crate in a sling over the bay
    m = Mod(14, FY, 106)
    by = CEIL - 0.72
    h_beam(m, [HOIST_X, by, 106.5], [HOIST_X, by, 121.75], mat="yellow", w=5, d=7)
    for z in (106.75, 109.0, 110.75):
        m.box([HOIST_X - 0.03125, by + 0.2, z], [HOIST_X + 0.03125, CEIL + 0.3, z + 0.0625], "plate")
        m.box([HOIST_X - 0.125, by + 0.2, z - 0.0625], [HOIST_X + 0.125, by + 0.26, z + 0.125], "plate")
    for z in (106.5, 121.6875):
        m.box([HOIST_X - 0.1875, by - 0.25, z], [HOIST_X + 0.1875, by + 0.22, z + 0.0625], "stripe_y")
    tz = 111.3
    m.box([HOIST_X - 0.25, by - 0.1, tz - 0.3], [HOIST_X - 0.19, by + 0.3, tz + 0.3], "plate")
    m.box([HOIST_X + 0.19, by - 0.1, tz - 0.3], [HOIST_X + 0.25, by + 0.3, tz + 0.3], "plate")
    m.box([HOIST_X - 0.25, by - 0.9, tz - 0.4], [HOIST_X + 0.25, by - 0.3, tz + 0.4], "orange")
    m.box([HOIST_X - 0.3, by - 0.75, tz + 0.4], [HOIST_X + 0.3, by - 0.45, tz + 0.75], "gray")
    m.add(text("2T", m.p(HOIST_X + 0.25, by - 0.72, tz - 0.2), "black", facing="x", depth=1, mirror="z"))
    hook = FY + 4.9
    m.line([HOIST_X, by - 0.9, tz], [HOIST_X, hook, tz], 0.6, "dsteel")
    m.box([HOIST_X - 0.09, hook - 0.25, tz - 0.09], [HOIST_X + 0.09, hook, tz + 0.09], "yellow")
    cw, chh, cd = 22, 16, 18
    cy = hook - 1.9
    m.put(crate(cw, chh, cd), HOIST_X - cw / 32.0, cy, tz - cd / 32.0, rotate=[0, 12, 4])
    for dx in (-0.6, 0.6):
        for dz in (-0.5, 0.5):
            m.line([HOIST_X, hook - 0.25, tz], [HOIST_X + dx, cy + 1.0, tz + dz], 0.75, "black")
    m.path([[HOIST_X + 0.2, by - 0.9, tz + 0.5], [HOIST_X + 0.75, FY + 3.0, tz + 0.9], [HOIST_X + 0.8, FY + 1.7, tz + 1.0]], 0.75, "black")
    m.box([HOIST_X + 0.72, FY + 1.3, tz + 0.92], [HOIST_X + 0.9, FY + 1.7, tz + 1.08], "yellow")
    m.box([HOIST_X + 0.9, FY + 1.5, tz + 0.96], [HOIST_X + 0.96, FY + 1.6, tz + 1.04], "led_g")
    m.box([HOIST_X + 0.9, FY + 1.36, tz + 0.96], [HOIST_X + 0.96, FY + 1.46, tz + 1.04], "led_r")
    m.build("hoist")


# ---------------------------------------------------------------- on the floor
CART = (22.62, 116.4, -7)              # the sample cart where it was left: x, z of its north-west corner, turn


def track():
    """The cart track from the buffer under the mezzanine through the aperture to the buffer behind the gate; clips
    every half block, fishplates every four. The winch at the north end and its slack cable."""
    m = Mod(21, FY, 105)
    z1, z2 = 107.0, 128.0
    for x in RAILS:
        m.box([x - 0.0625, FY, z1], [x + 0.0625, FY + 0.125, z2], "plate")
        m.add(box(m.p(x - 0.125, FY, z1 + 0.25), [4, 1, 1], "dsteel", array={"count": int((z2 - z1) * 2), "step": [0, 0, 8]}))
        m.add(box(m.p(x + 0.0625, FY + 0.03125, z1 + 3.9), [1, 1, 4], "rust", array={"count": 6, "step": [0, 0, 64]}))
    for z in (z1 - 0.25, z2):
        m.box([RAILS[0] - 0.25, FY, z], [RAILS[1] + 0.25, FY + 0.5, z + 0.25], "stripe_y")
        m.box([RAILS[0] - 0.125, FY + 0.5, z + 0.0625], [RAILS[1] + 0.125, FY + 0.5625, z + 0.1875], "black")
    # winch: drum between two cheeks, motor, the cable run out along the track and gone slack
    wz = 105.6
    m.box([GX - 0.5, FY, wz], [GX + 0.5, FY + 0.0625, wz + 0.75], "plate")
    for x in (GX - 0.4375, GX + 0.375):
        m.box([x, FY + 0.0625, wz + 0.125], [x + 0.0625, FY + 0.625, wz + 0.625], "gray")
    m.cyl([GX - 0.375, FY + 0.34, wz + 0.375], 3, 12, "black", axis="x")
    m.box([GX + 0.4375, FY + 0.0625, wz + 0.125], [GX + 0.8, FY + 0.5, wz + 0.5], "orange")
    m.path([[GX, FY + 0.2, wz + 0.5], [GX + 0.03, FY + 0.03, wz + 2.1], [GX - 0.22, FY + 0.03, 110.5], [GX + 0.16, FY + 0.03, 113.4],
            [GX + 0.03, FY + 0.03, CART[1] + 0.1]], 0.75, "black")
    m.build("track")


def cart():
    """The sample cart, stopped askew with its south axle off the rails: frame, four wheels, a cradle with the sample
    canister (its south cap gone), the instrument mast, the push bar."""
    o = [box([0, 3, 0], [24, 2, 38], "gray"), box([1, 5, 1], [22, 0.5, 36], "plate"),
         box([0, 3, -1], [24, 2, 1], "stripe_y"), box([0, 3, 38], [24, 2, 1], "stripe_y")]
    for z in (5, 31):
        o += [cyl([2, 2.5, z], 2.5, 2, "black", axis="x"), cyl([20, 2.5, z], 2.5, 2, "black", axis="x"), box([4, 2, z - 0.5], [16, 1, 1], "dsteel")]
    for z in (12, 26):                                                # cradle blocks
        o += [box([6, 5.5, z], [12, 3, 2], "dsteel"), box([9, 6.5, z], [6, 2, 2], op="cut")]
    o += [cyl([12, 10.5, 9], 4, 22, "plate", axis="z", sides=8, phase=22.5), cyl([12, 10.5, 11], 4.4, 2, "lblue", axis="z", sides=8, phase=22.5),
          cyl([12, 10.5, 25], 4.4, 2, "lblue", axis="z", sides=8, phase=22.5), cyl([12, 10.5, 27], 3, 4.5, op="cut", axis="z"),
          box([9, 14, 17], [6, 1, 5], "yellow")]
    o += [box([2, 5.5, 2], [2, 26, 2], "gray"), box([1, 27, 1], [5, 5, 6], "black"), box([2, 28, 7], [3, 3, 1], "tint"), box([3, 32, 2], [1, 3, 1], "led_r")]
    o += [box([1, 5.5, 0], [1, 16, 1], "gray"), box([22, 5.5, 0], [1, 16, 1], "gray"), box([1, 20.5, 0], [22, 1, 1], "rail_y")]
    m = Mod(21, FY, 115)
    m.put(o, CART[0] - 0.75, FY, CART[1], rotate=CART[2])
    m.put([cyl([0, 0, 0], 4.2, 2, "plate", sides=8, phase=22.5), cyl([0, 2, 0], 2, 1, "lblue")], 24.3, FY, 119.6)     # the cap
    m.build("sample cart")


def scaffold():
    """A tube scaffold against the west post, two lifts, planks, a ladder on the north side; the cover of the east post
    is not here, it lies by its post."""
    m = Mod(17, FY, 123)
    x1, x2, z1, z2 = 17.7, 19.2, 123.4, 125.6
    for x in (x1, x2):
        for z in (z1, z2):
            m.box([x - 0.0625, FY + 0.0625, z - 0.0625], [x + 0.0625, FY + 5.3, z + 0.0625], "plate")
            m.box([x - 0.1875, FY, z - 0.1875], [x + 0.1875, FY + 0.0625, z + 0.1875], "gray")
    for y in (FY + 1.9, FY + 3.9, FY + 5.0):
        for z in (z1, z2):
            m.box([x1 - 0.2, y, z - 0.0625], [x2 + 0.2, y + 0.125, z + 0.0625], "plate")
        for x in (x1, x2):
            m.box([x - 0.0625, y - 0.125, z1 - 0.2], [x + 0.0625, y, z2 + 0.2], "plate")
    for k, y in enumerate((FY + 2.025, FY + 4.025)):
        for i in range(4):
            if k == 1 and i == 0:
                continue                                              # a plank short on the top lift
            xa = x1 - 0.05 + i * 0.4
            m.box([xa, y, z1 - 0.3 + 0.1 * (i % 2)], [xa + 0.34, y + 0.125, z2 + 0.25 - 0.15 * (i % 3)], "wood_l")
    for (za, zb), (ya, yb) in (((z1, z2), (FY + 0.1, FY + 1.9)), ((z2, z1), (FY + 2.1, FY + 3.9))):
        m.line([x1, ya, za], [x1, yb, zb], 0.8, "plate")
    m.line([x1, FY + 0.1, z2], [x2, FY + 1.9, z2], 0.8, "plate")
    for x in (x1 + 0.35, x1 + 0.85):                                  # ladder
        m.line([x, FY, z1 - 0.9], [x, FY + 4.6, z1 - 0.1], 0.8, "plate")
    for i in range(1, 17):
        t = i / 17.0
        m.box([x1 + 0.35, FY + 4.6 * t, z1 - 0.9 + 0.8 * t - 0.03], [x1 + 0.85, FY + 4.6 * t + 0.0625, z1 - 0.9 + 0.8 * t + 0.03], "plate")
    m.box([x1 + 0.9, FY + 2.15, z2 - 0.6], [x1 + 1.4, FY + 2.45, z2 - 0.3], "red")              # tool box
    m.box([x1 + 1.05, FY + 2.45, z2 - 0.48], [x1 + 1.25, FY + 2.5, z2 - 0.42], "black")
    m.cyl([x1 + 0.5, FY + 4.15, z1 + 0.6], 3.5, 2, "black", hollow=1.2)                         # a coil of cable
    m.build("scaffold")


def stores():
    """What stands about: the pallet in the hoist bay, the stack by the west wall, three drums, the east post's cover,
    two crates that were dragged out of the stack, two work lights (one on its side)."""
    m = Mod(11, FY, 109)
    pal = [box([0, 3, 0], [26, 1, 20], "wood_l")] + [box([0, 0, z], [26, 3, 2], "wood") for z in (0, 9, 18)]
    m.put(pal, 14.9, FY, 110.4, rotate=4)
    m.put(crate(), 15.0, FY + 0.25, 110.5, rotate=4)
    for (x, y, z, r, lab) in ((11.3, 0, 117.2, 0, "BOREAS"), (11.35, 0, 118.6, 2, "BOREAS"), (11.3, 1.0, 117.9, -3, "BOREAS"), (11.4, 0, 120.4, 0, "")):
        m.put(crate(label=lab), x, FY + y, z, rotate=90 + r)
    for (x, z, col) in ((11.6, 122.3, "blue"), (12.3, 122.9, "blue"), (11.55, 123.3, "red")):
        m.cyl([x, FY, z], 4.5, 14, col)
        m.cyl([x, FY + 0.3, z], 4.8, 1, "plate")
        m.cyl([x, FY + 0.875, z], 4.8, 1, "plate")
    m.put(crate(), 16.4, FY, 116.3, rotate=24)                        # dragged
    m.put(crate(20, 14, 16, ""), 18.9, FY, 114.2, rotate=[0, -33, 0])
    m.put(crate(18, 14, 16, ""), 18.3, FY + 0.05, 112.9, rotate=[84, 15, 0])
    m.build("stores")
    m = Mod(18, FY, 119)
    cover = [box([0, 0, 0], [14, 20, 1], "lgray")] + [box([bx, by, 0.5], [1, 1, 1], "black") for bx in (1, 12) for by in (1, 18)]
    m.put(cover, 25.9, FY, 122.9, rotate=[-18, 0, 0])
    for (x, z, up) in WORK_LIGHTS:
        if up:
            for a, b in (((-0.3, -0.3), (0, 0)), ((0.3, -0.25), (0, 0)), ((0, 0.35), (0, 0))):
                m.line([x + a[0], FY, z + a[1]], [x + b[0], FY + 0.9, z + b[1]], 0.75, "black")
            m.box([x - 0.0625, FY + 0.9, z - 0.0625], [x + 0.0625, FY + 2.0, z + 0.0625], "yellow")
        else:
            m.line([x, FY + 0.08, z], [x + 1.7, FY + 0.08, z + 0.5], 0.8, "yellow")
            m.box([x + 1.6, FY, z + 0.3], [x + 2.0, FY + 0.3, z + 0.75], "black")
            m.box([x + 1.65, FY + 0.3, z + 0.35], [x + 1.95, FY + 0.36, z + 0.7], "white")
    m.build("cover and lights")


WORK_LIGHTS = ((19.5, 121.5, 1), (26.5, 121.5, 1), (24.3, 117.9, 0))   # x, z of the mast, standing


def floor():
    track()
    cart()
    scaffold()
    stores()


# ---------------------------------------------------------------- what happened
M["floe"] = {"mix": [["minecraft:packed_ice", 5], ["minecraft:ice", 2], ["minecraft:snow", 1]], "scale": 4}
M["crystal_core"] = "chisel:antiblock:6"
# Rime on the frame grows out of the aperture like the ice on the floor: solid next to the opening, ending in rows of
# unequal length (rows beside the jambs, columns over the head and up from the floor). GROW is written for a model whose
# origin is (19, FY, 122). The same rule recolours every material of the frame.
GROW = ("(max(max(%g-x,x-%g),y-%g) < 1+10*rand(if(max(%g-x,x-%g) > y-%g,floor(y/2),floor(x/2)+500),77)"
        " || y < 2+7*rand(floor(x/3),floor(z/3),78)*(abs(x-%g) < 46))"
        % ((XL - 19) * 16, (XR - 19) * 16, (SILL + AH - FY) * 16, (XL - 19) * 16, (XR - 19) * 16, (SILL + AH - FY) * 16, (GX - 19) * 16))
for _name, _base in (("fr_gray", "gray"), ("fr_plate", "plate"), ("fr_lgray", "lgray"), ("fr_yellow", "yellow")):
    M[_name] = {"select": GROW, "of": [_base, "frost"]}
M["fr_col"] = {"select": "rand(floor(y/2),5) < 0.7 && rand(floor(x/2),floor(y/2),floor(z/2)) < 0.8", "of": ["gray", "frost"]}
M["sooted"] = {"select": "rand(floor(x/2),floor(y/2),floor(z/2)+7) < 0.75", "of": ["gray", "black"]}
M["sooted_p"] = {"select": "rand(floor(x/2),floor(y/2),floor(z/2)+7) < 0.75", "of": ["plate", "black"]}


def crystals(rng, n=5, size=1.0):
    """A cluster of six sided ice crystals growing from the origin along +y, as in the cave and the lift shaft."""
    o = []
    for _ in range(n):
        h, r = rng.uniform(8, 24) * size, rng.uniform(1.5, 2.8) * size
        c = [{"type": "cylinder", "base": [0, -2, 0], "r": r, "h": h, "sides": 6, "mat": "crystal"},
             {"type": "cone", "base": [0, h - 2, 0], "r": r, "h": r * 1.6, "sides": 6, "mat": "crystal"},
             {"type": "cylinder", "base": [0, -2, 0], "r": max(0.7, r - 1.2), "h": h, "sides": 6, "mat": "crystal_core"}]
        o.append(group(c, rotate=[rng.uniform(-38, 38), rng.uniform(0, 360), rng.uniform(-38, 38)], pivot=[0, 0, 0],
                       move=[rng.uniform(-4, 4) * size, 0, rng.uniform(-4, 4) * size]))
    return o


def patch(m, a, b, mat, seed, fill_=0.6, h=1):
    """A flat patch with a ragged outline on the level a[1]: full in the middle, cells dropping out towards the edge
    of the box a..b. h bits thick, added only where nothing stands."""
    w, d = (b[0] - a[0]) * 8.0, (b[2] - a[2]) * 8.0
    m.expr([a[0], a[1], a[2]], [b[0], a[1] + h / 16.0, b[2]],
           "max(abs(x-%g)/%g,abs(z-%g)/%g) < %g+%g*rand(floor(x/2),floor(z/2),%d)" % (w, w, d, d, fill_, 1 - fill_, seed), mat, op="keep")


def story():
    """Cause and effect, laid over the finished set: ice and crystals out of the aperture, rime on the frame, the trail
    to the mezzanine and over the flattened railing, soot where the bank and the busbar let go, the dead, the scrapes
    behind the dragged crates, paper round the desk. Edits what stands there, so the other parts come first."""
    rng = random.Random(SEED + 522)
    # the frame: frost painted into its skin, thick near the aperture; icicles under the lintel and the flanges
    m = Mod(19, FY, 122)
    a, b = [XL - FT - 0.4, FY, ZN - 0.25], [XR + FT + 0.4, TOP + 0.3, ZS + 0.25]
    for mat, only in (("fr_gray", "minecraft:concrete:7"), ("fr_plate", "chisel:tyrian:15"), ("fr_lgray", "minecraft:concrete:8"), ("fr_yellow", "minecraft:concrete:4")):
        m.box(a, b, mat, op="paint", only=only)
    for _ in range(16):
        x, n = rng.uniform(XL + 0.45, XR - 0.45), rng.choice((3, 4, 6, 9, 13))
        z = rng.choice((ZN + 0.03, ZN + 0.16, ZS - 0.09))
        q = m.p(x, SILL + AH, z)
        m.add({"type": "line", "op": "keep", "from": [int(q[0]) + 0.5, q[1], int(q[2]) + 0.5], "to": [int(q[0]) + 0.5, q[1] - n, int(q[2]) + 0.5],
               "r": 1.0 if n > 6 else 0.75, "r2": 0.4, "mat": "icicle"})
    m.box([BUS_X - 0.4, TOP - 0.7, ZN - 0.25], [XR + FT, TOP + 0.3, GZ - 0.2], "sooted", op="paint", only="minecraft:concrete:7")
    m.box([BUS_X - 0.4, TOP - 0.7, ZN - 0.25], [XR + FT, TOP + 0.3, GZ - 0.2], "sooted_p", op="paint", only="chisel:tyrian:15")
    for (x, y, z, rot, n, size) in ((XL + 0.3, SILL, ZN - 0.15, [-25, 0, 10], 6, 1.0), (XR - 0.45, SILL, ZN + 0.1, [-35, 0, -15], 4, 0.8),
                                    (XR - 0.9, SILL + 1.2, GZ - 0.1, [-78, 0, -8], 5, 1.25), (XL + 0.05, SILL + 2.7, ZN + 0.3, [-55, 0, -50], 4, 0.8),
                                    (GX - 0.2, SILL + AH, ZN + 0.4, [-150, 0, 0], 4, 0.7), (GX - 0.6, SILL, ZS + 0.1, [40, 0, 5], 4, 0.8)):
        m.put(crystals(rng, n, size), x, y, z, rotate=rot)
    m.build("frost on the gate")

    # ice on the floor: tongues of unequal length out of the aperture, in three flat thicknesses, loose cells beyond
    m = Mod(18, FY, 112)
    zb = ZN - 0.125
    tongue = "%g*(0.3+0.7*rand(floor(x/4),31))*max(0,1-abs(x-64)/62)"
    for a, b, far, flip in (([GX - 4, FY, 113.0], [GX + 4, FY + 0.1875, zb], 150, 0), ([GX - 4, FY, ZS + 0.125], [GX + 4, FY + 0.1875, ZS + 3.0], 44, 1)):
        dz = "z" if flip else "(%g-z)" % ((b[2] - a[2]) * 16)
        m.expr(a, b, "(%s < %s && y < 1+(%s < 0.5*%s)+(%s < 0.2*%s)) || (y < 1 && rand(floor(x/3),floor(z/3),21) < 0.22-%s/420)"
               % (dz, tongue % far, dz, tongue % far, dz, tongue % far, dz), "floe", op="keep")
    m.build("ice on the floor")

    # the trail: rime from the ice to the mezzanine column, up the column, across the deck from the flattened railing
    m = Mod(16, FY, 106)
    for i, (xa, za, xb, zb2) in enumerate(((20.3, 112.0, 21.7, 114.2), (19.8, 110.4, 21.1, 112.3), (19.1, 109.1, 20.5, 110.8))):
        patch(m, [xa, FY, za], [xb, FY, zb2], "frost", 23 + i, 0.35)
        m.put(crystals(rng, 3, 0.45), xa + 0.5, FY, za + 0.6)
    m.box([19.1, FY, 108.3], [19.9, DECK, 109.2], "fr_col", op="paint", only="minecraft:concrete:7")
    for i, (xa, za, xb, zb2) in enumerate(((17.3, 107.0, 19.8, 108.6), (16.0, 105.8, 18.0, 107.6))):
        patch(m, [xa, Y, za], [xb, Y, zb2], "frost", 27 + i, 0.4)
    m.put(crystals(rng, 4, 0.5), 18.7, Y, 108.2)
    m.build("trail")

    # the bank: soot up the wall over rack C2 and on its top plate, shards of cans in the aisle
    m = Mod(31, FY, 112)
    z0 = RACKS[1][0]
    m.expr([X1, FY + 3.6, z0 - 0.5], [X1 + 0.0625, FY + 9.5, z0 + 3.0], "rand(floor(z/2),floor(y/2),41) < 1.1-abs(z-28)/34-y/110",
           "black", op="paint", only=CONC)
    m.box([RACK_X[0], FY + 4.1, z0], [RACK_X[1], FY + 4.3, z0 + 2.5], "sooted_p", op="paint", only="chisel:tyrian:15")
    for _ in range(16):
        x, z = rng.uniform(31.3, 33.1), rng.uniform(z0 - 0.3, z0 + 2.8)
        m.put([box([0, 0, 0], [rng.choice((1, 2, 3)), 1, rng.choice((1, 2))], rng.choice(("black", "lgray", "blue", "copper")), op="keep")], x, FY, z, rotate=rng.uniform(0, 90))
    m.build("burst bank")

    # the dead: one by the cart, one at the foot of the stair; blood under them and between the cart and the first
    m = Mod(13, FY, 113)
    m.put(hazmat_body(), 25.4, FY, 114.3, rotate=[0, 118, 0])
    patch(m, [24.5, FY, 113.6], [26.0, FY, 115.3], "blood", 51, 0.5)
    m.line([23.7, FY + 0.03, 117.0], [25.0, FY + 0.03, 115.2], 1.0, "blood_dry", op="keep")
    m.line([23.9, FY + 0.03, 117.3], [25.3, FY + 0.03, 115.3], 0.75, "blood_dry", op="keep")
    m.put(hazmat_body(), 14.6, FY, 115.6, rotate=[0, -62, 0])
    patch(m, [13.6, FY, 115.8], [15.0, FY, 117.6], "blood", 52, 0.45)
    m.build("the dead")

    # scrapes in the floor paint behind the dragged crates, oil under the transformer
    m = Mod(11, FY - 1, 112)
    for a, b in (((12.7, 117.4), (16.5, 116.5)), ((12.7, 118.3), (16.9, 117.4)), ((12.8, 118.9), (18.9, 114.5)), ((12.8, 119.7), (19.6, 115.0))):
        m.line([a[0], FY - 0.03, a[1]], [b[0], FY - 0.03, b[1]], 0.6, "lgray", op="paint")
    m.expr([32.2, FY - 0.0625, 125.1], [33.6, FY, 126.0], "rand(floor(x/2),floor(z/2),61) < 0.8", "black", op="paint")
    m.build("scrapes")

    # the desk: paper on the deck, rime inside the first pane of the screen
    m = Mod(27, Y, 104)
    for _ in range(18):
        x, z = rng.uniform(27.4, 33.5), rng.uniform(104.8, 106.1)
        m.put([box([0, 0, 0], [3, 0.5, 4], "paper", op="keep")], x, Y, z, rotate=rng.uniform(0, 180))
    m.box([27.25, Y + 0.75, BZ + 0.6875], [29.2, Y + 2.7, BZ + 0.75], "rime", op="keep")
    m.build("desk litter")


# ---------------------------------------------------------------- lights
CEIL_LAMPS = {(18, 110): 1, (28, 110): 0, (18, 114): 0, (28, 114): 1, (18, 118): 1, (28, 118): 0, (18, 122): 0, (28, 122): 1,
              (18, 126): 1, (28, 126): 0, (18, 130): 0, (28, 130): 1, (17, 106): 1, (22, 106): 1, (31, 106): 1}   # x, z: alive
WALL_LAMPS = ((X0, FY + 3, 114), (X0, FY + 3, 122), (X0, FY + 3, 130), (X1, FY + 5, 110), (X1, FY + 5, 118), (X1, FY + 5, 126))   # bulkhead lights
DECK_RODS = ((15, 106), (21, 105), (24, 107), (30, 106))                  # tubes under the mezzanine, between the joists
SILL_LAMPS = ((22, 124), (22, 125))                                       # in the floor under the sill: they shine up through the rail slots


def lights():
    """Every real light block, set last. Chiseled blocks do not shine, so the light comes from sea lanterns (ceiling
    panels, bulkhead lights, the bars inside the gate posts, two under the sill) and end rods (under the mezzanine,
    on the work light masts); bits only frame them."""
    m = Mod(X0 + 1, FY, Z0 + 1)
    for (x, y, z) in WALL_LAMPS:
        xa = X0 + 1 if x == X0 else X1 - 0.0625
        for a, b in (([y - 0.0625, z - 0.0625], [y, z + 1.0625]), ([y + 1, z - 0.0625], [y + 1.0625, z + 1.0625]), ([y, z - 0.0625], [y + 1, z]),
                     ([y, z + 1], [y + 1, z + 1.0625]), ([y + 0.3125, z], [y + 0.375, z + 1]), ([y + 0.625, z], [y + 0.6875, z + 1])):
            m.box([xa, a[0], a[1]], [xa + 0.0625, b[0], b[1]], "gray")
    for (x, z) in CEIL_LAMPS:
        for a, b in (([x - 0.0625, z - 0.0625], [x + 1.0625, z]), ([x - 0.0625, z + 1], [x + 1.0625, z + 1.0625]), ([x - 0.0625, z], [x, z + 1]), ([x + 1, z], [x + 1.0625, z + 1])):
            m.box([a[0], CEIL - 0.0625, a[1]], [b[0], CEIL, b[1]], "gray")
    m.build("lamp frames")
    b = [{"x": x, "y": CEIL, "z": z, "block": "minecraft:sea_lantern" if on else "minecraft:concrete:15"} for (x, z), on in CEIL_LAMPS.items()]
    b += [{"x": x, "y": y, "z": z, "block": "minecraft:sea_lantern"} for (x, y, z) in WALL_LAMPS]
    b += [{"x": x, "y": y, "z": int(GZ), "block": "minecraft:sea_lantern"} for (x, y), on in EMITTERS.items() if on]
    b += [{"x": x, "y": FY - 1, "z": z, "block": "minecraft:sea_lantern"} for (x, z) in SILL_LAMPS]
    b += [{"x": x, "y": DECK - 1, "z": z, "block": "minecraft:end_rod:0"} for (x, z) in DECK_RODS]
    b += [{"x": int(x), "y": FY + 2, "z": int(z), "block": "minecraft:end_rod:1"} for (x, z, up) in WORK_LIGHTS if up]
    call("set_blocks", {"blocks": b})
    print("  lights %d" % len(b))


def effects():
    """Two command blocks under the floor north of the gate keep cold mist drifting off the sill and a few motes in the
    field. Take the redstone blocks beside them away to stop it."""
    cmds = ["particle snowshovel %g %g %g 1.2 0.2 0.5 0.02 3 force" % (GX, SILL + 0.3, ZN - 0.5),
            "particle endRod %g %g %g 1.2 1.7 0.02 0.002 1 force" % (GX, RING[1], ZN + 0.6)]
    blocks = [{"x": 21 + i, "y": FY - 3, "z": 121, "block": "minecraft:repeating_command_block", "nbt": "{Command:\"%s\",auto:0b,TrackOutput:0b}" % c}
              for i, c in enumerate(cmds)]
    call("set_blocks", {"blocks": blocks})
    fill([21, FY - 3, 120], [22, FY - 3, 120], "minecraft:redstone_block", updates=True)
    print("  effects armed")


PARTS = {"shell": shell, "balcony": balcony, "gate": gate, "plant": plant, "floor": floor, "story": story, "lights": lights, "effects": effects}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        print(n, flush=True)
        PARTS[n]()
