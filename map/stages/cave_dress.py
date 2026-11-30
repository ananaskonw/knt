"""Stage 41: everything inside the shaft and the cave. Floors, dripstone and ice, the frozen pond, crystals, the crack
with its bridge, old timbering, the explorers' camp, cables and lamps, the blood trail.

All models are edits of the carved rock (op keep fills only free cells), so they follow the real walls.
Run: python3 cave_dress.py [zone ...]     zones: shaft camp passage_b gallery timbers squeeze grotto tunnel lights (default: all)
"""
import math
import random
import sys

from cave import FLAT, LADDER, P, floor_y
from common import SEED, call, detail
from kit import box, cyl, expr, group, line, mats, path, sphere, text

CHAIN = ["A", "B", "C", "D", "E", "F", "Gp", "H"]
M = mats({
    "sediment": {"mix": [["minecraft:gravel", 3], ["minecraft:dirt:1", 2], ["minecraft:stone:5", 1], ["minecraft:cobblestone", 1]], "scale": 2, "smooth": 2},
    "rubble": {"mix": [["minecraft:dirt", 4], ["minecraft:gravel", 3], ["minecraft:stone", 2], ["quartz", 1], ["minecraft:snow", 1], ["conc", 1]], "scale": 2},
    "drip": {"mix": [["minecraft:stone:5", 3], ["minecraft:stone", 2], ["chisel:limestone2:7", 1]], "scale": [2, 5, 2]},
    "pond": {"mix": [["minecraft:ice", 5], ["minecraft:packed_ice", 2]], "scale": 5, "smooth": 4},
    "frost": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 1]], "scale": 2},
    "crystal": {"mix": [["minecraft:stained_glass:3", 3], ["minecraft:stained_glass:9", 2], ["minecraft:sea_lantern", 2], ["minecraft:packed_ice", 1]], "scale": [2, 6, 2]},
    "crystal_core": "chisel:antiblock:6",
    "void": {"mix": [["chisel:voidstone:0", 3], ["minecraft:obsidian", 2], ["chisel:energizedvoidstone:0", 1]], "scale": 2},
    "void_glow": "chisel:antiblock:5",
    "timber": "minecraft:log:1",
    "plank": {"mix": [["minecraft:planks:1", 3], ["minecraft:planks:5", 1]], "scale": [16, 2, 3]},
    "rope": "minecraft:planks:2",
    "hazmat": "minecraft:concrete:4",
    "cable": "minecraft:coal_block",
})


class Zone:
    """A box of the world edited by one detail call. b() turns world block coordinates into model bits."""

    def __init__(self, lo, hi):
        self.lo = [int(math.floor(v)) for v in lo]
        self.hi = [int(math.ceil(v)) for v in hi]
        self.ops = []

    def b(self, x, y, z):
        return [(x - self.lo[0]) * 16, (y - self.lo[1]) * 16, (z - self.lo[2]) * 16]

    def add(self, *ops):
        self.ops.extend(ops)

    def wexpr(self, lo, hi, inside, mat, op="keep"):
        """An expr shape over a world box; X, Y, Z in the expression are world bits."""
        lo = [math.floor(v) for v in lo]
        hi = [math.ceil(v) for v in hi]
        e = inside.replace("X", "(x+%d)" % (lo[0] * 16)).replace("Y", "(y+%d)" % (lo[1] * 16)).replace("Z", "(z+%d)" % (lo[2] * 16))
        self.ops.append({"type": "expr", "op": op, "at": self.b(*lo), "size": [(hi[i] - lo[i]) * 16 for i in range(3)], "inside": e, "mat": mat})

    def at(self, ops, x, y, z, rotate=None, op=None):
        g = group(ops, move=self.b(x, y, z), rotate=rotate)
        if op:
            g["op"] = op
        self.ops.append(g)

    def build(self, name):
        if self.ops:
            detail(self.lo, self.ops, materials=M, edit=True, name=name)


# ---------------------------------------------------------------- geometry helpers
def _proj(x, z, a, b):
    ax, _, az, _ = P[a]
    bx, _, bz, _ = P[b]
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
    return t, math.hypot(x - ax - t * dx, z - az - t * dz)


def nearest(x, z):
    best = None
    for a, b in zip(CHAIN, CHAIN[1:]):
        t, d = _proj(x, z, a, b)
        r = P[a][3] + (P[b][3] - P[a][3]) * t
        if best is None or d - r < best[0]:
            best = (d - r, a, b, t, d, r)
    return best


