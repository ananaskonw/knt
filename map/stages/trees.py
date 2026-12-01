"""Stage 26: trees built from bits. The front row of the forest along the road and the lots (spruces and pines that
forest.py leaves to this stage), and bare birches and oaks near the station and on the lot.

Run: python3 trees.py [front] [bare]         both when no part is named
     python3 trees.py preview spruce|pine [height in blocks]     pictures of one tree without touching the world
"""
import math
import random
import sys

import terrain
from common import G, SEED, SHOTS, call, detail
from kit import B, box, group, line, mats, path, sphere

M = mats({
    "birch": "minecraft:log:2", "oak": "minecraft:log2:1", "twig": "minecraft:log:1", "bark": "minecraft:log:1",
    # needles are bits of the same leaves the block forest is made of, so the two kinds of tree have one colour;
    # the leaves texture has holes, the dark body inside the crown shows through them
    "needle": "minecraft:leaves:5",
    "needle_d": {"mix": [["minecraft:leaves:5", 4], ["minecraft:concrete:13", 1]], "scale": [3, 2, 3]},
    "core": {"mix": [["minecraft:concrete:13", 3], ["minecraft:stained_hardened_clay:13", 1]], "scale": [4, 5, 4]},
})

# Bare trees: x, z, height in blocks, species. The first four stand inside the station lot.
TREES = [
    (-31, -33, 8.5, "birch"), (-29, -47, 7.0, "birch"), (31, -44, 9.0, "birch"), (32, -20, 6.5, "birch"),
    (-40, -12, 7.5, "birch"), (41, -11, 8.0, "oak"), (-45, 12, 7.0, "birch"), (-76, 13, 8.5, "birch"), (36, 13, 7.5, "birch"),
    (66, 12, 9.0, "oak"), (-20, -64, 8.0, "birch"), (16, -65, 9.5, "oak"), (-92, -11, 8.0, "birch"), (110, -9, 7.0, "birch"),
]
IN_LOT = 4          # these were built with the lot and are left alone unless asked for by position


def tree(h, species, rng):
    """Returns ops for a bare tree with its foot at the origin; h in bits."""
    bark = species
    limbs = []          # (points, r, r2)
    lean = (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08))
    r0 = 2.8 if species == "oak" else 2.2
    trunk = [[0.5, -8, 0.5], [0.5 + lean[0] * h * 0.4, h * 0.4, 0.5 + lean[1] * h * 0.4], [0.5 + lean[0] * h * 0.8, h * 0.8, 0.5 + lean[1] * h * 0.8], [0.5 + lean[0] * h, h, 0.5 + lean[1] * h]]
    limbs.append((trunk, r0, 0.7))
    n = rng.randint(7, 10) if species == "birch" else rng.randint(9, 12)
    for i in range(n):
        t = 0.32 + 0.62 * (i + rng.random() * 0.6) / n
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        base = [0.5 + lean[0] * h * t, h * t, 0.5 + lean[1] * h * t]
        ln = h * (0.42 - 0.25 * t) * rng.uniform(0.8, 1.25) * (1.3 if species == "oak" else 1.0)
        rise = (0.9 if species == "birch" else 0.45) * rng.uniform(0.7, 1.2)
        mid = [base[0] + math.cos(a) * ln * 0.5, base[1] + ln * 0.5 * rise, base[2] + math.sin(a) * ln * 0.5]
        tip = [base[0] + math.cos(a + 0.2) * ln, base[1] + ln * rise * (0.75 if species == "birch" else 1.1), base[2] + math.sin(a + 0.2) * ln]
        if species == "birch":   # birch twigs droop at the ends
            tip[1] -= ln * 0.18
        r = max(0.9, r0 * (1 - t) * 0.75)
        limbs.append(([base, mid, tip], r, 0.5))
        for k in range(rng.randint(1, 3)):     # side twigs
            s = rng.uniform(0.35, 0.85)
            p0 = [base[0] + (tip[0] - base[0]) * s, mid[1] if s < 0.6 else (mid[1] + tip[1]) / 2, base[2] + (tip[2] - base[2]) * s]
            a2 = a + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1)
            l2 = ln * rng.uniform(0.3, 0.55)
            p1 = [p0[0] + math.cos(a2) * l2, p0[1] + l2 * rng.uniform(0.1, 0.7) - (l2 * 0.2 if species == "birch" else 0), p0[2] + math.sin(a2) * l2]
            limbs.append(([p0, p1], 0.8, 0.5))
    ops = []
    # snow first, one bit above every limb; the wood drawn after it leaves a white line on top
    for pts, r, r2 in limbs[1:]:
        ops.append({"type": "path", "points": [[p[0], p[1] + 1.3, p[2]] for p in pts], "r": max(0.8, r * 0.9), "r2": 0.5, "smooth": len(pts) > 2, "mat": "snow"})
    for pts, r, r2 in limbs:
        ops.append({"type": "path", "points": pts, "r": r, "r2": r2, "smooth": len(pts) > 2, "mat": bark if r > 0.85 else "twig"})
    # snow in the main forks and a cone drifted round the foot
    ops.append({"type": "expr", "at": [-14, -1, -14], "size": [29, 9, 29], "inside": "y < 7-0.55*len(x-14.5,z-14.5)+1.5*noise(x/4,z/4)", "mat": "snow", "op": "keep"})
    return ops


