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
    "p_orange": "minecraft:stained_hardened_clay:1", "p_plum": "minecraft:stained_hardened_clay:10", "p_beige": "minecraft:hardened_clay",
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
    cond = ("y < %g-(rand(x/6+%d,z/5) < 0.3)" % (t, s)) if t >= 2 else "y < %g" % t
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
    """Two-armed lot lamp standing at x, z = 0. state: ok, dead, bent, fallen. The lenses look down from y = 160 and
    reach from 12 to 38 bits either side of the pole, so a light block in the block layer below hangs under a head."""
    own = private(rng, "lamp", state)
    foot = [box([-6, 0, -6], [12, 8, 12], "conc", round=1.5, round_axis="y"),
            box([-6, 4, -6], [12, 3, 12], {"mix": [["yellow", 4], ["conc", 2], ["black", 1]], "scale": 1}, op="paint"),
            box([-4, 8, -4], [8, 1, 8], "steel")]
    for (bx, bz) in ((-4, -4), (3, -4), (-4, 3), (3, 3)):
        foot.append(box([bx, 9, bz], [1, 1, 1], "gray"))                                   # anchor nuts
    pole = [cyl([0, 9, 0], 2.1, 50, "steel"), box([-1, 17, 1], [2, 6, 1], "gray", op="paint"), box([-2, 36, -2], [4, 3, 4], "yellow", op="paint"),
            cyl([0, 59, 0], 2.6, 2, "gray"), box([-1, 61, -1], [2, 98, 2], "steel"), box([-2, 156, -2], [4, 2, 4], "gray")]
    for side in (-1, 1):
        x0 = 10 if side > 0 else -40
        tip = 35 if side > 0 else -40
        lens = "glow" if state == "ok" else ("black" if own.random() < 0.3 else "quartz")
        pole += [line([side * 1.5, 157.5, 0], [side * 11, 162.5, 0], 1.1, "steel"),
                 box([x0, 160, -4], [30, 5, 8], "gray"), cut([tip, 163, -4], [5, 2, 8]), box([x0 + 3, 160, -3], [24, 1, 6], lens),
                 box([x0 + (2 if side > 0 else 18), 165, -2], [10, 1, 4], "black")]
        if lens == "black":
            pole += [box([x0 + 8, 160, -3], [3, 1, 2], "quartz"), box([x0 + 19, 160, 1], [4, 1, 2], "quartz")]
        if state != "fallen":
            pole.append(cap([x0, 165, -4], [30, own.choice((2, 3, 3, 4)), 8], own.randint(0, 99), rim=2))
            for _ in range(own.randint(2, 5)):
                n = own.choice((2, 3, 3, 5, 7))
                pole.append(box([x0 + own.randint(1, 28), 160 - n, own.choice((-4, 3))], [1, n, 1], "icicle"))
    if state == "bent":
        turn, lean = rng.randint(0, 359), rng.choice((-17, 14))
        return group(foot + [group([group(pole, rotate=[0, 0, lean], pivot=[0, 9, 0])], rotate=[0, turn, 0], pivot=[0, 0, 0])])
    if state == "fallen":      # sheared off above the footing, the stump still bolted on; it lies with both heads level
        lying = group([group(pole, rotate=[0, 90, 0], pivot=[0, 0, 0])], rotate=[0, 0, 91.5], pivot=[0, 9, 0])
        return group(foot + [cyl([0, 9, 0], 2.1, 3, "steel"), group([lying], rotate=[0, rng.randint(0, 359), 0], pivot=[0, 0, 0])])
    return group(foot + pole)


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
# All sizes in bits. sill = underside, nose = front edge of the bonnet, belt = foot of the windows, tailh = rear edge
# of the boot, r and wx = wheels, ws / rs = foot and top of the windscreen / top and foot of the rear screen (x),
# pil = pillars between the side windows, cpil = width of the last pillar, doors = door seams, ti = how far the
# cabin stands in from the flanks.
SHAPES = {
    "sedan": dict(ln=70, wd=28, sill=4, nose=11, belt=14, roof=23, tailh=13, r=5, wx=(13, 56), ws=(19, 27), rs=(47, 55), pil=(37,), cpil=4, doors=(21, 37, 49), ti=2),
    "hatch": dict(ln=60, wd=27, sill=4, nose=11, belt=14, roof=23, tailh=14, r=5, wx=(11, 48), ws=(16, 24), rs=(53, 58), pil=(33, 44), cpil=3, doors=(18, 33), ti=2),
    "estate": dict(ln=74, wd=28, sill=4, nose=11, belt=14, roof=23, tailh=14, r=5, wx=(14, 59), ws=(19, 27), rs=(70, 73), pil=(37, 52), cpil=3, doors=(21, 37, 51), ti=2),
    "suv": dict(ln=74, wd=30, sill=6, nose=15, belt=17, roof=29, tailh=17, r=6, wx=(14, 59), ws=(17, 24), rs=(71, 73), pil=(36, 53), cpil=3, doors=(22, 37, 51), ti=2),
    "van": dict(ln=82, wd=30, sill=5, nose=13, belt=16, roof=33, tailh=16, r=6, wx=(14, 66), ws=(7, 18), rs=(81, 82), pil=(34,), cpil=1, doors=(22, 34), ti=1),
    "pickup": dict(ln=84, wd=30, sill=6, nose=14, belt=16, roof=27, tailh=16, r=6, wx=(15, 67), ws=(20, 27), rs=(46, 48), pil=(), cpil=2, doors=(23, 42), ti=2),
}
# what the colour names of the callers become on a car: (paint, colour of seams and sills), one picked per car
PAINT = {
    "white": (("p_white", "lgray"),), "quartz": (("p_cream", "s_light"),), "lgray": (("p_silver", "gray"),), "gray": (("p_gray", "black"),),
    "black": (("p_black", "gray"),), "red": (("p_red", "s_dark"), ("p_maroon", "s_dark")), "blue": (("p_navy", "black"), ("p_dusk", "s_mid")),
    "green": (("p_green", "black"),), "brown": (("p_brown", "s_dark"), ("p_beige", "s_light")), "cyan": (("p_petrol", "black"), ("p_dusk", "s_mid")),
    "yellow": (("p_mustard", "s_dark"), ("p_beige", "s_light")), "orange": (("p_orange", "s_dark"),), "purple": (("p_plum", "s_dark"), ("p_maroon", "s_dark")),
    "taxi": (("p_taxi", "black"),),
}


def private(rng, *salt):
    """Random numbers for the details of one model, derived from the caller's generator without advancing it, so
    that adding a detail never moves anything the caller places afterwards."""
    st = rng.getstate()[1]
    return random.Random("%d %d %d %s" % (st[-1], st[st[-1] % 624], st[0], salt))