def walk_y(x, z):
    """Top of the floor fill at a point of the main passage."""
    _, a, b, t, _, _ = nearest(x, z)
    return floor_y(a) + (floor_y(b) - floor_y(a)) * t + 0.22


def ceil_y(x, z):
    _, a, b, t, d, r = nearest(x, z)
    cy = P[a][1] + (P[b][1] - P[a][1]) * t
    return cy + math.sqrt(max(0.0, r * r - d * d))


def floors():
    """Levels the passage floors with gravel and dirt, sloping from chamber to chamber."""
    for a, b in zip(CHAIN, CHAIN[1:]):
        ax, _, az, ra = P[a]
        bx, _, bz, rb = P[b]
        fa, fb = floor_y(a), floor_y(b)
        r = max(ra, rb) + 1.5
        lo = [min(ax, bx) - r, min(fa, fb) - 2.2, min(az, bz) - r]
        hi = [max(ax, bx) + r, max(fa, fb) + 0.7, max(az, bz) + r]
        z = Zone(lo, hi)
        dx, dz = (bx - ax) * 16, (bz - az) * 16
        t = "clamp(((X-%g)*%g+(Z-%g)*%g)/%g,0,1)" % (ax * 16, dx, az * 16, dz, dx * dx + dz * dz)
        z.wexpr(lo, hi, "Y < %g+%g*%s+2.5+2.5*noise(X/19,Z/19)" % (fa * 16, (fb - fa) * 16, t), "sediment")
        z.build("floor %s-%s" % (a, b))


def dripstone(zone, rng, a, b, count, ice=0.0, long=1.0):
    """Stalactites and a few stalagmites along one stretch of passage."""
    for _ in range(count):
        t = rng.random()
        cx = P[a][0] + (P[b][0] - P[a][0]) * t
        cz = P[a][2] + (P[b][2] - P[a][2]) * t
        r = P[a][3] + (P[b][3] - P[a][3]) * t
        ang, rad = rng.uniform(0, 6.283), r * math.sqrt(rng.random()) * 0.85
        x, z = cx + rad * math.cos(ang), cz + rad * math.sin(ang)
        mat = "icicle" if rng.random() < ice else "drip"
        if rng.random() < 0.72:
            n = rng.choice((5, 7, 9, 12, 16, 22, 30, 40)) * long
            top = zone.b(x, ceil_y(x, z) + 1.1, z)
            zone.add({"type": "line", "op": "keep", "from": top, "to": [top[0] + rng.uniform(-1, 1), top[1] - 18 - n, top[2] + rng.uniform(-1, 1)],
                      "r": 1.3 + n / 14.0, "r2": 0.45, "mat": mat})
        else:
            n = rng.choice((4, 6, 8, 11, 15, 20)) * long
            base = zone.b(x, walk_y(x, z) - 0.3, z)
            zone.add({"type": "line", "op": "keep", "from": base, "to": [base[0], base[1] + 5 + n, base[2]], "r": 1.6 + n / 9.0, "r2": 0.5, "mat": mat})


def hazmat_body():
    """A figure in a yellow suit lying on its back along +x, feet at the origin. About 30 x 5 x 12 bits."""
    return [box([-3, 0, 1], [3.5, 3.5, 3], "black"), box([-3, 0, 6], [3.5, 3.5, 3], "black"),
            box([0, 0, 1], [13, 3, 3], "hazmat"), box([0, 0, 6], [13, 3, 3], "hazmat"),
            box([13, 0, 0], [11, 4.5, 10], "hazmat"), box([13, 0.5, -3], [10, 3, 3], "hazmat"), box([14, 0.5, 10], [10, 3, 3], "hazmat"),
            box([22, 0, -3.5], [3, 3, 3.5], "black"), box([23, 0, 10], [3, 3, 3.5], "black"),
            sphere([27.5, 3.5, 5], 3.8, "hazmat"), box([28, 3, 3], [3.5, 2.5, 4], "tint"),
            box([15, 4.5, 2], [6, 1, 6], "gray"), box([13, 2, 4.5], [11, 2.6, 1], "gray")]


