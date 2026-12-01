"""Stage 15: forest. Spruces with drooping whorls, pines on the dry ridges, snags, young growth, boulders and fallen
logs over the whole landscape, in stands and glades rather than an even scatter.

These are normal blocks (thousands of trees). The front row along the road and the lots is not planted here:
scatter() hands those places to trees.py, which builds them from bits.

Every tree draws its shape from its own position, so taking one out or blocking a new area changes nothing else.

Run: python3 forest.py [--reset]      --reset first clears what stands above the ground outside the plowed surfaces
"""
import math
import random
import sys

import numpy as np

import terrain
from common import LOT, MALL, SEED, YARD, Vox, rnd, world_rect
from terrain import X1, X2, Z1, Z2

LOG, LOG_X, LOG_Z = "minecraft:log:1", "minecraft:log:5", "minecraft:log:9"      # spruce
DARK, DARK_X, DARK_Z = "minecraft:log2:1", "minecraft:log2:5", "minecraft:log2:9"   # dark oak, for dead wood
LEAF = "minecraft:leaves:5"      # spruce, never decays
CELL = 5
FRONT = (4.0, 10.0)              # distance from a plowed surface: the row that trees.py builds from bits

# no trees here (world rectangles): the strip round the mall, the service yard and its walls
BLOCKED = [world_rect((MALL[0] - 6, MALL[1] - 4, MALL[2] + 6, MALL[3] + 8)), world_rect((YARD[0] - 6, YARD[1] - 6, YARD[2] + 2, YARD[3] + 6))]


def layer(n):
    return "minecraft:snow_layer:%d" % (max(1, min(7, n)) - 1)


class Stand(object):
    """Where the trees go: a Vox that knows the ground, so no leaf replaces a block of the landscape or reaches
    over a lot."""

    def __init__(self):
        f = terrain.fields()
        self.v = Vox()
        self.top = np.where(f["cut"], 100, f["top"])
        self.n = f["n"]
        self.closed = f["keep"] | (f["paved"] & ~f["road"]) | f["cut"]

    def free(self, x, y, z):
        i, k = x - X1, z - Z1
        if not (0 <= i < self.top.shape[0] and 0 <= k < self.top.shape[1]) or self.closed[i, k]:
            return False
        return y > self.top[i, k] or (y == self.top[i, k] and self.n[i, k] == 0)

    def wood(self, x, y, z, block):
        i, k = x - X1, z - Z1
        if 0 <= i < self.top.shape[0] and 0 <= k < self.top.shape[1] and not self.closed[i, k] and y >= self.top[i, k]:
            self.v.set(x, y, z, block)

    def leaf(self, x, y, z, block=LEAF):
        if self.free(x, y, z):
            self.v.keep(x, y, z, block)
            return True
        return False

    def snow(self, x, y, z, n):
        if self.free(x, y, z):
            self.v.keep(x, y, z, layer(n))


def _lobes(rng, flag=0.0):
    """An uneven outline: a few waves round the trunk, and a lean to one side for trees the wind has shaped."""
    lobes = [(rng.uniform(0.10, 0.26), rng.randint(2, 5), rng.uniform(0, 6.283)) for _ in range(3)]
    if flag:
        lobes.append((flag, 1, 2.4))            # away from the north-west wind
    return lobes


def _edge(lobes, ang):
    return 1.0 + sum(a * math.cos(k * ang + p) for a, k, p in lobes)


def whorl(st, x, y, z, r, rng, lobes, droop=True):
    """One ring of boughs. The outer cells hang a block lower than the inner ones."""
    cells = []
    ri = int(math.ceil(r * 1.5)) + 1
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            if not (dx or dz):
                continue
            d = math.hypot(dx, dz)
            rr = r * _edge(lobes, math.atan2(dz, dx))
            if d > rr + 0.35 or (d > rr - 0.2 and rng.random() < 0.4):
                continue
            yy = y - 1 if (droop and d > max(1.25, rr - 1.3)) else y
            if st.leaf(x + dx, yy, z + dz):
                cells.append((x + dx, yy, z + dz))
    return cells


def snow_caps(st, cells, rng, heavy):
    have = set(cells)
    for (x, y, z) in cells:
        if (x, y + 1, z) in have or (x, y + 1, z) in st.v.cells:
            continue
        st.snow(x, y + 1, z, rng.randint(4, 6) if rng.random() < heavy * 0.3 else rng.randint(1, 3) + (1 if heavy > 0.6 else 0))