# ---------------------------------------------------------------- conifers
def bough(length, drop, rng, mat, snow=0.85, thick=3):
    """One bough along +x from the trunk: three flat plates that step down towards the tip, each with its slab of snow
    unless the wind has shaken it off."""
    ops = []
    plates = ((0.04, 0.52, 0.40, 0.12), (0.46, 0.80, 0.30, 0.52), (0.74, 1.0, 0.17, 0.92))     # from, to, width, share of the drop
    for a, b, w, d in plates:
        x0, x1 = length * a, length * b
        wid = max(3.0, length * w * rng.uniform(0.85, 1.15))
        y = -drop * d
        t = thick if a < 0.7 else thick - 1
        ops.append(box([x0, y, -wid / 2.0], [x1 - x0, t, wid], mat))
        if rng.random() < snow:
            inset = 1 if wid > 6 else 0
            ops.append(box([x0 + inset, y + t, -wid / 2.0 + inset], [x1 - x0 - inset, rng.choice((1, 2, 2, 3)), wid - 2 * inset], "snow"))
    return ops


def spruce(h, rng):
    """Ops for a snow laden spruce h bits high, foot at the origin. Whorls of boughs every block or so: the lower ones
    hang, the upper ones reach up."""
    ops = []
    lean = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
    r0 = 2.6 + h / 90.0
    ops.append(line([0, -6, 0], [lean[0] * h, h * 0.96, lean[1] * h], r0, "bark", r2=0.8))
    first = rng.uniform(26, 44)
    rmax = 20.0 + h * 0.125
    # the inside of the crown: a ragged core, so the tree is not a stack of plates seen from the side
    ops.append({"type": "cylinder", "base": [lean[0] * (first + 6), first + 6, lean[1] * (first + 6)], "axis": "y", "r": rmax * 0.36, "r2": 1.5,
                "h": h - first - 10, "sides": 7, "phase": rng.uniform(0, 50), "mat": "core"})
    y, turn = first, rng.uniform(0, 360)
    while y < h - 12:
        t = (y - first) / (h - first)
        reach = (rmax * (1.0 - t) ** 0.85 + 4.0) * rng.uniform(0.9, 1.08)
        n = 6 if t < 0.35 else (5 if t < 0.7 else 4)
        turn += 360.0 / n / 2.0 + rng.uniform(-10, 10)
        for i in range(n):
            ln = reach * rng.uniform(0.78, 1.1)
            drop = ln * (0.58 * (1.0 - t) ** 1.3 - 0.14 * t) * rng.uniform(0.75, 1.2)
            mat = "needle_d" if rng.random() < 0.4 else "needle"
            ops.append(group(bough(ln, drop, rng, mat), move=[lean[0] * y, y, lean[1] * y], rotate=[0, turn + i * 360.0 / n + rng.uniform(-9, 9), 0]))
        y += rng.uniform(11, 16) * (1.0 - 0.25 * t)
    top = [lean[0] * h, h, lean[1] * h]
    ops.append(line([top[0], h - 16, top[2]], [top[0], h + 5, top[2]], 2.2, "needle", r2=0.8))
    ops.append(sphere([top[0], h + 1, top[2]], [2.2, 2.6, 2.2], "snow"))
    for _ in range(rng.randint(3, 5)):            # dead twigs below the crown
        a, yy = rng.uniform(0, 6.283), rng.uniform(12, first - 3)
        ln = rng.uniform(8, 16)
        ops.append(line([0, yy, 0], [math.cos(a) * ln, yy - ln * 0.3, math.sin(a) * ln], 0.9, "twig", r2=0.6))
    return ops, rmax + 4


