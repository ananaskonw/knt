"""Stage 15: forest. Snow-laden spruces and pines, dead trees, young growth, boulders and fallen logs around the set.

Normal blocks only (thousands of trees); the detailed trees next to the set are made elsewhere with bits.
Run: python3 forest.py [--reset]
"""
import math
import random
import sys

import terrain
from common import G, MALL, SEED, TERRAIN, Vox, clear, fbm, rnd

LOG = "minecraft:log:1"          # spruce
LOG_X, LOG_Z = "minecraft:log:5", "minecraft:log:9"
DARK = "minecraft:log2:1"        # dark oak, for dead trees
LEAF = "minecraft:leaves:5"      # spruce, never decays
SNOW = "minecraft:snow"


def layer(n):
    return "minecraft:snow_layer:%d" % (max(1, min(7, n)) - 1)


def disc(v, cx, y, cz, r, rng, block=LEAF, ragged=0.25):
    cells = []
    ri = int(math.ceil(r))
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            d = math.hypot(dx, dz)
            if d <= r - ragged or (d <= r + 0.3 and rng.random() > 0.45):
                if dx or dz:
                    v.keep(cx + dx, y, cz + dz, block)
                    cells.append((cx + dx, cz + dz))
    return cells


def snow_caps(v, cells_by_y, rng, heavy):
    """Snow on every leaf that has nothing above it."""
    for y, cells in cells_by_y.items():
        above = set(cells_by_y.get(y + 1, ()))
        for (x, z) in cells:
            if (x, z) in above or (x, y + 1, z) in v.cells:
                continue
            if rng.random() < heavy * 0.25:
                v.keep(x, y + 1, z, layer(rng.randint(5, 7)))
            else:
                v.keep(x, y + 1, z, layer(rng.randint(1, 3) + (1 if heavy > 0.6 else 0)))


