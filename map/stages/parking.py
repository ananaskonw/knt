"""Stage 60: the megamall parking lot. Asphalt and stall lines, wind packed snow with ruts, footprints and plough windrows,
lamp posts, cars under snow, cart corrals and stray carts, the fence, the entry with its gate, the sealed-off checkpoint by the mall.

Run: python3 parking.py [part ...]     parts: surface lamps cars carts fence entry checkpoint (default: all)
"""
import math
import random
import sys
from functools import lru_cache

from common import G, LOT, MALL, SEED, Vox, call, clear, detail, fill, rnd
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

X1, Z1, X2, Z2 = LOT
ROWS = [20, 37, 54, 71]          # first z of each double row of stalls (5 + 5 blocks deep)
STALL_X1, STALL_X2 = -66, 66     # stalls are 3 wide
SPINE = (-5, 5)                  # central drive from the entry to the mall doors
AISLES = (16.5, 33.5, 50.5, 67.5, 82.5)   # centre lines (z) of the drives between the rows
WIND = (0.7071, 0.7071)          # the wind blows from the north-west: its direction over x (east) and z (south)
M = mats({
    "glassd": "minecraft:stained_glass:15",
    "rustcar": {"mix": [["chisel:factory:1", 3], ["chisel:factory:14", 2], ["black", 1]], "scale": 3, "smooth": 2},
    "mesh": {"checker": ["steel", "none"], "size": 1},
    "bars": {"stripes": ["steel", "none"], "axis": "x", "size": [1, 2]},
    "barsz": {"stripes": ["steel", "none"], "axis": "z", "size": [1, 2]},
    "sand": "minecraft:sandstone",
    "canvas": "minecraft:wool:0",
    "olive": "minecraft:concrete:13",
    # car paint as old cars wear it, and the materials of their trim
    "p_white": "minecraft:concrete:0", "p_cream": "minecraft:quartz_block", "p_silver": "minecraft:concrete:8",
    "p_gray": "minecraft:concrete:7", "p_black": "minecraft:concrete:15", "p_red": "minecraft:concrete:14",
    "p_maroon": "minecraft:stained_hardened_clay:14", "p_navy": "minecraft:concrete:11", "p_green": "minecraft:concrete:13",
    "p_brown": "minecraft:concrete:12", "p_petrol": "minecraft:concrete:9", "p_mustard": "minecraft:stained_hardened_clay:4",
    "p_orange": "minecraft:stained_hardened_clay:1", "p_plum": "minecraft:stained_hardened_clay:10", "p_beige": "minecraft:stained_hardened_clay:0",
    "p_taxi": "minecraft:concrete:4", "p_dusk": "minecraft:stained_hardened_clay:3",
    "s_light": "minecraft:stained_hardened_clay:8", "s_mid": "minecraft:stained_hardened_clay:9", "s_dark": "minecraft:stained_hardened_clay:15",
    "frost": {"mix": [["minecraft:packed_ice", 3], ["minecraft:snow", 2]], "scale": [2, 1, 2]},
    "grille": {"stripes": ["black", "gray"], "axis": "y", "size": 1},
    "lens": "minecraft:quartz_block",
    "amber": "minecraft:stained_hardened_clay:1",
    "cloth": "minecraft:wool:7",
    "char": {"mix": [["black", 3], ["minecraft:coal_block", 2], ["chisel:factory:14", 1]], "scale": 2},
})
LINE = {"mix": [["white", 5], ["none", 2], ["lgray", 1]], "scale": 1}        # worn paint


# ---------------------------------------------------------------- wind and snow
def local_wind(yaw=0):
    """The wind direction in the coordinates of a model that stands turned yaw degrees clockwise."""
    a = math.radians(yaw)
    return WIND[0] * math.cos(a) + WIND[1] * math.sin(a), -WIND[0] * math.sin(a) + WIND[1] * math.cos(a)


def cap(at, size, seed=0, rim=2, bare=0.0, yaw=0, op="keep", mat="snow"):
    """Wind crust on a flat top instead of a smooth lump: a slab size[1] bits thick in two flat levels, its rim broken
    off in coarse chunks, the windward share `bare` of it swept clean."""
    w, t, d = size
    s = int(seed) % 89
    cond = ("y < %g-(rand(x/4+%d,z/3) < 0.3)" % (t, s)) if t >= 2 else "y < %g" % t
    if rim:
        cond += " && (min(min(x,%g-x),min(z,%g-z)) > %g || rand(x/2+%d,z/2) > 0.42)" % (w, d, rim, s + 31)
    if bare:
        wx, wz = local_wind(yaw)
        reach = (w * abs(wx) + d * abs(wz)) / 2.0
        cond += " && (x-%g)*%.3f+(z-%g)*%.3f > %g+5*rand(x/3+%d,z/3)" % (w / 2.0, wx, d / 2.0, wz, reach * (2 * bare - 1) - 2.5, s + 53)
    return expr(at, size, cond, mat, op=op)


def tail(at, size, cx, cz, width, length, base, lift=2, seed=0, op="keep"):
    """Drift tail in the lee of an obstacle at cx, cz (bits inside the box at, size): two flat plates on the snow,
    `width` wide at the obstacle and tapering to a point `length` bits down the wind, the outline in coarse steps."""
    wx, wz = WIND
    s = "((x-%g)*%.3f+(z-%g)*%.3f)" % (cx, wx, cz, wz)
    c = "abs((x-%g)*%.3f-(z-%g)*%.3f)" % (cx, wz, cz, wx)
    o = []
    for k, (f, up) in enumerate(((1.0, lift), (0.55, lift + 2))):
        o.append(expr(at, size, "y < %g && %s > 0 && %s < %g*(1-%s/%g)+2*rand(x/3+%d,z/3)-1"
                      % (base + up, s, c, width * f / 2.0, s, length * f, int(seed) % 83 + k), "snow", op=op))
    return o


