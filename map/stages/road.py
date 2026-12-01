"""Stage 20: the road, built from bits along route.py: asphalt that follows the grade and the bends, worn paint, cracks
and patches, wheel tracks, packed snow in streaks, what the plough pushed to the sides.

Everything is computed per bit in road coordinates (s along the centre line, u across it, both in blocks), so tracks,
streaks and paint follow the bends. Nothing here is a smooth height field: the snow lies in flat sheets one or two bits
thick with broken edges, and the banks are clods.

Run: python3 road.py [build]                     the whole road (about 130 tiles)
     python3 road.py tile <x> <z>                one 16 x 16 block tile (x, z = any block in it)
     python3 road.py preview <x> <z> [file.png]  a picture of that tile from above, without the game
"""
import math
import random
import sys

import numpy as np

import route
import terrain
from common import G, SEED, call, detail
from terrain import NX, NZ, X1, Z1, _hash, smooth, vnoise

ASPHALT = "chisel:basalt:7"
TILE = 16
PAL = {"a": ASPHALT, "k": "minecraft:concrete:15", "w": "minecraft:concrete:0", "y": "minecraft:concrete:4",
       "s": "minecraft:snow", "g": "minecraft:concrete_powder:8", "d": "minecraft:gravel", "i": "minecraft:packed_ice"}
RGB = {"a": (62, 62, 68), "k": (24, 24, 28), "w": (225, 225, 220), "y": (220, 180, 40), "s": (244, 247, 252),
       "g": (176, 178, 182), "d": (128, 122, 120), "i": (150, 190, 230), ".": (255, 0, 255)}
SHOULDER = 1.75         # blocks beside the asphalt that this stage builds (terrain.py leaves them level)

# Where a lot or a driveway opens onto the road there is no bank and no edge line: (s from, s to, side).
# Side -1 is the left when driving towards the mall: the station, and later the mall lot.
OPENINGS = [(-31.5, -16.5, -1), (16.5, 31.5, -1),
            (route.mall_s(10.5), route.mall_s(-10.5), -1), (route.mall_s(-51.5), route.mall_s(-64.5), -1)]


def _masks():
    f = terrain.fields()
    flat = f["paved"] & ~f["road"]
    band = (f["road"] | (f["shoulder"] & (f["rd"] - route.HALF < SHOULDER))) & ~f["keep"] & ~flat
    entry = np.zeros((NX, NZ), dtype=bool)
    for r in terrain.FLATS[2:]:                   # the lot entries are asphalt as well
        entry[r[0] - X1:r[2] - X1 + 1, r[1] - Z1:r[3] - Z1 + 1] = True
    return band | entry, entry


def _features():
    """Cracks, patches and potholes, the same on every run."""
    rng = random.Random(SEED + 22)
    cracks, s = [], route.S0
    while s < route.S1:
        s += rng.uniform(6.0, 24.0)
        cracks.append((s, rng.choice((7.0, 7.0, 3.4, 2.2)), rng.choice((-1, 1)), rng.random() * 100))
    patches, s = [], route.S0
    while s < route.S1:
        s += rng.uniform(18.0, 60.0)
        u0 = rng.uniform(-6.0, 3.5)
        patches.append((s, s + rng.uniform(1.2, 4.5), u0, u0 + rng.uniform(0.9, 2.6)))
    holes, s = [], route.S0
    while s < route.S1:
        s += rng.uniform(25.0, 70.0)
        holes.append((s, rng.choice((-4.15, -2.25, 2.25, 4.15)) + rng.uniform(-0.3, 0.3), rng.uniform(0.35, 0.6)))
    return np.array(cracks), patches, holes


BAND, ENTRY = _masks()
CRACKS, PATCHES, HOLES = _features()
_CURV = np.abs(np.gradient(np.unwrap(route.TH), route.S))


def _cells(a, size, seed, b=None, size_b=1.0):
    """A random number per cell of a grid laid over a (and b)."""
    ia = np.floor(a / size).astype(np.int64)
    ib = np.zeros_like(ia) if b is None else np.floor(b / size_b).astype(np.int64)
    return _hash(ia, ib, seed)