def spruce(v, x, y, z, h, rng):
    bare = max(2, min(5, h // 5 + rng.randint(0, 1)))
    rmax = 1.6 + h / 5.5 + rng.random() * 0.6
    top = y + h
    for i in range(h):
        v.set(x, y + i, z, LOG)
    by_y = {}
    v.set(x, top, z, LEAF)
    v.set(x, top + 1, z, LEAF)
    v.keep(x, top + 2, z, layer(rng.randint(2, 4)))
    by_y[top + 1] = [(x, z)]
    span = float(h - bare)
    k = rng.randint(0, 2)
    for yy in range(top, y + bare - 1, -1):
        t = (top - yy + 1) / span
        phase = (top - yy + k) % 3
        r = 0.7 + rmax * t + (0.75, -0.55, 0.1)[phase]
        r = min(r, rmax + 0.8)
        by_y[yy] = disc(v, x, yy, z, r, rng)
    snow_caps(v, by_y, rng, heavy=0.7)
    if h >= 15:  # root flare
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if rng.random() < 0.5:
                v.keep(x + dx, y, z + dz, LOG)


def pine(v, x, y, z, h, rng):
    """Tall bare trunk with a flat crown near the top."""
    for i in range(h):
        v.set(x, y + i, z, LOG)
    by_y = {}
    crown = rng.randint(4, 6)
    for i in range(crown):
        yy = y + h - i
        r = (1.2, 2.4, 3.1, 2.6, 3.4, 2.2)[i] + rng.random() * 0.5
        by_y[yy] = disc(v, x, yy, z, r, rng, ragged=0.5)
    v.set(x, y + h + 1, z, LEAF)
    by_y[y + h + 1] = [(x, z)]
    snow_caps(v, by_y, rng, heavy=0.5)
    for _ in range(rng.randint(1, 3)):  # dead stubs on the trunk
        yy = y + rng.randint(h // 3, h - crown - 1)
        dx, dz = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        v.keep(x + dx, yy, z + dz, LOG_X if dx else LOG_Z)
        v.keep(x + dx, yy + 1, z + dz, layer(2))


def dead(v, x, y, z, h, rng):
    for i in range(h):
        v.set(x, y + i, z, DARK)
    v.keep(x, y + h, z, layer(rng.randint(2, 5)))
    for _ in range(rng.randint(2, 4)):
        yy = y + rng.randint(h // 2, h - 1)
        dx, dz = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        n = rng.randint(1, 3)
        for i in range(1, n + 1):
            v.keep(x + dx * i, yy + (i // 2), z + dz * i, "minecraft:log2:5" if dx else "minecraft:log2:9")
            v.keep(x + dx * i, yy + (i // 2) + 1, z + dz * i, layer(rng.randint(1, 3)))


def sapling(v, x, y, z, rng):
    h = rng.randint(2, 4)
    by_y = {}
    for i in range(h):
        v.set(x, y + i, z, LOG if i < h - 1 else LEAF)
        if 0 < i < h - 1 or h == 2:
            by_y[y + i] = disc(v, x, y + i, z, 1.0 if i > 1 else 1.5, rng, ragged=0.4)
    by_y[y + h - 1] = by_y.get(y + h - 1, []) + [(x, z)]
    snow_caps(v, by_y, rng, heavy=0.9)


def boulder(v, x, y, z, rng):
    r = 1.2 + rng.random() * 1.6
    ri = int(r) + 1
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            for dy in range(-1, ri + 1):
                d = math.sqrt(dx * dx + (dy * 1.35) ** 2 + dz * dz)
                if d <= r + (rnd(x + dx * 7 + dy * 13, z + dz * 5, 44) - 0.5) * 0.9:
                    v.set(x + dx, y + dy, z + dz, rng.choice(("minecraft:stone", "minecraft:stone", "minecraft:cobblestone", "minecraft:stone:5")))
    for dx in range(-ri, ri + 1):  # snow on top
        for dz in range(-ri, ri + 1):
            for dy in range(ri, -2, -1):
                if (x + dx, y + dy, z + dz) in v.cells:
                    v.keep(x + dx, y + dy + 1, z + dz, layer(rng.randint(3, 6)))
                    break


def fallen(v, x, y, z, rng):
    n = rng.randint(4, 7)
    along_x = rng.random() < 0.5
    for i in range(n):
        px, pz = (x + i, z) if along_x else (x, z + i)
        gy = terrain.ground(px, pz, planted=True)
        v.set(px, gy, pz, LOG_X if along_x else LOG_Z)
        v.keep(px, gy + 1, pz, layer(rng.randint(3, 6)))


def blocked(x, z):
    """Keep clear: plowed surfaces with a margin, and the strip in front of the mall sign."""
    if terrain.flat_dist(x, z, planted=True) < 4.5:
        return True
    return MALL[0] - 6 <= x <= MALL[2] + 6 and MALL[1] - 4 <= z <= MALL[3] + 8


def scatter(v):
    """Places every tree, boulder and log into v, always in the same order. Returns the counts per kind."""
    x1, z1, x2, z2 = TERRAIN
    rng = random.Random(SEED)
    counts = {}
    cell = 5
    for cx in range(x1 // cell, x2 // cell):
        for cz in range(z1 // cell, z2 // cell):
            x = cx * cell + int(rnd(cx, cz, 1) * cell)
            z = cz * cell + int(rnd(cx, cz, 2) * cell)
            if blocked(x, z):
                continue
            bowl = terrain._bowl(x, z)
            if bowl > 92:
                continue
            fd = terrain.flat_dist(x, z, planted=True)
            dens = 0.62 + 0.3 * fbm(x / 40.0, z / 40.0, 2, 9)
            if fd < 14:
                dens += 0.2           # a wall of trees along the road and the lots
            if bowl > 55:
                dens *= 0.45          # far side of the hills
            roll = rnd(cx, cz, 3)
            y = terrain.ground(x, z, planted=True)
            v.item = (x, z)
            kind = None
            if roll < dens:
                t = rnd(cx, cz, 4)
                if t < 0.66:
                    kind = "spruce"
                    spruce(v, x, y, z, int(9 + rnd(cx, cz, 5) ** 1.4 * 15), rng)
                elif t < 0.80:
                    kind = "pine"
                    pine(v, x, y, z, int(14 + rnd(cx, cz, 5) * 10), rng)
                elif t < 0.87:
                    kind = "dead"
                    dead(v, x, y, z, int(5 + rnd(cx, cz, 5) * 8), rng)
                else:
                    kind = "sapling"
                    sapling(v, x, y, z, rng)
            elif roll > 0.985:
                kind = "boulder"
                boulder(v, x, y, z, rng)
            elif roll > 0.972:
                kind = "fallen"
                fallen(v, x, y, z, rng)
            elif roll > 0.94:
                kind = "sapling"
                sapling(v, x, y, z, rng)
            if kind:
                counts[kind] = counts.get(kind, 0) + 1
    return counts


def build(reset=False):
    x1, z1, x2, z2 = TERRAIN
    if reset:
        clear([x1, G, z1], [x2, 160, z2])
        terrain.build()
    v = Vox()
    counts = scatter(v)
    print("forest:", counts, len(v.cells), "blocks")
    v.flush("forest")


class Trace(Vox):
    """A Vox that remembers which item wrote what, so single items can be taken out of the standing forest."""

    def __init__(self):
        Vox.__init__(self)
        self.item = None
        self.log = {}

    def set(self, x, y, z, block):
        Vox.set(self, x, y, z, block)
        self.log.setdefault((x, y, z), []).append((self.item, True, block))

    def keep(self, x, y, z, block):
        Vox.keep(self, x, y, z, block)
        self.log.setdefault((x, y, z), []).append((self.item, False, block))


def remove(inside, name="forest removal", clear=None):
    """Takes out every item rooted where inside(x, z) is true. The scatter is replayed, so the neighbours keep their
    exact shape and get back the cells a removed tree had taken from them. clear = (x1, y1, z1, x2, y2, z2) also empties
    that box of everything except what the remaining trees have in it. Returns the removed roots."""
    t = Trace()
    scatter(t)
    out, gone = Vox(), set()

    def left(cell):
        val = None
        for item, is_set, block in t.log.get(cell, ()):
            if inside(*item):
                gone.add(item)
            elif is_set or val is None:
                val = block
        return val

    for cell, writes in t.log.items():
        if any(inside(*w[0]) for w in writes):
            val = left(cell)
            if val != t.cells[cell]:
                out.set(cell[0], cell[1], cell[2], val or "minecraft:air")
    if clear:
        x1, y1, z1, x2, y2, z2 = clear
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    out.set(x, y, z, left((x, y, z)) or "minecraft:air")
    for (x, z) in gone:              # the snow layer a trunk stood in
        top, n = terrain.column(x, z, planted=True)
        if n and out.cells.get((x, top, z)) == "minecraft:air" and not (clear and x1 <= x <= x2 and z1 <= z <= z2):
            out.set(x, top, z, layer(n))
    print("forest: %d items out" % len(gone))
    out.flush(name)
    return gone


if __name__ == "__main__":
    build(reset="--reset" in sys.argv)