def spruce(st, x, y, z, h, rng):
    bare = max(2, int(h * rng.uniform(0.12, 0.34)))
    crown = h - bare
    rmax = min(4.6, 1.4 + crown / 5.2 + rng.uniform(-0.3, 0.5))
    lobes = _lobes(rng, rng.uniform(0.15, 0.3) if rng.random() < 0.3 else 0.0)
    lean = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1))) if rng.random() < 0.14 else (0, 0)
    at = lambda i: (x + (lean[0] if i > h * 0.55 else 0), z + (lean[1] if i > h * 0.55 else 0))
    for i in range(h):
        tx, tz = at(i)
        st.wood(tx, y + i, tz, LOG)
    tx, tz = at(h)
    cells = []
    for dy in (0, 1):
        if st.leaf(tx, y + h + dy, tz):
            cells.append((tx, y + h + dy, tz))
    yy, k = y + h - 1, rng.randint(0, 1)
    while yy >= y + bare:
        t = (y + h - yy) / float(crown)
        big = k % 2 == 0
        r = (0.9 + rmax * t ** 0.85) * (1.0 if big else 0.6) * rng.uniform(0.88, 1.1)
        tx, tz = at(yy - y)
        cells += whorl(st, tx, yy, tz, r, rng, lobes, droop=big and r > 1.8)
        yy -= 1
        k += 1
    snow_caps(st, cells, rng, heavy=0.7)
    if h >= 16:                                  # root flare
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if rng.random() < 0.45:
                st.wood(x + dx, y, z + dz, LOG)
    for _ in range(rng.randint(0, 2)):           # a dead stub or two below the crown
        dx, dz = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        yy = y + rng.randint(1, max(1, bare))
        st.wood(x + dx, yy, z + dz, LOG_X if dx else LOG_Z)
        st.snow(x + dx, yy + 1, z + dz, 2)