def prism(points, start, depth, mat=None, axis="z", **kw):
    o = {"type": "prism", "points": [list(p) for p in points], "axis": axis, "from": start, "depth": depth}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def wheel(wx, r, wd, south, hub="lgray", flat=False, bare=False, liner=True):
    """One wheel in its arch: the arch cut out of the flank and lined dark, the tyre, the rim with its hub.
    flat: the car sits 2 bits low and the tyre is pressed out on the ground. bare: a burnt rim without a tyre."""
    z0, zr = (wd - 4, wd - 1) if south else (0, 0)
    o = [{"type": "cylinder", "op": "cut", "base": [wx, r, z0 - 1], "axis": "z", "r": r + 1.4, "h": 6}]
    if liner:
        o.append(box([wx - r - 1, 2, wd - 5 if south else 4], [2 * r + 2, 2 * r, 1], "black"))
    if bare:
        return o + [cyl([wx, r, z0 + 1], r * 0.62, 2, "rust2", axis="z", clip=[wx - r, 2, z0, wx + r, 3 * r, z0 + 4]),
                    cyl([wx, r, zr], 1.2, 1, "black", axis="z"), box([wx - r, 2, z0], [2 * r, 1, 4], "char")]
    tyre = cyl([wx, r, z0], r, 4, "rubber", axis="z")
    if flat:
        tyre["clip"] = [wx - r - 1, 2, z0 - 1, wx + r + 1, 3 * r, z0 + 5]
        o.append(box([wx - r + 1, 2, z0 - (0 if south else 1)], [2 * r - 2, 2, 5], "rubber"))
    o += [tyre, cyl([wx, r, zr], r * 0.62, 1, hub, axis="z"), cyl([wx, r, zr], 1.2, 1, "gray" if hub != "gray" else "black", axis="z")]
    return o


def cabin_inside(S, body, seat="cloth", burnt=False):
    """Hollows the front of the cabin and furnishes it: floor, two seats, dashboard, steering wheel on the north side."""
    ln, wd, sill, belt, roof, ti = S["ln"], S["wd"], S["sill"], S["belt"], S["roof"], S["ti"]
    x0, x1 = S["ws"][0] + 4, min(S["doors"][1] + 9, S["rs"][1] - 3)
    o = [cut([x0, sill + 1, 2], [x1 - x0, belt - sill - 1, wd - 4]), cut([x0, belt, ti + 1], [x1 - x0, roof - belt - 1, wd - 2 * ti - 2]),
         box([x0, sill + 1, 2], [x1 - x0, 1, wd - 4], "char" if burnt else "gray"), box([x0 - 1, belt - 2, ti + 1], [2, 3, wd - 2 * ti - 2], "char" if burnt else "black")]
    sx, sw = S["doors"][0] + 6, (wd - 8) // 2
    for z in (3, wd - 3 - sw):
        if burnt:      # springs and frames
            o += [box([sx, sill + 2, z], [8, 2, sw], {"checker": ["char", "none"], "size": 1}), box([sx + 7, sill + 2, z], [1, 11, sw], {"stripes": ["char", "none"], "axis": "z", "size": [1, 2]})]
        else:
            o += [box([sx, sill + 2, z], [8, 3, sw], seat), box([sx + 6, sill + 2, z], [2, 10, sw], seat), box([sx + 6, sill + 12, z + 2], [2, 2, sw - 4], seat)]
    o += [{"type": "torus", "center": [x0 + 2.5, belt - 0.5, 3 + sw / 2.0], "axis": "x", "R": 2.6, "r": 0.8, "mat": "black"},
          line([x0 - 1, belt - 1.5, 3 + sw / 2.0], [x0 + 2.5, belt - 0.5, 3 + sw / 2.0], 0.6, "black")]
    return o


