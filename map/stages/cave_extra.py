"""Stage 42: who went down before, and what leaks out of the laboratory. A trail of glow sticks through the whole cave,
a dead miner with his lamp in the first passage, a rift in the wall of the dark stretch that lights it, stones
hanging in the air of the antechamber, and ice that grows sideways towards the vault instead of down.

Everything is an edit of the dressed cave. Run after cave_dress.py: python3 cave_extra.py [part ...]
parts: sticks miner rift floaters ice (default: all)
"""
import math
import random
import sys

from cave import P
from cave_dress import CHAIN, M as CM, Zone, walk_y
from common import SEED, call
from kit import box, cyl, expr, group, line, path, sphere

M = CM            # Zone.build uses cave_dress.M: add to it
M.update({
    "stick": "chisel:antiblock:10", "stick_dead": "minecraft:concrete:5",
    "bone": "minecraft:bone_block", "helmet": "minecraft:concrete:4", "cloth": {"mix": [["minecraft:wool:12", 3], ["minecraft:wool:7", 1], ["none", 2]], "scale": 2},
    "plasma": {"select": "if(noise(y/6,z/6)>0.6,1,0)", "of": ["minecraft:concrete:0", "minecraft:concrete:3"]},
    "floater": {"mix": [["minecraft:stone", 4], ["minecraft:stone:5", 3], ["minecraft:cobblestone", 2], ["chisel:voidstone:0", 1]], "scale": 2, "smooth": 2},
    "iron_d": "chisel:iron:2",
})
VAULT = (22.0, 54.4, 25.0)       # what the anomaly pulls towards


def ray(a, b):
    """Point where the line from a to b meets the cave (bit exact), or None."""
    r = call("raycast", {"from": [float(v) for v in a], "to": [float(v) for v in b], "max_distance": math.dist(a, b) + 0.1})
    return r.get("hit_point") if r.get("hit") else None


def floor_at(x, z, above=None):
    y = (walk_y(x, z) if above is None else above) + 1.3
    hit = ray([x, y, z], [x, y - 5, z])
    return hit[1] if hit else None


def route(step):
    """Points along the main passage, one every step blocks, with the direction of travel."""
    pts = []
    carry = step * 0.6
    for a, b in zip(CHAIN, CHAIN[1:]):
        ax, _, az, _ = P[a]
        bx, _, bz, _ = P[b]
        ln = math.hypot(bx - ax, bz - az)
        d = carry
        while d < ln:
            t = d / ln
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t, (bx - ax) / ln, (bz - az) / ln))
            d += step
        carry = d - ln
    return pts


# ---------------------------------------------------------------- glow sticks
def sticks():
    rng = random.Random(SEED + 140)
    n = 0
    for (x, z, dx, dz) in route(5.2):
        side = rng.uniform(-1.0, 1.0)
        x, z = x - dz * side, z + dx * side
        fy = floor_at(x, z)
        if fy is None:
            continue
        zone = Zone([x - 1, fy - 0.5, z - 1], [x + 1, fy + 0.6, z + 1])
        a = rng.uniform(0, math.pi)
        dead = rng.random() < 0.22
        p = zone.b(x, fy, z)
        zone.add(line([p[0] - 2.6 * math.cos(a), p[1] + 0.6, p[2] - 2.6 * math.sin(a)], [p[0] + 2.6 * math.cos(a), p[1] + 0.9, p[2] + 2.6 * math.sin(a)], 0.75,
                      "stick_dead" if dead else "stick"))
        zone.build("glow stick")
        n += 1
    print("  %d glow sticks" % n)


