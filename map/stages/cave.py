"""Stage 40: the shaft under the store and the cave down to the laboratory door.

The cave is a chain of capsules (spine points with radii) with noise on the walls. Blocks well inside become air, blocks
near the surface are carved at bit resolution and painted with rock strata. cave_dress.py adds everything that stands in it.
Run: python3 cave.py
"""
import math
import sys

from common import G, Vox, call, detail, fill

# name: (x, y, z, radius) in blocks. Floors lie radius / FLAT below the spine.
P = {
    "top": (9.0, 101.0, -45.0, 2.05),
    "neck": (9.0, 66.0, -45.0, 2.05),
    "A": (9.0, 62.5, -45.0, 4.2),        # drop chamber under the shaft
    "B": (2.0, 61.0, -36.0, 2.8),
    "C": (-9.0, 59.5, -27.0, 6.5),       # ice gallery
    "C2": (-16.0, 61.5, -32.0, 3.0),     # side pocket with the frozen fall
    "D": (-15.0, 57.5, -13.0, 3.2),
    "E": (-7.0, 56.5, -2.0, 2.4),        # squeeze under the road
    "F": (5.0, 56.5, 7.0, 6.8),          # crystal grotto with the crack
    "Gp": (15.0, 54.8, 15.0, 3.0),
    "H": (22.0, 55.0, 20.5, 5.0),        # antechamber of the laboratory
    "ledge": (5.6, 82.6, -45.0, 2.0),    # pocket half way down the shaft
    "K1": (8.5, 50.0, 2.5, 1.5),         # crack across the grotto floor
    "K2": (1.5, 50.0, 11.5, 1.5),
}
FLAT = 1.7
# (from, to, scale below the spine, scale above it)
SEGS = [
    ("top", "neck", 1.0, 1.0), ("A", "A", FLAT, 1.0), ("A", "B", FLAT, 1.0), ("B", "C", FLAT, 1.0), ("C", "C2", FLAT, 1.0), ("C", "D", FLAT, 1.0),
    ("D", "E", FLAT, 1.0), ("E", "F", FLAT, 1.0), ("F", "Gp", FLAT, 1.0), ("Gp", "H", FLAT, 1.0), ("ledge", "ledge", 1.5, 1.0), ("K1", "K2", 0.26, 0.26),
]
NOISE_AMP = 0.69                 # blocks, half range of the wall noise
MARGIN = 1.1 + NOISE_AMP
ROUGH = "(14*noise(X/80,Y/80,Z/80)+6*noise(X/24,Y/24,Z/24)+2*noise(X/7,Y/7,Z/7)-11)"
LADDER = (8, -47)                # ladder column in the shaft, hangs on the block north of it
LADDER_Y = (60, 98)
LAB_Y = 52                       # feet level of the laboratory floor

STRATA = {"select": "if(abs(noise(X/26,Y/26,Z/26)-0.5)<0.013*smoothstep(-160,330,Z),6,floor(5.99*noise((Y+0.3*X+12*noise(X/50,Z/50))/11,7.5)))"
          .replace("X", "(x+wx)").replace("Y", "(y+wy)").replace("Z", "(z+wz)"),
          "of": ["chisel:basalt:7", "minecraft:stone:5", "minecraft:stone", "minecraft:stone", "minecraft:cobblestone", "minecraft:stone:5", "chisel:voidstone:0"]}


def floor_y(name):
    x, y, z, r = P[name]
    return y - r / FLAT


def seg_d(p, s):
    a, b, kd, ku = P[s[0]], P[s[1]], s[2], s[3]
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    l2 = dx * dx + dy * dy + dz * dz
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy + (p[2] - a[2]) * dz) / l2))
    px, py, pz = p[0] - a[0] - t * dx, p[1] - a[1] - t * dy, p[2] - a[2] - t * dz
    py *= kd if py < 0 else ku
    return math.sqrt(px * px + py * py + pz * pz) - (a[3] + (b[3] - a[3]) * t)


def sdf(p, segs=None):
    """Distance to the cave wall in blocks, negative inside (without the wall noise)."""
    return min(seg_d(p, s) for s in (segs or SEGS))


def seg_expr(s):
    """The same distance as an expression of world bit coordinates X, Y, Z."""
    a, b, kd, ku = P[s[0]], P[s[1]], s[2], s[3]
    ax, ay, az, ra = [v * 16 for v in a]
    bx, by, bz, rb = [v * 16 for v in b]
    dx, dy, dz = bx - ax, by - ay, bz - az
    l2 = dx * dx + dy * dy + dz * dz
    if l2 == 0:
        py = "(Y-%g)" % ay
        return "len(X-%g,%s*if(%s<0,%g,%g),Z-%g)-%g" % (ax, py, py, kd, ku, az, ra)
    t = "clamp(((X-%g)*%g+(Y-%g)*%g+(Z-%g)*%g)/%g,0,1)" % (ax, dx, ay, dy, az, dz, l2)
    py = "(Y-%g-%s*%g)" % (ay, t, dy)
    return "len(X-%g-%s*%g,%s*if(%s<0,%g,%g),Z-%g-%s*%g)-(%g+%g*%s)" % (ax, t, dx, py, py, kd, ku, az, t, dz, ra, rb - ra, t)


