"""Stage 26: bare trees built from bits. Birches and one old oak near the station, the bus shelter and the mall front,
every branch with its line of snow. The forest itself is forest.py.

Run: python3 trees.py
"""
import math
import random
import sys

import terrain
from common import G, SEED, detail
from kit import B, mats

M = mats({"birch": "minecraft:log:2", "oak": "minecraft:log2:1", "twig": "minecraft:log:1"})

# x, z, height in blocks, species
TREES = [
    (-31, -33, 8.5, "birch"), (-29, -47, 7.0, "birch"), (31, -44, 9.0, "birch"), (32, -20, 6.5, "birch"), (-37, -10, 7.5, "birch"),
    (40, -10, 8.0, "oak"), (-42, 9, 7.0, "birch"), (-72, 9, 8.5, "birch"), (30, 9, 7.5, "birch"), (62, 9, 9.0, "oak"),
    (-80, 88, 8.0, "birch"), (79, 99, 7.5, "birch"), (-79, 60, 9.0, "oak"), (79, 40, 8.0, "birch"), (-20, -62, 8.0, "birch"), (16, -62, 9.5, "oak"),
]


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


def build(only=None, edit=False):
    """only = [(x, z), ..] builds just those trees; the others keep their shape, the random sequence stays the same.
    edit = keep what already stands in the blocks a tree touches."""
    rng = random.Random(SEED + 110)
    n = 0
    for (x, z, h, species) in TREES:
        model = tree(h * B, species, rng)
        if only is not None and (x, z) not in only:
            continue
        y = terrain.ground(x, z) if terrain.flat_dist(x, z) > 0 else G
        ops = [{"type": "group", "ops": model, "move": [6 * B + 8, 0, 6 * B + 8]}]
        detail([x - 6, y, z - 6], ops, materials=M, name="tree %s" % species, quiet=True, edit=edit)
        n += 1
    print("  %d bare trees" % n)


if __name__ == "__main__":
    build()