# ---------------------------------------------------------------- the miner
def skeleton():
    """Sitting figure, back against x = 0, legs out along +x, 22 x 22 x 14 bits."""
    o = [line([2.5, 2.5, 0], [1.2, 14, 0], 0.8, "bone"), box([1, 1.5, -3], [3.5, 2.5, 6], "bone", round=1)]
    for y in (7, 9, 11, 13):                                        # ribs
        o.append({"type": "torus", "center": [2.6, y, 0], "axis": "y", "R": 3.0 - 0.2 * abs(y - 10), "r": 0.5, "mat": "bone", "arc": [20, 340]})
    o += [box([1.2, 6, -3.4], [3.6, 8.5, 6.8], "cloth", hollow=0.8), box([0.4, 13.6, -4.6], [2.4, 1.4, 9.2], "bone")]
    # skull under the helmet, jaw dropped
    o += [box([0.2, 15.6, -2.6], [5.2, 5, 5.2], "bone", round=1.4), box([4.6, 17.6, -1.9], [1, 1.5, 1.4], "black"), box([4.6, 17.6, 0.5], [1, 1.5, 1.4], "black"),
          box([1.6, 14.4, -2], [3.8, 1, 4], "bone"), {"type": "sphere", "center": [2.8, 20.2, 0], "radii": [3.9, 2.6, 3.9], "mat": "helmet", "clip": [-2, 20, -5, 8, 24, 5]},
          box([-0.6, 19.6, -4], [7.2, 0.8, 8], "helmet"), box([5.6, 20.4, -1], [1.6, 1.6, 2], "gray"), box([7.1, 20.6, -0.6], [0.5, 1.2, 1.2], "quartz")]
    for s in (-1, 1):                                               # legs, boots, arms
        o += [line([3, 2.4, 2.2 * s], [12, 2.6, 3.2 * s], 0.8, "bone"), line([12, 2.6, 3.2 * s], [20, 1.2, 3.8 * s], 0.7, "bone"),
              box([18.6, 0, 3.8 * s - 1.4], [4.6, 2.2, 2.8], "black"), box([18.6, 2.2, 3.8 * s - 1.4], [2.2, 2.4, 2.8], "black"),
              line([1.6, 13.6, 4.2 * s], [3.6, 7, 5.6 * s], 0.7, "bone"), line([3.6, 7, 5.6 * s], [8, 1.6, 5.2 * s], 0.6, "bone")]
    return o


def miner():
    # against the wall of the first passage, where the light of the shaft ends
    cx, cz = 4.6, -39.4
    ux, uz = 0.79, 0.61                      # towards the wall
    fy = floor_at(cx, cz)
    wall = ray([cx, fy + 0.7, cz], [cx + ux * 6, fy + 0.7, cz + uz * 6])
    if not wall:
        print("  miner: no wall found")
        return
    bx, bz = wall[0] - ux * 0.12, wall[2] - uz * 0.12
    fy = floor_at(bx - ux * 0.5, bz - uz * 0.5, above=fy) or fy
    zone = Zone([bx - 3, fy - 0.4, bz - 3], [bx + 3, fy + 2.4, bz + 3])
    ang = math.degrees(math.atan2(-uz, -ux))
    zone.at(skeleton(), bx, fy, bz, rotate=ang)
    # his pick against the wall, the lamp he put down
    px, pz = bx + uz * 0.75, bz - ux * 0.75
    p = zone.b(px, fy, pz)
    zone.add(line([p[0] - ux * 9, p[1], p[2] - uz * 9], [p[0] + ux * 1, p[1] + 22, p[2] + uz * 1], 0.8, "wood_d"),
             path([[p[0] - 5.5 * uz, p[1] + 19, p[2] + 5.5 * ux], [p[0] + ux * 1.4, p[1] + 22.6, p[2] + uz * 1.4], [p[0] + 5.5 * uz, p[1] + 19, p[2] - 5.5 * ux]], 0.9, "iron_d", smooth=True))
    lx, lz = bx - uz * 0.9 - ux * 0.8, bz + ux * 0.9 - uz * 0.8
    ly = floor_at(lx, lz, above=fy) or fy
    q = zone.b(lx, ly, lz)
    zone.add(group([box([-2.5, 0, -2.5], [5, 1, 5], "rust"), box([-2, 1, -2], [4, 5, 4], "tint"), box([-2.5, 1, -2.5], [5, 5, 5], "rust", hollow=0.6, open="y"),
                    box([-2.5, 6, -2.5], [5, 1, 5], "rust"), {"type": "torus", "center": [0, 8.2, 0], "axis": "x", "R": 2.2, "r": 0.45, "mat": "rust"}],
                   move=q, rotate=[0, 20, 82], pivot=[0, 0, 0]))
    zone.build("miner")
    # the people who found him left a light standing: a real one (end rod), on the flattest free spot near by
    rng = random.Random(SEED + 144)
    best = None
    for k in range(14):
        ex = bx - ux * rng.uniform(1.0, 1.9) + uz * rng.uniform(-1.8, 1.8)
        ez = bz - uz * rng.uniform(1.0, 1.9) - ux * rng.uniform(-1.8, 1.8)
        ey = floor_at(ex, ez, above=fy)
        if ey is None:
            continue
        cell = [int(math.floor(ex)), int(math.ceil(ey - 0.02)), int(math.floor(ez))]
        gap = cell[1] - ey
        if call("inspect_pos", {"pos": cell}).get("block") == "minecraft:air" and (best is None or gap < best[0]):
            best = (gap, cell)
    if best:
        call("set_blocks", {"blocks": [{"x": best[1][0], "y": best[1][1], "z": best[1][2], "block": "minecraft:end_rod:1"}]})
    print("  miner at %.1f %.1f %.1f, light %s" % (bx, fy, bz, best))


