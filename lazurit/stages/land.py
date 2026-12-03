#!/usr/bin/env python3
"""The landscape: relief, the mound behind the hangar, the forest, the road bed, the undergrowth. Normal blocks.

usage: land.py [terrain] [yard] [forest] [flora]      (no argument: all four, in that order)
terrain lays every column outside the fence again and clears 45 blocks above it, the forest included: follow it
with forest and flora, and with the stages that dress the road. yard lays the ground inside the fence and flattens
what lies on it. forest stamps its trees; flora only plants on bare ground.
"""
import math
import sys

from lz import CENTER, FENCE, G, HANGAR, LAND, ROAD, Vox, call, clear, fbm, rect_dist, rng, rnd, smooth, stand, vnoise

TOP = G - 1
LOG = "minecraft:log:1"
LOG_X, LOG_Z = "minecraft:log:5", "minecraft:log:9"
DARK = "minecraft:log2:1"
LEAF = "minecraft:leaves:5"         # spruce, never decays
NEEDLE = "minecraft:leaves:4"       # oak leaves that never decay: the biome tints them olive, the pines' crowns
YARD = (FENCE[0] + 1, FENCE[1] + 1, FENCE[2] - 1, FENCE[3] - 1)


def _road_points():
    pts = []
    for (ax, az), (bx, bz) in zip(ROAD, ROAD[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az)))
        for i in range(n):
            pts.append((ax + (bx - ax) * i / n, az + (bz - az) * i / n))
    pts.append(ROAD[-1])
    # round the corners of the polyline
    for _ in range(6):
        pts = [pts[0]] + [((pts[i - 1][0] + pts[i][0] * 2 + pts[i + 1][0]) / 4, (pts[i - 1][1] + pts[i][1] * 2 + pts[i + 1][1]) / 4)
                          for i in range(1, len(pts) - 1)] + [pts[-1]]
    return pts


_ROAD = _road_points()


def road_dist(x, z):
    """Distance from the centre of a block to the centre line of the road."""
    if abs(x - 200) + abs(z - 330) > 260:
        return 99.0
    px, pz = x + 0.5, z + 0.5
    return min(math.hypot(px - a, pz - b) for a, b in _ROAD)


def flat_dist(x, z):
    """0 on ground that is kept level (the compound, the road), growing with the distance from it."""
    return min(rect_dist(x, z, (FENCE[0] - 1, FENCE[1] + 1, FENCE[2] + 1, FENCE[3] + 1)), max(0.0, road_dist(x, z) - 4.5))


def mound(x, z):
    """The wooded hillock over the stair core, held by the hangar's back wall and its wing walls."""
    if z > 226 or (z == 226 and 244 <= x <= 275):
        return 0.0
    r = math.hypot((x - 259.5) / 30.0, (z - 213.0) / 19.0)
    return (8.2 + vnoise(x / 6.0, z / 6.0, 77) * 0.9) * smooth(1.0, 0.45, r)


def height(x, z):
    """y of the top ground block."""
    t = smooth(0.5, 15, flat_dist(x, z))
    n = fbm(x / 43.0, z / 43.0, 3, seed=5) * 3.4 + vnoise(x / 9.0, z / 9.0, seed=9) * 0.75
    d = math.hypot(x - CENTER[0], z - CENTER[1])
    rim = 15 * smooth(104, 150, d) * (0.75 + 0.25 * vnoise(x / 23.0, z / 23.0, 31))
    return int(round(TOP + n * t + mound(x, z) + rim * smooth(4, 30, flat_dist(x, z))))


def ground(x, z):
    """Top block of the forest floor."""
    p = fbm(x / 13.0, z / 13.0, 2, seed=21)
    q = rnd(x, z, 3)
    if p > 0.34:
        return "minecraft:dirt:2" if q < 0.85 else "minecraft:dirt:1"       # podzol under the dense stands
    if p < -0.42 and q < 0.6:
        return "minecraft:dirt:1"
    if q > 0.985:
        return "minecraft:mossy_cobblestone"
    return "minecraft:grass"