def in_row(x, z):
    """True inside a double row of stalls."""
    return STALL_X1 <= x <= STALL_X2 and not SPINE[0] <= x <= SPINE[1] and any(r <= z <= r + 9 for r in ROWS)


@lru_cache(maxsize=None)
def _level(x, z):
    # plough windrows: along the outer edges of the lot, and dumped at the heads of the rows beside the spine
    if Z1 + 2 <= z <= Z2 - 8 and (x <= X1 + 1 or x >= X2 - 1) and X1 <= x <= X2 and rnd(x > 0, z // 6, 76) < 0.8:
        return 4 + int(rnd(x, z, 77) * 3)
    if abs(x) in (7, 8):
        for r in ROWS:
            if r + 1 <= z <= r + 8 and rnd(x > 0, r, 78) < 0.75:
                return (3 if z in (r + 1, r + 8) else 4) + int(rnd(x, z, 77) * 3)
    # everything else lies in streaks down the wind: scoured thin or bare, or drifted over
    u, v = (x + z) * 0.7071 + (rnd(x, z, 71) - 0.5) * 3.0, (x - z) * 0.7071 + (rnd(x, z, 72) - 0.5) * 1.2
    a = rnd(math.floor(u / 17.0), math.floor(v / 4.3), 73) < 0.36
    b = rnd(math.floor((u + 6) / 11.0), math.floor((v + 1.7) / 3.1), 74) < 0.30
    c = rnd(math.floor((u + 3) / 13.0), math.floor((v + 0.9) / 3.7), 75) < 0.24
    if in_row(x, z):
        return 3 if c and not (a or b) else 2 - a - b
    if a or (b and SPINE[0] <= x <= SPINE[1]):
        return 0
    return 2 if c else 1


def snow_depth(x, z):
    """Snow on the open lot in eighths of a block. Flat levels, no slopes: 0 bare asphalt, 1 a thin crust on the drives,
    2 packed snow on the stalls, 3 a drift, 4 to 6 the lumps of a plough windrow."""
    return _level(int(math.floor(x)), int(math.floor(z)))


@lru_cache(maxsize=None)
def _cells(x, z):
    """Heights in bits of the sixteen 4-bit cells of a block, rows north to south: the level of the block, its edge
    broken off where a lower block adjoins, a windrow in lumps with flat tops."""
    n = _level(x, z)
    out = []
    for b in range(4):
        for a in range(4):
            if n >= 4:
                h = 2 * n + (-6, -2, 0, 2)[int(rnd((4 * x + a) // 2, (4 * z + b) // 2, 81) * 3.999)]
                out.append(max(2, min(15, h - (2 if rnd(4 * x + a, 4 * z + b, 82) < 0.3 else 0))))
                continue
            h = n
            for dx, dz, k in ((-1, 0, a), (1, 0, 3 - a), (0, -1, b), (0, 1, 3 - b)):
                if k < 2:
                    m = _level(x + dx, z + dz)
                    if m < h and rnd(4 * x + a, 4 * z + b, 90 + dx + 3 * dz) < (0.5, 0.18)[k]:
                        h = m
            out.append(2 * h)
    return tuple(out)


def _lanes():
    """Wheel tracks as (axis of travel, centre line in bits, first block, last block)."""
    out = []
    for zc in AISLES:
        out += [("x", (zc - 1.7) * B, X1 + 2, X2 - 2), ("x", (zc + 1.7) * B, X1 + 2, X2 - 2)]
    out += [("z", (0.5 - 1.9) * B, 6, 83), ("z", (0.5 + 1.9) * B, 6, 83), ("z", -71.0 * B, 15, 92), ("z", 72.0 * B, 15, 92)]
    return out


LANES = _lanes()


@lru_cache(maxsize=None)
def _ruts(x, z):
    """Tyre ruts crossing a block as (i, k, w, d) in bits: two per lane on the drives, and the pairs left by cars
    that backed out of a stall."""
    out = []
    for n, (axis, c, lo, hi) in enumerate(LANES):
        along, across = (x, z) if axis == "x" else (z, x)
        if not lo <= along <= hi or rnd(along // 7, n, 84) > 0.7:
            continue
        for side in (-11, 11):
            p = int(round(c + side - 1.5)) - across * B
            if -3 < p < B:
                out.append((0, p, B, 3) if axis == "x" else (p, 0, 3, B))
    if in_row(x, z):
        for r in ROWS:
            if r <= z <= r + 9:
                south = z >= r + 5
                for col in range((x - STALL_X1) // 3 - 1, (x - STALL_X1) // 3 + 1):
                    if rnd(col, 2 * r + south, 85) < 0.12 and (z >= r + 6 if south else z <= r + 3):
                        for side in (-11, 11):
                            p = int(round((STALL_X1 + col * 3 + 2.0) * B + side - 1.5)) - x * B
                            if -3 < p < B:
                                out.append((p, 0, 3, B))
    return tuple(out)


_PRINTS = None


def _prints():
    """Footprints as {block: [(i, k, w, d), ..]}: trails from stalls towards the mall doors; some stop half way."""
    global _PRINTS
    if _PRINTS is None:
        _PRINTS = {}
        rng = random.Random(SEED + 96)
        for _ in range(18):
            row, col, south = rng.randint(0, 3), rng.randint(0, 43), rng.random() < 0.5
            sx, sz = STALL_X1 + col * 3 + 2.0 + 1.2, ROWS[row] + (7.5 if south else 2.5)
            tx, tz = rng.choice((-30.0, -2.0, 3.0, 31.0)) + rng.uniform(-2, 2), Z2 + 1.0
            dist = math.hypot(tx - sx, tz - sz) * B
            ux, uz = (tx - sx) * B / dist, (tz - sz) * B / dist
            w, d = (2, 4) if abs(uz) > abs(ux) else (4, 2)
            for n in range(int(dist * rng.choice((1, 1, 1, 0.6, 0.35)) / 10)):
                side = 2.5 if n % 2 else -2.5
                px, pz = int(sx * B + ux * n * 10 - uz * side), int(sz * B + uz * n * 10 + ux * side)
                if rng.random() > 0.08:
                    _PRINTS.setdefault((px // B, pz // B), []).append((px % B, pz % B, w, d))
    return _PRINTS


@lru_cache(maxsize=8192)
def _bits(x, z):
    """A block of the lot as 16 rows of 16 heights in bits, or None where it is one flat slab."""
    cells, marks = _cells(x, z), _ruts(x, z) + tuple(_prints().get((x, z), ()))
    if _level(x, z) >= 4:
        marks = ()
    if not marks and min(cells) == max(cells):
        return None
    g = [[cells[(k // 4) * 4 + i // 4] for i in range(B)] for k in range(B)]
    pressed = set()
    for (i0, k0, w, d) in marks:
        for k in range(max(0, k0), min(B, k0 + d)):
            for i in range(max(0, i0), min(B, i0 + w)):
                pressed.add((i, k))
    for (i, k) in pressed:
        g[k][i] = max(0, g[k][i] - 2)
    return g


def _boxes(g):
    """Merges a height grid into few boxes (i, k, w, d, h)."""
    out, running = [], {}
    for k in range(B + 1):
        runs = set()
        if k < B:
            i = 0
            while i < B:
                j = i
                while j < B and g[k][j] == g[k][i]:
                    j += 1
                if g[k][i]:
                    runs.add((i, j - i, g[k][i]))
                i = j
        for key in [r for r in running if r not in runs]:
            k0 = running.pop(key)
            out.append((key[0], k0, key[1], k - k0, key[2]))
        for key in runs:
            running.setdefault(key, k)
    return out


def ground_snow(ox, oz, nx, nz, plain=True):
    """The lot from block ox, oz over nx by nz blocks as bit boxes, bit for bit what surface() lays. A model replaces
    the blocks it touches, so everything that stands on the lot starts with this. plain=False leaves out the blocks
    that are one flat slab, which surface() lays as snow layers."""
    ops = []
    for i in range(nx):
        for k in range(nz):
            x, z = ox + i, oz + k
            n, g = _level(x, z), _bits(x, z)
            if g is not None:
                ops += [box([i * B + a, 0, k * B + b], [w, h, d], "snow") for (a, b, w, d, h) in _boxes(g)]
            elif n and plain:
                ops.append(box([i * B, 0, k * B], [B, 2 * n, B], "snow"))
            kind = stall_line(x, z) if n == 0 else None
            if kind:
                ops.append(box([i * B, 0, k * B], [2, 1, B] if kind == "x" else [B, 1, 2], LINE))
    return ops


def stall_line(x, z):
    """True where a painted line lies: between stalls and along the middle of each double row."""
    if not (STALL_X1 <= x <= STALL_X2) or SPINE[0] <= x <= SPINE[1]:
        return None
    for r in ROWS:
        if r <= z <= r + 9:
            if (x - STALL_X1) % 3 == 0:
                return "x"
            if z == r + 5:
                return "z"
    return None


def surface():
    clear([X1, G, Z1], [X2, G + 14, Z2])
    fill([X1, G - 1, Z1], [X2, G - 1, Z2 + 4], "chisel:basalt:7")
    # flat blocks as snow layers, then everything with an edge, a rut, a footprint or a painted line as bits
    v = Vox()
    for x in range(X1, X2 + 1):
        for z in range(Z1, Z2 + 1):
            n = _level(x, z)
            if n and _bits(x, z) is None:
                v.set(x, G, z, "minecraft:snow_layer:%d" % (n - 1))
    v.flush("lot snow", updates=False)
    for tx in range(X1, X2 + 1, 32):
        for tz in range(Z1, Z2 + 1, 32):
            ops = ground_snow(tx, tz, min(32, X2 + 1 - tx), min(32, Z2 + 1 - tz), plain=False)
            if ops:
                detail([tx, G, tz], ops, materials=M, name="lot %d %d" % (tx, tz))
    # arrows and a striped hump on the spine, where it is bare
    ops = []
    for i, z in enumerate(range(24, 90, 17)):
        if snow_depth(0, z) == 0:
            ops.append(group([box([-1, 0, 0], [2, 1, 30], "white"), {"type": "prism", "points": [[-6, 30], [6, 30], [0, 40]], "axis": "y", "from": 0, "depth": 1, "mat": "white"}],
                             move=[(0 - X1) * B + 8 - (X1 % 1), 0, (z - Z1) * B]))
    if ops:
        detail([X1, G, Z1], ops, materials=M, name="arrows", edit=True)
    hump = [expr([0, 0, 0], [(SPINE[1] - SPINE[0] + 1) * B, 4, 16], "y < 3.2*sin(3.14*z/16)", {"stripes": ["yellow", "black"], "axis": "x", "size": 8})]
    detail([SPINE[0], G, 84], hump, materials=M, name="hump")


# ---------------------------------------------------------------- lamp posts
def lamp(state, rng):
    """Two-armed lot lamp standing at x, z = 0. state: ok, dead, bent, fallen."""
    h = 148
    ops = [cyl([0, 0, 0], 5, 12, "yellow"), cyl([0, 12, 0], 5.4, 1.5, "gray"), cyl([0, 13, 0], 1.7, h - 13, "steel")]
    for side in (-1, 1):
        ops += [line([0, h - 2, 0], [side * 24, h + 4, 0], 1.2, "steel"), box([side * 24 - 6, h + 2, -3.5], [12, 3, 7], "gray"),
                box([side * 24 - 5, h + 1.4, -2.5], [10, 0.8, 5], "glow" if state == "ok" else "quartz"),
                expr([side * 24 - 6, h + 5, -3.5], [12, 5, 7], "y < 2+2.5*noise(x/3,z/3)", "snow")]
    ops.append(sphere([0, h + 1, 0], 2.4, "steel"))
    if state == "bent":
        return group(ops, rotate=[0, rng.randint(0, 359), rng.choice((-17, 14))], pivot=[0, 12, 0])
    if state == "fallen":
        return group(ops, rotate=[0, rng.randint(0, 359), 87], pivot=[0, 4, 0])
    return group(ops)


def lamps():
    rng = random.Random(SEED + 90)
    lit = []
    for r in ROWS:
        for i, x in enumerate((-55, -31, -7, 8, 32, 56)):
            roll = rng.random()
            state = "ok" if roll < 0.2 else ("bent" if roll < 0.32 else ("fallen" if roll < 0.4 else "dead"))
            ox, oz = x - 6, r + 5 - 6
            detail([ox, G, oz], [group([lamp(state, rng)], move=[6 * B + 8, 0, 6 * B])], materials=M, name="lamp", quiet=True)
            # island kerb round the base
            if state == "ok":
                lit += [{"x": x - 1, "y": G + 9, "z": r + 5, "block": "minecraft:end_rod:0"}, {"x": x + 2, "y": G + 9, "z": r + 5, "block": "minecraft:end_rod:0"}]
    if lit:
        call("set_blocks", {"blocks": lit})
    print("  lamps done, %d lit heads" % len(lit))


# ---------------------------------------------------------------- cars
SHAPES = {   # length, width, belt line, roof, cabin outline as fractions of the length
    "sedan": (70, 28, 12, 22, (0.26, 0.78, 0.66, 0.38)),
    "hatch": (60, 27, 12, 22, (0.27, 0.98, 0.88, 0.40)),
    "suv": (74, 30, 15, 28, (0.22, 0.98, 0.93, 0.34)),
    "van": (82, 30, 14, 32, (0.05, 0.99, 0.99, 0.16)),
    "pickup": (84, 30, 15, 27, (0.24, 0.58, 0.55, 0.35)),
}


def car(kind, col, rng, snow=5, door=False, burnt=False, police=False, smashed=False):
    """A car with its nose at x = 0, standing on y = 0. Returns (ops, length, width)."""
    ln, wd, belt, roof, (a, b, c, d) = SHAPES[kind]
    body = "rustcar" if burnt else col
    glass = "none" if burnt else "glassd"
    cab = [[ln * a, belt], [ln * b, belt], [ln * c, roof], [ln * d, roof]]
    mx, my = sum(p[0] for p in cab) / 4.0, sum(p[1] for p in cab) / 4.0

    def scaled(k, ky=None):
        ky = k if ky is None else ky
        return [[mx + (p[0] - mx) * k, my + (p[1] - my) * ky] for p in cab]

    def shell(mat):
        o = [box([0, 4, 0], [ln, belt - 4, wd], mat, round=2), {"type": "prism", "points": cab, "axis": "z", "from": 1.5, "depth": wd - 3, "mat": mat}]
        if kind == "pickup":
            o.append(box([ln * 0.6, belt, 0], [ln * 0.4, 5, wd], mat, hollow=1.5, open="top"))
        return o

    ops = []
    if snow:
        ops.append(group(shell("snow"), move=[0, snow, 0]))
        ops.append(sphere([mx, roof + snow - 1, wd / 2.0], [ln * 0.15, 2.5, wd * 0.33], "snow"))
    ops += shell(body)
    if not burnt:
        ops.append({"type": "prism", "points": scaled(1.035), "axis": "z", "from": 3, "depth": wd - 6, "mat": glass})
        ops.append({"type": "prism", "points": scaled(0.84, 0.74), "axis": "z", "from": 0.9, "depth": wd - 1.8, "mat": glass})
        # dark inside, so the glass reads as windows
        ops.append({"type": "prism", "points": scaled(0.8, 0.66), "axis": "z", "from": 2.6, "depth": wd - 5.2, "mat": "black"})
        ops.append({"type": "prism", "points": scaled(0.975, 0.9), "axis": "z", "from": 4.6, "depth": wd - 9.2, "mat": "black"})
    else:
        ops.append({"type": "prism", "op": "cut", "points": scaled(0.84, 0.74), "axis": "z", "from": 0, "depth": wd})
        ops.append({"type": "prism", "op": "cut", "points": scaled(0.9, 0.8), "axis": "z", "from": 3, "depth": wd - 6})
    ops.append(box([mx - 1, belt, 0.9], [2, roof - belt, wd - 1.8], body))                       # pillar between the doors
    ops.append(box([ln * d + 1, roof, 2], [ln * (c - d) - 2, 1, wd - 4], body))
    # arches and wheels
    for wx in (ln * 0.19, ln * 0.80):
        for wz in (-0.5, wd - 4.5):
            ops.append({"type": "cylinder", "op": "cut", "base": [wx, 5, wz], "axis": "z", "r": 6.4, "h": 5})
            ops.append(cyl([wx, 4 if burnt else 5, wz + 0.5], 4 if burnt else 5, 4, "rubber", axis="z"))
            if not burnt:
                ops.append(cyl([wx, 5, wz + (0.2 if wz < 0 else 4.0)], 2.6, 0.8, "lgray", axis="z"))
    # lamps, grille, bumpers, plates, mirrors
    ops += [box([-0.6, 8, 2], [0.8, 2.5, 5], "glow" if not burnt else "black"), box([-0.6, 8, wd - 7], [0.8, 2.5, 5], "glow" if not burnt else "black"),
            box([-0.6, 7, 9], [0.8, 3, wd - 18], "black"), box([-1, 4, 0], [2, 3, wd], "gray"), box([ln - 1, 4, 0], [2, 3, wd], "gray"),
            box([ln - 0.2, 8, 2], [0.8, 2.5, 5], "red"), box([ln - 0.2, 8, wd - 7], [0.8, 2.5, 5], "red"),
            box([-1.4, 4.5, wd / 2.0 - 3], [0.6, 2, 6], "white"), box([ln + 0.8, 4.5, wd / 2.0 - 3], [0.6, 2, 6], "white"),
            box([ln * a + 1, belt, -1.5], [2.5, 2, 2], body), box([ln * a + 1, belt, wd - 0.5], [2.5, 2, 2], body)]
    if police:
        ops += [box([0, 4, 0], [ln * 0.3, belt - 4, wd], "black", round=2), box([ln * 0.78, 4, 0], [ln * 0.22, belt - 4, wd], "black", round=2),
                box([mx - 3, roof + 1, 4], [6, 2, wd - 8], "lgray"), box([mx - 3, roof + 1, 4], [6, 2.5, 6], "chisel:antiblock:4"), box([mx - 3, roof + 1, wd - 10], [6, 2.5, 6], "chisel:antiblock:1"),
                text("POLICE", [ln * 0.36, 6, wd + 0.1], "black", pixel=1, depth=0.7), text("POLICE", [ln * 0.36, 6, -0.8], "black", pixel=1, depth=0.7, mirror="x")]
    if door:   # driver's door standing open, the seat visible
        ops.append({"type": "box", "op": "cut", "at": [ln * a + 4, 6, -1], "size": [ln * 0.2, roof - 8, 4]})
        ops.append(group([box([0, 0, 0], [ln * 0.2, belt - 6, 1.5], body), box([1, belt - 6, 0.3], [ln * 0.2 - 2, roof - belt - 2, 0.9], glass)],
                         move=[ln * a + 4, 6, -0.5], rotate=[0, -62, 0], pivot=[0, 0, 0]))
        ops.append(box([ln * a + 6, 8, 3], [8, 8, 8], "gray"))
    if smashed and not burnt:
        ops.append({"type": "expr", "op": "cut", "at": [ln * a - 2, belt, 3], "size": [ln * 0.2, roof - belt, wd - 6], "inside": "noise(y/3,z/3) > 0.42"})
    return ops, ln, wd


def place_car(cx, cz, yaw, kind, col, rng, base=None, **kw):
    """Car centred on world x, z (blocks), turned yaw degrees clockwise from nose-west. Snow of the lot is rebuilt round it."""
    ops, ln, wd = car(kind, col, rng, **kw)
    ox, oz = int(math.floor(cx)) - 4, int(math.floor(cz)) - 4
    lx, lz = (cx - ox) * B, (cz - oz) * B
    model = [group(ops, move=[lx - ln / 2.0, 0, lz - wd / 2.0], rotate=[0, yaw, 0], pivot=[ln / 2.0, 0, wd / 2.0])]
    # ground snow under and around the car: the lot's depth, banked up on the west side
    depth = 2 * (base if base is not None else max(1, snow_depth(int(cx), int(cz))))
    half = (ln / 2.0, wd / 2.0) if yaw % 180 == 0 else (wd / 2.0, ln / 2.0)
    drift = ("y < %g+1.5*noise(x/9,z/9)+9*exp(-max(0,%g-x)/7)*step(x,%g)*smoothstep(%g,%g,z)*smoothstep(%g,%g,z)*(0.5+noise(z/7,3))"
             % (depth, lx - half[0], lx - half[0] + 3, lz - half[1] - 8, lz - half[1] + 2, lz + half[1] + 8, lz + half[1] - 2))
    drift = drift.replace("y < %g+1.5*noise(x/9,z/9)+" % depth, "y < ")
    model = ground_snow(ox, oz, 9, 9) + [expr([0, 0, 0], [9 * B, 14, 9 * B], drift, "snow")] + model
    detail([ox, G, oz], model, materials=M, name="car %s" % kind, quiet=True)


def stall_centre(row, col, south):
    return STALL_X1 + col * 3 + 2.0, ROWS[row] + (7.5 if south else 2.5)


def cars():
    rng = random.Random(SEED + 91)
    colours = ["red", "blue", "white", "lgray", "gray", "black", "green", "brown", "cyan", "yellow", "quartz"]
    kinds = ["sedan", "sedan", "hatch", "hatch", "suv", "van", "pickup"]
    used, n = set(), 0
    while n < 21:
        row, col, south = rng.choice((0, 1, 2, 2, 3, 3, 3)), rng.randint(0, 43), rng.random() < 0.5
        cx, cz = stall_centre(row, col, south)
        if (row, col, south) in used or (row, col - 1, south) in used or (row, col + 1, south) in used or SPINE[0] - 2 <= cx <= SPINE[1] + 2 or abs((cx + 1) % 24 - 12) > 10.5:
            continue
        used.add((row, col, south))
        roll = rng.random()
        place_car(cx + rng.uniform(-0.25, 0.25), cz + rng.uniform(-0.3, 0.3), 90 if rng.random() < 0.5 else 270, rng.choice(kinds), rng.choice(colours), rng,
                  snow=rng.choice((2, 3, 3, 4)), door=roll < 0.12, burnt=0.12 <= roll < 0.2, smashed=0.2 <= roll < 0.4)
        n += 1
    # the ones that tell a story: left in the aisles, one into a lamp, the police car across the spine
    place_car(-20.5, 49.5, 20, "sedan", "red", rng, snow=2, door=True)
    place_car(13.0, 66.5, 200, "suv", "black", rng, snow=3, door=True, smashed=True)
    place_car(33.6, 59.0, 80, "hatch", "blue", rng, snow=2, smashed=True)
    place_car(0.5, 90.5, 12, "sedan", "white", rng, snow=2, police=True, door=True)
    place_car(-46.0, 33.0, 160, "pickup", "green", rng, snow=3, burnt=True)
    place_car(52.0, 84.0, 185, "van", "white", rng, snow=4)
    print("  cars done")


# ---------------------------------------------------------------- carts
def cart(tipped=False):
    ops = [box([0, 4, 0], [10, 6, 7], "mesh", hollow=1, open="top"), box([0, 4, 0], [10, 1, 7], "steel"), line([10.5, 10.5, 0.5], [12.5, 12.5, 0.5], 0.7, "steel"),
           line([10.5, 10.5, 6.5], [12.5, 12.5, 6.5], 0.7, "steel"), box([12, 12, 0], [1, 1, 7], "red"), box([1, 1.5, 0.5], [10, 1, 1], "steel"), box([1, 1.5, 5.5], [10, 1, 1], "steel"),
           box([8, 2, 0.5], [1, 3, 1], "steel"), box([8, 2, 5.5], [1, 3, 1], "steel")]
    for (wx, wz) in ((1.5, 0.5), (1.5, 5.5), (10, 0.5), (10, 5.5)):
        ops.append(box([wx, 0, wz], [1.5, 1.5, 1], "black"))
    if tipped:
        return group(ops, rotate=[90, 0, 0], pivot=[0, 0, 0])
    return group(ops)


def carts():
    rng = random.Random(SEED + 92)
    # corrals: tube frames in the stall rows with a sign and a few nested carts
    for (row, col, south) in ((0, 7, True), (1, 30, False), (2, 12, True), (2, 36, False), (3, 20, True), (3, 5, False)):
        cx, cz = stall_centre(row, col, south)
        ox, oz = int(cx) - 2, int(cz) - 3
        base = 2 * max(1, snow_depth(int(cx), int(cz)))
        ops = ground_snow(ox, oz, 5, 7)
        fr = []
        for sx in (4, 40):
            fr += [box([sx, 0, 6], [2, 18, 2], "steel"), box([sx, 0, 70], [2, 18, 2], "steel"), box([sx, 16, 6], [2, 2, 66], "steel"), box([sx, 8, 6], [2, 1.5, 66], "steel")]
        fr += [box([4, 16, 70], [38, 2, 2], "steel"), box([10, 18, 70], [26, 9, 1.5], "blue"), text("CARTS", [13.5, 20, 71.4], "white", pixel=1, depth=0.7),
               text("CARTS", [13.5, 20, 69.4], "white", pixel=1, depth=0.7, mirror="x")]
        for k in range(rng.randint(2, 5)):
            fr.append(group([cart()], move=[12 + rng.choice((0, 12)), 0, 12 + k * 9], rotate=[0, 90, 0], pivot=[5, 0, 3.5]))
        ops.append(group(fr, move=[(cx - ox) * B - 23, 0, (cz - oz) * B - 40]))
        detail([ox, G, oz], ops, materials=M, name="corral", quiet=True)
    # strays
    for _ in range(16):
        x, z = rng.uniform(X1 + 8, X2 - 8), rng.uniform(Z1 + 6, Z2 - 4)
        if snow_depth(int(x), int(z)) == 0 and rng.random() < 0.3:
            continue
        ox, oz = int(x) - 1, int(z) - 1
        base = 2 * max(1, snow_depth(int(x), int(z)))
        tipped = rng.random() < 0.45
        ops = ground_snow(ox, oz, 3, 3) + [expr([0, 0, 0], [3 * B, 9, 3 * B], "y < 5*exp(-len(x-24,z-24)/5)", "snow"),
               group([cart(tipped)], move=[18, 7 if tipped else 0, 20], rotate=[0, rng.randint(0, 359), 0], pivot=[6, 0, 3.5])]
        detail([ox, G, oz], ops, materials=M, name="cart", quiet=True)
    print("  carts done")


# ---------------------------------------------------------------- fence and entry
def fence():
    """Chain link fence along the road side of the lot, sagging in places, open at the two entries."""
    rng = random.Random(SEED + 93)
    z = Z1
    x = X1
    while x < X2:
        seg = min(8, X2 - x)
        if -11 <= x + seg / 2.0 <= 11 or -65 <= x + seg / 2.0 <= -51:
            x += seg
            continue
        ln = seg * B
        lean = rng.choice((0, 0, 0, 0, 9, -12, 24)) if rng.random() < 0.5 else 0
        gone = rng.random() < 0.1
        ops = [expr([0, 0, 0], [ln, 12, 16], "y < 5+4*noise((x+%d)/21,2)+3*smoothstep(4,14,z)" % (x * 16), "snow")]
        if not gone:
            f = [box([0, 0, 7], [2, 34, 2], "steel"), box([ln - 2, 0, 7], [2, 34, 2], "steel"), box([0, 32, 7.5], [ln, 1.5, 1], "steel"), box([0, 3, 7.5], [ln, 1, 1], "steel"),
                 box([2, 4, 7.5], [ln - 4, 28, 1], "mesh")]
            ops.append(group(f, rotate=[lean, 0, 0], pivot=[0, 0, 8]))
        detail([x, G, z], ops, materials=M, name="fence", quiet=True)
        x += seg
    print("  fence done")


def entry():
    """Main entry from the road: island with a ticket post and a barrier arm each way, a booth, the big sign."""
    ox, oz = -12, 6
    ops = []
    # island down the middle, booth on it
    ops += [box([11 * B, 0, 0], [2 * B, 5, 7 * B], "yellow", round=6, round_axis="y"), box([11 * B + 2, 0, 2], [2 * B - 4, 5, 7 * B - 4], "conc", round=5, round_axis="y")]
    booth = [box([0, 0, 0], [26, 38, 30], "white", hollow=2), cut([-1, 14, 4], [28, 14, 22]), box([0.5, 14, 4], [1, 14, 22], "glassd"), box([24.5, 14, 4], [1, 14, 22], "glassd"),
             cut([4, 14, -1], [18, 14, 2]), box([4, 14, 0.5], [18, 14, 1], "glassd"), box([-2, 38, -2], [30, 3, 34], "blue"), box([-3, 38, -3], [32, 1.5, 36], "orange"),
             expr([-2, 41, -2], [30, 8, 34], "y < 3+4*noise(x/8,z/8)", "snow"), text("P", [10, 27, -0.8], "white", pixel=2, depth=0.8, mirror="x")]
    ops.append(group(booth, move=[11 * B + 3, 5, 40]))
    for side, (px, ang, up) in enumerate(((11 * B - 8, 0, 76), (13 * B + 4, 180, 8))):
        post = [box([0, 0, 0], [6, 18, 6], "yellow"), box([1, 18, 1], [4, 2, 4], "gray"),
                group([box([0, 0, 0], [96, 2.5, 2.5], {"stripes": ["red", "white"], "axis": "x", "size": 8}), box([-8, -1, -1], [8, 4.5, 4.5], "gray")],
                      move=[3, 16, 2], rotate=[0, 0, up], pivot=[0, 1, 1])]
        tick = [box([0, 0, 0], [7, 20, 7], "yellow"), box([1, 12, -0.6], [5, 5, 0.6], "black"), box([2, 8, -0.6], [3, 1, 0.6], "lgray")]
        ops.append(group(post, move=[px, 5, 20], rotate=[0, ang, 0], pivot=[3, 0, 3]))
        ops.append(group(tick, move=[px, 5, 4 if side == 0 else 92]))
    ops.append(expr([0, 0, 0], [24 * B, 10, 7 * B], "y < 2+3*noise(x/19,z/19)-2.2*step(0.5,noise(x/60,z/9))", "snow", op="keep"))
    detail([ox, G, oz], ops, materials=M, name="entry")
    # pylon sign east of the entry, its faces to the road traffic
    sx, sz = 13, 8
    hgt = 13 * B
    s = [box([6, 0, 4], [6, hgt - 8, 6], "steel"), box([6, 0, 70], [6, hgt - 8, 6], "steel"), box([4, 0, 2], [10, 8, 10], "conc"), box([4, 0, 68], [10, 8, 10], "conc"),
         box([3, 70, 0], [12, hgt - 70, 80], "red"), box([2, 70, -1], [14, 2, 82], "steel"), box([2, hgt - 2, -1], [14, 2, 82], "steel")]
    tenants = ("CINEMA", "MARKET", "ELECTRO", "SPORT")
    for face_x, mir in ((2, None), (15, "z")):
        kw = {"mirror": mir} if mir else {}
        s.append(text("MEGA", [face_x, hgt - 36, 9], "chisel:antiblock:15", pixel=4, facing="x", depth=1.2, **kw))
        s.append(text("MALL", [face_x, hgt - 62, 9], "chisel:antiblock:15" if not mir else "white", pixel=4, facing="x", depth=1.2, **kw))
        for i, t in enumerate(tenants):
            y = hgt - 78 - i * 13
            s.append(box([face_x, y - 2, 4], [1, 11, 72], ("blue", "green", "black", "orange")[i]))
            tw = text_width(t, 1)
            s.append(text(t, [face_x - (0.3 if not mir else -0.3), y + 1, 40 - tw // 2], "white", pixel=1, facing="x", depth=1.4, **kw))
    s.append(expr([0, hgt, -2], [18, 12, 84], "y < 4+5*noise(x/6,z/11)-0.3*abs(x-9)", "snow"))
    rng = random.Random(SEED + 94)
    for _ in range(30):
        pz = rng.randint(1, 78) + 0.5
        px = rng.choice((2.5, 14.5))
        s.append(line([px, 70, pz], [px, 70 - rng.choice((3, 5, 7, 10, 14)), pz], 0.8, "icicle", r2=0.4))
    detail([sx, G, sz], s, materials=M, name="mall sign")


def checkpoint():
    """The cordon in front of the mall doors: concrete barriers, sandbags, wire, a tent, a truck, flood lamps, signs."""
    rng = random.Random(SEED + 95)
    ox, oz = -22, 84
    ops = ground_snow(ox, oz, 44, 13)
    jersey = [{"type": "prism", "points": [[0, 0], [10, 0], [8, 4], [6.5, 14], [3.5, 14], [2, 4]], "axis": "x", "from": 0, "depth": 44, "mat": "conc"},
              box([0, 14, 3.5], [44, 0.01, 3], "conc"), expr([0, 14, 3], [44, 5, 4], "y < 1.5+2*noise(x/7,3)", "snow")]
    for i, x in enumerate(range(8, 44 * B - 60, 52)):
        if 18 * B < x < 26 * B and i % 2:
            continue
        ops.append(group(jersey, move=[x, 0, 30 + rng.randint(-3, 3)], rotate=[0, rng.randint(-5, 5), 0]))
    for i in range(3):       # sandbag wall east of the gap
        for j in range(7 - i):
            ops.append(sphere([27 * B + j * 9 + i * 4.5, 3 + i * 5, 60], [5, 3, 4], "sand" if (i + j) % 3 else "minecraft:sandstone:2"))
    # coils of wire along the top of the barriers
    for x in range(10, 16 * B, 14):
        ops.append({"type": "torus", "center": [x, 20, 35], "axis": "x", "R": 5, "r": 0.8, "mat": "steel"})
    # tent with a red cross
    tent = [{"type": "roof", "at": [0, 26, 0], "size": [80, 18, 60], "style": "gable", "ridge": "x", "thickness": 1.5, "mat": "canvas"},
            box([0, 0, 0], [80, 26, 60], "canvas", hollow=1.2, open="y"), cut([26, 0, -1], [28, 22, 3]), box([34, 30, -0.7], [12, 4, 0.8], "red"), box([38, 26, -0.7], [4, 12, 0.8], "red"),
            expr([-2, 26, -2], [84, 26, 64], "y < 21-0.62*abs(z-32)+2*noise(x/9,z/9) && y > 14-0.62*abs(z-32)", "snow", op="keep"),
            box([8, 0, 8], [30, 7, 12], "lgray"), box([8, 7, 8], [30, 1.5, 12], "white"), box([46, 0, 30], [26, 10, 14], "steel"), box([50, 10, 32], [8, 6, 6], "olive")]
    ops.append(group(tent, move=[30 * B, 0, 80]))
    # flood lamp tower and warning boards
    tower = [box([-8, 0, -8], [16, 3, 16], "yellow"), cyl([0, 3, 0], 1.6, 96, "steel"), box([-12, 96, -2], [24, 2, 4], "steel"),
             box([-12, 98, -4], [10, 8, 5], "gray"), box([2, 98, -4], [10, 8, 5], "gray"), box([-11, 99, -4.6], [8, 6, 0.6], "glow"), box([3, 99, -4.6], [8, 6, 0.6], "quartz")]
    ops.append(group(tower, move=[15 * B, 0, 70]))
    for (bx, bz, ry, lines) in ((6 * B, 22, 4, ("QUARANTINE", "KEEP OUT")), (24 * B, 20, -8, ("ZONE SEALED", "NO ENTRY")), (38 * B, 24, 6, ("QUARANTINE", "KEEP OUT"))):
        sign = [box([0, 0, 0], [2, 30, 2], "steel"), box([42, 0, 0], [2, 30, 2], "steel"), box([-2, 14, -0.5], [48, 18, 1.5], "yellow"), box([-2, 14, -0.9], [48, 18, 0.5], "black", hollow=1.5, open="z")]
        for k, t in enumerate(lines):
            tw = text_width(t, 1)
            sign.append(text(t, [22 - tw // 2, 25 - k * 8, -1.3], "black", pixel=1, depth=0.8, mirror="x"))
        ops.append(group(sign, move=[bx, 0, bz], rotate=[0, ry, 0]))
    detail([ox, G, oz], ops, materials=M, name="checkpoint")
    call("set_blocks", {"blocks": [{"x": ox + 14, "y": G + 5, "z": oz + 3, "block": "minecraft:end_rod:2"}]})
    # the army truck, parked across the lane behind the barriers
    truck = [box([0, 8, 0], [34, 22, 34], "olive", round=2), box([2, 18, -0.6], [14, 9, 0.6], "glassd"), box([2, 18, 34], [14, 9, 0.6], "glassd"), box([-0.6, 18, 4], [0.6, 9, 26], "glassd"),
             box([-1.5, 8, 2], [2, 4, 30], "gray"), box([-0.8, 12, 3], [0.8, 3, 5], "glow"), box([-0.8, 12, 26], [0.8, 3, 5], "glow"),
             box([36, 8, 0], [84, 4, 34], "olive"), {"type": "cylinder", "base": [36, 12, 17], "axis": "x", "r": 19, "h": 84, "arc": [0, 180], "mat": "canvas", "hollow": 1.5},
             box([36, 12, 0], [84, 14, 1.5], "canvas"), box([36, 12, 32.5], [84, 14, 1.5], "canvas")]
    for wx in (12, 62, 92):
        for wz in (-1, 30):
            truck.append(cyl([wx, 7, wz], 7, 5, "rubber", axis="z"))
            truck.append(cyl([wx, 7, wz + (0 if wz < 0 else 4.4)], 3, 0.8, "olive", axis="z"))
    snowed = ground_snow(24, 88, 10, 5) + [group(truck, move=[14, 0, 20], rotate=[0, 8, 0], pivot=[60, 0, 17]),
              expr([14, 30, 18], [36, 8, 38], "y < 2+3*noise(x/7,z/7)", "snow", op="keep"), expr([48, 46, 22], [88, 9, 30], "y < 6-0.03*(z-15)*(z-15)+2*noise(x/9,z/9)", "snow", op="keep")]
    detail([24, G, 88], snowed, materials=M, name="army truck")


PARTS = {"surface": surface, "lamps": lamps, "cars": cars, "carts": carts, "fence": fence, "entry": entry, "checkpoint": checkpoint}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