# ---------------------------------------------------------------- the rift
def rift():
    sx, sy0, sz = -12.0, None, -20.0                 # in the long dark stretch between the gallery and the timbers
    ux, uz = -0.92, -0.39                            # towards the west wall
    fy = floor_at(sx, sz)
    wall = ray([sx, fy + 1.5, sz], [sx + ux * 8, fy + 1.5, sz + uz * 8])
    if not wall:
        print("  rift: no wall found")
        return
    wx, wz = wall[0], wall[2]
    floor_w = floor_at(wx + 0.9, wz + 0.3, above=fy) or fy
    yc = (floor_w + 1.55) * 16
    zc = wz * 16
    xf = wx * 16                                     # wall face, world bits
    xb = xf - 13                                     # back of the slit
    zone = Zone([wx - 2.6, floor_w - 0.6, wz - 2.8], [wx + 2.2, floor_w + 3.4, wz + 2.8])
    lo, hi = zone.lo, zone.hi
    Zc = "(%g+3.5*sin((Y-%g)/6)+3*(noise(Y/5,7)-0.5))" % (zc, yc)
    W = "(3.6*(1-pow(abs(Y-%g)/21,1.6)))" % yc
    d = "len(Y-%g,Z-%g)" % (yc, zc)
    zone.wexpr(lo, hi, "%s < 40 && X < %g && noise(X/3,Y/3,Z/3) > 0.42+0.011*%s" % (d, xf + 8, d), "frost", op="paint")
    zone.wexpr(lo, hi, "abs(Z-%s) < %s+2.4 && X > %g" % (Zc, W, xb - 3), "void", op="paint")
    zone.wexpr(lo, hi, "abs(Z-%s) < %s && X > %g" % (Zc, W, xb), "none", op="cut")
    # the light itself fills the slit almost to the face of the wall, so it shows from every angle
    zone.wexpr(lo, hi, "abs(Z-%s) < %s+0.6 && X > %g && X <= %g" % (Zc, W, xb - 2, xf - 2.5), "plasma", op="add")
    rng = random.Random(SEED + 141)
    for _ in range(26):                              # motes in front of it, needles of ice round it
        y, z = yc + rng.uniform(-24, 24), zc + rng.uniform(-9, 9)
        p = zone.b(0, 0, 0)
        zone.add(sphere([xf + rng.uniform(1, 16) - lo[0] * 16, y - lo[1] * 16, z - lo[2] * 16], rng.choice((0.6, 0.6, 0.9)),
                        rng.choice(("void_glow", "chisel:antiblock:13", "minecraft:concrete:0", "minecraft:concrete:3"))))
    for _ in range(34):
        y, z = yc + rng.uniform(-30, 30), zc + rng.uniform(-22, 22)
        if abs(z - zc) < 5 and abs(y - yc) < 20:
            continue
        hit = ray([wx + 1.2, y / 16.0, z / 16.0], [wx - 2, y / 16.0, z / 16.0])
        if not hit:
            continue
        b0 = zone.b(hit[0], hit[1], hit[2])
        ln = rng.uniform(4, 13)
        zone.add(line(b0, [b0[0] + ln, b0[1] + rng.uniform(-2, 2), b0[2] + (z - zc) * 0.12 * ln / 6.0], 1.1, "icicle", r2=0.4))
    zone.wexpr([wx - 0.5, floor_w - 0.3, wz - 2.5], [wx + 2.2, floor_w + 0.8, wz + 2.5],
               "Y < %g+8*exp(-len(X-%g,Z-%g)/9)+2*noise(X/4,Z/4)-1.5" % (floor_w * 16, xf + 4, zc), "snow", op="keep")
    zone.build("rift")
    # lanterns behind the back of the slit
    lx = int(math.floor((xb - 3) / 16.0)) - 1
    lights = [{"x": lx, "y": int(math.floor(yc / 16.0)) + dy, "z": int(math.floor(wz)), "block": "minecraft:sea_lantern"} for dy in (-1, 0, 1)]
    call("set_blocks", {"blocks": lights})
    print("  rift in the wall at %.1f %.1f %.1f, lanterns at x=%d" % (wx, yc / 16.0, wz, lx))