def yard_ground(x, z):
    """Inside the fence: trodden earth and gravel that the grass is taking back."""
    p = fbm(x / 7.0, z / 7.0, 2, seed=58)
    q = rnd(x, z, 8)
    if p > 0.25:
        return "minecraft:grass"
    if p < -0.3:
        return "minecraft:gravel" if q < 0.6 else "minecraft:dirt:1"
    return "minecraft:dirt:1" if q < 0.55 else "minecraft:grass"


def road_block(x, z, d):
    """Old asphalt, one dark surface: only its edges crumble and a few pot-holes go down to the gravel. The cracks,
    patches and weeds are drawn on it in bits by roads.py."""
    q = rnd(x, z, 12)
    if d > 3.3 and q < 0.3:
        return "minecraft:gravel" if q < 0.14 else "minecraft:dirt:1" if q < 0.24 else "minecraft:grass"
    if fbm(x / 4.0, z / 4.0, 2, seed=91) > 0.6:
        return "minecraft:gravel"
    return "chisel:basalt:7"


def road():
    """Lays the road surface again, outside and inside the fence, and takes the plants off it."""
    v = Vox()
    for x in range(LAND[0], LAND[2] + 1):
        for z in range(LAND[1], LAND[3] + 1):
            d = road_dist(x, z)
            if d > 4.0 or in_rect(x, z, APRON) or (in_rect(x, z, FENCE) and z <= APRON[3]):
                continue
            h = height(x, z)
            v.set(x, h, z, road_block(x, z, d))
            v.set(x, h + 1, z, "minecraft:air")
            v.set(x, h + 2, z, "minecraft:air")
    v.flush("road", follow=True)
    stand()


def in_rect(x, z, r, pad=0):
    return r[0] - pad <= x <= r[2] + pad and r[1] - pad <= z <= r[3] + pad


APRON = (250, 256, 269, 262)        # concrete slabs in front of the hangar door


