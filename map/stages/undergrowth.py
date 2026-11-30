"""Stage 27: undergrowth built from bits where the camera passes: the road verges, round the gas station and along the
sides of the mall lot. Young firs under their snow, bare shrubs, stumps, fallen trunks, boulders, dead grass.
The forest itself (normal blocks) is forest.py; this stage only fills the gaps in front of it.

Run after forest.py and road.py: python3 undergrowth.py [forest] [verge]
"""
import math
import random
import sys

import terrain
from common import SEED, call, detail
from kit import B, box, cyl, expr, group, line, mats, path, sphere

M = mats({
    "needle": {"mix": [["minecraft:concrete:13", 4], ["minecraft:wool:13", 3], ["minecraft:stained_hardened_clay:13", 3], ["minecraft:concrete_powder:13", 1]], "scale": 1},
    "bark": "minecraft:log:1", "twig": "minecraft:log:1", "logx": "minecraft:log:5", "logz": "minecraft:log:9", "birchx": "minecraft:log:6",
    "rock": {"mix": [["minecraft:stone", 4], ["minecraft:cobblestone", 2], ["minecraft:stone:5", 2], ["minecraft:gravel", 1]], "scale": 2, "smooth": 2},
    "straw": {"mix": [["minecraft:hay_block", 2], ["minecraft:planks:2", 1], ["minecraft:sandstone", 1]], "scale": 1},
    "moss": "minecraft:mossy_cobblestone",
    "berry": "minecraft:concrete:14",
})

# x1, z1, x2, z2, share of the scatter
ZONES = [
    (-128, -25, -38, -11, 4.5), (38, -25, 128, -11, 4.5),          # north verge, either side of the station
    (-128, 11, -80, 25, 2.5), (80, 11, 128, 25, 2.5),              # south verge, either side of the lot
    (-50, -62, -37, -9, 2.0), (37, -62, 50, -9, 2.0), (-36, -72, 36, -61, 2.0),   # round the station
    (-92, 14, -79, 100, 2.0), (79, 14, 92, 100, 2.0),              # the sides of the lot
]


def surface(x0, z0, nx, nz):
    """The snow of the terrain inside a block rectangle as bit boxes. Returns (y of the model's origin, ops)."""
    cols = {(i, k): terrain.column(x0 + i, z0 + k) for i in range(nx) for k in range(nz)}
    y0 = min(c[0] for c in cols.values())
    ops = []
    for (i, k), (top, n) in cols.items():
        h = (top - y0) * B + 2 * n
        if h > 0:
            ops.append(box([i * B, 0, k * B], [B, h, B], "snow"))
    return y0, ops, cols


def fir(rng):
    h = rng.uniform(26, 62)
    r, t = h * rng.uniform(0.30, 0.40), rng.uniform(8, 11)
    c = r + 5
    P = "((1-y/%g)*%g*(0.5+0.5*(1-mod(y,%g)/%g))+1.2+3*(noise(x/3,y/3,z/3)-0.5))" % (h, r, t, t)
    P2 = P.replace("y", "(y-1.8)").replace("mod((y-1.8)", "mod(max(0,y-1.8)")
    L = "len(x-%g,z-%g)" % (c, c)
    size = [2 * c, h, 2 * c]
    return [cyl([0, 0, 0], 1.3, 9, "bark"),
            expr([-c, 6, -c], size, "%s < %s && noise(x/5,y/6,z/5) > %g" % (L, P2, rng.uniform(0.38, 0.6)), "snow"),
            expr([-c, 6, -c], size, "%s < %s" % (L, P), "needle"),
            sphere([0, 6 + h, 0], [1.6, 2.5, 1.6], "snow")], r


