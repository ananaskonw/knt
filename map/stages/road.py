"""Stage 20: the road. Asphalt, worn paint, wind-packed snow with wheel tracks, dirty slush along the berms.

Run: python3 road.py
"""
import math

import terrain
from common import G, ROAD_HALF, TERRAIN, Vox, clear, detail, fbm, fill, rnd

ASPHALT = "chisel:basalt:7"
CRACKED = "chisel:basalt:0"
NEAR = 128          # |x| below this gets the bit-level surface, beyond it normal snow layers
SEG = 32            # blocks per detail call

MATS = {
    "snow": "minecraft:snow",
    "white": {"mix": [["minecraft:concrete:0", 6], ["none", 2], ["minecraft:concrete:8", 1]], "scale": 1},
    "yellow": {"mix": [["minecraft:concrete:4", 6], ["none", 2], ["minecraft:concrete:1", 1]], "scale": 1},
    "slush": {"mix": [["minecraft:snow", 5], ["minecraft:concrete_powder:8", 2], ["minecraft:gravel", 1], ["minecraft:concrete_powder:0", 2]],
              "scale": 2, "smooth": 3},
}

# Snow thickness on the road in bits. z = 0 is the north edge of the asphalt, 104 the centre line. ox = world x of the segment in bits.
SNOW = ("y < max("
        "11*smoothstep(62,104,abs(z-104))*(0.55+0.9*noise((x+ox)/29,z/17)),"
        # a thin wind-packed crust in long streaks, missing in the wheel tracks
        "(step(0.5,noise((x+ox)/75,z/8+3))+step(0.71,noise((x+ox)/75,z/8+3)))"
        "*step(6,min(abs(abs(z-104)-33),abs(abs(z-104)-63))+5*noise((x+ox)/45,abs(z-104)/7))"
        "*step(0.3,noise((x+ox)/190,z/120+40)),"
        # the odd low drift across a lane
        "4*smoothstep(0.78,0.93,noise((x+ox)/95,z/60+80))"
        ")")


