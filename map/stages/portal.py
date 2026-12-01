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


# ---------------------------------------------------------------- lights
CEIL_LAMPS = {(18, 110): 1, (28, 110): 0, (18, 114): 0, (28, 114): 1, (18, 118): 1, (28, 118): 0, (18, 122): 0, (28, 122): 1,
              (18, 126): 1, (28, 126): 0, (18, 130): 0, (28, 130): 1, (14, 106): 1, (22, 106): 1, (31, 106): 1}   # x, z: alive
WALL_LAMPS = ((X0, 114), (X0, 122), (X0, 130), (X1, 110), (X1, 118), (X1, 126))                                    # bulkhead lights, y = FY + 3


def lights():
    """Every real light block. Chiseled blocks do not shine, so these are sea lanterns and end rods beside the bits."""
    b = [{"x": x, "y": CEIL, "z": z, "block": "minecraft:sea_lantern" if on else "minecraft:concrete:15"} for (x, z), on in CEIL_LAMPS.items()]
    b += [{"x": x, "y": FY + 3, "z": z, "block": "minecraft:sea_lantern"} for (x, z) in WALL_LAMPS]
    call("set_blocks", {"blocks": b})
    print("  lights %d" % len(b))


PARTS = {"shell": shell, "lights": lights}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        print(n, flush=True)
        PARTS[n]()