def car(kind, col, rng, snow=5, door=False, burnt=False, police=False, smashed=False, yaw=0, flat=None, rack=None):
    """A car with its nose at x = 0 (pointing west), standing on y = 0. Returns (ops, length, width).
    kind: sedan hatch estate suv van pickup. col: a colour name of PAINT or any material. snow: load in bits.
    yaw: how far the caller turns the model clockwise, so the snow knows where the wind comes from. flat: on four
    flat tyres (None = some of the snowed-in ones). rack: roof bars or a roof box (None = the odd one). The details are random per car without drawing from rng."""
    S = SHAPES[kind]
    ln, wd, sill, nose, belt, roof, tailh, r, ti = [S[k] for k in ("ln", "wd", "sill", "nose", "belt", "roof", "tailh", "r", "ti")]
    (wsb, wst), (rst, rsb) = S["ws"], S["rs"]
    doors = S["doors"]
    own = private(rng, kind, col, snow)
    seed = own.randint(0, 9999)
    body, shade = own.choice(PAINT[col]) if col in PAINT else (col, "gray")
    if burnt:
        body = shade = "rustcar"
    trim = "rustcar" if burnt else own.choice(("black", "black", "gray", "steel", body))                  # bumpers
    hub = own.choice(("lgray", "lgray", "steel", "gray", "black"))
    if flat is None:
        flat = bool(snow >= 2 and not police and own.random() < 0.25)
    low = flat or burnt
    wide = kind in ("estate", "suv", "van")          # the roof runs to the tail
    mid = wd / 2.0
    o = []

    def both(f):
        """Runs f(z of the outer skin, step outwards) for the north and the south flank."""
        f(0, -1)
        f(wd - 1, 1)

    def paint(at, size, mat):
        if not burnt:
            o.append(box(at, size, mat, op="paint", only=body))

    # ---- lower body: one side profile through the whole width
    prof = [[1, sill], [0, sill + 2], [0, nose], [wsb, belt], [rsb, belt], [ln, tailh], [ln, sill + 2], [ln - 1, sill]]
    o.append(prism(prof, 0, wd, body))
    if kind == "pickup":       # load bed with a tailgate
        o += [box([rsb + 2, belt, 0], [ln - rsb - 2, 4, wd], body), cut([rsb + 4, sill + 5, 2], [ln - rsb - 6, belt - sill, wd - 4]),
              box([rsb + 4, sill + 5, 2], [ln - rsb - 6, 1, wd - 4], "black" if not burnt else "rustcar")]
    # ---- cabin: a skin of glass over a dark core, the roof and the pillars in body colour laid on it
    cab = [[wsb, belt], [rsb, belt], [rst, roof], [wst, roof]]
    if burnt:
        o.append(prism(cab, ti, wd - 2 * ti, body, hollow=1))
        o.append(cut([wsb + 2, belt, ti - 1], [rsb - wsb - 4, roof - belt - 1, wd - 2 * ti + 2]))
        o.append(prism([[wsb + 1, belt], [rsb - 1, belt], [rst - 1, roof - 1], [wst + 1, roof - 1]], ti + 1, wd - 2 * ti - 2, op="cut"))
    else:
        o += [prism(cab, ti, wd - 2 * ti, "glassd"),
              prism([[wsb + 2.5, belt], [rsb - 2.5, belt], [rst - 1.5, roof - 1], [wst + 1.5, roof - 1]], ti + 1, wd - 2 * ti - 2, "black")]
    o.append(box([wst, roof - 1, ti], [rst - wst, 1, wd - 2 * ti], body))
    for z in (ti, wd - ti - 1):
        o.append(prism([[wsb, belt], [wsb + 2, belt], [wst + 2, roof], [wst, roof]], z, 1, body))
        o.append(prism([[rsb - S["cpil"], belt], [rsb, belt], [rst, roof], [rst - S["cpil"], roof]], z, 1, body))
        for px in S["pil"]:
            o.append(box([px - 1, belt, z], [2, roof - belt, 1], body))
        if kind == "van":      # panel sides behind the front doors
            o.append(box([S["pil"][0], belt, z], [rsb - S["pil"][0], roof - belt, 1], body))
    if kind == "van":          # two rear doors with small windows
        o.append(box([ln - 1, belt, ti], [1, roof - belt, wd - 2 * ti], body))
        if not burnt:
            o += [box([ln - 1, belt + 7, 4], [1, 7, 9], "glassd"), box([ln - 1, belt + 7, wd - 13], [1, 7, 9], "glassd")]
        paint([ln - 1, sill + 3, mid - 0.5], [1, roof - sill - 4, 1], shade)
        o.append(box([ln - 1, belt + 2, mid + 1], [1, 1, 2], "black"))
    # ---- nose
    hy = nose - 4
    lamp_f, lamp_r = ("black", "black") if burnt else ("lens", "red")
    o += [box([0, hy, 2], [1, 3, 5], lamp_f), box([0, hy, wd - 7], [1, 3, 5], lamp_f), box([0, hy, 8], [1, 3, wd - 16], "black" if burnt else "grille"),
          box([-1, sill, 0], [2, 3, wd], trim), box([-1, sill, 0], [5, 3, 1], trim), box([-1, sill, wd - 1], [5, 3, 1], trim)]
    if not burnt:
        o += [box([0, hy + 1, mid - 0.5], [1, 1, 1], "steel"), box([1, hy, 0], [2, 2, 1], "amber"), box([1, hy, wd - 1], [2, 2, 1], "amber"),
              {"type": "sprite", "at": [-1, sill + 1, mid - 4], "rows": ["########", "#g#gg#g#"], "palette": {"#": "white", "g": "gray"}, "facing": "x", "depth": 1},
              box([0, sill + 3, 6], [1, 1, wd - 12], "black")]
        paint([1, nose - 2, 2], [wsb - 2, belt - nose + 3, 1], shade)             # bonnet shut lines
        paint([1, nose - 2, wd - 3], [wsb - 2, belt - nose + 3, 1], shade)
    # ---- tail
    ty = tailh - 5
    tall = 6 if kind in ("van", "suv", "estate") else 3
    o += [box([ln - 1, sill, 0], [2, 3, wd], trim), box([ln - 4, sill, 0], [5, 3, 1], trim), box([ln - 4, sill, wd - 1], [5, 3, 1], trim)]
    for z, zi in ((1, 4), (wd - 5, wd - 5)):
        o.append(box([ln - 1, ty, z], [1, tall, 4], lamp_r))
        if not burnt:
            o += [box([ln - 1, ty, zi], [1, 1, 1], "amber"), box([ln - 1, ty + 1, zi], [1, 1, 1], "white")]
    if not burnt:
        o += [box([ln - 2, ty + 1, 0], [1, 2, 1], "red"), box([ln - 2, ty + 1, wd - 1], [1, 2, 1], "red"),
              {"type": "sprite", "at": [ln - 1, sill + 4, mid - 4], "rows": ["########", "#g#gg#g#"], "palette": {"#": own.choice(("white", "yellow")), "g": "gray"}, "facing": "x", "depth": 1},
              box([ln - 2, sill - 1, 5], [3, 1, 1], "steel")]
        if kind in ("sedan", "pickup"):
            paint([rsb + 1, tailh - 3, 2], [ln - rsb - 1, 5, 1], shade)           # boot lid / tailgate seams
            paint([rsb + 1, tailh - 3, wd - 3], [ln - rsb - 1, 5, 1], shade)
        else:
            paint([ln - 1, sill + 3, 2], [1, belt - sill - 3, 1], shade)
            paint([ln - 1, sill + 3, wd - 3], [1, belt - sill - 3, 1], shade)
    # ---- flanks: sill, door seams, handles, rub strip, mirrors, filler flap
    x_a, x_b = S["wx"][0] + r + 2, S["wx"][1] - r - 2
    strip = own.random() < 0.4

    def flank(z, out):
        paint([x_a, sill, z], [x_b - x_a, 1, 1], shade)
        for x in doors:
            paint([x, sill + 1, z], [1, belt - sill - 1, 1], shade)
        for x in doors[1:]:
            paint([x - 4, belt - 3, z], [2, 1, 1], "black" if body != "p_black" else "steel")
        if strip:
            paint([x_a, sill + 4, z], [x_b - x_a, 1, 1], "black" if body != "p_black" else "gray")
        if kind == "van" and out > 0:       # sliding door on the south side
            paint([doors[1] + 1, belt, z], [20, 1, 1], shade)
            paint([doors[1] + 21, sill + 1, z], [1, roof - sill - 3, 1], shade)
        o.append(box([wsb + 1, belt, z + out], [2, 2, 1], "black" if not burnt else body))
        o.append(box([wsb + 1, belt, z + 2 * out], [1, 2, 1], "black" if not burnt else body))
    both(flank)
    paint([ln - 13, belt - 3, 0], [2, 2, 1], shade)
    # ---- wipers, frost, a scraped patch
    if not burnt:
        o += [box([wsb, belt, ti + 2], [1, 1, mid - ti - 3], "black"), box([wsb, belt, mid + 1], [1, 1, mid - ti - 3], "black")]
        if kind in ("hatch", "estate", "suv"):
            o.append(box([rsb - 1, belt, mid - 4], [1, 1, 6], "black"))
        if snow:
            fh = (roof - belt) * own.choice((0.3, 0.55, 0.55, 0.95, 0.95, 1.3))
            cond = "y < %g+3*rand(x/3+%d,z/3)" % (fh, seed % 61)
            if own.random() < 0.35:       # the driver scraped a hole to see through
                cond += " && !(x < %g && z < %g && y > 1 && y < %g)" % (wst - wsb + 3, mid - ti - 1, roof - belt - 2)
            o.append(expr([wsb, belt, ti], [rsb - wsb, roof - belt, wd - 2 * ti], cond, "frost", op="paint", only="glassd"))
    # ---- the odd roof rack, roof box, aerial, spare wheel
    extra = own.random() if rack is None else (0.1 if rack else 1.0)
    if not burnt and not police:
        if wide or extra < 0.3:
            rail = "black" if wide else "steel"
            if wide:
                o += [box([wst + 2, roof, ti], [rst - wst - 5, 1, 1], rail), box([wst + 2, roof, wd - ti - 1], [rst - wst - 5, 1, 1], rail)]
            if extra < 0.3:
                for x in (wst + 4, rst - 7 if not wide else wst + 22):
                    o += [box([x, roof, ti], [2, 1, 1], rail), box([x, roof, wd - ti - 1], [2, 1, 1], rail), box([x, roof + 1, ti - 1], [1, 1, wd - 2 * ti + 2], rail)]
                if extra < 0.14 and kind != "pickup":
                    o.append(box([wst + 2, roof + 2, mid - 6], [24 if wide else rst - wst - 5, 4, 12], own.choice(("black", "lgray", "gray")), round=1.5))
                elif extra < 0.2 and wide:      # a ladder or pipes strapped on
                    o += [box([wst + 1, roof + 2, mid - 5], [34, 1, 1], "alu"), box([wst + 1, roof + 2, mid + 4], [34, 1, 1], "alu"),
                          box([wst + 1, roof + 2, mid - 5], [1, 1, 10], "alu", array={"count": 9, "step": [4, 0, 0]})]
        if own.random() < 0.5:
            o.append(box([rst - 3, roof, ti + 2], [1, 6, 1], "black"))
        if kind == "suv" and own.random() < 0.6:
            o += [cyl([ln, belt - 3, mid], 5.5, 3, "rubber", axis="x"), cyl([ln + 2, belt - 3, mid], 3.5, 1.5, body, axis="x")]
    if kind == "pickup" and not burnt:
        load = own.random()
        if load < 0.35:            # crates and a drum
            o += [box([rsb + 6, sill + 6, 4], [12, 9, 10], "wood"), box([rsb + 7, sill + 15, 5], [9, 6, 8], "card"), cyl([rsb + 24, sill + 6, wd - 9], 4, 12, "blue"),
                  cyl([rsb + 24, sill + 17, wd - 9], 4.3, 1, "gray")]
        elif load < 0.6:           # spare tyres thrown in
            o += [cyl([rsb + 12, sill + 6, mid - 2], 5.5, 4, "rubber", hollow=2.5), cyl([rsb + 22, sill + 6, mid + 4], 5.5, 4, "rubber", hollow=2.5),
                  cyl([rsb + 17, sill + 10, mid + 1], 5.5, 4, "rubber", hollow=2.5)]
    # ---- police livery
    if police and not burnt:
        o += [box([0, sill + 3, 0], [wsb - 3, belt, wd], "p_black", op="paint", only=body), box([rsb - 1, sill + 3, 0], [ln - rsb + 1, belt, wd], "p_black", op="paint", only=body),
              box([x_a, belt - 2, 0], [x_b - x_a, 1, wd], "blue", op="paint", only=body),
              box([(wst + rst) / 2.0 - 3, roof, ti + 2], [6, 2, wd - 2 * ti - 4], "lgray"), box([(wst + rst) / 2.0 - 3, roof, ti + 2], [6, 3, 7], "chisel:antiblock:4"),
              box([(wst + rst) / 2.0 - 3, roof, wd - ti - 9], [6, 3, 7], "chisel:antiblock:1"), box([-2, sill + 1, 4], [1, 7, 1], "black"), box([-2, sill + 1, wd - 5], [1, 7, 1], "black"),
              box([-2, sill + 6, 4], [1, 1, wd - 8], "black"),
              text("POLICE", [doors[0] + 1, sill + 2, wd - 1], "black", pixel=1, depth=1, op="paint"), text("POLICE", [doors[0] + 1, sill + 2, 0], "black", pixel=1, depth=1, op="paint", mirror="x")]
    # ---- what happened to it: an open door, smashed glass, fire
    if door or smashed or burnt:
        o += cabin_inside(S, body, seat=own.choice(("cloth", "brown", "gray", "minecraft:wool:12")), burnt=burnt)
    if smashed and not burnt:      # windscreen and one side window knocked in, shards left in the frames
        o += [expr([wsb, belt + 1, ti + 2], [wst - wsb + 3, roof - belt - 2, wd - 2 * ti - 4], "len((z-%g)/1.7,y-%g) < 2.6+2*rand(z/2+%d,y/2)" % (mid - ti - 2 + own.uniform(-3, 3), (roof - belt) / 2.0 - 1, seed % 53), op="cut"),
              expr([wst + 3, belt + 1, wd - ti - 2], [doors[1] - wst - 5, roof - belt - 2, 3], "len((x-%g)/1.5,y-3) < 2+2*rand(x/2+%d,y/2)" % ((doors[1] - wst - 5) / 2.0, seed % 47), op="cut"),
              cap([wsb + 4, sill + 2, 3], [9, 2, wd - 6], seed + 5, rim=1, op="keep")]
    if door:           # the north front door stands open; snow has blown in over the sill
        d0, d1 = doors[0], doors[1]
        o.append(cut([d0 + 1, sill + 1, -1], [d1 - d0 - 1, roof - sill - 2, ti + 2]))
        leaf = [box([0, 0, 0], [d1 - d0 - 1, belt - sill - 1, 1.5], body), box([0, belt - sill - 1, 0], [d1 - d0 - 1, roof - belt - 1, 1], "none" if burnt else "glassd"),
                box([0, roof - sill - 3, 0], [d1 - d0 - 1, 1, 1], body), box([d1 - d0 - 2, belt - sill - 1, 0], [1, roof - belt - 1, 1], body)]
        if wst > d0:   # the leaf follows the windscreen pillar
            leaf.append(prism([[0, belt - sill - 1], [wst + 2 - d0 - 1, roof - sill - 2], [0, roof - sill - 2]], 0, 1, op="cut"))
            leaf.append(prism([[0, belt - sill - 1], [2, belt - sill - 1], [wst + 3 - d0, roof - sill - 2], [wst + 1 - d0, roof - sill - 2]], 0, 1, body))
        o.append(group(leaf, move=[d0 + 1, sill + 1, -1], rotate=[0, -own.choice((48, 62, 70)), 0], pivot=[0, 0, 0]))
        if snow:
            o.append(cap([d0 + 2, sill + 2, 0], [d1 - d0 - 3, 2, 8], seed + 9, rim=1, op="keep"))
    if burnt:          # bonnet sprung, engine bay black, snow inside the shell
        o += [cut([4, nose - 2, 3], [wsb - 7, belt - nose + 3, wd - 6]), box([4, nose - 3, 3], [wsb - 7, 2, wd - 6], "char"),
              group([box([0, 0, 0], [wsb - 5, 1, wd - 4], "rustcar")], move=[3, belt, 2], rotate=[0, 0, -28], pivot=[wsb - 5, 0, 0]),
              cap([wsb + 5, sill + 2, 3], [rsb - wsb - 10, 3, wd - 6], seed + 3, rim=2, op="keep")]
    # ---- wheels
    for wxi in S["wx"]:
        for south in (False, True):
            o += wheel(wxi, r, wd, south, hub=hub, flat=low and not burnt, bare=burnt)
    if not burnt and own.random() < 0.5:      # rust eating the arches and the sills
        for wxi in S["wx"]:
            o.append(expr([wxi - r - 3, sill, 0], [2 * r + 6, r + 5, wd], "len(x-%g,y-%g) < %g && y < %g && rand(x/2+%d,y/2,z/8) < 0.5 && (z < 1 || z > %g)" % (r + 3, r - sill, r + 3.4, r - sill + 1, seed % 41, wd - 1),
                          "rust", op="paint", only=body))
    # ---- snow: crust on roof, bonnet and boot with broken rims and a windward strip swept bare, plaster on the windward flank
    if snow:
        wx, wz = local_wind(yaw)
        t, tb = snow + 1, max(1, snow)
        bare = own.choice((0.0, 0.2, 0.3, 0.45))
        o.append(cap([wst - 1, roof, ti], [rst - wst + 2, t, wd - 2 * ti], seed, rim=2, bare=bare, yaw=yaw))
        half = wsb // 2
        o += [cap([1, nose + 1, 1], [half, tb + (belt - nose) // 2, wd - 2], seed + 1, rim=2, bare=bare, yaw=yaw),
              cap([half + 1, belt - 1, 1], [wsb - half - 1, tb + 1, wd - 2], seed + 2, rim=2, yaw=yaw)]
        if snow >= 3:
            o.append(cap([wsb, belt, ti + 1], [4, tb + 1, wd - 2 * ti - 2], seed + 4, rim=1))
            o.append(expr([wsb, belt, ti], [wst - wsb + 1, roof - belt, wd - 2 * ti], "y < %g*x-1 && y > %g*x-4 && rand(x/2,z/3+%d) < 0.55" % ((roof - belt) / float(wst - wsb), (roof - belt) / float(wst - wsb), seed % 37), "snow", op="keep", move=[-1, 0, 0]))
        if kind == "pickup":
            o += [cap([rsb + 4, sill + 6, 2], [ln - rsb - 6, tb + 3, wd - 4], seed + 6, rim=0), cap([rsb + 2, belt + 4, 0], [ln - rsb - 2, 1, wd], seed + 7, rim=1)]
        elif rsb < ln - 6:
            o.append(cap([rsb, belt, 1], [ln - rsb - 1, tb, wd - 2], seed + 6, rim=2, yaw=yaw))
        o += [box([-1, sill + 3, 2], [1, 1, wd - 4], "snow", op="keep"), box([ln, sill + 3, 2], [1, 1, wd - 4], "snow", op="keep"),
              box([wsb + 1, belt + 2, -2], [2, 1, 2], "snow", op="keep"), box([wsb + 1, belt + 2, wd], [2, 1, 2], "snow", op="keep")]
        lumps = "y < 2*floor(3.6*rand(x/4+%d,z/4))-1" % (seed % 29)
        if abs(wz) > 0.3:
            o.append(expr([2, sill, -1 if wz > 0 else wd], [ln - 4, 7, 1], lumps, "snow", op="keep"))
        if abs(wx) > 0.3:
            o.append(expr([-2 if wx > 0 else ln + 1, sill + 3, 2], [1, 7, wd - 4], lumps, "snow", op="keep"))
    # ---- corners taken off in plan
    for (cx, cz, sx, sz) in ((-1, 0, 1, 1), (-1, wd, 1, -1), (ln + 1, 0, -1, 1), (ln + 1, wd, -1, -1)):
        o.append(prism([[cx, cz], [cx + 3.2 * sx, cz], [cx, cz + 3.2 * sz]], 0, roof, axis="y", op="cut"))
    if low:
        o = [group(o, move=[0, -2, 0])]
    return o, ln, wd


def drift(cx, cz, hx, hz, base, size, seed=0):
    """Snow the wind packed against an obstacle with the footprint cx +- hx, cz +- hz (bits) inside a patch of `size`:
    a short steep bank in 2-bit steps on the two windward sides, flat tails in the lee."""
    d = "len(max(abs(x-%g)-%g,0),max(abs(z-%g)-%g,0))" % (cx, hx, cz, hz)
    s = "((x-%g)+(z-%g))" % (cx, cz)
    bank = "y < %g+min(2*floor((6-0.8*%s+3*rand(x/3+%d,z/3))/2),2-0.3*%s)" % (base, d, int(seed) % 71, s)
    return ([expr([0, 0, 0], size, bank, "snow", op="keep")] + tail([0, 0, 0], size, cx + hx * 0.4, cz + hz * 0.4, 2.2 * min(hx, hz), 30 + int(seed) % 14, base, seed=seed)
            + tail([0, 0, 0], size, cx + hx * 0.9, cz - hz * 0.5, 0.9 * min(hx, hz), 20, base, lift=1, seed=seed + 1))


def place_car(cx, cz, yaw, kind, col, rng, base=None, **kw):
    """Car centred on world x, z (blocks), turned yaw degrees clockwise from nose-west. Snow of the lot is rebuilt round it."""
    ops, ln, wd = car(kind, col, rng, yaw=yaw, **kw)
    ox, oz = int(math.floor(cx)) - 4, int(math.floor(cz)) - 4
    lx, lz = (cx - ox) * B, (cz - oz) * B
    model = [group(ops, move=[lx - ln / 2.0, 0, lz - wd / 2.0], rotate=[0, yaw, 0], pivot=[ln / 2.0, 0, wd / 2.0])]
    # ground snow under and around the car: the lot's own, a bank on the windward side, tails in the lee
    depth = 2 * (base if base is not None else max(1, snow_depth(int(cx), int(cz))))
    half = (ln / 2.0, wd / 2.0) if abs(math.cos(math.radians(yaw))) > 0.7 else (wd / 2.0, ln / 2.0)
    model = ground_snow(ox, oz, 9, 9) + drift(lx, lz, half[0], half[1], depth, [9 * B, 14, 9 * B], seed=int(cx * 7 + cz * 13)) + model
    detail([ox, G, oz], model, materials=M, name="car %s" % kind, quiet=True)


def stall_centre(row, col, south):
    return STALL_X1 + col * 3 + 2.0, ROWS[row] + (7.5 if south else 2.5)


def cars():
    rng = random.Random(SEED + 91)
    colours = ["red", "blue", "white", "lgray", "gray", "black", "green", "brown", "cyan", "yellow", "quartz"]
    kinds = ["sedan", "estate", "hatch", "hatch", "suv", "van", "pickup"]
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
def cart(tipped=False, snow=0):
    """Shopping cart, 13 long, 7 wide, 13 high, the handle at the high x end. snow: bits of snow lying in the basket."""
    ops = [  # chassis: two rails, a wire tray, the uprights that carry the handle
        box([1, 2, 0], [10, 1, 1], "steel"), box([1, 2, 6], [10, 1, 1], "steel"), box([1, 2, 1], [1, 1, 5], "steel"), box([3, 3, 1], [7, 1, 5], "mesh"),
        line([10.5, 3.5, 0.5], [11.5, 11.5, 0.5], 0.6, "steel"), line([10.5, 3.5, 6.5], [11.5, 11.5, 6.5], 0.6, "steel"),
        # basket: wire walls and floor under a solid rim, the nose wall slanted in
        box([1, 5, 0], [10, 5, 7], "mesh", hollow=1, open="top"), box([0, 10, 0], [12, 1, 7], "steel", hollow=1, open="y"),
        cut([0, 4, -1], [2, 3, 9]), box([2, 5, 1], [1, 3, 5], "mesh"), box([1, 8, 0], [1, 2, 7], "mesh"),
        # child seat flap, handle with its grips, coin lock
        box([9, 7, 1], [1, 3, 5], "red"), box([12, 12, 0], [1, 1, 7], "red"), box([12, 12, 0], [1, 1, 1], "gray"), box([12, 12, 6], [1, 1, 1], "gray"),
        box([11, 11, 0], [1, 1, 7], "steel"), box([11, 12, 3], [1, 1, 1], "yellow")]
    for (wx, wz) in ((1, 0), (1, 6), (9, 0), (9, 6)):          # castors
        ops += [box([wx, 0, wz], [2, 2, 1], "black"), box([wx + 0.5, 0.5, wz], [1, 1, 1], "lgray")]
    if tipped:
        return group(ops, rotate=[90, 0, 0], pivot=[0, 0, 0])
    if snow:
        ops.append(cap([2, 6, 1], [8, snow, 5], seed=snow * 7, rim=1))
    return group(ops)


def carts():
    rng = random.Random(SEED + 92)
    # corrals: tube frames in the stall rows with a sign and a few nested carts
    for n, (row, col, south) in enumerate(((0, 7, True), (1, 30, False), (2, 12, True), (2, 36, False), (3, 20, True), (3, 5, False))):
        cx, cz = stall_centre(row, col, south)
        ox, oz = int(cx) - 2, int(cz) - 3
        base = 2 * max(1, snow_depth(int(cx), int(cz)))
        ops = ground_snow(ox, oz, 5, 7)
        fr = []
        for sx in (4, 40):      # two hoops of tube on bolted feet, the post feet painted against bumpers
            fr += [box([sx, 0, 6], [2, 17, 2], "steel"), box([sx, 0, 70], [2, 17, 2], "steel"), box([sx, 16, 7], [2, 2, 64], "steel"), box([sx, 8, 8], [2, 1, 62], "steel"),
                   box([sx, 3, 8], [2, 1, 62], "steel"),
                   box([sx - 1, 0, 5], [4, 1, 4], "gray"), box([sx - 1, 0, 69], [4, 1, 4], "gray"),
                   box([sx, 1, 6], [2, 6, 2], {"stripes": ["yellow", "black"], "axis": "y", "size": 2}), box([sx, 1, 70], [2, 6, 2], {"stripes": ["yellow", "black"], "axis": "y", "size": 2}),
                   box([sx, 18, 9 + 13 * sx % 17], [2, 1, 22], "snow"), box([sx, 18, 44 - sx % 7], [2, 1, 17], "snow")]
        # closed end: cross rails, a kerb the carts run against, the sign on two stalks
        fr += [box([4, 16, 70], [38, 2, 2], "steel"), box([6, 8, 70], [34, 1, 2], "steel"), box([6, 0, 66], [34, 3, 3], "conc"), box([6, 2, 66], [34, 1, 3], "yellow", op="paint"),
               box([12, 18, 70], [1, 2, 1], "steel"), box([33, 18, 70], [1, 2, 1], "steel"), box([9, 20, 70], [28, 10, 2], "blue"), box([9, 20, 70], [28, 10, 2], "white", hollow=1, open="z", op="paint"),
               text("CARTS", [13.5, 23, 71], "white", pixel=1, depth=1, op="paint"), text("CARTS", [13.5, 23, 70], "white", pixel=1, depth=1, mirror="x", op="paint"),
               cap([9, 30, 70], [28, 2, 2], seed=n, rim=0)]
        for k in range(rng.randint(2, 5)):
            fr.append(group([cart(snow=(0, 2, 3, 2)[(k + n) % 4])], move=[12 + rng.choice((0, 12)), 0, 12 + k * 9], rotate=[0, 90, 0], pivot=[5, 0, 3.5]))
        mx, mz = (cx - ox) * B - 23, (cz - oz) * B - 40
        ops += tail([0, 0, 0], [5 * B, 12, 7 * B], mx + 42, mz + 70, 26, 30, base, seed=n)
        ops.append(group(fr, move=[mx, 0, mz]))
        detail([ox, G, oz], ops, materials=M, name="corral", quiet=True)
    # strays, each with the tail the wind left behind it
    for n in range(16):
        x, z = rng.uniform(X1 + 8, X2 - 8), rng.uniform(Z1 + 6, Z2 - 4)
        if snow_depth(int(x), int(z)) == 0 and rng.random() < 0.3:
            continue
        ox, oz = int(x) - 1, int(z) - 1
        base = 2 * max(1, snow_depth(int(x), int(z)))
        tipped = rng.random() < 0.45
        ops = ground_snow(ox, oz, 3, 3) + tail([0, 0, 0], [3 * B, 9, 3 * B], 26, 26, 12, 20, base, seed=n) + [
            expr([14, 0, 14], [14, 9, 14], "y < %g+2*floor(2.4*rand(x/3+%d,z/3)) && x+z < 16+4*rand(x/2,z/2+%d)" % (base, n, n), "snow", op="keep"),
            group([cart(tipped, snow=0 if tipped else n % 4)], move=[18, 7 if tipped else 0, 20], rotate=[0, rng.randint(0, 359), 0], pivot=[6, 0, 3.5])]
        detail([ox, G, oz], ops, materials=M, name="cart", quiet=True)
    print("  carts done")


# ---------------------------------------------------------------- fence and entry
def fence():
    """Chain link fence along the road side of the lot, sagging in places, open at the two entries. The plough threw
    its windrow against it: lumps with flat tops, no bank."""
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
        s = (x * 7) % 61
        ops = [expr([0, 0, 0], [ln, 12, 16], "y < 2+2*floor(2.6*rand(x/7+%d,z/5))+2*(z > 6)*floor(2.2*rand(x/5+%d,z/4+9))" % (s, s), "snow")]
        if not gone:
            f = [box([0, 0, 7], [2, 34, 2], "steel"), box([ln - 2, 0, 7], [2, 34, 2], "steel"), box([0, 32, 7.5], [ln, 1.5, 1], "steel"), box([0, 3, 7.5], [ln, 1, 1], "steel"),
                 box([2, 4, 7.5], [ln - 4, 28, 1], "mesh"), box([-0.5, 34, 6.5], [3, 1, 3], "gray"), box([ln - 2.5, 34, 6.5], [3, 1, 3], "gray"),
                 line([2, 4, 8], [ln - 2, 31, 8], 0.5, "steel"), box([0, 35, 7], [2, 1, 2], "snow"), box([ln - 2, 35, 7], [2, 1, 2], "snow")]
            ops.append(group(f, rotate=[lean, 0, 0], pivot=[0, 0, 8]))
        detail([x, G, z], ops, materials=M, name="fence", quiet=True)
        x += seg
    print("  fence done")


def entry():
    """Main entry from the road: island with a ticket post and a barrier arm each way, a booth, the big sign."""
    ox, oz = -12, 6
    ops = ground_snow(ox, oz, 24, 7)
    # island down the middle, booth on it
    ops += [box([11 * B, 0, 0], [2 * B, 5, 7 * B], "yellow", round=6, round_axis="y"), box([11 * B + 2, 0, 2], [2 * B - 4, 5, 7 * B - 4], "conc", round=5, round_axis="y")]
    booth = [box([0, 0, 0], [26, 38, 30], "white", hollow=2), cut([-1, 14, 4], [28, 14, 22]), box([0.5, 14, 4], [1, 14, 22], "glassd"), box([24.5, 14, 4], [1, 14, 22], "glassd"),
             cut([4, 14, -1], [18, 14, 2]), box([4, 14, 0.5], [18, 14, 1], "glassd"), box([-2, 38, -2], [30, 3, 34], "blue"), box([-3, 38, -3], [32, 1.5, 36], "orange"),
             # window frames and sills, the door with its handle, a kick plate, the counter inside, a lamp under the eave
             box([0, 13, 3], [1, 1, 24], "lgray"), box([25, 13, 3], [1, 1, 24], "lgray"), box([3, 13, 0], [20, 1, 1], "lgray"), box([0, 14, 14.5], [1, 14, 1], "lgray"), box([25, 14, 14.5], [1, 14, 1], "lgray"),
             box([8, 0, 29], [10, 30, 1], "blue"), box([8, 0, 29], [10, 30, 1], "lgray", hollow=1, open="z", op="paint"), box([16, 14, 30], [1, 2, 1], "steel"), box([0, 0, 0], [26, 3, 30], "gray", hollow=1, op="paint"),
             box([2, 12, 6], [6, 1, 18], "wood"), box([11, 36, -1], [4, 1, 1], "quartz"),
             cap([-2, 41, -2], [30, 4, 34], seed=3, rim=3, bare=0.25), text("P", [10, 27, 0], "blue", pixel=2, depth=1, mirror="x", op="paint")]
    for i in range(7):
        booth.append(box([-2 + i * 4.5, 38 - (2, 4, 3, 6, 2, 5, 3)[i], 31], [1, (2, 4, 3, 6, 2, 5, 3)[i], 1], "icicle"))
    ops.append(group(booth, move=[11 * B + 3, 5, 40]))
    for side, (px, ang, up) in enumerate(((11 * B - 8, 0, 76), (13 * B + 4, 180, 8))):
        post = [box([0, 0, 0], [6, 18, 6], "yellow"), box([1, 18, 1], [4, 2, 4], "gray"), box([0, 0, 0], [6, 2, 6], "black"), box([1, 10, -1], [4, 5, 1], "gray"), box([2, 20, 2], [2, 1, 2], "snow"),
                group([box([0, 0, 0], [96, 2.5, 2.5], {"stripes": ["red", "white"], "axis": "x", "size": 8}), box([-8, -1, -1], [8, 4.5, 4.5], "gray"), box([94, -1, 0.5], [3, 4.5, 1.5], "red")],
                      move=[3, 16, 2], rotate=[0, 0, up], pivot=[0, 1, 1])]
        tick = [box([0, 0, 0], [7, 20, 7], "yellow"), box([1, 12, -0.6], [5, 5, 0.6], "black"), box([2, 8, -0.6], [3, 1, 0.6], "lgray"), box([0, 0, 0], [7, 2, 7], "black"),
                box([-0.5, 20, -0.5], [8, 1, 8], "gray"), cap([-0.5, 21, -0.5], [8, 2, 8], seed=side, rim=1)]
        ops.append(group(post, move=[px, 5, 20], rotate=[0, ang, 0], pivot=[3, 0, 3]))
        ops.append(group(tick, move=[px, 5, 4 if side == 0 else 92]))
    detail([ox, G, oz], ops, materials=M, name="entry")
    # pylon sign east of the entry, its faces to the road traffic
    sx, sz = 13, 8
    hgt = 13 * B
    s = [box([6, 0, 4], [6, hgt - 8, 6], "steel"), box([6, 0, 70], [6, hgt - 8, 6], "steel"), box([4, 0, 2], [10, 8, 10], "conc"), box([4, 0, 68], [10, 8, 10], "conc"),
         box([3, 70, 0], [12, hgt - 70, 80], "red"), box([2, 70, -1], [14, 2, 82], "steel"), box([2, hgt - 2, -1], [14, 2, 82], "steel"),
         # footing bolts, a cross brace between the legs, the frame closed at both ends
         box([2, 70, -1], [14, hgt - 70, 1], "steel"), box([2, 70, 80], [14, hgt - 70, 1], "steel"), line([9, 10, 10], [9, 66, 70], 1.0, "steel"), line([9, 66, 10], [9, 10, 70], 1.0, "steel")]
    for fz in (2, 68):
        for (bx, bz) in ((4, 0), (13, 0), (4, 9), (13, 9)):
            s.append(box([bx, 8, fz + bz], [1, 1, 1], "gray"))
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
    # one tenant panel has dropped out of the west face: the tubes behind it show
    s += [cut([2, hgt - 106, 4], [2, 11, 72]), box([4, hgt - 106, 4], [1, 11, 72], "black"), box([3, hgt - 103, 8], [1, 1, 64], "quartz"), box([3, hgt - 99, 8], [1, 1, 64], "quartz")]
    s.append(cap([1, hgt, -2], [16, 5, 84], seed=11, rim=3, bare=0.3))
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
              box([0, 14, 3.5], [44, 0.01, 3], "conc"), box([0, 0, 0], [1, 14, 10], "gray", op="paint"), box([43, 0, 0], [1, 14, 10], "gray", op="paint"),
              cut([8, 0, 0], [6, 2, 10]), cut([30, 0, 0], [6, 2, 10]),                                      # fork lift slots
              box([14, 6, 2], [16, 4, 1], {"stripes": ["red", "white"], "axis": "x", "size": 4}, op="paint"),
              cap([0, 14, 3], [44, 3, 4], seed=5, rim=1)]
    for i, x in enumerate(range(8, 44 * B - 60, 52)):
        if 18 * B < x < 26 * B and i % 2:
            continue
        ops.append(group(jersey, move=[x, 0, 30 + rng.randint(-3, 3)], rotate=[0, rng.randint(-5, 5), 0]))
    for i in range(3):       # sandbag wall east of the gap: bags with flat faces, laid in bond
        for j in range(7 - i):
            ops.append(box([27 * B + j * 9 + i * 4.5 - 4, 0.5 + i * 5, 56], [8.4, 5, 8], "sand" if (i + j) % 3 else "minecraft:sandstone:2", round=1.5))
    ops.append(cap([27 * B - 2, 15, 56], [52, 3, 8], seed=8, rim=2))
    # coils of wire along the top of the barriers
    for x in range(10, 16 * B, 14):
        ops.append({"type": "torus", "center": [x, 20, 35], "axis": "x", "R": 5, "r": 0.8, "mat": "steel"})
    # tent with a red cross: the snow has slid off the canvas in slabs
    tent = [{"type": "roof", "at": [0, 26, 0], "size": [80, 18, 60], "style": "gable", "ridge": "x", "thickness": 1.5, "mat": "canvas"},
            box([0, 0, 0], [80, 26, 60], "canvas", hollow=1.2, open="y"), cut([26, 0, -1], [28, 22, 3]), box([34, 30, -0.7], [12, 4, 0.8], "red"), box([38, 26, -0.7], [4, 12, 0.8], "red"),
            expr([-2, 26, -2], [84, 26, 64], "y < 17-0.6*abs(z-32)+2*floor(2.5*rand(x/7,z/6)) && y > 14-0.62*abs(z-32) && rand(x/9+3,z/8) > 0.25", "snow", op="keep"),
            box([8, 5, 8], [30, 2, 12], "lgray"), box([8, 7, 8], [30, 1.5, 12], "white"), box([46, 0, 30], [26, 10, 14], "steel"), box([50, 10, 32], [8, 6, 6], "olive"),
            # poles, guy ropes, a rolled door flap, the legs of the cot
            box([0, 0, 0], [2, 26, 2], "steel"), box([78, 0, 0], [2, 26, 2], "steel"), box([0, 0, 58], [2, 26, 2], "steel"), box([78, 0, 58], [2, 26, 2], "steel"),
            line([0, 26, 0], [-10, 0, -10], 0.5, "wood_l"), line([80, 26, 0], [90, 0, -10], 0.5, "wood_l"), line([0, 26, 60], [-10, 0, 70], 0.5, "wood_l"), line([80, 26, 60], [90, 0, 70], 0.5, "wood_l"),
            cyl([26, 22, 0], 1.5, 28, "canvas", axis="x"), box([9, 0, 9], [1, 5, 1], "steel"), box([36, 0, 18], [1, 5, 1], "steel"), box([9, 0, 18], [1, 5, 1], "steel"), box([36, 0, 9], [1, 5, 1], "steel")]
    ops.append(group(tent, move=[30 * B, 0, 80]))
    # flood lamp tower and warning boards
    tower = [box([-8, 0, -8], [16, 3, 16], "yellow"), cyl([0, 3, 0], 1.6, 96, "steel"), box([-12, 96, -2], [24, 2, 4], "steel"),
             box([-12, 98, -4], [10, 8, 5], "gray"), box([2, 98, -4], [10, 8, 5], "gray"), box([-11, 99, -4.6], [8, 6, 0.6], "glow"), box([3, 99, -4.6], [8, 6, 0.6], "quartz"),
             # generator on the trailer base, outriggers, the cable up the mast
             box([-7, 3, 2], [14, 9, 6], "olive"), box([-5, 12, 3], [3, 3, 3], "black"), box([-16, 0, -1], [8, 2, 2], "steel"), box([8, 0, -1], [8, 2, 2], "steel"),
             box([-1, 0, -16], [2, 2, 8], "steel"), line([1.5, 12, 1.5], [1.5, 96, 1.5], 0.5, "black"), cap([-12, 106, -4], [10, 2, 5], seed=2, rim=1), cap([2, 106, -4], [10, 2, 5], seed=4, rim=1)]
    ops.append(group(tower, move=[15 * B, 0, 70]))
    for (bx, bz, ry, lines) in ((6 * B, 22, 4, ("QUARANTINE", "KEEP OUT")), (24 * B, 20, -8, ("ZONE SEALED", "NO ENTRY")), (38 * B, 24, 6, ("QUARANTINE", "KEEP OUT"))):
        sign = [box([0, 0, 0], [2, 30, 2], "steel"), box([42, 0, 0], [2, 30, 2], "steel"), box([-2, 14, -0.5], [48, 18, 1.5], "yellow"), box([-2, 14, -0.9], [48, 18, 0.5], "black", hollow=1.5, open="z"),
                # feet weighted with sandbags, a cross tie, snow on the top edge
                box([-3, 0, -3], [8, 1, 8], "steel"), box([39, 0, -3], [8, 1, 8], "steel"), box([-4, 1, -4], [9, 4, 6], "sand", round=1.5), box([39, 1, 0], [9, 4, 6], "sand", round=1.5),
                box([2, 6, 0.5], [40, 1, 1], "steel"), cap([-2, 32, -1], [48, 2, 2], seed=bx, rim=0)]
        for k, t in enumerate(lines):
            tw = text_width(t, 1)
            sign.append(text(t, [22 - tw // 2, 25 - k * 8, -1.3], "black", pixel=1, depth=0.8, mirror="x"))
        ops.append(group(sign, move=[bx, 0, bz], rotate=[0, ry, 0]))
    detail([ox, G, oz], ops, materials=M, name="checkpoint")
    call("set_blocks", {"blocks": [{"x": ox + 14, "y": G + 5, "z": oz + 3, "block": "minecraft:end_rod:2"}]})
    # the army truck, parked across the lane behind the barriers
    truck = [box([0, 8, 0], [34, 22, 34], "olive", round=2), box([-1.5, 8, 2], [2, 4, 30], "gray"), box([-0.8, 12, 3], [0.8, 3, 5], "lens"), box([-0.8, 12, 26], [0.8, 3, 5], "lens"),
             box([36, 8, 0], [84, 4, 34], "olive"), {"type": "cylinder", "base": [36, 12, 17], "axis": "x", "r": 19, "h": 84, "arc": [0, 180], "mat": "canvas", "hollow": 1.5},
             box([36, 12, 0], [84, 14, 1.5], "canvas"), box([36, 12, 32.5], [84, 14, 1.5], "canvas"),
             # cab: glass that reads as glass, door seams and handles, grille, mirrors, steps, wipers
             box([0, 18, 3], [1, 9, 28], "glassd"), box([1, 18, 1], [16, 9, 32], "black"), box([2, 18, 0], [14, 9, 1], "glassd"), box([2, 18, 33], [14, 9, 1], "glassd"),
             box([0, 18, 16], [1, 9, 2], "olive"), box([0, 12, 10], [1, 5, 14], "grille"), box([18, 9, 0], [1, 18, 1], "black", op="paint"), box([18, 9, 33], [1, 18, 1], "black", op="paint"),
             box([14, 15, 0], [2, 1, 1], "black", op="paint"), box([14, 15, 33], [2, 1, 1], "black", op="paint"), box([3, 5, -1], [10, 1, 3], "steel"), box([3, 5, 32], [10, 1, 3], "steel"),
             box([1, 22, -3], [1, 4, 2], "black"), box([1, 22, 35], [1, 4, 2], "black"), box([0, 18, 5], [1, 1, 9], "black"), box([0, 18, 20], [1, 1, 9], "black"),
             # chassis under the bed, tank, tail board, hoops showing through the canvas, a star on the doors
             box([30, 5, 6], [90, 3, 22], "black"), cyl([44, 6, 3], 3, 14, "olive", axis="x"), box([119, 12, 0], [1, 14, 34], "olive"),
             box([5, 11, 33], [5, 5, 1], "white", op="paint"), box([5, 11, 0], [5, 5, 1], "white", op="paint")]
    for hx in (40, 60, 80, 100, 116):
        truck.append({"type": "cylinder", "base": [hx, 12, 17], "axis": "x", "r": 19, "h": 1.5, "arc": [0, 180], "mat": "olive", "hollow": 1})
    for wx in (12, 62, 92):
        for wz, zr in ((-1, -1), (30, 34)):
            truck += [cyl([wx, 7, wz], 7, 5, "rubber", axis="z"),
                      cyl([wx, 7, zr], 4, 1, "olive", axis="z"), cyl([wx, 7, zr], 1.5, 1, "black", axis="z")]
    snowed = ground_snow(24, 88, 10, 5) + [group(truck, move=[14, 0, 20], rotate=[0, 8, 0], pivot=[60, 0, 17]),
              cap([14, 30, 18], [36, 4, 38], seed=6, rim=3, bare=0.3, yaw=8),
              expr([48, 46, 22], [88, 9, 30], "y < 5-0.03*(z-15)*(z-15)+2*floor(1.6*rand(x/9,z/7)) && rand(x/11+5,z/9) > 0.3", "snow", op="keep")]
    detail([24, G, 88], snowed, materials=M, name="army truck")


PARTS = {"surface": surface, "lamps": lamps, "cars": cars, "carts": carts, "fence": fence, "entry": entry, "checkpoint": checkpoint}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