def shrub(rng):
    o, tips = [], []
    n = rng.randint(7, 12)
    for i in range(n):
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        ln, hh = rng.uniform(5, 11), rng.uniform(8, 18)
        mid = [math.cos(a) * ln * 0.35 + 0.5, hh * 0.55, math.sin(a) * ln * 0.35 + 0.5]
        tip = [math.cos(a) * ln + 0.5, hh, math.sin(a) * ln + 0.5]
        o.append(path([[0.5, 0, 0.5], mid, tip], 0.6, "twig", smooth=True))
        if rng.random() < 0.6:
            fork = [tip[0] + rng.uniform(-3, 3), tip[1] + rng.uniform(1, 4), tip[2] + rng.uniform(-3, 3)]
            o.append(line(mid, fork, 0.5, "twig"))
            tips.append(fork)
        tips.append(tip)
    caps = [sphere([p[0], p[1] + 1.2, p[2]], [rng.uniform(1.6, 2.6), 1.3, rng.uniform(1.6, 2.6)], "snow") for p in tips if rng.random() < 0.75]
    if rng.random() < 0.3:      # a few frozen berries
        caps += [sphere([p[0] + rng.uniform(-1, 1), p[1] - 1, p[2] + rng.uniform(-1, 1)], 0.6, "berry") for p in tips[:5]]
    return caps + o, 10


def stump(rng):
    r, h = rng.uniform(3.5, 6), rng.uniform(4, 11)
    o = [cyl([0, 0, 0], r, h, "bark"), cyl([0, 0, 0], r + 1.3, 2, "bark"), sphere([0, h + 0.8, 0], [r * 0.95, 2.2, r * 0.95], "snow")]
    if rng.random() < 0.5:      # the splinter where it broke
        o.append({"type": "expr", "at": [-r, h, -r], "size": [2 * r, 9, 2 * r], "inside": "len(x-%g,z-%g) < %g && y < 8*noise(x/2,z/2)-2 && x < %g" % (r, r, r - 0.5, r), "mat": "minecraft:planks:1"})
    return o, r + 2


def trunk(rng):
    ln, r = rng.uniform(40, 76), rng.uniform(3.5, 5.2)
    along_x = rng.random() < 0.5
    mat = rng.choice(("logx", "logx", "birchx")) if along_x else "logz"
    ax = "x" if along_x else "z"
    base = [-ln / 2.0, r - 1, 0] if along_x else [0, r - 1, -ln / 2.0]
    o = [cyl(base, r, ln, mat, axis=ax, r2=r * 0.8)]
    for k in range(rng.randint(2, 4)):       # stubs of branches
        s = rng.uniform(-0.35, 0.4) * ln
        p0 = [s, r, 0] if along_x else [0, r, s]
        o.append(line(p0, [p0[0] + rng.uniform(-3, 3), r + rng.uniform(5, 12), p0[2] + rng.uniform(-3, 3)], 0.8, "twig"))
    size = [ln + 4, 6, 2 * r + 2] if along_x else [2 * r + 2, 6, ln + 4]
    at = [-ln / 2.0 - 2, 2 * r - 2.5, -r - 1] if along_x else [-r - 1, 2 * r - 2.5, -ln / 2.0 - 2]
    cross = "abs(z-%g)" % (r + 1) if along_x else "abs(x-%g)" % (r + 1)
    o.append(expr(at, size, "y < 4.5-0.22*%s*%s+1.8*noise(x/5,z/5) && noise(x/9,z/9) > 0.22" % (cross, cross), "snow", op="keep"))
    return o, ln / 2.0 if True else r


def boulder(rng):
    rx, ry, rz = rng.uniform(6, 13), rng.uniform(4, 8), rng.uniform(6, 12)
    o = [sphere([0, ry * 0.45 + 2.2, 0], [rx * 0.92, ry, rz * 0.92], "snow"), sphere([0, ry * 0.45, 0], [rx, ry, rz], "rock")]
    if rng.random() < 0.5:
        o.append(sphere([rx * 0.6, ry * 0.25, rz * 0.5], [rx * 0.5, ry * 0.5, rz * 0.5], "rock"))
    if rng.random() < 0.4:
        o.append({"type": "expr", "op": "paint", "at": [-rx, 0, -rz], "size": [2 * rx, 2 * ry, 2 * rz], "inside": "noise(x/3,y/3,z/3) > 0.62 && y < %g" % ry, "mat": "moss"})
    return o, max(rx, rz)