# ---------------------------------------------------------------- zones
def shaft():
    rng = random.Random(SEED + 50)
    z = Zone([3, 64, -49], [12, 99, -41])
    # the rope from the counter, down to the ledge
    z.add({"type": "path", "op": "keep", "points": [z.b(7.47, 99.0, -45.4), z.b(7.42, 93, -45.32), z.b(7.36, 88, -45.26), z.b(7.3, 84.3, -45.2)], "r": 0.8, "mat": "rope"})
    z.add({"type": "sphere", "op": "keep", "center": z.b(7.3, 84.2, -45.2), "r": 1.6, "mat": "rope"})
    # blood running down the wall below the hole, fading out
    z.wexpr([9.6, 86, -44.2], [12, 98.9, -42.6], "rand(Z,Y/3) > 0.45+0.03*(1580-Y)/16 && noise(Z/2.5,Y/9) > 0.42", "blood_dry", op="paint")
    # ice on the upper walls where the cold comes down, icicles on every lip
    z.wexpr([6, 88, -48], [12, 98.9, -42], "noise(X/9,Y/14,Z/9) > 0.66", "ice", op="paint")
    for _ in range(46):
        ang = rng.uniform(0, 6.283)
        y = rng.uniform(70, 97.5)
        rr = rng.uniform(1.5, 2.3)
        x, zz = 9.0 + rr * math.cos(ang), -45.0 + rr * math.sin(ang)
        if abs(x - 8.5) < 0.8 and zz < -46:
            continue
        n = rng.choice((4, 6, 8, 11, 15))
        top = z.b(x, y, zz)
        z.add({"type": "line", "op": "keep", "from": top, "to": [top[0], top[1] - n, top[2]], "r": 1.0 + n / 15.0, "r2": 0.4, "mat": "icicle"})
    # brackets that hold the ladder, every few metres
    for y in range(62, 98, 4):
        b0 = z.b(8, y + 0.4, -47)
        z.add(box([b0[0] - 1.5, b0[1], b0[2]], [1.5, 2, 3], "rust", op="keep"), box([b0[0] + 16, b0[1], b0[2]], [1.5, 2, 3], "rust", op="keep"))
    # the ledge: someone in a suit who got this far, a crate, a pack
    fy = P["ledge"][1] - P["ledge"][3] / 1.5 + 0.2
    z.wexpr([3.4, fy - 1.2, -47.4], [7.4, fy + 0.2, -42.6], "Y < %g+2*noise(X/9,Z/9)" % (fy * 16), "sediment")
    body = hazmat_body()
    z.at([group(body, rotate=[0, 0, 0])], 4.35, fy + 0.12, -46.2, rotate=[0, -78, 0], op="keep")
    z.at([box([0, 0, 0], [9, 8, 9], "wood"), box([-0.5, 2, -0.5], [10, 1, 10], "wood_d"), box([-0.5, 6, -0.5], [10, 1, 10], "wood_d")], 4.5, fy + 0.12, -44.1, rotate=[0, 15, 0], op="keep")
    z.at([box([0, 0, 0], [6, 7, 4], "green"), box([1, 7, 1], [4, 1.5, 2], "green"), box([0.5, 1, 4], [5, 3, 1.5], "gray")], 5.5, fy + 0.12, -44.6, rotate=[0, -30, 0], op="keep")
    z.wexpr([3.6, fy, -47], [6.8, fy + 0.2, -45], "Y < %g+1 && noise(X/3,Z/3) > 0.55" % (fy * 16), "blood_dry", op="paint")
    z.build("shaft")
    call("set_blocks", {"blocks": [{"x": 5, "y": 83, "z": -44, "block": "minecraft:end_rod:1"}]})


