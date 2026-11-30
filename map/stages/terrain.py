"""Stage 10: landscape. Snow-covered ground, a ring of hills around the set, plowed flats for the road and the lots.

height(x, z) is the snow surface (float y). Other stages import it to stand things on the ground.
Run: python3 terrain.py [--reset]     --reset first clears everything above ground in the terrain bounds.
"""
import functools
import math
import sys

from common import (G, GAS_LOT, LOT, MALL, ROAD_HALF, TERRAIN, YARD, call, clear, fbm, rect_dist, smooth)

CX, CZ = 0, 20  # centre of the set
FLATS = [
    GAS_LOT,
    (LOT[0], LOT[1], LOT[2], MALL[3]),      # parking, apron and the mall footprint
    (-10, ROAD_HALF, 10, LOT[1]),           # main entry of the parking
    (-64, ROAD_HALF, -52, LOT[1]),          # west entry
    (-31, -8, -17, -ROAD_HALF),             # gas station driveways
    (17, -8, 31, -ROAD_HALF),
]
# Dug out with straight sides after the forest was planted (yard.py). They are not part of FLATS: the slopes around
# them stay as they were, and forest.py replays its scatter on the landscape before the cuts (planted=True).
CUTS = [YARD]


def _bowl(x, z):
    return max(0.0, math.hypot(x / 1.15, z - CZ) - 108.0)


def natural(x, z):
    """Unplowed snow surface."""
    d = _bowl(x, z)
    ring = smooth(0, 44, d) * (1 - smooth(50, 94, d))
    ridge = 16.0 * ring * (0.8 + 0.45 * fbm(x / 95.0, z / 95.0, 2, 5))
    amp = 0.4 + 0.6 * ring
    rough = 4.0 * fbm(x / 64.0, z / 64.0, 4, 1) + 1.5 * fbm(x / 21.0, z / 21.0, 3, 2) + 0.3 * fbm(x / 6.0, z / 6.0, 2, 3)
    h = 101.3 + ridge + rough * amp
    return 100.0 + (h - 100.0) * (1 - smooth(86, 98, d))


def flat_dist(x, z, planted=False):
    """Distance to the nearest plowed surface (0 on it). planted = the landscape before the cuts."""
    d = max(0.0, abs(z) - ROAD_HALF)
    for r in (FLATS if planted else FLATS + CUTS):
        if d == 0:
            break
        d = min(d, rect_dist(x, z, r))
    return d


@functools.lru_cache(maxsize=None)
def height(x, z, planted=False):
    d = flat_dist(x, z, True)
    if d == 0 or (not planted and any(rect_dist(x, z, r) == 0 for r in CUTS)):
        return float(G)
    n = natural(x, z)
    width = 6.0 + max(0.0, n - 101.3) * 1.25          # wider cut where the hills are high
    bank = 0.95 * math.exp(-((d - 2.3) / 1.4) ** 2) * (0.65 + 0.35 * fbm(x / 9.0, z / 9.0, 2, 7))   # plowed berm
    return G + (n - G) * smooth(0, width, d) + bank


def column(x, z, planted=False):
    """(top, layers): solid blocks fill y < top, then a snow layer of 1..7 eighths at y = top."""
    h = height(x, z, planted)
    top = int(math.floor(h + 1e-6))
    n = int((h - top) * 8 + 0.5)
    if n >= 8:
        top, n = top + 1, 0
    return top, n


def ground(x, z, planted=False):
    """First free y above the snow at this column (where something standing on the ground starts)."""
    top, n = column(x, z, planted)
    return top + (1 if n >= 5 else 0)


def build(reset=False):
    x1, z1, x2, z2 = TERRAIN
    if reset:
        clear([x1, G, z1], [x2, 200, z2])
    tile = 64
    palette = {"s": "minecraft:stone", "d": "minecraft:dirt", "S": "minecraft:snow", "a": "minecraft:air"}
    for i in range(1, 8):
        palette[str(i)] = "minecraft:snow_layer:%d" % (i - 1)
    total = 0
    for tx in range(x1 // tile, x2 // tile + 1):
        for tz in range(z1 // tile, z2 // tile + 1):
            cols = {}
            ymax = G
            for x in range(tx * tile, tx * tile + tile):
                for z in range(tz * tile, tz * tile + tile):
                    if x1 <= x <= x2 and z1 <= z <= z2:
                        c = column(x, z)
                        cols[(x, z)] = c
                        ymax = max(ymax, c[0] + 1)
            if not cols:
                continue
            y0 = G - 1
            layers = []
            for y in range(y0, ymax + 1):
                rows = []
                for z in range(tz * tile, tz * tile + tile):
                    row = []
                    for x in range(tx * tile, tx * tile + tile):
                        c = cols.get((x, z))
                        if c is None:
                            row.append(".")
                            continue
                        top, n = c
                        if y < top:
                            row.append("S" if y >= top - 2 else ("d" if y >= top - 5 else "s"))
                        elif y == top and n:
                            row.append(str(n))
                        else:
                            row.append("." if y > top + 1 else "a")
                    rows.append("".join(row))
                layers.append(rows)
            call("build_voxels", {"origin": [tx * tile, y0, tz * tile], "voxels": {"palette": palette, "layers": layers}, "updates": False})
            total += len(cols)
            print("  terrain tile %d,%d  up to y=%d" % (tx, tz, ymax), flush=True)
    print("terrain: %d columns" % total)


if __name__ == "__main__":
    build(reset="--reset" in sys.argv)