def pine(st, x, y, z, h, rng):
    """Tall bare trunk, a ragged crown in the top third, a few heavy limbs."""
    for i in range(h):
        st.wood(x, y + i, z, LOG)
    lobes = _lobes(rng, rng.uniform(0.2, 0.4))
    cells = []
    yy = y + h
    for i in range(rng.randint(3, 5)):
        r = (1.3, 2.6, 3.3, 2.7, 3.5)[i] * rng.uniform(0.85, 1.15)
        cells += whorl(st, x, yy, z, r, rng, lobes, droop=False)
        if st.leaf(x, yy, z):
            cells.append((x, yy, z))
        yy -= rng.choice((1, 1, 2))
    if st.leaf(x, y + h + 1, z):
        cells.append((x, y + h + 1, z))
    snow_caps(st, cells, rng, heavy=0.5)
    for _ in range(rng.randint(1, 3)):
        yy = y + rng.randint(h // 3, max(h // 3, yy - y - 1))
        dx, dz = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        for i in range(1, rng.randint(1, 2) + 1):
            st.wood(x + dx * i, yy, z + dz * i, LOG_X if dx else LOG_Z)
            st.snow(x + dx * i, yy + 1, z + dz * i, 2)


def snag(st, x, y, z, h, rng):
    """A dead trunk broken off, its stubs, sometimes the top lying beside it."""
    for i in range(h):
        st.wood(x, y + i, z, DARK)
    st.snow(x, y + h, z, rng.randint(2, 5))
    for _ in range(rng.randint(1, 3)):
        yy = y + rng.randint(h // 2, h - 1)
        dx, dz = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        for i in range(1, rng.randint(1, 2) + 1):
            st.wood(x + dx * i, yy + (i // 2), z + dz * i, DARK_X if dx else DARK_Z)
            st.snow(x + dx * i, yy + (i // 2) + 1, z + dz * i, rng.randint(1, 3))
    if rng.random() < 0.5:
        fallen(st, x + rng.choice((-2, 2)), z + rng.choice((-1, 1)), rng, DARK_X, DARK_Z)


def young(st, x, y, z, rng):
    h = rng.randint(2, 5)
    cells = []
    lobes = _lobes(rng)
    for i in range(h):
        st.wood(x, y + i, z, LOG)
        if i >= 1:
            cells += whorl(st, x, y + i, z, 0.6 + 1.3 * (h - i) / h, rng, lobes, droop=False)
    if st.leaf(x, y + h, z):
        cells.append((x, y + h, z))
    snow_caps(st, cells, rng, heavy=0.9)


def boulder(st, x, y, z, rng):
    r = 1.2 + rng.random() * 1.8
    ri = int(r) + 1
    squash = rng.uniform(1.2, 1.7)
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            col = None
            for dy in range(-2, ri + 1):
                d = math.sqrt(dx * dx + (dy * squash) ** 2 + dz * dz)
                if d <= r + (rnd(x + dx * 7 + dy * 13, z + dz * 5, 44) - 0.5) * 1.1:
                    st.v.set(x + dx, y + dy, z + dz, rng.choice(("minecraft:stone", "minecraft:stone", "minecraft:cobblestone", "minecraft:stone:5")))
                    col = dy
            if col is not None and (x + dx, y + col + 1, z + dz) not in st.v.cells:
                st.v.keep(x + dx, y + col + 1, z + dz, layer(rng.randint(2, 6)))


def fallen(st, x, z, rng, lx=LOG_X, lz=LOG_Z):
    n = rng.randint(4, 8)
    along_x = rng.random() < 0.5
    for i in range(n):
        px, pz = (x + i, z) if along_x else (x, z + i)
        if not (X1 <= px <= X2 and Z1 <= pz <= Z2) or st.closed[px - X1, pz - Z1]:
            break
        gy = int(st.top[px - X1, pz - Z1]) + (1 if st.n[px - X1, pz - Z1] >= 5 else 0)
        st.v.set(px, gy, pz, lx if along_x else lz)
        st.v.keep(px, gy + 1, pz, layer(rng.randint(3, 6)))


def scatter(st=None):
    """Plants every tree, boulder and log into st (None = only decide). Returns (counts per kind, front) where front is
    the list of places left to trees.py: (x, z, kind, height in blocks)."""
    f = terrain.fields()
    h, fd, nat = f["h"], f["fd"], f["nat"]
    shut = f["paved"] | f["shoulder"] | f["keep"] | f["cut"] | f["ice"]
    gx, gz = np.gradient(h)
    steep = np.hypot(gx, gz)
    counts, front = {}, []
    for cx in range(X1 // CELL, X2 // CELL + 1):
        for cz in range(Z1 // CELL, Z2 // CELL + 1):
            x = cx * CELL + int(rnd(cx, cz, 1) * CELL)
            z = cz * CELL + int(rnd(cx, cz, 2) * CELL)
            if not (X1 + 3 <= x <= X2 - 3 and Z1 + 3 <= z <= Z2 - 3):
                continue
            i, k = x - X1, z - Z1
            if shut[i, k] or fd[i, k] < FRONT[0] or any(r[0] <= x <= r[2] and r[1] <= z <= r[3] for r in BLOCKED):
                continue
            slope, roll, kind = steep[i, k], rnd(cx, cz, 3), None
            y = int(f["top"][i, k]) + (1 if f["n"][i, k] >= 5 else 0)
            rng = random.Random(SEED * 31 + x * 7919 + z * 104729)
            if slope > 1.25:                                     # rock: nothing roots here, stones lie at its foot
                if roll > 0.9 and st is not None:
                    boulder(st, x, y, z, rng)
                    kind = "boulder"
            else:
                dens = 0.56 + 0.34 * float(terrain.fbm(np.float64(x / 45.0), np.float64(z / 45.0), 2, 9))
                if float(terrain.fbm(np.float64(x / 70.0 + 5.0), np.float64(z / 70.0 - 3.0), 2, 10)) < -0.36:
                    dens *= 0.08                                 # a glade
                if fd[i, k] > 70:
                    dens *= 0.62                                 # nobody walks there
                if slope > 0.8:
                    dens *= 0.5
                in_front = fd[i, k] < FRONT[1]
                if in_front:
                    dens *= 0.62                                 # the verge is kept thinner than the forest
                dry = float(terrain.fbm(np.float64(x / 85.0), np.float64(z / 85.0), 2, 11)) + (nat[i, k] - 104.0) / 14.0
                t, size = rnd(cx, cz, 4), rnd(cx, cz, 5)
                if roll < dens:
                    if dry > 0.55:
                        kind = "pine" if t < 0.6 else ("spruce" if t < 0.84 else ("snag" if t < 0.93 else "young"))
                    else:
                        kind = "spruce" if t < 0.7 else ("pine" if t < 0.78 else ("snag" if t < 0.85 else "young"))
                    if in_front and kind in ("spruce", "pine"):
                        front.append((x, z, kind, 8 + int(size * 8)))
                        kind = "front"
                    elif st is not None:
                        if kind == "spruce":
                            spruce(st, x, y, z, int(9 + size ** 1.3 * 16), rng)
                        elif kind == "pine":
                            pine(st, x, y, z, int(14 + size * 11), rng)
                        elif kind == "snag":
                            snag(st, x, y, z, int(4 + size * 8), rng)
                        else:
                            young(st, x, y, z, rng)
                elif roll > 0.986:
                    kind = "boulder"
                    if st is not None:
                        boulder(st, x, y, z, rng)
                elif roll > 0.972:
                    kind = "fallen"
                    if st is not None:
                        fallen(st, x, z, rng)
                elif roll > 0.945 and not in_front:
                    kind = "young"
                    if st is not None:
                        young(st, x, y, z, rng)
            if kind:
                counts[kind] = counts.get(kind, 0) + 1
    return counts, front


def build(reset=False):
    if reset:
        terrain.build(reset=True)
    st = Stand()
    counts, front = scatter(st)
    print("forest:", counts, len(st.v.cells), "blocks;", len(front), "places left to trees.py")
    st.v.flush("forest")


if __name__ == "__main__":
    build(reset="--reset" in sys.argv)