def camp():
    """Drop chamber: the heap that came down with the floor, and what the first people down here left."""
    rng = random.Random(SEED + 51)
    f = floor_y("A")
    z = Zone([4, f - 2, -51], [15, 68, -39])
    z.wexpr([5, f - 0.5, -49], [13, f + 3.2, -41], "Y < %g+34-0.62*len(X-%g,Z+%g)+5*noise(X/7,Z/7)" % (f * 16, 9.3 * 16, 44.6 * 16), "rubble")
    # pieces of the store on the heap
    z.at([box([0, 0, 0], [15, 1.5, 15], "quartz")], 10.1, f + 1.3, -44.0, rotate=[18, 30, -12], op="keep")
    z.at([box([0, 0, 0], [26, 1, 7], "lgray"), box([0, 1, 0], [26, 4, 1], "lgray")], 7.2, f + 1.0, -46.9, rotate=[-15, 55, 20], op="keep")
    for _ in range(18):
        px, pz = rng.uniform(6.5, 11.5), rng.uniform(-47.5, -42.5)
        d = math.hypot(px - 9.3, pz + 44.6)
        z.at([box([0, 0, 0], [rng.choice((2, 3, 4)), rng.choice((2, 3)), rng.choice((2, 3))], rng.choice(("red", "yellow", "blue", "white", "lime")))],
             px, f + max(0.25, 2.1 - 0.62 * d) + 0.05, pz, rotate=[0, rng.randint(0, 179), 0], op="keep")
    # camp against the east wall: crate, bedroll, pack, coil of rope, a cooking tin
    z.at([box([0, 0, 0], [11, 9, 11], "wood"), box([-0.5, 2, -0.5], [12, 1, 12], "wood_d"), box([-0.5, 7, -0.5], [12, 1, 12], "wood_d"),
          text("POLAR", [0.5, 3, 11.1], "black", pixel=1, depth=0.6)], 11.6, f + 0.25, -43.2, rotate=[0, 20, 0], op="keep")
    z.at([cyl([0, 2.2, 0], 2.2, 22, "red", axis="x"), box([0, 0, -3], [22, 1, 6], "blue")], 10.2, f + 0.25, -41.9, rotate=[0, -12, 0], op="keep")
    z.at([box([0, 0, 0], [7, 8, 5], "brown"), box([1, 8, 1], [5, 1.5, 3], "brown"), box([0.5, 1, 5], [6, 4, 1.5], "gray")], 12.3, f + 0.25, -45.0, rotate=[8, 70, 0], op="keep")
    z.add({"type": "torus", "op": "keep", "center": z.b(9.2, f + 0.33, -41.6), "axis": "y", "R": 3.5, "r": 1.0, "mat": "rope"})
    z.at([cyl([0, 0, 0], 1.8, 3, "steel", hollow=0.6), line([1.8, 2.5, 0.5], [5.5, 2.5, 0.5], 0.6, "steel")], 10.6, f + 0.25, -43.4, op="keep")
    # the trail starts here
    z.wexpr([6, f - 0.2, -47], [10, f + 2.6, -42], "noise(X/3.2,Y/3.2,Z/3.2) > 0.8 && len(X-%g,Z+%g) < 16" % (8.2 * 16, 45.4 * 16), "blood_dry", op="paint")
    z.build("camp")
    call("set_blocks", {"blocks": [{"x": 12, "y": int(f) + 1, "z": -42, "block": "minecraft:end_rod:1"}]})


def trail(zone, pts, seed):
    """Dried blood dragged along the floor between the given points."""
    for i, (x, zz) in enumerate(pts):
        y = walk_y(x, zz)
        zone.wexpr([x - 0.6, y - 0.5, zz - 0.6], [x + 0.6, y + 0.25, zz + 0.6],
                   "noise(X/2.6,Z/2.6+%d) > 0.52 && len(X-%g,Z-%g) < 7+3*noise(X/5,%d)" % (seed + i, x * 16, zz * 16, i), "blood_dry", op="paint")


def passage_b():
    rng = random.Random(SEED + 52)
    z = Zone([-4, 56, -42], [10, 66, -30])
    dripstone(z, rng, "A", "B", 14, ice=0.6)
    dripstone(z, rng, "B", "C", 8, ice=0.5)
    trail(z, [(7.0, -42.6), (5.6, -40.8), (4.1, -38.9), (2.4, -36.6), (0.6, -34.9), (-1.2, -33.4)], 3)
    # a boot left behind
    y = walk_y(3.2, -37.6)
    z.at([box([0, 0, 0], [6, 2.5, 3], "black"), box([0, 2.5, 0], [3, 3, 3], "black")], 3.2, y + 0.02, -37.6, rotate=[0, 40, 0], op="keep")
    z.build("passage B")


