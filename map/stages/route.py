"""The road. One centre line: in from the west edge, past the gas station, round the east side of the hill over a
low pass, through a hairpin and west again along the front of the megamall lot, then off the map.

s is the distance along the centre line in blocks: 0 in front of the station, growing towards the mall.
The asphalt is 13 blocks wide. Where the road runs along x the centre line lies on z + 0.5, so that 13 whole blocks
are asphalt: z = -6..6 at the station, and z = -6..6 of the mall frame in front of the lot.

Run: python3 route.py        prints the marks along the road
"""
import math

import numpy as np

from common import G, MALL_SHIFT

HALF = 6.5          # half width of the asphalt
STEP = 0.25         # spacing of the samples along the centre line

# East of the station: straight, right 70, straight, left 40, straight, hairpin right 150, then west past the mall.
L0, A1, R1, A2, R2, L2, R3 = 84.0, 70.0, 60.0, 40.0, 60.0, 10.0, 45.0
_a1, _t2 = math.radians(A1), math.radians(A1 - A2)
# the straight between the first two bends is as long as it takes to come out of the hairpin on the mall's road
L1 = (MALL_SHIFT[2] - R1 * (1 - math.cos(_a1)) - R2 * (math.cos(_t2) - math.cos(_a1)) - L2 * math.sin(_t2)
      - R3 * (math.cos(_t2) + 1)) / math.sin(_a1)
EAST = [("S", L0), ("R", R1, A1), ("S", L1), ("L", R2, A2), ("S", L2), ("R", R3, 180.0 - (A1 - A2)),
        ("S", 271.0), ("L", 110.0, 25.0), ("S", 150.0)]
# West of the station, traced away from it: a long S that brings the road in 29 blocks further north.
WEST = [("S", 104.0), ("R", 120.0, 22.0), ("S", 30.0), ("L", 120.0, 22.0), ("S", 110.0)]

# Height of the asphalt: knots (s, y) joined by straight grades and then rounded. Level in front of the station and
# all along the mall, 8.4 blocks up over the pass between them.
KNOTS = [(-400, 106.0), (-300, 105.5), (-215, 103.2), (-128, G), (104, G), (222, G + 8.4), (246, G + 8.4), (348, G + 1.6),
         (372, G), (636, G), (720, G + 3.0), (800, G + 4.5), (900, G + 5.0)]
ROUND = 16          # the grades are rounded over this many blocks, twice


def _trace(x, z, th, segs):
    pts = [(x, z, th)]
    for seg in segs:
        if seg[0] == "S":
            n = max(1, int(round(seg[1] / STEP)))
            for i in range(1, n + 1):
                d = seg[1] * i / n
                pts.append((x + d * math.cos(th), z + d * math.sin(th), th))
        else:
            sign = 1.0 if seg[0] == "R" else -1.0          # R turns towards the south when driving east
            r, ang = seg[1], math.radians(seg[2])
            cx, cz = x - sign * r * math.sin(th), z + sign * r * math.cos(th)
            n = max(1, int(round(r * ang / STEP)))
            for i in range(1, n + 1):
                t = th + sign * ang * i / n
                pts.append((cx + sign * r * math.sin(t), cz - sign * r * math.cos(t), t))
        x, z, th = pts[-1]
    return pts


def _build():
    east = _trace(0.0, 0.5, 0.0, EAST)
    west = _trace(0.0, 0.5, math.pi, WEST)[1:]
    west = [(x, z, th - math.pi) for (x, z, th) in reversed(west)]      # heading turned to face the mall
    pts = np.array(west + east)
    seg = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    s -= s[len(west)]
    return pts[:, 0].copy(), pts[:, 1].copy(), pts[:, 2].copy(), s


PX, PZ, TH, S = _build()
DX, DZ = np.cos(TH), np.sin(TH)
S0, S1 = float(S[0]), float(S[-1])


def _profile():
    ks, ky = np.array([k[0] for k in KNOTS], float), np.array([k[1] for k in KNOTS], float)
    grid = np.arange(math.floor(S0) - 4 * ROUND, math.ceil(S1) + 4 * ROUND + 1, 1.0)
    y = np.interp(grid, ks, ky)
    box = np.ones(ROUND) / ROUND
    for _ in range(2):
        y = np.convolve(np.pad(y, ROUND, mode="edge"), box, mode="same")[ROUND:-ROUND]
    return grid, y


_GS, _GY = _profile()


def level(s):
    """Height of the asphalt surface at s (float y, or an array)."""
    return np.interp(s, _GS, _GY)


def at(s):
    """(x, z, heading in radians) of the centre line at s."""
    i = int(np.clip(np.searchsorted(S, s), 1, len(S) - 1))
    t = (s - S[i - 1]) / max(1e-9, S[i] - S[i - 1])
    return (float(PX[i - 1] + (PX[i] - PX[i - 1]) * t), float(PZ[i - 1] + (PZ[i] - PZ[i - 1]) * t), float(TH[i]))


def offset(s, side):
    """A point beside the road: side blocks to the right of the centre line when driving towards the mall
    (at the station that is south), negative to the left. Returns (x, z, heading)."""
    x, z, th = at(s)
    return x - side * math.sin(th), z + side * math.cos(th), th