def bounds(segs):
    lo, hi = [1e9] * 3, [-1e9] * 3
    for s in segs:
        for n in s[:2]:
            x, y, z, r = P[n]
            ext = (r + MARGIN + 1, r / min(s[2], s[3]) + MARGIN + 1, r + MARGIN + 1)
            for i, v in enumerate((x, y, z)):
                lo[i] = min(lo[i], v - ext[i])
                hi[i] = max(hi[i], v + ext[i])
    return [int(math.floor(v)) for v in lo], [int(math.ceil(v)) for v in hi]


def protected(x, y, z):
    if y >= G - 1:                                   # never touch the store floor
        return True
    if (x, z) == (LADDER[0], LADDER[1] - 1) and LADDER_Y[0] - 1 <= y <= LADDER_Y[1]:   # wall the ladder hangs on
        return True
    return False


def classify(segs=None):
    """Returns (air blocks, boundary blocks -> (nearby segment indexes, paint flag))."""
    segs = segs or SEGS
    lo, hi = bounds(segs)
    air, edge = [], {}
    for x in range(lo[0], hi[0] + 1):
        for y in range(max(2, lo[1]), min(G - 2, hi[1]) + 1):
            for z in range(lo[2], hi[2] + 1):
                c = (x + 0.5, y + 0.5, z + 0.5)
                ds = [seg_d(c, s) for s in segs]
                d = min(ds)
                if d > MARGIN or protected(x, y, z):
                    continue
                if d < -MARGIN:
                    air.append((x, y, z))
                else:
                    near = tuple(i for i, v in enumerate(ds) if v < MARGIN + 0.2)
                    edge[(x, y, z)] = (near, d < 0.9)
    return air, edge


def carve(segs=None, ladder=True, name="cave"):
    segs = segs or SEGS
    air, edge = classify(segs)
    print("cave: %d air blocks, %d edge blocks" % (len(air), len(edge)), flush=True)
    v = Vox()
    for (x, y, z) in air:
        v.set(x, y, z, "minecraft:air")
    v.flush("cave air")
    # runs of edge blocks along x with the same segment set, grouped into 16 block tiles
    tiles = {}
    for (x, y, z) in sorted(edge, key=lambda k: (k[1], k[2], k[0])):
        near, paint = edge[(x, y, z)]
        key = (x // 16, y // 16, z // 16)
        runs = tiles.setdefault(key, [])
        if runs and runs[-1][1] == y and runs[-1][2] == z and runs[-1][0] + runs[-1][3] == x and runs[-1][4] == near and runs[-1][5] == paint:
            runs[-1][3] += 1
        else:
            runs.append([x, y, z, 1, near, paint])
    done = 0
    for (tx, ty, tz), runs in sorted(tiles.items()):
        ox, oy, oz = tx * 16, ty * 16, tz * 16
        ops = []
        for (x, y, z, n, near, paint) in runs:
            at = [(x - ox) * 16, (y - oy) * 16, (z - oz) * 16]
            size = [n * 16, 16, 16]
            d = ",".join(seg_expr(segs[i]) for i in near)
            inside = ("min(%s)<%s" % (d, ROUGH)) if len(near) > 1 else ("%s<%s" % (d, ROUGH))
            inside = inside.replace("X", "(x+%d)" % (x * 16)).replace("Y", "(y+%d)" % (y * 16)).replace("Z", "(z+%d)" % (z * 16))
            ops.append({"type": "expr", "op": "cut", "at": at, "size": size, "inside": inside})
            if paint:
                ops.append({"type": "box", "op": "paint", "only": "minecraft:stone:0", "at": at, "size": size, "mat": "strata"})
        detail([ox, oy, oz], ops, materials={"strata": STRATA}, vars={"wx": ox * 16, "wy": oy * 16, "wz": oz * 16}, edit=True, name="cave %d %d %d" % (tx, ty, tz), quiet=True)
        done += 1
        if done % 8 == 0:
            print("  cave tiles %d / %d" % (done, len(tiles)), flush=True)
    if not ladder:
        return
    # the ladder down the shaft (real ladder blocks, so the descent can be walked)
    lad = [{"x": LADDER[0], "y": y, "z": LADDER[1], "block": "minecraft:ladder:3"} for y in range(LADDER_Y[0], LADDER_Y[1] + 1)]
    call("set_blocks", {"blocks": lad})
    print("cave carved")


if __name__ == "__main__":
    carve()