def gallery():
    """Ice gallery: frozen pond lit from below, something dark in the ice, a frozen fall, columns."""
    rng = random.Random(SEED + 53)
    cx, cy, cz, r = P["C"]
    f = floor_y("C")
    z = Zone([cx - r - 2, f - 3.2, cz - r - 2], [cx + r + 2, cy + r + 2, cz + r + 2])
    lvl = f + 0.62
    # deepen the bed a little, then fill it with ice
    z.wexpr([cx - 5, f - 2.6, cz - 5], [cx + 5, f + 0.4, cz + 5.5],
            "len((X-%g)/1.25,Z-%g)+0.9*(%g-Y) < 62+10*noise(X/21,Z/21)" % ((cx - 0.5) * 16, (cz + 0.4) * 16, f * 16), "none", op="cut")
    # the thing in the ice: a long dark shape with too many limbs, lying on the bed
    tx, tz = cx - 0.6, cz + 0.6
    thing = [{"type": "path", "points": [[0, 2, 0], [10, 3.5, 3], [22, 3, 1], [34, 2.5, -4], [44, 2, -3]], "r": 2.6, "r2": 1.0, "smooth": True, "mat": "void"},
             sphere([-2, 2.5, -0.5], [4.5, 2.8, 3.4], "void"), box([-6, 2, -1.5], [3, 1, 0.8], "void_glow"), box([-6, 2, 0.5], [3, 1, 0.8], "void_glow")]
    for i, (sx, side) in enumerate(((6, 1), (9, -1), (15, 1), (18, -1), (25, 1), (28, -1))):
        thing.append({"type": "path", "points": [[sx, 3, side * 2], [sx + 3, 4.5, side * 8], [sx + 1, 1.5, side * 14], [sx - 3, 0.8, side * 17]], "r": 0.9, "smooth": True, "mat": "void"})
    z.at(thing, tx - 1.2, f - 1.55, tz, rotate=[0, 28, 0], op="keep")
    z.wexpr([cx - 6, f - 2.6, cz - 6], [cx + 6, lvl + 0.1, cz + 6.5], "Y < %g" % (lvl * 16), "pond")
    z.wexpr([cx - 6, lvl - 0.07, cz - 6], [cx + 6, lvl + 0.2, cz + 6.5], "Y < %g+1.4 && noise(X/11,Z/11) > 0.6 && rand(X,Z) > 0.25" % (lvl * 16), "frost")
    # frozen fall out of the side pocket
    c2 = P["C2"]
    z.wexpr([cx - 7.5, f - 0.5, cz - 6.5], [cx - 3, c2[1] + 0.5, cz - 2.5],
            "len(X-(%g+0.55*(%g-Y))-6*noise(Y/19,2),Z-%g) < 9+7*noise(Y/13,X/31)+0.03*(%g-Y)" % ((c2[0] + 4.6) * 16, (c2[1] - 1.0) * 16, (c2[2] + 1.6) * 16, c2[1] * 16), "pond")
    z.wexpr([c2[0] - 2.5, floor_y("C2") - 1, c2[2] - 2.5], [c2[0] + 3, floor_y("C2") + 0.45, c2[2] + 3], "Y < %g+2*noise(X/9,Z/9)" % ((floor_y("C2") + 0.3) * 16), "pond")
    # columns and dripstone, mostly ice in here
    for (px, pz, rr) in ((cx + 3.6, cz - 3.4, 6.5), (cx - 3.9, cz + 3.8, 5), (cx + 4.4, cz + 2.9, 4)):
        base = z.b(px, f - 0.3, pz)
        h = (ceil_y(px, pz) - f + 1.4) * 16
        z.add({"type": "revolve", "op": "keep", "base": base, "axis": "y", "smooth": True, "mat": "drip" if rr > 6 else "icicle",
               "profile": [[rr + 4, 0], [rr, h * 0.12], [rr * 0.55, h * 0.45], [rr * 0.7, h * 0.75], [rr + 5, h]]})
    dripstone(z, rng, "C", "C", 60, ice=0.75, long=1.3)
    dripstone(z, rng, "C", "D", 10, ice=0.4)
    trail(z, [(-3.2, -31.5), (-4.6, -30.1), (-6.2, -22.6), (-9.4, -21.0), (-12.0, -18.4)], 11)
    z.build("ice gallery")
    # light under the ice
    call("set_blocks", {"blocks": [{"x": int(math.floor(cx - 2)), "y": int(math.floor(f - 2.4)), "z": int(math.floor(cz + 1)), "block": "minecraft:sea_lantern"},
                                   {"x": int(math.floor(cx + 2)), "y": int(math.floor(f - 2.4)), "z": int(math.floor(cz - 2)), "block": "minecraft:sea_lantern"}]})