def grid_field(x1, z1, nx, nz, reach=48.0, stride=2):
    """For the centres of the blocks x1..x1+nx-1, z1..z1+nz-1: distance to the centre line, s of the nearest point and
    the side (+1 right, -1 left). Blocks further than reach get distance inf. Arrays are indexed [x - x1, z - z1]."""
    d = np.full((nx, nz), np.inf)
    s = np.zeros((nx, nz))
    side = np.ones((nx, nz))
    w = int(math.ceil(reach)) + 1
    for i in range(0, len(PX), stride):
        cx, cz = int(math.floor(PX[i])) - x1, int(math.floor(PZ[i])) - z1
        a0, a1, b0, b1 = max(0, cx - w), min(nx, cx + w + 1), max(0, cz - w), min(nz, cz + w + 1)
        if a0 >= a1 or b0 >= b1:
            continue
        ox = (np.arange(a0, a1) + x1 + 0.5 - PX[i])[:, None]
        oz = (np.arange(b0, b1) + z1 + 0.5 - PZ[i])[None, :]
        dist = np.hypot(ox, oz)
        cur = d[a0:a1, b0:b1]
        m = dist < cur
        if not m.any():
            continue
        along = ox * DX[i] + oz * DZ[i]
        cross = oz * DX[i] - ox * DZ[i]
        cur[m] = dist[m]
        s[a0:a1, b0:b1][m] = (S[i] + along)[m]
        side[a0:a1, b0:b1][m] = np.where(cross >= 0, 1.0, -1.0)[m]
    d[d > reach] = np.inf
    return d, s, side


def query(xs, zs, reach=24.0):
    """The same three values for arbitrary points (arrays of world x and z, any shape), exact to a fraction of a bit.
    Meant for small areas: one road tile at bit resolution."""
    xs, zs = np.asarray(xs, float), np.asarray(zs, float)
    lo_x, hi_x, lo_z, hi_z = xs.min() - reach, xs.max() + reach, zs.min() - reach, zs.max() + reach
    idx = np.nonzero((PX >= lo_x) & (PX <= hi_x) & (PZ >= lo_z) & (PZ <= hi_z))[0]
    shape = xs.shape
    d = np.full(xs.size, np.inf)
    s = np.zeros(xs.size)
    side = np.ones(xs.size)
    if len(idx) == 0:
        return d.reshape(shape), s.reshape(shape), side.reshape(shape)
    fx, fz = xs.ravel(), zs.ravel()
    near = np.full(xs.size, np.inf)                 # distance to the nearest sample; d is the distance from its tangent
    cols = np.arange(fx.size)
    chunk = max(1, 4000000 // max(1, fx.size))
    for c in range(0, len(idx), chunk):
        ii = idx[c:c + chunk]
        ox = fx[None, :] - PX[ii][:, None]
        oz = fz[None, :] - PZ[ii][:, None]
        dist = np.hypot(ox, oz)
        k = np.argmin(dist, axis=0)
        best = dist[k, cols]
        m = best < near
        if not m.any():
            continue
        jj = ii[k]
        along = ox[k, cols] * DX[jj] + oz[k, cols] * DZ[jj]
        cross = oz[k, cols] * DX[jj] - ox[k, cols] * DZ[jj]
        near[m] = best[m]
        d[m] = np.abs(cross[m])
        s[m] = (S[jj] + along)[m]
        side[m] = np.where(cross[m] >= 0, 1.0, -1.0)
    d[near > reach] = np.inf
    return d.reshape(shape), s.reshape(shape), side.reshape(shape)


def marks():
    """Named places along the road as s."""
    m, s = {"station": 0.0}, 0.0
    names = ["bend 1", "bend 1 end", "bend 2", "bend 2 end", "hairpin", "hairpin end", "mall bend", "mall bend end", "east end"]
    for seg, name in zip(EAST, names):
        s += seg[1] if seg[0] == "S" else seg[1] * math.radians(seg[2])
        m[name] = s
    # along the mall the road runs west on z = MALL_SHIFT[2] + 0.5: x of the mall frame -> s
    x_end = at(m["hairpin end"])[0]
    for name, x in (("lot east", 76), ("main entry", 0), ("west entry", -58), ("lot west", -76), ("yard", -95)):
        m[name] = m["hairpin end"] + (x_end - (x + MALL_SHIFT[0]))
    m["west end"] = S0
    return m


def mall_s(x_local):
    """s of the point of the mall's road with x = x_local in the mall frame."""
    mk = marks()
    return mk["hairpin end"] + (at(mk["hairpin end"])[0] - (x_local + MALL_SHIFT[0]))


if __name__ == "__main__":
    print("L1 = %.2f, length %.0f blocks, s = %.0f .. %.0f" % (L1, S1 - S0, S0, S1))
    for name, s in sorted(marks().items(), key=lambda kv: kv[1]):
        x, z, th = at(s)
        print("  %-14s s=%7.1f  x=%7.1f z=%7.1f  heading %5.0f  y=%6.2f" % (name, s, x, z, math.degrees(th) % 360, level(s)))
