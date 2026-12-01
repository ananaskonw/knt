"""Stage 10: landscape. Hills, rock steps, the pass the road climbs, a frozen pond, plowed surfaces with their banks.

The ground is computed once for the whole map as arrays (numpy) and kept in a cache file; height(), column(),
ground() and flat_dist() answer from them, in the coordinates of the current frame (see common.py).

Run: python3 terrain.py build [--reset]    --reset first clears everything above ground, except the station lot
     python3 terrain.py preview [file.png]  a shaded picture of the relief without the game
"""
import hashlib
import math
import os
import sys

import numpy as np

import common
import route
from common import G, GAS_LOT, LOT, MALL, ROAD_HALF, TERRAIN, YARD, call, clear, world_rect

X1, Z1, X2, Z2 = TERRAIN
NX, NZ = X2 - X1 + 1, Z2 - Z1 + 1

# Plowed, level surfaces besides the road (world rectangles).
FLATS = [
    GAS_LOT,
    world_rect((LOT[0], LOT[1], LOT[2], MALL[3])),          # parking, apron and the mall footprint
    world_rect((-10, ROAD_HALF + 1, 10, LOT[1])),           # main entry of the parking
    world_rect((-64, ROAD_HALF + 1, -52, LOT[1])),          # west entry
]
# Dug out with straight sides and held by walls (yard.py). The slopes around them stay as they are; planted=True asks
# for the landscape before the cut.
CUTS = [world_rect(YARD)]
# build() does not touch these columns: what stands there is not rebuilt with the landscape.
KEEP = [GAS_LOT]

# Landforms: centre x, z, radius x, z, height. The hill between the station and the mall has the laboratory under it.
HILLS = [
    (10, 90, 118, 64, 25), (-62, 102, 52, 42, 8), (150, 128, 34, 30, 9),      # the hill, its west top, the knoll in the hairpin
    (186, 100, 72, 62, 9),                                                     # the saddle the road crosses
    (-30, -146, 215, 52, 18), (92, -122, 70, 50, 8), (-190, -105, 70, 55, 9),  # ridge behind the station
    (196, -62, 80, 75, 14), (240, 95, 46, 150, 19), (222, 262, 70, 84, 13),    # north-east, east rim, south-east
    (0, 345, 240, 46, 18), (-150, 330, 60, 50, 6),                             # ridge behind the mall
    (-135, 300, 52, 60, 11),                                                   # the slope the service yard is cut into
    (-222, 105, 46, 110, 17), (-215, 300, 60, 70, 12),                         # west rim
]
POND = (-176, 60, 30, 23)          # centre x, z, radius x, z: ice at y = 97