def timbers():
    """Old mine timbering in the passage between the gallery and the squeeze."""
    rng = random.Random(SEED + 54)
    a, b = P["C"], P["D"]
    z = Zone([-21, 53, -22], [-8, 62, -6])
    dx, dz = P["E"][0] - b[0], P["E"][2] - b[2]
    n = math.hypot(dx, dz)
    ux, uz = dx / n, dz / n
    for i in range(4):
        px, pz = b[0] + ux * (i * 2.6 - 3.6), b[2] + uz * (i * 2.6 - 3.6)
        y = walk_y(px, pz)
        ang = math.degrees(math.atan2(uz, ux))
        broken = i == 2
        frame = [box([-2.5, 0, -34], [5, 40, 5], "timber"), box([-2.5, 0, 29], [5, 40 if not broken else 22, 5], "timber"),
                 group([box([-3, 0, -38], [6, 5, 76], "timber")], move=[0, 40, 0], rotate=[-16 if broken else 0, 0, 0], pivot=[0, 0, -36]),
                 box([-1, 6, -33], [2, 30, 2], "plank"), box([-1, 14, 30], [2, 20 if not broken else 6, 2], "plank")]
        z.at(frame, px, y - 0.15, pz, rotate=[0, ang, 0], op="keep")
        if i in (0, 3):
            for k in range(3):
                z.at([box([0, 0, 0], [40, 1.5, 6], "plank")], px - uz * (k - 1) * 0.5 + ux * 0.2, y + 2.55 + 0.02 * k, pz + ux * (k - 1) * 0.5, rotate=[0, ang + rng.randint(-4, 4), 0], op="keep")
    # a warning board nailed to the first frame, a lamp bracket, a broken barrow wheel
    px, pz = b[0] - ux * 3.9, b[2] - uz * 3.9
    y = walk_y(px, pz)
    z.at([box([0, 0, 0], [30, 9, 1.5], "plank"), text("DANGER", [3.5, 2, 1.4], "white", pixel=1, depth=0.8)], px - uz * 1.0, y + 1.5, pz + ux * 1.0, rotate=[0, 62, -6], op="keep")
    z.at([{"type": "torus", "center": [0, 5, 0], "axis": "x", "R": 5, "r": 1, "mat": "rust"}, line([0, 5, -5], [0, 5, 5], 0.7, "rust"), line([0, 0, 0], [0, 10, 0], 0.7, "rust")],
         b[0] + 1.6, walk_y(b[0] + 1.6, b[2] + 1.0) + 0.02, b[2] + 1.0, rotate=[0, 30, 14], op="keep")
    dripstone(z, rng, "D", "E", 8, ice=0.2)
    trail(z, [(-14.2, -14.6), (-14.6, -11.2), (-12.8, -8.8)], 21)
    z.build("timbers")
    call("set_blocks", {"blocks": [{"x": -15, "y": int(walk_y(-15, -12)) + 2, "z": -12, "block": "minecraft:end_rod:0"}]})


def squeeze():
    """The tight stretch under the road: claw marks in the rock and the last of the blood."""
    e = P["E"]
    z = Zone([-13, 53, -8], [0, 60, 5])
    for (x, y, zz, ax, az) in ((-8.6, 56.6, -4.4, 0.4, 0.92), (-5.4, 56.9, 0.3, 0.6, 0.8), (-9.9, 55.9, -1.2, 0.3, 0.95)):
        for k in range(4):
            a = z.b(x + ax * 0.0, y + 0.9 - k * 0.14, zz)
            bb = z.b(x + ax * 1.7, y + 0.3 - k * 0.14, zz + az * 1.7)
            z.add({"type": "line", "op": "cut", "from": a, "to": bb, "r": 0.8})
    trail(z, [(-10.2, -5.6), (-8.0, -3.1), (-5.9, -0.9)], 31)
    z.wexpr([-8.0, 55.0, -3.0], [-6.0, 55.7, -1.0], "noise(X/3,Y/3,Z/3) > 0.66", "blood_dry", op="paint")
    z.build("squeeze")


def crystals(zone, rng, x, y, z, up, n=7, size=1.0):
    """A cluster of hexagonal crystals growing from a point; up = +1 from the floor, -1 from the ceiling."""
    ops = []
    for i in range(n):
        h = rng.uniform(8, 26) * size * (1.5 if i == 0 else 1)
        r = rng.uniform(1.6, 3.4) * size
        tilt_x, tilt_z = rng.uniform(-38, 38), rng.uniform(-38, 38)
        if i == 0:
            tilt_x, tilt_z = tilt_x * 0.3, tilt_z * 0.3
        c = [{"type": "cylinder", "base": [0, -3, 0], "axis": "y", "r": r, "h": h, "sides": 6, "mat": "crystal"},
             {"type": "cone", "base": [0, h - 3, 0], "axis": "y", "r": r, "h": r * 1.6, "sides": 6, "mat": "crystal"},
             {"type": "cylinder", "base": [0, -3, 0], "axis": "y", "r": max(0.8, r - 1.2), "h": h, "sides": 6, "mat": "crystal_core"}]
        ops.append(group(c, move=[rng.uniform(-5, 5) * size, 0, rng.uniform(-5, 5) * size], rotate=[tilt_x + (180 if up < 0 else 0), rng.randint(0, 59), tilt_z]))
    zone.at(ops, x, y, z, op="keep")