def pine(h, rng):
    """Ops for a pine h bits high: a long bare trunk, a few heavy limbs near the top that carry flat pads of needles."""
    ops = []
    lean = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
    r0 = 3.0 + h / 100.0
    ops.append(line([0, -6, 0], [lean[0] * h, h * 0.97, lean[1] * h], r0, "bark", r2=1.3))
    y, turn, reach_max = h * rng.uniform(0.58, 0.66), rng.uniform(0, 360), 0.0
    while y < h - 6:
        t = (y - h * 0.58) / (h * 0.42)
        n = rng.randint(2, 4)
        turn += rng.uniform(50, 90)
        for i in range(n):
            a = math.radians(turn + i * 360.0 / n + rng.uniform(-20, 20))
            ln = (30.0 * (1.0 - 0.55 * t) + 6.0) * rng.uniform(0.75, 1.1)
            rise = ln * rng.uniform(0.1, 0.4)
            base = [lean[0] * y, y, lean[1] * y]
            tip = [base[0] + math.cos(a) * ln, y + rise, base[2] + math.sin(a) * ln]
            mid = [(base[0] + tip[0]) / 2, y + rise * 0.3, (base[2] + tip[2]) / 2]
            ops.append(path([base, mid, tip], 1.6, "bark", r2=0.8, smooth=True))
            spots = [(tip, 1.0), ([mid[0] + (tip[0] - mid[0]) * 0.3, mid[1] + 2, mid[2] + (tip[2] - mid[2]) * 0.3], 0.8)]
            for _ in range(rng.randint(1, 2)):       # tufts beside the limb
                q = rng.uniform(0.45, 0.95)
                spots.append(([base[0] + (tip[0] - base[0]) * q + rng.uniform(-7, 7), y + rise * q + rng.uniform(-2, 4),
                               base[2] + (tip[2] - base[2]) * q + rng.uniform(-7, 7)], rng.uniform(0.55, 0.8)))
            for c, k in spots:
                size = [rng.uniform(10, 15) * k, rng.uniform(5, 7), rng.uniform(10, 15) * k]
                ops.append(box([c[0] - size[0] / 2, c[1] - 1, c[2] - size[2] / 2], size, "needle_d" if rng.random() < 0.5 else "needle", round=2.5))
                if rng.random() < 0.85:
                    ops.append(box([c[0] - size[0] / 2 + 2, c[1] - 1 + size[1], c[2] - size[2] / 2 + 2], [size[0] - 4, rng.choice((1, 2, 2)), size[2] - 4], "snow"))
            reach_max = max(reach_max, ln + 12)
        y += rng.uniform(13, 20)
    top = [lean[0] * h, h, lean[1] * h]
    ops.append(box([top[0] - 7, h - 4, top[2] - 7], [14, 6, 14], "needle", round=2))
    ops.append(box([top[0] - 6, h + 2, top[2] - 6], [12, 2, 12], "snow"))
    for _ in range(rng.randint(2, 4)):            # broken stubs down the trunk
        a, yy = rng.uniform(0, 6.283), rng.uniform(h * 0.2, h * 0.55)
        ln = rng.uniform(6, 13)
        ops.append(line([lean[0] * yy, yy, lean[1] * yy], [math.cos(a) * ln, yy + ln * 0.15, math.sin(a) * ln], 1.1, "twig", r2=0.7))
        ops.append(line([lean[0] * yy, yy + 1.2, lean[1] * yy], [math.cos(a) * ln * 0.8, yy + ln * 0.15 + 1.2, math.sin(a) * ln * 0.8], 0.8, "snow"))
    return ops, reach_max