# ---------------------------------------------------------------- noise on arrays (same hash as common.py)
def _hash(ix, iz, seed):
    n = (ix * 374761393 + iz * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def vnoise(x, z, seed=0):
    ix, iz = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fz = x - ix, z - iz
    u, v = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b = _hash(ix, iz, seed), _hash(ix + 1, iz, seed)
    c, d = _hash(ix, iz + 1, seed), _hash(ix + 1, iz + 1, seed)
    return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * 2 - 1


def fbm(x, z, octaves=4, seed=0, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * vnoise(x, z, seed + o * 101)
        norm += amp
        amp *= gain
        x, z = x * 2.03 + 17.1, z * 2.03 - 9.7
    return total / norm


def smooth(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _rect_dist(xi, zi, r):
    """Distance in blocks from block (xi, zi) to a rectangle of blocks; 0 inside, 1 for the blocks next to it."""
    dx = np.maximum(np.maximum(r[0] - xi, 0), xi - r[2])
    dz = np.maximum(np.maximum(r[1] - zi, 0), zi - r[3])
    return np.hypot(dx, dz)


# ---------------------------------------------------------------- the fields
def _natural(X, Z):
    """Unplowed ground."""
    wx = X + 26.0 * fbm(X / 110.0, Z / 110.0, 3, 31)                 # bent coordinates, so no hill is an ellipse
    wz = Z + 26.0 * fbm(X / 110.0 + 40.0, Z / 110.0 - 17.0, 3, 32)
    h = np.full(X.shape, 100.7)
    for cx, cz, rx, rz, amp in HILLS:
        u = np.clip(1.0 - np.hypot((wx - cx) / rx, (wz - cz) / rz), 0.0, 1.0)
        h += amp * (0.55 * u ** 1.25 + 0.45 * u * u * (3 - 2 * u))
    crest = 1.0 - np.abs(fbm(X / 58.0, Z / 58.0, 4, 33))             # sharp crests and gullies
    up = np.clip((h - 100.7) / 6.0, 0.0, 1.0)                        # broken ground on the hills, calm valley floors
    h += (0.35 + 0.65 * up) * (4.2 * (crest - 0.62) + 2.6 * fbm(X / 37.0, Z / 37.0, 3, 34)) + 0.9 * fbm(X / 13.0, Z / 13.0, 2, 35)
    # gullies: narrow V cuts that run down the hillsides, deeper the higher the ground
    g = np.abs(fbm(X / 47.0 + 9.0, Z / 47.0 - 4.0, 3, 39))
    some = smooth(-0.1, 0.25, fbm(X / 90.0 - 3.0, Z / 90.0 + 8.0, 2, 40))        # not every slope has them
    h -= up * some * 3.4 * (1.0 - smooth(0.0, 0.13, g))
    # rock steps: on some hillsides the slope breaks into treads and risers five blocks high
    rock = smooth(0.05, 0.38, fbm(X / 75.0, Z / 75.0, 2, 36)) * np.clip((h - 103.5) / 4.0, 0.0, 1.0)
    u = (h - 100.0) / 5.0
    fl = np.floor(u)
    stepped = 100.0 + 5.0 * (fl + smooth(0.78, 0.98, u - fl))
    h += rock * (stepped - h)
    # the pond lies in a hollow
    pd = np.hypot((wx - POND[0]) / POND[2], (wz - POND[1]) / POND[3])
    h += smooth(1.9, 0.9, pd) * (97.0 - h)
    return h, pd


def _compute():
    xi = (np.arange(NX) + X1)[:, None] * np.ones((1, NZ), dtype=np.int64)
    zi = np.ones((NX, 1), dtype=np.int64) * (np.arange(NZ) + Z1)[None, :]
    xi, zi = xi.astype(np.int64), zi.astype(np.int64)
    X, Z = xi + 0.5, zi + 0.5
    nat, pd = _natural(X, Z)

    d, s, side = route.grid_field(X1, Z1, NX, NZ, reach=70.0)
    er = d - route.HALF                                              # distance beyond the asphalt edge
    lr = route.level(s)
    ef = np.full((NX, NZ), np.inf)
    for r in FLATS:
        ef = np.minimum(ef, _rect_dist(xi, zi, r))
    on_road, on_flat = er <= 0, ef == 0
    paved = on_road | on_flat
    e = np.minimum(er, ef - 0.5)                                     # distance from the nearest plowed edge
    level = np.where(on_flat | (ef - 0.5 < er), float(G), lr)        # and its height

    # the landscape keeps its height to the border where the road leaves; elsewhere it sinks to the plain outside
    edge = np.minimum(np.minimum(xi - X1, X2 - xi), np.minimum(zi - Z1, Z2 - zi))
    fade = np.maximum(smooth(0.0, 28.0, edge), smooth(46.0, 16.0, er))
    nat = 100.0 + (nat - 100.0) * fade

    t = np.maximum(0.0, e - 3.2)
    k_up = 0.55 + 0.5 * (0.5 + 0.5 * fbm(X / 23.0, Z / 23.0, 2, 37)) + 1.3 * smooth(0.1, 0.5, fbm(X / 60.0, Z / 60.0, 2, 38))
    h = level + np.clip(nat - level, -0.5 * t, k_up * t)
    h = np.where(np.isfinite(e), h, nat)
    # what the plough left: a lumpy bank three blocks away from the edge
    lump = 0.45 + 1.0 * _hash(np.floor_divide(xi, 3), np.floor_divide(zi, 3), 41) ** 2
    bank = lump * np.clip(1.0 - np.abs(e - 3.3) / 1.6, 0.0, 1.0) ** 0.7
    h = h + np.where(np.isfinite(e), bank, 0.0)
    shoulder = (~paved) & (e < 1.75)                                 # beside the asphalt the ground stays level: road.py builds there
    h = np.where(paved | shoulder, level, h)
    ice = (pd < 0.93) & ~paved & (e > 8)
    h = np.where(ice, 97.0, h)

    # snow layers: eighths of a block. The step from one level to the next is broken up, so that no slope is drawn
    # as contour lines.
    white = _hash(xi, zi, 51)
    clump = 0.5 + 0.5 * vnoise(X / 2.3, Z / 2.3, 52)
    q = np.floor(h * 8.0 + 0.15 + 0.7 * (0.6 * white + 0.4 * clump)).astype(np.int64)
    exact = paved | shoulder | ice
    q = np.where(exact, np.floor(h + 1e-6).astype(np.int64) * 8, q)
    top, n = q // 8, q % 8

    cut = np.zeros((NX, NZ), dtype=bool)
    for r in CUTS:
        cut |= _rect_dist(xi, zi, r) == 0
    keep = np.zeros((NX, NZ), dtype=bool)
    for r in KEEP:
        keep |= _rect_dist(xi, zi, r) == 0
    fd = np.where(paved, 0.0, e + 0.5)
    return {"h": h, "top": top.astype(np.int16), "n": n.astype(np.int8), "fd": fd, "paved": paved, "road": on_road,
            "shoulder": shoulder, "ice": ice, "cut": cut, "keep": keep, "level": level, "s": s, "side": side.astype(np.int8),
            "rd": d, "nat": nat}


_F = None


def fields():
    """The arrays, indexed [x - X1, z - Z1] in world coordinates: h (height), top and n (see column), fd (distance to
    the nearest plowed surface), paved, road, shoulder, ice, cut, keep, level (of the nearest plowed surface),
    s / side / rd (the road: distance along, side, distance from the centre line), nat (unplowed ground)."""
    global _F
    if _F is None:
        key = hashlib.md5()
        for name in (__file__, route.__file__):
            with open(name.replace(".pyc", ".py"), "rb") as f:
                key.update(f.read())
        key.update(repr((TERRAIN, GAS_LOT, LOT, MALL, YARD, common.MALL_SHIFT, common.SEED)).encode())
        path = "/tmp/dw_terrain_%s.npz" % key.hexdigest()[:12]
        if os.path.isfile(path):
            with np.load(path) as z:
                _F = {k: z[k] for k in z.files}
        else:
            _F = _compute()
            np.savez(path, **_F)
    return _F


def _at(x, z):
    sx, _, sz = common.shift()
    i, k = int(math.floor(x)) + sx - X1, int(math.floor(z)) + sz - Z1
    return (i, k) if 0 <= i < NX and 0 <= k < NZ else None


def _cut(f, p, planted):
    return (not planted) and bool(f["cut"][p])


def height(x, z, planted=False):
    """Snow surface (float y) of a block column. Outside the landscape lies the plain."""
    f, p = fields(), _at(x, z)
    if p is None or _cut(f, p, planted):
        return float(G)
    return float(f["h"][p])


def column(x, z, planted=False):
    """(top, layers): solid blocks fill y < top, then a snow layer of 1..7 eighths at y = top."""
    f, p = fields(), _at(x, z)
    if p is None or _cut(f, p, planted):
        return G, 0
    return int(f["top"][p]), int(f["n"][p])


def ground(x, z, planted=False):
    """First free y above the snow at this column (where something standing on the ground starts)."""
    top, n = column(x, z, planted)
    return top + (1 if n >= 5 else 0)


def flat_dist(x, z, planted=False):
    """Distance to the nearest plowed surface in blocks: 0 on it, 1 beside it. planted = the landscape before the cuts."""
    f, p = fields(), _at(x, z)
    if p is None:
        return 999.0
    if _cut(f, p, planted):
        return 0.0
    return float(f["fd"][p])


def paved(x, z):
    """True on the asphalt of the road and on the lots."""
    f, p = fields(), _at(x, z)
    return bool(p is not None and f["paved"][p])


# ---------------------------------------------------------------- building
ROCK = ("minecraft:stone", "minecraft:stone", "minecraft:stone", "minecraft:stone:5", "minecraft:stone:5", "minecraft:cobblestone")


def build(reset=False):
    f = fields()
    top = np.where(f["cut"], G, f["top"]).astype(np.int64)
    n = np.where(f["cut"], 0, f["n"]).astype(np.int64)
    if reset:
        kx1, kz1, kx2, kz2 = KEEP[0]
        for a, b in (((X1, Z1), (X2, kz1 - 1)), ((X1, kz2 + 1), (X2, Z2)), ((X1, kz1), (kx1 - 1, kz2)), ((kx2 + 1, kz1), (X2, kz2))):
            clear([a[0], G - 1, a[1]], [b[0], 170, b[1]])
        print("  cleared above ground", flush=True)
    # how much of a column's side shows: the drop to its lowest neighbour
    pad = np.pad(top, 1, mode="edge")
    low = np.minimum(np.minimum(pad[:-2, 1:-1], pad[2:, 1:-1]), np.minimum(pad[1:-1, :-2], pad[1:-1, 2:]))
    drop = top - low
    palette = {"s": "minecraft:stone", "d": "minecraft:dirt", "S": "minecraft:snow", "a": "minecraft:air",
               "i": "minecraft:ice", "p": "minecraft:packed_ice", "r": ROCK[0], "n": ROCK[3], "c": ROCK[5]}
    for i in range(1, 8):
        palette[str(i)] = "minecraft:snow_layer:%d" % (i - 1)
    tile, total = 64, 0
    for tx in range(X1 // tile, X2 // tile + 1):
        for tz in range(Z1 // tile, Z2 // tile + 1):
            xs = [x for x in range(tx * tile, tx * tile + tile) if X1 <= x <= X2]
            zs = [z for z in range(tz * tile, tz * tile + tile) if Z1 <= z <= Z2]
            if not xs or not zs:
                continue
            a0, a1, b0, b1 = xs[0] - X1, xs[-1] - X1 + 1, zs[0] - Z1, zs[-1] - Z1 + 1
            t_, n_, d_, l_ = top[a0:a1, b0:b1], n[a0:a1, b0:b1], drop[a0:a1, b0:b1], low[a0:a1, b0:b1]
            keep, paved_, ice = f["keep"][a0:a1, b0:b1], (f["paved"] | f["shoulder"] | f["cut"])[a0:a1, b0:b1], f["ice"][a0:a1, b0:b1]
            if keep.all():
                continue
            y0 = min(G - 1, int(min(t_.min(), l_.min())) - 2)
            y1 = int(t_.max()) + 1
            layers = []
            for y in range(y0, y1 + 1):
                rows = []
                for k in range(len(zs)):
                    row = []
                    for i in range(len(xs)):
                        if keep[i, k]:
                            row.append(".")
                            continue
                        tp = int(t_[i, k])
                        if y >= tp:
                            if y == tp and n_[i, k]:
                                row.append(str(int(n_[i, k])))
                            else:
                                row.append("a" if (y <= G or y <= tp + 1) else ".")
                        elif ice[i, k]:
                            row.append("i" if y == tp - 1 else ("p" if y == tp - 2 else "s"))
                        elif paved_[i, k]:
                            row.append("S" if y == tp - 1 else "s")
                        elif d_[i, k] >= 3 and y >= l_[i, k] - 1 and (y < tp - 1 or d_[i, k] >= 6):
                            row.append("rrrnnc"[int(common.rnd(xs[i] * 3 + y, zs[k] * 3 - y, 61) * 5.999)])
                        else:
                            row.append("S" if y >= tp - 2 else ("d" if y >= tp - 5 else "s"))
                    rows.append("".join(row))
                layers.append(rows)
            call("build_voxels", {"origin": [xs[0], y0, zs[0]], "voxels": {"palette": palette, "layers": layers}, "updates": False})
            total += len(xs) * len(zs)
            print("  terrain tile %d,%d  y=%d..%d" % (tx, tz, y0, y1), flush=True)
    print("terrain: %d columns" % total)


def preview(path="/tmp/relief.png", scale=2):
    from PIL import Image
    f = fields()
    h = np.where(f["cut"], G, f["h"]).astype(float)
    gx, gz = np.gradient(h)
    slope = np.hypot(gx, gz)
    shade = np.clip(0.80 - 1.1 * gx - 0.7 * gz, 0.15, 1.3)           # light from the north-west
    t = np.clip((h - 97.0) / 29.0, 0, 1)[:, :, None]
    rgb = np.array([150, 185, 150.0]) * (1 - t) + np.array([255, 250, 240.0]) * t
    band = (np.floor(h / 4.0) != np.floor(np.roll(h, 1, 0) / 4.0)) | (np.floor(h / 4.0) != np.floor(np.roll(h, 1, 1) / 4.0))
    rgb[slope > 1.4] = (120, 110, 104)
    rgb *= shade[:, :, None]
    rgb[band] *= 0.8                                                 # a contour every four blocks
    rgb[f["ice"]] = (120, 170, 225)
    rgb[f["paved"] & ~f["road"]] = (150, 152, 158)
    rgb[f["road"]] = (58, 58, 64)
    rgb[f["cut"]] = (110, 100, 96)
    rgb[f["keep"]] = (170, 150, 120)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8).transpose(1, 0, 2))
    img = img.resize((NX * scale, NZ * scale), Image.NEAREST)
    img.save(path)
    free = ~(f["paved"] | f["shoulder"] | f["ice"])
    parts = [float(((slope >= a) & (slope < b) & free).sum()) / free.sum() for a, b in ((0, 0.05), (0.05, 0.15), (0.15, 0.4), (0.4, 1.0), (1.0, 99))]
    print("wrote", path, "height %.1f..%.1f" % (h.min(), h.max()), "road blocks", int(f["road"].sum()), "ice", int(f["ice"].sum()))
    print("slope share: flat %.2f gentle %.2f slope %.2f steep %.2f cliff %.2f" % tuple(parts))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        preview(*(sys.argv[2:3]))
    elif len(sys.argv) > 1 and sys.argv[1] == "build":
        build(reset="--reset" in sys.argv)
    else:
        print(__doc__)
