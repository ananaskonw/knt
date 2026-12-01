"""Shared helpers for the Deep Winter build scripts.

Every stage script is deterministic and can be re-run: it clears its own volume first, then builds.
Coordinates: +x east, +z south, y up. G = feet level of the plowed ground (top solid block is G-1).
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MAP_ROOT, "tools"))
import mcp  # noqa: E402

G = 100
SEED = 20261130
SHOTS = os.environ.get("SHOTS", "/tmp/shots")

# ---------------------------------------------------------------- layout (block coordinates, inclusive)
ROAD_HALF = 6                      # asphalt spans 13 blocks; in front of the station that is z = -6..6
GAS_LOT = (-34, -58, 34, -7)       # x1, z1, x2, z2: forecourt + store
STORE = (-12, -54, 12, -38)        # outer walls of the store
SHAFT = (7, -47, 10, -44)          # hole behind the counter, 4 x 4
# The megamall stands far down the road. Its scripts keep coordinates of their own, in which the road in front of the
# lot is z = 0 again: LOT, MALL and YARD are in that frame, and MALL_SHIFT moves them into the world (see frames below).
LOT = (-76, 13, 76, 96)            # megamall parking (mall frame)
MALL = (-76, 101, 76, 126)         # megamall shell (mall frame)
YARD = (-95, 93, -77, 118)         # floor of the service yard west of the mall, cut into the slope (mall frame)
MALL_SHIFT = (0, 0, 176)           # mall frame -> world
TERRAIN = (-256, -192, 271, 383)   # generated landscape (world)


# ---------------------------------------------------------------- frames
# Everything a stage sends to the game goes through the helpers below, and they add the shift of the current frame.
# parking.py, parking_extra.py, mall.py and yard.py run in the mall frame; every other script runs in the world frame
# and wraps what belongs to the mall in "with frame('mall'):". terrain.py answers in the current frame as well.
FRAMES = {"world": (0, 0, 0), "mall": MALL_SHIFT}
MALL_SCRIPTS = ("parking.py", "parking_extra.py", "mall.py", "yard.py")
_shift = FRAMES["mall"] if os.path.basename(sys.argv[0]) in MALL_SCRIPTS else FRAMES["world"]


def shift():
    """(dx, dy, dz) of the current frame."""
    return _shift


class frame(object):
    """with frame("mall"): ...   coordinates inside the block are local to that frame."""

    def __init__(self, name):
        self.new = FRAMES[name] if isinstance(name, str) else tuple(name)

    def __enter__(self):
        global _shift
        self.old, _shift = _shift, self.new
        return self

    def __exit__(self, *exc):
        global _shift
        _shift = self.old


def to_world(p):
    return [p[0] + _shift[0], p[1] + _shift[1], p[2] + _shift[2]]


def world_rect(r, name="mall"):
    """A rectangle (x1, z1, x2, z2) of a frame in world coordinates."""
    dx, _, dz = FRAMES[name]
    return (r[0] + dx, r[1] + dz, r[2] + dx, r[3] + dz)


_VEC_KEYS = ("from", "to", "origin", "center", "pos", "camera", "look_at", "dest")


def _moved(args):
    """A copy of tool arguments with every position moved into the world."""
    if _shift == (0, 0, 0) or not args:
        return args
    dx, dy, dz = _shift
    a = dict(args)
    for k in _VEC_KEYS:
        v = a.get(k)
        if isinstance(v, (list, tuple)) and all(isinstance(c, (int, float)) for c in v):
            if len(v) == 3:
                a[k] = to_world(v)
            elif len(v) == 2:                       # heightmap takes [x, z]
                a[k] = [v[0] + dx, v[1] + dz]
    if "origin" not in a and isinstance(a.get("blocks"), list):
        a["blocks"] = [dict(b, x=b["x"] + dx, y=b["y"] + dy, z=b["z"] + dz) if isinstance(b, dict) and "x" in b else b
                       for b in a["blocks"]]
    if isinstance(a.get("orbit"), dict) and isinstance(a["orbit"].get("target"), (list, tuple)):
        a["orbit"] = dict(a["orbit"], target=to_world(a["orbit"]["target"]))
    if all(isinstance(a.get(k), (int, float)) for k in ("x", "y", "z")):
        a["x"], a["y"], a["z"] = a["x"] + dx, a["y"] + dy, a["z"] + dz
    return a


# ---------------------------------------------------------------- game calls
def call(tool, args=None, **kw):
    return mcp.call(tool, _moved(args), **kw)


def cmd(*commands):
    return mcp.call("run_commands", {"commands": list(commands)})


def fill(a, b, block, **kw):
    args = {"from": list(a), "to": list(b), "block": block, "updates": False}
    args.update(kw)
    return mcp.call("fill", _moved(args))


def clear(a, b):
    """Air-fills a box in slabs that stay under the per-call block limit."""
    x1, y1, z1 = [min(a[i], b[i]) for i in range(3)]
    x2, y2, z2 = [max(a[i], b[i]) for i in range(3)]
    per_layer = (x2 - x1 + 1) * (z2 - z1 + 1)
    step = max(1, 400000 // per_layer)
    y = y1
    while y <= y2:
        fill([x1, y, z1], [x2, min(y2, y + step - 1), z2], "minecraft:air")
        y += step


def detail(origin, ops, materials=None, parts=None, vars=None, edit=False, name="", quiet=False, **kw):
    """One Chisels and Bits model. Coordinates are bits (16 per block) from the min corner of origin."""
    args = {"origin": list(origin), "target": "chisel", "grid": 16, "ops": ops}
    if materials:
        args["materials"] = materials
    if parts:
        args["parts"] = parts
    if vars:
        args["vars"] = vars
    if edit:
        args["edit"] = True
    args.update(kw)
    t = time.time()
    r = mcp.call("detail_build", _moved(args))
    if not quiet:
        print("  detail %-22s %6s blocks %5.1fs" % (name, r.get("blocks_changed", r.get("blocks")), time.time() - t), flush=True)
    return r


def shot(name, camera, look_at, width=1280, fov=None, settle=1500, quality=0.88, client=None):
    """One screenshot into SHOTS. client = film_client_settings for this picture, set in the same request
    (render_distance, gamma, time, fog_density): the settings belong to the game, not to a script, so say what a
    picture needs. Underground: {"render_distance": 4, "gamma": 1.0}; outdoors: {"render_distance": 8, "gamma": 0.5}."""
    args = {"camera": list(camera), "look_at": list(look_at), "max_width": width, "settle_ms": settle, "quality": quality}
    if fov:
        args["fov"] = fov
    out = os.path.join(SHOTS, name)
    if client:
        r = mcp.call("batch", {"steps": [{"tool": "film_client_settings", "args": dict(client)},
                                         {"tool": "screenshot", "args": _moved(args)}]}, out=out)
    else:
        r = mcp.call("screenshot", _moved(args), out=out)
    return r.get("_images", [None])[0] if isinstance(r, dict) else None


# ---------------------------------------------------------------- deterministic noise
def _hash(ix, iz, seed):
    n = (ix * 374761393 + iz * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def rnd(ix, iz, seed=0):
    """Random 0..1 for an integer cell."""
    return _hash(int(ix), int(iz), seed + SEED)


def vnoise(x, z, seed=0):
    ix, iz = math.floor(x), math.floor(z)
    fx, fz = x - ix, z - iz
    u, v = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b = _hash(ix, iz, seed), _hash(ix + 1, iz, seed)
    c, d = _hash(ix, iz + 1, seed), _hash(ix + 1, iz + 1, seed)
    return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * 2 - 1


def fbm(x, z, octaves=4, seed=0, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total += amp * vnoise(x, z, seed + o * 101)
        norm += amp
        amp *= gain
        x, z = x * 2.03 + 17.1, z * 2.03 - 9.7
    return total / norm


def smooth(e0, e1, v):
    if e0 == e1:
        return 0.0 if v < e0 else 1.0
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def rect_dist(x, z, r):
    """Distance from a point to a rectangle (x1, z1, x2, z2); 0 inside."""
    dx = max(r[0] - x, 0, x - r[2])
    dz = max(r[1] - z, 0, z - r[3])
    return math.hypot(dx, dz)


# ---------------------------------------------------------------- sparse buffer of normal blocks
_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789#$%&*+-/:;<=>?@^_~|!"


class Vox:
    """Collects normal blocks and sends them as build_voxels tiles. Later set() calls win."""

    def __init__(self, tile=48):
        self.cells = {}
        self.tile = tile

    def set(self, x, y, z, block):
        self.cells[(x, y, z)] = block

    def keep(self, x, y, z, block):
        self.cells.setdefault((x, y, z), block)

    def box(self, x1, y1, z1, x2, y2, z2, block):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.cells[(x, y, z)] = block

    def flush(self, name="", updates=False):
        tiles = {}
        for (x, y, z), b in self.cells.items():
            tiles.setdefault((x // self.tile, z // self.tile), []).append((x, y, z, b))
        t0, n = time.time(), 0
        for (tx, tz), cells in sorted(tiles.items()):
            ys = [c[1] for c in cells]
            y0, y1 = min(ys), max(ys)
            x0, z0 = tx * self.tile, tz * self.tile
            palette, rev = {}, {}
            grid = [[["."] * self.tile for _ in range(self.tile)] for _ in range(y1 - y0 + 1)]
            for x, y, z, b in cells:
                ch = rev.get(b)
                if ch is None:
                    ch = _CHARS[len(rev)]
                    rev[b] = ch
                    palette[ch] = b
                grid[y - y0][z - z0][x - x0] = ch
            layers = [["".join(row) for row in layer] for layer in grid]
            mcp.call("build_voxels", {"origin": to_world([x0, y0, z0]), "voxels": {"palette": palette, "layers": layers}, "updates": updates})
            n += len(cells)
        print("  blocks %-22s %7d in %d tiles %5.1fs" % (name, n, len(tiles), time.time() - t0), flush=True)
        self.cells = {}