def grass(rng):
    o = []
    for k in range(rng.randint(3, 6)):
        cx, cz = rng.uniform(-9, 9), rng.uniform(-9, 9)
        for b in range(rng.randint(5, 9)):
            a, hh = rng.uniform(0, 6.28), rng.uniform(6, 13)
            o.append(line([cx + 0.5, 0, cz + 0.5], [cx + 0.5 + math.cos(a) * hh * 0.35, hh, cz + 0.5 + math.sin(a) * hh * 0.35], 0.5, "straw"))
    return o, 10


KINDS = [(fir, 7), (shrub, 4), (stump, 2), (trunk, 2), (boulder, 2), (grass, 4)]


VERGE = [(-128, -17, -38, -9.5, 1), (38, -17, 128, -9.5, 1), (-128, 9.5, -80, 17, 1), (80, 9.5, 128, 17, 1)]   # the open strip by the road
VERGE_KINDS = [(fir, 7), (shrub, 4), (grass, 4), (boulder, 1), (stump, 1), (trunk, 2)]
PASSES = {"forest": (260, 120, None, None), "verge": (150, 124, VERGE, VERGE_KINDS)}


def build(count=260, seed=120, zones=None, weights=None):
    ZONES = zones or globals()["ZONES"]
    rng = random.Random(SEED + seed)
    total = sum(z[4] for z in ZONES)
    kinds = [k for k, w in (weights or KINDS) for _ in range(w)]
    n = tries = 0
    stats = {}
    while n < count and tries < count * 14:
        tries += 1
        roll = rng.uniform(0, total)
        for (x1, z1, x2, z2, w) in ZONES:
            if roll < w:
                break
            roll -= w
        x, z = rng.uniform(x1, x2), rng.uniform(z1, z2)
        if terrain.flat_dist(x, z) < 3.5:
            continue
        make = rng.choice(kinds)
        ops, reach = make(rng)
        half = int(math.ceil((reach + 4) / B))
        bx, bz = int(math.floor(x)), int(math.floor(z))
        x0, z0, size = bx - half, bz - half, 2 * half + 1
        y0, snow, cols = surface(x0, z0, size, size)
        ymax = max(c[0] for c in cols.values())
        levels = [c[0] * B + 2 * c[1] for c in cols.values()]
        if max(levels) - min(levels) > 30:      # a bank too steep to stand on
            continue
        # the footing must be clear; branches of the big trees overhead are kept (edit) and may touch
        r = call("count_blocks", {"from": [x0, y0, z0], "to": [x0 + size - 1, ymax + (2 if make is fir else 1), z0 + size - 1]})
        if any(k not in ("minecraft:snow", "minecraft:snow_layer", "minecraft:air") for k in r["counts"]):
            continue
        top, layers = cols[(half, half)]
        foot = (top - y0) * B + 2 * layers - 1
        c = half * B + (x - bx) * B
        cz = half * B + (z - bz) * B
        rr = max(6.0, reach * 0.8)       # a small drift round the foot, whatever the slope
        d = "len(x-%g,z-%g)" % (c, cz)
        drift = expr([0, 0, 0], [size * B, foot + 12, size * B], "%s < %g && y < %g+5*exp(-1.6*%s/%g)-1.1+0.8*noise(x/4,z/4)" % (d, rr, foot, d, rr), "snow", op="keep")
        model = group(ops, move=[c, foot, cz], rotate=[0, rng.uniform(-25, 25) if make is trunk else rng.uniform(0, 360), 0], pivot=[0, 0, 0])
        detail([x0, y0, z0], snow + [model, drift], materials=M, name=make.__name__, quiet=True, edit=True)
        stats[make.__name__] = stats.get(make.__name__, 0) + 1
        n += 1
    print("  undergrowth: %d pieces in %d tries %s" % (n, tries, stats))


if __name__ == "__main__":
    for name in (sys.argv[1:] or list(PASSES)):
        build(*PASSES[name])