def surface(bx, bz, nb=TILE):
    """The road in the tile whose north-west block is (bx, bz), per bit. Arrays are indexed [x, z]:
    use (built here), ground (top of asphalt or of the shoulder's snow, in bits), top (top of everything),
    ground_c / cover_c / top_c (characters of PAL: body below the surface, the snow on asphalt, the top bit)."""
    n = nb * 16
    cx = bx + (np.arange(n) + 0.5) / 16.0
    cz = bz + (np.arange(n) + 0.5) / 16.0
    xs, zs = np.meshgrid(cx, cz, indexing="ij")
    d, s, side = route.query(xs, zs, reach=14.0)
    d = np.where(np.isfinite(d), d, 99.0)
    u, au = d * side, d
    grow = lambda m: np.repeat(np.repeat(m[bx - X1:bx - X1 + nb, bz - Z1:bz - Z1 + nb], 16, 0), 16, 1)
    band, entry = grow(BAND), grow(ENTRY)
    asph = band & ((au <= route.HALF) | entry)
    sh = band & ~asph
    lev = np.where(entry, G * 16, np.rint(route.level(s) * 16.0)).astype(np.int64)
    # on an entry the road coordinates mean nothing: use the world's
    s = np.where(entry, xs * 0.9 + 400.0, s)
    u = np.where(entry, np.where(np.abs(zs % 7.0 - 3.5) < 9, (xs % 6.5) - 3.25, 0.0), u)
    au = np.where(entry, np.abs(u), au)

    opening = np.zeros((n, n), dtype=bool)
    for s0, s1, sd in OPENINGS:
        opening |= (s >= s0) & (s <= s1) & (side == sd)
    jit = _hash(np.floor(s * 8).astype(np.int64), np.floor(u * 8).astype(np.int64), 72) - 0.5        # cells of two bits

    # wheel tracks: bare asphalt, two per lane
    wob = 0.16 * vnoise(s / 21.0, np.sign(u) * 5.0 + 11.0, 71)
    tr = np.minimum(np.abs(au - 2.25 - wob), np.abs(au - 4.15 - wob))
    track = tr < 0.36 + 0.10 * vnoise(s / 6.0, u * 0.7 + 3.0, 73) + 0.16 * jit
    # packed snow in streaks along the road: always in the middle, often between the wheels, seldom elsewhere
    streak = vnoise(s / 8.0, u / 1.0 + 20.0, 74) + 0.4 * vnoise(s / 1.9, u / 0.42, 75) + 0.5 * jit
    thr = np.where(au < 1.25, -0.15, np.where((au > 2.75) & (au < 3.65), 0.0, 0.45))
    thr = thr + 0.7 * smooth(0.1, 0.6, vnoise(s / 27.0, 1.5, 89))        # stretches the plough scraped clean
    cover = (streak > thr).astype(np.int64) + ((streak > thr + 0.5) & (vnoise(s / 4.0, u / 0.7 + 50.0, 76) > 0.0))
    cover[track] = 0
    # the plough's windrow leans onto the outer block of the asphalt, in clods
    clod = _cells(s, 0.42, 77, au + 40.0 * (side > 0), 0.34)
    ramp = np.clip((au - 5.45 - 0.5 * vnoise(s / 6.0, side * 2.0, 90)) / 1.05, 0.0, 1.0)
    lean = np.floor(ramp * 5.0 + clod * 3.0 * (ramp > 0.08) + 0.5 * jit).astype(np.int64)
    cover = np.where((au > 4.9) & ~opening & ~entry, np.maximum(cover, lean), cover)
    # here and there the wind lays a tongue of snow across a lane, thin at its tip
    reach = 6.5 - 11.0 * smooth(0.35, 0.8, vnoise(s / 31.0, 7.7, 78))
    lat = u * np.where(vnoise(s / 90.0, 3.3, 79) > 0, 1.0, -1.0)
    tip = lat - reach - 0.6 * vnoise(s / 1.3, 5.0, 80) - 0.25 * jit
    drift = np.clip(np.floor(np.clip(tip, 0, None) * 1.3 + (tip > 0)), 0, 5).astype(np.int64)
    drift = np.where(track, np.maximum(drift - 2, 0), drift)
    cover = np.where(entry, cover, np.maximum(cover, drift))
    cover = np.where(asph, cover, 0)

    # the asphalt's own top bit: paint, cracks, patches
    top_c = np.full((n, n), ord("a"), dtype=np.uint8)
    for s0, s1, u0, u1 in PATCHES:
        top_c[(s > s0) & (s < s1) & (u > u0) & (u < u1) & (jit > -0.42)] = ord("k")
    i = np.clip(np.searchsorted(CRACKS[:, 0], s), 1, len(CRACKS) - 1)
    for k in (i - 1, i):
        cs, cw, cd, cp = CRACKS[k, 0], CRACKS[k, 1], CRACKS[k, 2], CRACKS[k, 3]
        wig = 0.30 * vnoise(u / 0.8, cp, 82) + 0.12 * vnoise(u / 0.21, cp + 9.0, 83)
        top_c[(np.abs(s - cs - wig) < 0.034) & (u * cd > -cw) & (u * cd < 6.6)] = ord("k")
    along = np.abs(au - 3.25 - 0.3 * vnoise(s / 2.6, np.sign(u) * 9.0, 84)) < 0.034
    top_c[along & (vnoise(s / 40.0, 4.4, 85) > 0.3)] = ord("k")
    worn = _hash(np.floor(s * 8).astype(np.int64), np.floor(u * 8).astype(np.int64), 81) < 0.8
    curv = np.interp(s, route.S, _CURV)
    top_c[(au > 5.1875) & (au < 5.375) & worn & ~opening & ~entry] = ord("w")
    dashed = (au < 0.125) & (np.mod(s, 9.0) < 3.0) & (curv < 0.004)
    double = (au > 0.0625) & (au < 0.25) & (curv >= 0.004)
    top_c[(dashed | double) & worn & ~entry] = ord("y")
    # potholes in the wheel tracks, iced over
    dig = np.zeros((n, n), dtype=np.int64)
    for hs, hu, hr in HOLES:
        q = np.hypot(s - hs, u - hu) / hr + 0.35 * jit
        hole = np.clip(np.floor(3.4 - 3.4 * q * q), 0, 3).astype(np.int64)
        dig = np.maximum(dig, np.where(entry, 0, hole))
    top_c[dig >= 2] = ord("i")
    top_c[dig == 1] = ord("a")
    cover[dig > 0] = 0
    ground = lev - dig

    # dirty snow: the top bit of the windrow is grey here and there
    cover_c = np.full((n, n), ord("s"), dtype=np.uint8)
    dirt = _cells(s, 0.42, 88, au + 40.0 * (side > 0), 0.34)             # one colour per clod
    crust_top = np.where((au > 5.3) & (dirt < 0.3), ord("g"), ord("s")).astype(np.uint8)
    crust_top[(au > 5.6) & (dirt < 0.06)] = ord("d")

    # the shoulder: a ridge of clods half a block out, then a low strip up to the bank that terrain.py builds
    e = au - route.HALF
    clod2 = _cells(s, 0.55, 86, e + 60.0 * (side > 0), 0.38)
    big = _cells(s, 1.7, 87, side, 1.0)
    ridge = (2.5 + 5.5 * clod2 + 4.0 * big) * np.clip(1.0 - np.abs(e - 0.5) / 0.8, 0.0, 1.0) ** 0.5
    hs = np.floor(np.maximum(ridge, 1.0 + 2.0 * clod2) + 0.6 * jit + 0.5).astype(np.int64)
    dirt2 = _cells(s, 0.55, 91, e + 60.0 * (side > 0), 0.38)
    sh_top = np.where((e < 0.95) & (dirt2 < 0.3), ord("g"), ord("s")).astype(np.uint8)
    sh_top[(e < 0.7) & (dirt2 < 0.07)] = ord("d")

    use = asph | sh
    ground = np.where(sh, lev + np.maximum(hs, 1), ground)
    top = np.where(asph, ground + cover, ground)
    ground_c = np.where(sh, ord("s"), ord("a")).astype(np.uint8)
    surf_c = np.where(sh, sh_top, top_c)
    return {"use": use, "asph": asph, "ground": ground, "top": top, "ground_c": ground_c, "surf_c": surf_c,
            "cover_c": cover_c, "crust_top": crust_top}


