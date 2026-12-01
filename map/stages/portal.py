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

    def build(self, name, edit=False):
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
        m.build(name)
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
    m.build("paving")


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
    fill([X0 + 1, FY, 104], [X1 - 1, CEIL - 1, BZ], "minecraft:air")
    fill([X0 + 1, FY, BZ + 1], [13, Y + 2, 115], "minecraft:air")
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
        m.box([a[0] - (e if a[0] < GX else 0), a[1], a[2] - e], [b[0] + (e if a[0] > GX else 0), b[1], b[2] + e], "plate")
        n = int(round((b[0] - a[0]) * 4))
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / float(n)
            for z in (a[2] - e / 2, b[2] + e / 2):
                m.box([x - 0.0625, a[1] - 0.09375, z - 0.0625], [x + 0.0625, b[1] + 0.09375, z + 0.0625], "black")
        xo = a[0] - e / 2 if a[0] < GX else b[0] + e / 2
        for i in range(1, 8):
            z = a[2] + (b[2] - a[2]) * i / 8.0
            m.box([xo - 0.0625, a[1] - 0.09375, z - 0.0625], [xo + 0.0625, b[1] + 0.09375, z + 0.0625], "black")
    else:
        m.box([a[0], a[1], a[2] - e], [b[0], b[1] + e, b[2] + e], "plate")
        for i in range(5):
            y = a[1] + 0.125 + i * 0.25
            for z in (a[2] - e / 2, b[2] + e / 2):
                m.box([a[0] - 0.09375, y - 0.0625, z - 0.0625], [b[0] + 0.09375, y + 0.0625, z + 0.0625], "black")
        for i in range(1, 8):
            z = a[2] + (b[2] - a[2]) * i / 8.0
            m.box([a[0] - 0.09375, b[1] + e / 2 - 0.0625, z - 0.0625], [b[0] + 0.09375, b[1] + e / 2 + 0.0625, z + 0.0625], "black")


def gate():
    """The frame: two posts of two segments each, two corner pieces and a lintel, flat sided, flanged and bolted, on
    skid plates anchored to the floor. Windings show in the jambs, cooling jackets sit on the outer sides, the east
    post has lost a cover. Then the field. Empties x = 18..27, z = 122..127 up to the lintel."""
    fill([18, FY, 122], [27, FY + 7, 127], "minecraft:air")
    m = Mod(18, FY, 122)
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
    q = m.p(GX, SILL + AH + 0.5, ZN - 0.0625)
    m.add(text("GATE 2", [q[0] - text_width("GATE 2", 2) / 2.0, q[1], q[2]], "black", pixel=2, depth=1, mirror="x"))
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
    for x in (XL + 0.1, XR - 0.225):
        m.box([x, TOP, GZ - 0.25], [x + 0.125, TOP + 0.375, GZ + 0.25], "plate")
        m.box([x - 0.01, TOP + 0.125, GZ - 0.0625], [x + 0.14, TOP + 0.25, GZ + 0.0625], op="cut")
    for z in BUS_Z:
        m.box([BUS_X - 0.125, TOP - 0.3, z - 0.125], [BUS_X + 0.125, TOP + 0.6, z + 0.125], "sheds")
        m.box([BUS_X - 0.0625, TOP + 0.6, z - 0.0625], [BUS_X + 0.0625, TOP + 0.75, z + 0.0625], "copper")
    # grilles over the light bars in the posts
    for (x, y) in EMITTERS:
        xa = XL if x < GX else XR - 0.0625
        m.box([xa, y + 0.125, GZ - 0.4375], [xa + 0.0625, y + 0.875, GZ + 0.4375], "slats")
    m.prism(inner, "z", GZ - 0.0625, 0.125, "field")
    m.build("gate")


BUS_X, BUS_Z = XR + FT - 0.5, (GZ - 0.5, GZ, GZ + 0.5)   # where the busbars land on the lintel's east shoulder


# ---------------------------------------------------------------- lights
CEIL_LAMPS = {(18, 110): 1, (28, 110): 0, (18, 114): 0, (28, 114): 1, (18, 118): 1, (28, 118): 0, (18, 122): 0, (28, 122): 1,
              (18, 126): 1, (28, 126): 0, (18, 130): 0, (28, 130): 1, (17, 106): 1, (22, 106): 1, (31, 106): 1}   # x, z: alive
WALL_LAMPS = ((X0, 114), (X0, 122), (X0, 130), (X1, 110), (X1, 118), (X1, 126))                                    # bulkhead lights, y = FY + 3


def lights():
    """Every real light block. Chiseled blocks do not shine, so these are sea lanterns and end rods beside the bits."""
    b = [{"x": x, "y": CEIL, "z": z, "block": "minecraft:sea_lantern" if on else "minecraft:concrete:15"} for (x, z), on in CEIL_LAMPS.items()]
    b += [{"x": x, "y": FY + 3, "z": z, "block": "minecraft:sea_lantern"} for (x, z) in WALL_LAMPS]
    call("set_blocks", {"blocks": b})
    print("  lights %d" % len(b))


PARTS = {"shell": shell, "balcony": balcony, "lights": lights}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        print(n, flush=True)
        PARTS[n]()