def grotto():
    """Crystal grotto: the crack with the glow in it, the plank bridge, crystal clusters."""
    rng = random.Random(SEED + 55)
    cx, cy, cz, r = P["F"]
    f = floor_y("F")
    z = Zone([cx - r - 2, 43, cz - r - 2], [cx + r + 2, cy + r + 2, cz + r + 2])
    # the crack: keep it open through the floor fill, line its bottom with the dark growth
    k1, k2 = P["K1"], P["K2"]
    kd = "len(X-%g-T*%g,Z-%g-T*%g)" % (k1[0] * 16, (k2[0] - k1[0]) * 16, k1[2] * 16, (k2[2] - k1[2]) * 16)
    kt = "clamp(((X-%g)*%g+(Z-%g)*%g)/%g,0,1)" % (k1[0] * 16, (k2[0] - k1[0]) * 16, k1[2] * 16, (k2[2] - k1[2]) * 16, ((k2[0] - k1[0]) ** 2 + (k2[2] - k1[2]) ** 2) * 256)
    kd = kd.replace("T", kt)
    z.wexpr([0, f - 2.5, 1], [10, f + 0.8, 13], "%s < 15+5*noise(X/13,Z/13)+0.5*(Y-%g)" % (kd, f * 16), "none", op="cut")
    z.wexpr([0, 43.5, 1], [10, 47.2, 13], "Y < %g+10*noise(X/9,Z/9)" % (44.6 * 16), "void")
    z.wexpr([0, 44, 1], [10, 48.2, 13], "noise(X/4,Y/4,Z/4) > 0.74", "void_glow")
    for _ in range(26):   # tendrils climbing out of the crack
        t = rng.random()
        bx_, bz_ = k1[0] + (k2[0] - k1[0]) * t, k1[2] + (k2[2] - k1[2]) * t
        side = rng.choice((-1, 1))
        ox_, oz_ = side * 0.79 * rng.uniform(0.7, 1.2), side * 0.61 * rng.uniform(0.7, 1.2)
        top = rng.uniform(49, f + 1.2)
        z.add({"type": "path", "op": "keep", "points": [z.b(bx_, 45, bz_), z.b(bx_ + ox_ * 0.6, 47.5, bz_ + oz_ * 0.6), z.b(bx_ + ox_, top - 1, bz_ + oz_),
                                                         z.b(bx_ + ox_ * 1.5, top, bz_ + oz_ * 1.5)], "r": 1.3, "r2": 0.5, "smooth": True, "mat": "void"})
    # plank bridge across it, in the line of the passage
    ang = math.degrees(math.atan2(0.61, 0.79))
    bridge = [box([-46, -3, -9], [92, 3, 3], "timber"), box([-46, -3, 6], [92, 3, 3], "timber")]
    for i in range(-44, 44, 7):
        if i in (-2, 19):
            continue
        bridge.append(group([box([0, 0, -11], [6, 1.5, 22], "plank")], move=[i, 0, 0], rotate=[0, rng.randint(-5, 5), 0]))
    for side in (-11, 10):
        for px in (-44, 0, 42):
            bridge.append(box([px, 0, side], [2, 16, 2], "timber"))
        bridge.append({"type": "path", "points": [[-43.5, 15.5, side + 1], [0.5, 15.5, side + 1], [42.5, 15.5, side + 1]], "r": 0.8, "sag": 3, "mat": "rope"})
    bridge.append(group([box([0, 0, -11], [6, 1.5, 22], "plank")], move=[19, -1, 2], rotate=[0, 10, -28]))
    z.at(bridge, cx, f + 0.32, cz, rotate=[0, ang, 0], op="keep")
    # crystals: three big clusters with a lantern at heart, small ones scattered
    big = [(cx - 3.6, cz - 3.2, 1), (cx + 4.2, cz - 1.8, 1), (cx - 0.5, cz + 4.6, 1)]
    for (px, pz, up) in big:
        crystals(z, rng, px, walk_y(px, pz) + 0.1, pz, up, n=9, size=1.35)
    for _ in range(11):
        ang2, rad = rng.uniform(0, 6.283), r * rng.uniform(0.35, 0.86)
        px, pz = cx + rad * math.cos(ang2), cz + rad * math.sin(ang2)
        if rng.random() < 0.5:
            crystals(z, rng, px, walk_y(px, pz) + 0.05, pz, 1, n=rng.randint(3, 5), size=0.7)
        else:
            crystals(z, rng, px, ceil_y(px, pz) + 0.5, pz, -1, n=rng.randint(3, 5), size=0.8)
    dripstone(z, rng, "F", "F", 26, ice=0.1)
    dripstone(z, rng, "E", "F", 6)
    z.build("grotto")
    lights = [{"x": int(math.floor(px)), "y": int(math.floor(walk_y(px, pz))) - 1, "z": int(math.floor(pz)), "block": "minecraft:sea_lantern"} for (px, pz, _) in big]
    lights.append({"x": 5, "y": 44, "z": 7, "block": "minecraft:sea_lantern"})
    call("set_blocks", {"blocks": lights})