def base():
    x1, _, x2, _ = TERRAIN
    clear([x1, G, -ROAD_HALF], [x2, G + 2, ROAD_HALF])
    fill([x1, G - 1, -ROAD_HALF], [x2, G - 1, ROAD_HALF], ASPHALT)
    for r in terrain.FLATS[2:]:   # entries and driveways
        fill([r[0], G - 1, r[1]], [r[2], G - 1, r[3]], ASPHALT)
    v = Vox()
    for x in range(x1, x2 + 1):
        for z in range(-ROAD_HALF, ROAD_HALF + 1):
            if abs(x) >= NEAR:   # far stretches: normal snow layers instead of bits
                edge = 4.5 * max(0.0, (abs(z) - 3.2) / 2.8) * (0.6 + 0.8 * rnd(x // 3, z, 5))
                pack = max(0.0, -0.6 + 3.0 * (fbm(x / 11.0, z / 9.0, 2, 23) * 0.5 + 0.5))
                n = int(max(edge, pack) + 0.5)
                if n > 0:
                    v.set(x, G, z, "minecraft:snow_layer:%d" % (min(n, 6) - 1))
    v.flush("road base")


def overlay():
    w = (2 * ROAD_HALF + 1) * 16
    for x0 in range(-NEAR, NEAR, SEG):
        length = SEG * 16
        ops = [
            {"type": "box", "at": [0, 0, 18], "size": [length, 1, 3], "mat": "white"},
            {"type": "box", "at": [0, 0, w - 21], "size": [length, 1, 3], "mat": "white"},
        ]
        period, dash = 144, 48
        first = (-(x0 * 16)) % period
        start = first - period
        while start < length:
            a, b = max(0, start), min(length, start + dash)
            if b > a:
                ops.append({"type": "box", "at": [a, 0, 102], "size": [b - a, 1, 4], "mat": "yellow"})
            start += period
        ops.append({"type": "expr", "at": [0, 0, 0], "size": [length, 14, w], "inside": SNOW, "mat": "snow"})
        detail([x0, G, -ROAD_HALF], ops, materials=MATS, vars={"ox": x0 * 16}, name="road %d" % x0)


def slush():
    """A low ragged ridge of dirty snow where the plow left it, one block wide along both edges."""
    for side in (-1, 1):
        z = side * (ROAD_HALF + 1)
        for x0 in range(-NEAR, NEAR, SEG):
            length = SEG * 16
            # z runs 0..15 across the strip; the high side is away from the road
            away = "z" if side > 0 else "(15-z)"
            inside = "y < (3+9*noise((x+ox)/21,%d))*smoothstep(-2,13,%s)+3*noise((x+ox)/5,z/5)-1.5" % (side + 3, away)
            ops = [{"type": "expr", "at": [0, 0, 0], "size": [length, 15, 16], "inside": inside, "mat": "slush"}]
            # skip where a driveway or a lot entry crosses the berm
            clips = []
            for x in range(x0, x0 + SEG):
                if terrain.flat_dist(x, z) > 0:
                    clips.append(x)
            if not clips:
                continue
            runs, start = [], clips[0]
            for a, b in zip(clips, clips[1:] + [None]):
                if b != a + 1:
                    runs.append((start, a))
                    start = b
            for a, b in runs:
                seg = [dict(ops[0], at=[(a - x0) * 16, 0, 0], size=[(b - a + 1) * 16, 15, 16],
                            inside=inside.replace("(x+ox)", "(x+ox+%d)" % ((a - x0) * 16)))]
                detail([x0, G, z], seg, materials=MATS, vars={"ox": x0 * 16}, name="slush %d %d" % (side, a), quiet=True)
    print("  slush done")


def cracks():
    """Cracks, patches and iced potholes in the asphalt of the near stretch. Edits the top of the road blocks."""
    import random
    from common import SEED
    rng = random.Random(SEED + 22)
    w = (2 * ROAD_HALF + 1) * 16
    for x0 in range(-NEAR, NEAR, SEG):
        ops = []
        ln = SEG * 16
        for _ in range(7):          # wandering cracks, mostly along the lanes
            px, pz = rng.uniform(0, ln), rng.uniform(8, w - 8)
            pts = [[px, 15.5, pz]]
            ang = rng.choice((0.0, 0.0, 3.14, 1.57)) + rng.uniform(-0.4, 0.4)
            for _k in range(rng.randint(3, 7)):
                ang += rng.uniform(-0.5, 0.5)
                px, pz = px + 14 * math.cos(ang), pz + 14 * math.sin(ang)
                pts.append([max(0, min(ln, px)), 15.5, max(2, min(w - 2, pz))])
            ops.append({"type": "path", "op": "paint", "points": pts, "r": 0.75, "mat": "minecraft:concrete:15", "clip": [-400, 15, -400, 400, 16, 400]})
        for _ in range(2):          # repair patches of darker, newer asphalt
            ax, az = rng.uniform(0, ln - 40), rng.uniform(10, w - 40)
            ops.append({"type": "box", "op": "paint", "at": [ax, 15, az], "size": [rng.randint(18, 44), 1, rng.randint(10, 26)], "mat": "minecraft:concrete:15", "only": "chisel:basalt:7"})
        if rng.random() < 0.6:      # a pothole with ice in it
            hx, hz = rng.uniform(20, ln - 20), rng.choice((60, 150)) + rng.uniform(-10, 10)
            ops.append({"type": "expr", "op": "cut", "at": [hx - 12, 12, hz - 12], "size": [24, 4, 24], "inside": "len(x-12,z-12) < 7+4*noise(x/4,z/4) && y > 0.25*len(x-12,z-12)-1"})
            ops.append({"type": "expr", "op": "keep", "at": [hx - 12, 12, hz - 12], "size": [24, 3, 24], "inside": "len(x-12,z-12) < 9 && y < 2.2", "mat": "minecraft:ice"})
        detail([x0, G - 1, -ROAD_HALF], ops, edit=True, name="cracks %d" % x0, quiet=True)
    print("  cracks done")


if __name__ == "__main__":
    import sys
    parts = {"base": base, "overlay": overlay, "slush": slush, "cracks": cracks}
    for n in (sys.argv[1:] or list(parts)):
        parts[n]()