def _tiles():
    for bx in range(X1, X1 + NX, TILE):
        for bz in range(Z1, Z1 + NZ, TILE):
            if BAND[bx - X1:bx - X1 + TILE, bz - Z1:bz - Z1 + TILE].any():
                yield bx, bz


def tile(bx, bz, quiet=False):
    """Builds one tile: the blocks it owns are emptied from the lowest surface up, then the bits are set."""
    f = surface(bx, bz)
    use = f["use"]
    if not use.any():
        return 0
    ix, iz = np.nonzero(use)
    a0, a1, b0, b1 = [int(v) for v in ((ix.min() // 16) * 16, (ix.max() // 16 + 1) * 16, (iz.min() // 16) * 16, (iz.max() // 16 + 1) * 16)]
    crop = lambda m: m[a0:a1, b0:b1]
    use, ground, top = crop(use), crop(f["ground"]), crop(f["top"])
    ground_c, surf_c, cover_c, crust_top = crop(f["ground_c"]), crop(f["surf_c"]), crop(f["cover_c"]), crop(f["crust_top"])
    asph = crop(f["asph"])
    y0 = int((ground[use].min() - 1) // 16)
    y1 = int((top[use].max() - 1) // 16)
    # empty the blocks first: a model set on top of what stands there would keep the old bits in its gaps
    cols = BAND[bx - X1 + a0 // 16:bx - X1 + a1 // 16, bz - Z1 + b0 // 16:bz - Z1 + b1 // 16]
    rows = ["".join("a" if cols[i, k] else "." for i in range(cols.shape[0])) for k in range(cols.shape[1])]
    call("build_voxels", {"origin": [bx + a0 // 16, y0, bz + b0 // 16], "updates": False,
                          "voxels": {"palette": {"a": "minecraft:air"}, "layers": [rows] * (y1 - y0 + 2)}})
    layers = []
    dot = ord(".")
    for yy in range((y1 - y0 + 1) * 16):
        y = y0 * 16 + yy
        lay = np.full(use.shape, dot, dtype=np.uint8)
        m = use & (y < ground - 1)
        lay[m] = ground_c[m]
        m = use & (y == ground - 1)
        lay[m] = surf_c[m]
        m = asph & (y >= ground) & (y < top)
        lay[m] = cover_c[m]
        m = asph & (y >= ground) & (y == top - 1)
        lay[m] = crust_top[m]
        layers.append([lay[:, k].tobytes().decode("ascii") for k in range(lay.shape[1])])
    r = detail([bx + a0 // 16, y0, bz + b0 // 16], [{"type": "voxels", "at": [0, 0, 0], "palette": PAL, "layers": layers}],
               name="road %d,%d" % (bx, bz), quiet=quiet)
    return r.get("blocks_changed", r.get("blocks", 0)) or 0


def build():
    n = blocks = 0
    for bx, bz in _tiles():
        blocks += tile(bx, bz, quiet=True)
        n += 1
        if n % 10 == 0:
            print("  %d tiles, %d blocks" % (n, blocks), flush=True)
    print("road: %d tiles, %d blocks" % (n, blocks))


def preview(bx, bz, path="/tmp/road.png", px=4):
    from PIL import Image
    f = surface(bx, bz)
    n = f["use"].shape[0]
    rgb = np.zeros((n, n, 3))
    snow = f["asph"] & (f["top"] > f["ground"])
    ch = np.where(snow, f["crust_top"], f["surf_c"])
    for c, col in RGB.items():
        rgb[ch == ord(c)] = col
    h = f["top"].astype(float)
    gx, gz = np.gradient(h)
    rgb *= np.clip(1.0 - 0.16 * gx - 0.10 * gz, 0.55, 1.25)[:, :, None]      # every step of one bit shows as an edge
    rgb[~f["use"]] = (200, 205, 215)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((n * px, n * px), Image.NEAREST)
    img.save(path)
    u = f["use"]
    print("wrote", path, "bits used %d, cover levels %s" % (int(u.sum()), np.unique((f["top"] - f["ground"])[f["asph"]]).tolist()))


def _origin(x, z):
    return X1 + ((int(x) - X1) // TILE) * TILE, Z1 + ((int(z) - Z1) // TILE) * TILE


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "preview":
        preview(*_origin(a[1], a[2]), *a[3:4])
    elif a and a[0] == "tile":
        print(tile(*_origin(a[1], a[2])))
    elif not a or a[0] == "build":
        build()
    else:
        print(__doc__)