def tunnel():
    """Approach to the laboratory: cable on hooks with lamps, a barrier, crates and drums, the dark veins thickening."""
    rng = random.Random(SEED + 56)
    z = Zone([8, 50, 9], [22, 60, 21])
    pts = []
    for t in (0.0, 0.33, 0.66, 1.0):
        x = P["F"][0] + 5.5 + (P["H"][0] - 3 - P["F"][0] - 5.5) * t
        zz = P["F"][2] + 4.5 + (P["H"][2] - 2.5 - P["F"][2] - 4.5) * t
        pts.append((x, ceil_y(x, zz) - 0.45, zz))
    z.add({"type": "path", "op": "keep", "points": [z.b(*p) for p in pts], "r": 1.3, "sag": 5, "mat": "cable"})
    z.add({"type": "path", "op": "keep", "points": [z.b(p[0] + 0.15, p[1] + 0.05, p[2] - 0.1) for p in pts], "r": 0.8, "sag": 7, "mat": "yellow"})
    for p in pts:
        b0 = z.b(*p)
        z.add({"type": "line", "op": "keep", "from": [b0[0], b0[1] + 14, b0[2]], "to": b0, "r": 0.8, "mat": "steel"})
    # striped barrier across half the passage, knocked askew
    bx_, bz_ = 13.2, 13.4
    y = walk_y(bx_, bz_)
    bar = [box([-22, 10, -1.5], [44, 4, 3], {"stripes": ["yellow", "black"], "axis": "x", "size": 5}), box([-22, 4, -1.5], [44, 2, 3], "yellow"),
           box([-20, 0, -5], [2, 14, 2], "steel"), box([-20, 0, 3], [2, 14, 2], "steel"), box([18, 0, -5], [2, 14, 2], "steel"), box([18, 0, 3], [2, 14, 2], "steel")]
    z.at(bar, bx_, y, bz_, rotate=[0, -52, 7], op="keep")
    z.at([box([0, 0, 0], [22, 16, 1.5], "white"), box([0, 0, 0], [22, 16, 1.5], "red", hollow=1.5, open="z"), text("NO", [7, 9, 1.4], "red", pixel=1, depth=0.8),
          text("ENTRY", [1.5, 2.5, 1.4], "red", pixel=1, depth=0.8), box([10, -20, 0], [2, 20, 1.5], "steel")], 16.6, walk_y(16.6, 14.9) + 1.3, 14.9, rotate=[0, -140, 0], op="keep")
    # drums and crates along the wall
    for i, (px, pz, col, lean) in enumerate(((17.8, 17.6, "yellow", 0), (18.7, 17.0, "yellow", 0), (16.9, 18.3, "blue", 84))):
        d = [cyl([0, 0, 0], 4.5, 14, col), cyl([0, 4, 0], 4.9, 1, "gray"), cyl([0, 10, 0], 4.9, 1, "gray"), box([-2.5, 5.5, 4.2], [5, 4, 0.8], "black")]
        z.at(d, px, walk_y(px, pz) + (0.3 if lean else 0.02), pz, rotate=[lean, i * 40, 0], op="keep")
    for i, (px, pz, s) in enumerate(((19.6, 15.7, 12), (20.4, 16.6, 9))):
        z.at([box([0, 0, 0], [s, s - 2, s], "lgray"), box([0, s - 4, 0], [s, 1, s], "hazard"), box([2, 2, s], [s - 4, 3, 0.6], "white")], px, walk_y(px, pz) + 0.02, pz, rotate=[0, 25 * i + 10, 0], op="keep")
    dripstone(z, rng, "F", "Gp", 9)
    dripstone(z, rng, "Gp", "H", 7)
    z.build("tunnel")
    rods = []
    for p in pts[1:3]:
        rods.append({"x": int(math.floor(p[0])), "y": int(math.floor(p[1] - 1.1)), "z": int(math.floor(p[2])), "block": "minecraft:end_rod:0"})
    call("set_blocks", {"blocks": rods})


ZONES = {"floors": floors, "shaft": shaft, "camp": camp, "passage_b": passage_b, "gallery": gallery, "timbers": timbers, "squeeze": squeeze,
         "grotto": grotto, "tunnel": tunnel}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(ZONES)):
        ZONES[n]()