CONIFER = {"spruce": spruce, "pine": pine}


def foot(x, z, half):
    """What a tree stands in: the snow of the three by three blocks round the trunk as bit boxes (a model takes the
    snow layers of every block it touches), hollowed a little at the trunk and heaped at the rim, as snow lies under
    a tree. Returns (y of the model origin, ops, height of the foot in bits)."""
    cols = {(i, k): terrain.column(x + i, z + k) for i in (-1, 0, 1) for k in (-1, 0, 1)}
    y0 = min(c[0] for c in cols.values())
    ops = []
    for (i, k), (top, n) in cols.items():
        hgt = (top - y0) * B + 2 * n
        if hgt > 0:
            ops.append(box([(half + i) * B, 0, (half + k) * B], [B, hgt, B], "snow"))
    top, n = cols[(0, 0)]
    return y0, ops, (top - y0) * B + 2 * n


def plant(x, z, kind, h, rng, edit=False, dry=False):
    model, reach = CONIFER[kind](h * B, rng)
    half = int(math.ceil((reach + 2) / B))
    y0, snow, f = foot(x, z, half)
    c = half * B + 8
    ops = snow + [group(model, move=[c, f - 1, c])]
    # the well round the trunk and three clods on its rim
    ops.append({"type": "cylinder", "base": [c, f - 2, c], "r": 6, "h": 3, "op": "cut", "only": "minecraft:snow"})
    for _ in range(3):
        a, r = rng.uniform(0, 6.283), rng.uniform(8, 12)
        ops.append(box([c + math.cos(a) * r - 2, f, c + math.sin(a) * r - 2], [rng.randint(3, 5), rng.randint(1, 2), rng.randint(3, 5)], "snow"))
    kw = {"dry_run": True, "preview": ["iso", "front"], "preview_size": 512} if dry else {}
    return detail([x - half, y0, z - half], ops, materials=M, name="%s %d" % (kind, h), quiet=True, edit=edit, **kw)


def front(only=None):
    """The front row. only = [(x, z), ..] builds just those."""
    import forest
    _, places = forest.scatter(None)
    n = blocks = 0
    for (x, z, kind, h) in places:
        if only is not None and (x, z) not in only:
            continue
        rng = random.Random(SEED * 17 + x * 7919 + z * 104729)
        r = plant(x, z, kind, h, rng)
        blocks += r.get("blocks_changed", r.get("blocks", 0)) or 0
        n += 1
        if n % 20 == 0:
            print("  %d trees, %d blocks" % (n, blocks), flush=True)
    print("  front row: %d trees, %d blocks" % (n, blocks))


def bare(only=None, edit=False):
    """only = [(x, z), ..] builds just those trees; the others keep their shape, the random sequence stays the same.
    edit = keep what already stands in the blocks a tree touches."""
    rng = random.Random(SEED + 110)
    n = 0
    for i, (x, z, h, species) in enumerate(TREES):
        model = tree(h * B, species, rng)
        if (only is None and i < IN_LOT) or (only is not None and (x, z) not in only):
            continue
        y = terrain.ground(x, z) if terrain.flat_dist(x, z) > 0 else G
        ops = [{"type": "group", "ops": model, "move": [6 * B + 8, 0, 6 * B + 8]}]
        detail([x - 6, y, z - 6], ops, materials=M, name="tree %s" % species, quiet=True, edit=edit)
        n += 1
    print("  %d bare trees" % n)


build = bare        # the name other stages know


def preview(kind="spruce", h=12):
    import os
    rng = random.Random(7)
    model, reach = CONIFER[kind](int(h) * B, rng)
    half = int(math.ceil((reach + 2) / B))
    c = half * B + 8
    r = call("detail_build", {"origin": [600, 110, 600], "target": "chisel", "grid": 16, "materials": M, "dry_run": True,
                              "preview": ["iso", "front"], "preview_size": 560, "ops": [group(model, move=[c, 8, c])]},
             out=os.path.join(SHOTS, "tree_%s" % kind))
    print({k: v for k, v in r.items() if k not in ("_images", "_notes")})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "preview":
        preview(*a[1:3])
    else:
        for part in (a or ["front", "bare"]):
            {"front": front, "bare": bare}[part]()