# ---------------------------------------------------------------- stones in the air
def lump(r, rng):
    c = r + 2
    o = [expr([-c, -c, -c], [2 * c, 2 * c, 2 * c], "len(x-%g,y-%g,z-%g) < %g*(0.62+0.62*noise((x+%d)/3.3,y/3.3,z/3.3))" % (c, c, c, r, rng.randint(0, 999)), "floater")]
    if rng.random() < 0.4:
        o.append(sphere([rng.uniform(-1, 1), -r * 0.8, rng.uniform(-1, 1)], r * 0.36, "void_glow"))   # a lit core showing underneath
    return o


def floaters():
    rng = random.Random(SEED + 142)
    hx, hy, hz, hr = P["H"]
    gx, gy, gz, gr = P["Gp"]
    zone = Zone([12, 52.5, 11], [28.5, 61, 25])
    base = floor_at(hx, hz) or 53.3
    n = 0
    for i in range(22):
        a, rad = rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 4.3)
        x, z = hx + math.cos(a) * rad, hz + math.sin(a) * rad * 0.8 - 0.6
        r = rng.choice((3, 4, 4, 5, 6, 7, 9, 11))
        y = base + rng.uniform(2.1, 5.2) if rad < 3 else base + rng.uniform(0.8, 4.5)
        y = min(y, hy + math.sqrt(max(0.5, hr * hr - rad * rad)) - r / 16.0 - 0.5)
        if y - r / 16.0 < base + (1.95 if rad < 3 else 0.5):
            continue
        zone.at(lump(r, rng), x, y, z, rotate=rng.uniform(0, 90), op="keep")
        for k in range(rng.randint(2, 5)):                          # chips that follow each stone
            zone.at([sphere([0, 0, 0], rng.choice((0.7, 1.0, 1.4)), "floater")], x + rng.uniform(-0.9, 0.9), y + rng.uniform(-0.8, 0.5), z + rng.uniform(-0.9, 0.9), op="keep")
        n += 1
    # a string of pebbles rising along the last passage, as if poured upwards
    for i in range(26):
        t = i / 25.0
        x, z = gx + (hx - gx) * t + rng.uniform(-1.2, 1.2), gz + (hz - gz) * t + rng.uniform(-1.0, 1.0)
        y = (floor_at(x, z) or base) + 0.25 + 2.2 * t * t + rng.uniform(0, 0.5)
        zone.at([sphere([0, 0, 0], rng.choice((0.8, 1.0, 1.3, 1.8, 2.4)), "floater")], x, y, z, op="keep")
    zone.build("floating stones")
    print("  %d stones in the air" % n)


# ---------------------------------------------------------------- ice that grows sideways
def ice():
    rng = random.Random(SEED + 143)
    zone = Zone([-3, 52, -1], [28, 62.5, 25])
    n = 0
    for _ in range(140):
        a, b = rng.choice((("F", "Gp"), ("Gp", "H"), ("F", "F"), ("H", "H")))
        t = rng.random()
        sx, sy, sz = [P[a][i] + (P[b][i] - P[a][i]) * t for i in range(3)]
        el, az = rng.uniform(0.1, 1.45), rng.uniform(0, 2 * math.pi)
        dx, dy, dz = math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az)
        hit = ray([sx, sy, sz], [sx + dx * 9, sy + dy * 9, sz + dz * 9])
        if not hit:
            continue
        v = [VAULT[i] - hit[i] for i in range(3)]
        dist = math.sqrt(sum(c * c for c in v))
        if dist < 2.5:
            continue
        ln = rng.uniform(5, 15) * min(1.6, 0.7 + 6.0 / dist)        # longer the closer to the vault
        u = [c / dist for c in v]
        b0 = zone.b(*hit)
        zone.add(line(b0, [b0[0] + u[0] * ln, b0[1] + u[1] * ln - 0.06 * ln, b0[2] + u[2] * ln], 1.2 if ln > 9 else 0.9, "icicle", r2=0.4))
        n += 1
    zone.build("sideways ice")
    print("  %d needles of ice pointing at the vault" % n)


PARTS = {"sticks": sticks, "miner": miner, "rift": rift, "floaters": floaters, "ice": ice}

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(PARTS)):
        print(name, flush=True)
        PARTS[name]()