def apron_block(x, z):
    """Road slabs, 5 x 3, with grass and earth in the joints and a few slabs crazed."""
    q = rnd(x, z, 17)
    if (x - 250) % 5 == 4 or z == 259:
        return "minecraft:grass" if q < 0.45 else "minecraft:dirt:1" if q < 0.8 else "minecraft:gravel"
    slab = rnd((x - 250) // 5, 0 if z < 259 else 1, 18)
    return "chisel:concrete_lightgray:0" if slab < 0.3 else "minecraft:concrete:8" if slab < 0.75 else "chisel:concrete_lightgray:7"


def top_block(x, z):
    """The top ground block of a column, inside or outside the fence."""
    d = road_dist(x, z)
    if in_rect(x, z, FENCE):
        if in_rect(x, z, APRON):
            return apron_block(x, z)
        if d <= 4.0 and z > APRON[3]:
            return road_block(x, z, d)
        return yard_ground(x, z)
    if d <= 4.0:
        return road_block(x, z, d)
    if d <= 5.6:
        return "minecraft:gravel" if rnd(x, z, 14) < 0.4 else "minecraft:dirt:1" if rnd(x, z, 15) < 0.5 else "minecraft:grass"
    return ground(x, z)


def column(v, x, z, top):
    h = height(x, z)
    for y in range(min(h, TOP) - 3, h + 1):
        v.set(x, y, z, top if y == h else "minecraft:dirt")


def terrain():
    """Everything outside the fence. It first empties the landscape from y=58 to y=112, the forest included."""
    for a, b in (((LAND[0], LAND[1]), (LAND[2], FENCE[1] - 1)), ((LAND[0], FENCE[3] + 1), (LAND[2], LAND[3])),
                 ((LAND[0], FENCE[1]), (FENCE[0] - 1, FENCE[3])), ((FENCE[2] + 1, FENCE[1]), (LAND[2], FENCE[3]))):
        stand((a[0] + b[0]) // 2, 120, (a[1] + b[1]) // 2)
        clear((a[0], 58, a[1]), (b[0], 112, b[1]))
    v = Vox()
    for x in range(LAND[0], LAND[2] + 1):
        for z in range(LAND[1], LAND[3] + 1):
            if not in_rect(x, z, FENCE):
                column(v, x, z, top_block(x, z))
    v.flush("terrain", follow=True)
    stand()


def yard():
    """The ground inside the fence, the fence line included. It flattens whatever lies on it: run it before the
    stages of the surface, never after."""
    stand()
    clear((FENCE[0], G, FENCE[1]), (FENCE[2], G + 3, FENCE[3]))
    v = Vox()
    for x in range(FENCE[0], FENCE[2] + 1):
        for z in range(FENCE[1], FENCE[3] + 1):
            column(v, x, z, top_block(x, z))
    v.flush("yard")


# What relay() takes off the ground before it lays it again: plants, puddles and bit models.
LOOSE = ["minecraft:tallgrass", "minecraft:double_plant", "minecraft:deadbush", "minecraft:brown_mushroom", "minecraft:red_mushroom",
         "minecraft:carpet", "minecraft:waterlily", "minecraft:water", "minecraft:flowing_water", "chiselsandbits:*"]


def protected(x, z):
    """Columns that hold the hangar, its back wall or the wing walls: the ground under them is never laid again."""
    return in_rect(x, z, (250, 225, 269, 255)) or (z == 226 and 244 <= x <= 275)


def relay(x1, z1, x2, z2, plants=True):
    """Puts a box of the surface back as land.py made it, for a zone script that builds again from nothing: the top
    ground block and the three below it, and (plants=True) what grows there. Before that it removes plants, water
    and bit models from the ground level up to two blocks above it. Trees, stones and anything built of whole
    blocks stay: clear those yourself. The box must not touch the hangar."""
    cols = [(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
    if any(protected(x, z) for x, z in cols):
        raise ValueError("relay: the box %s touches the hangar or its walls" % ((x1, z1, x2, z2),))
    hs = {c: height(*c) for c in cols}
    lo, hi = min(hs.values()), max(hs.values())
    call("replace_blocks", {"from": [x1, lo, z1], "to": [x2, hi + 2, z2], "map": {b: "minecraft:air" for b in LOOSE}})
    r = call("heightmap", {"from": [x1, z1], "to": [x2, z2]})           # what still stands on the ground: trunks, stones
    free = {(x1 + dx, z1 + dz) for dz, row in enumerate(r["rows"]) for dx, y in enumerate(row.split()) if int(y) <= hs[(x1 + dx, z1 + dz)]}
    v = Vox()
    for (x, z), h in hs.items():
        top = top_block(x, z)
        column(v, x, z, top)
        if plants and (x, z) in free:
            plant(v, x, h, z, top)
    v.flush("relay %d,%d..%d,%d" % (x1, z1, x2, z2))


# ---------------------------------------------------------------- trees
def disc(v, cx, y, cz, r, rg, block=LEAF, ragged=0.25):
    ri = int(math.ceil(r))
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            d = math.hypot(dx, dz)
            if (dx or dz) and (d <= r - ragged or (d <= r + 0.3 and rg.random() > 0.45)):
                v.keep(cx + dx, y, cz + dz, block)


def spruce(v, x, y, z, h, rg):
    bare = max(2, min(6, h // 5 + rg.randint(0, 2)))
    rmax = 1.5 + h / 5.5 + rg.random() * 0.7
    top = y + h
    for i in range(h):
        v.set(x, y + i, z, LOG)
    v.set(x, top, z, LEAF)
    v.set(x, top + 1, z, LEAF)
    span, k = float(h - bare), rg.randint(0, 2)
    for yy in range(top, y + bare - 1, -1):
        t = (top - yy + 1) / span
        r = min(0.7 + rmax * t + (0.75, -0.55, 0.1)[(top - yy + k) % 3], rmax + 0.8)
        disc(v, x, yy, z, r, rg)
    for _ in range(rg.randint(0, 2)):          # dead lower branches
        yy = y + rg.randint(1, max(1, bare - 1))
        dx, dz = rg.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        v.keep(x + dx, yy, z + dz, LOG_X if dx else LOG_Z)
    if h >= 15:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if rg.random() < 0.45:
                v.keep(x + dx, y, z + dz, LOG)


def pine(v, x, y, z, h, rg):
    """A tall bare trunk with a flat crown near the top."""
    lean = rg.choice(((0, 0), (0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    bend = rg.randint(h // 2, h - 4)
    px, pz = x, z
    for i in range(h):
        if i == bend:
            px, pz = x + lean[0], z + lean[1]
        v.set(px, y + i, pz, LOG)
    crown = rg.randint(3, 5)
    for i in range(crown):
        r = (1.3, 2.6, 3.3, 2.7, 1.9)[i] + rg.random() * 0.6
        disc(v, px, y + h - i, pz, r, rg, block=NEEDLE, ragged=0.5)
    v.set(px, y + h + 1, pz, NEEDLE)
    for _ in range(rg.randint(1, 3)):          # stubs of broken branches
        yy = y + rg.randint(h // 3, h - crown - 1)
        dx, dz = rg.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        v.keep(x + dx, yy, z + dz, LOG_X if dx else LOG_Z)


def dead(v, x, y, z, h, rg):
    for i in range(h):
        v.set(x, y + i, z, DARK)
    for _ in range(rg.randint(2, 4)):
        yy = y + rg.randint(h // 2, h - 1)
        dx, dz = rg.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        for i in range(1, rg.randint(1, 3) + 1):
            v.keep(x + dx * i, yy + (i // 2), z + dz * i, "minecraft:log2:5" if dx else "minecraft:log2:9")


def young(v, x, y, z, rg):
    h = rg.randint(2, 4)
    for i in range(h):
        v.set(x, y + i, z, LOG if i < h - 1 else LEAF)
        if 0 < i < h - 1 or h == 2:
            disc(v, x, y + i, z, 1.0 if i > 1 else 1.5, rg, ragged=0.4)


def fallen(v, x, y, z, rg):
    n, along_x = rg.randint(4, 8), rg.random() < 0.5
    for i in range(n):
        px, pz = (x + i, z) if along_x else (x, z + i)
        if height(px, pz) + 1 == y:
            v.keep(px, y, pz, LOG_X if along_x else LOG_Z)
            if rg.random() < 0.3:
                v.keep(px, y + 1, pz, "minecraft:brown_mushroom" if rg.random() < 0.6 else "minecraft:carpet:13")
    v.keep(x - (1 if along_x else 0), y, z - (0 if along_x else 1), DARK)    # the stump


def boulder(v, x, y, z, rg):
    r = 1.1 + rg.random() * 1.5
    ri = int(r) + 1
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            for dy in range(-1, ri + 1):
                if math.sqrt(dx * dx + (dy * 1.4) ** 2 + dz * dz) <= r + (rnd(x + dx * 7 + dy * 13, z + dz * 5, 44) - 0.5) * 0.9:
                    v.set(x + dx, y + dy, z + dz, rg.choice(("minecraft:stone", "minecraft:mossy_cobblestone", "minecraft:cobblestone", "minecraft:stone:5",
                                                              "minecraft:mossy_cobblestone")))


def blocked(x, z):
    """No tree may stand here."""
    if in_rect(x, z, FENCE, 2) or in_rect(x, z, HANGAR, 2):
        return True
    return road_dist(x, z) < 6.0 or not in_rect(x, z, LAND, -3)


def scatter(v):
    rg = rng("forest")
    taken = {}
    n = 0
    for _ in range(26000):
        x, z = rg.randint(LAND[0] + 3, LAND[2] - 3), rg.randint(LAND[1] + 3, LAND[3] - 3)
        kind = rg.random()
        hh = rg.random()
        if blocked(x, z):
            continue
        dense = fbm(x / 29.0, z / 29.0, 2, seed=63)
        gap = 3 if dense > 0.1 else 4 if dense > -0.35 else 6          # stands and thin places
        if any((x + dx, z + dz) in taken for dx in range(-gap, gap + 1) for dz in range(-gap, gap + 1) if dx * dx + dz * dz < gap * gap):
            continue
        taken[(x, z)] = 1
        y = height(x, z) + 1
        near = rect_dist(x, z, FENCE)
        if kind < 0.60:
            spruce(v, x, y, z, 8 + int(hh * 15) - (3 if near < 7 else 0), rg)
        elif kind < 0.80:
            pine(v, x, y, z, 14 + int(hh * 11), rg)
        elif kind < 0.86:
            dead(v, x, y, z, 5 + int(hh * 9), rg)
        elif kind < 0.95:
            young(v, x, y, z, rg)
        elif kind < 0.98:
            fallen(v, x, y, z, rg)
        else:
            boulder(v, x, y, z, rg)
        n += 1
    return n


def forest():
    """Trees are stamped: a crown that reaches over the fence replaces what stands there. Plant before building."""
    v = Vox()
    n = scatter(v)
    print("  %d trees and stones, %d blocks" % (n, len(v.cells)), flush=True)
    v.flush("forest", follow=True)
    stand()


def surface():
    """(x, z) -> (y, id) of the top block of every column of the landscape; trunks count, leaves do not."""
    hm = {}
    for x0 in range(LAND[0], LAND[2] + 1, 96):
        for z0 in range(LAND[1], LAND[3] + 1, 96):
            x1, z1 = min(x0 + 95, LAND[2]), min(z0 + 95, LAND[3])
            stand(min(336, max(176, (x0 + x1) // 2)), 120, min(336, max(176, (z0 + z1) // 2)))
            r = call("heightmap", {"from": [x0, z0], "to": [x1, z1], "with_blocks": True})
            pal = r["top_block_palette"]
            for dz, (row, tops) in enumerate(zip(r["rows"], r["top_blocks"])):
                for dx, y in enumerate(row.split()):
                    hm[(x0 + dx, z0 + dz)] = (int(y), pal.get(tops[dx], ""))
    return hm


def plant(v, x, y, z, top):
    """Puts into v what grows on one column (y = its top block, top = that block's id). The choice hangs on the
    column's position alone, so a piece of ground gets the same plants every time it is laid."""
    if not ("grass" in top or "dirt" in top) or in_rect(x, z, HANGAR) or in_rect(x, z, APRON):
        return False
    if rnd(x, z, 71) > (0.30 if in_rect(x, z, YARD) else 0.42):
        return False
    k = rnd(x, z, 72)
    podzol = "podzol" in top or top.endswith("dirt:2")
    if k < (0.60 if podzol else 0.30):
        v.set(x, y + 1, z, "minecraft:tallgrass:2")
    elif k < 0.74:
        v.set(x, y + 1, z, "minecraft:tallgrass:1")
    elif k < 0.84:
        v.set(x, y + 1, z, "minecraft:double_plant:3")
        v.set(x, y + 2, z, "minecraft:double_plant:10")
    elif k < 0.92:
        v.set(x, y + 1, z, "minecraft:double_plant:2")
        v.set(x, y + 2, z, "minecraft:double_plant:10")
    elif k < 0.95:
        v.set(x, y + 1, z, "minecraft:deadbush")
    elif k < 0.975:
        v.set(x, y + 1, z, "minecraft:brown_mushroom")
    elif k < 0.985:
        v.set(x, y + 1, z, "minecraft:red_mushroom")
    else:
        v.set(x, y + 1, z, "minecraft:carpet:13")
    return True


def flora():
    """Ferns, grass, mushrooms and dead bushes on the forest floor and in the yard, on bare earth and grass only."""
    v = Vox()
    n = 0
    for (x, z), (y, top) in sorted(surface().items()):
        n += plant(v, x, y, z, top)
    print("  %d plants" % n, flush=True)
    v.flush("flora", follow=True)
    stand()


PARTS = {"terrain": terrain, "yard": yard, "forest": forest, "flora": flora, "road": road}

if __name__ == "__main__":
    for name in (sys.argv[1:] or ["terrain", "yard", "forest", "flora"]):
        print(name, flush=True)
        PARTS[name]()
