#!/usr/bin/env python3
"""The yard and the road: apron, asphalt, west yard, east strip, the road outside (z=301..340).

STATUS: material tests only (temporary).
"""
import sys

import land
from lz import B, G, M, box, call, clear, cut, cyl, detail, expr, fill, group, line, mats, path, preview, rng, setblocks, sheet, sphere, stand, text, text_rows, text_width

TOP = G - 1


def t3():
    blocks = []
    for x in range(270, 284):
        for z in range(236, 272):
            blocks.append((x, 63, z, "minecraft:grass"))
            blocks.append((x, 64, z, "minecraft:air"))
            blocks.append((x, 65, z, "minecraft:air"))
    fams = [("chisel:basalt", 16), ("chisel:basalt1", 10), ("chisel:basalt2", 16)]
    k = 0
    cuts = []
    for fam, n in fams:
        for v in range(n):
            x, z = 271 + 2 * (k % 6), 250 + 3 * (k // 6)
            blocks.append((x, 63, z, "%s:%d" % (fam, v)))
            blocks.append((x, 63, z + 1, "%s:%d" % (fam, v)))
            cuts.append(box([(x - 270) * B, -1, (z + 1 - 236) * B], [1, 1, 1], op="cut"))
            k += 1
    # asphalt candidates, 2 x 2 each, beside full basalt:7
    for x in range(270, 284):
        for z in range(236, 242):
            blocks.append((x, 63, z, "chisel:basalt:7"))
    blocks.append((272, 63, 246, "minecraft:water"))
    blocks.append((273, 63, 246, "minecraft:water"))
    for x in range(275, 284):
        for z in range(244, 248):
            blocks.append((x, 63, z, "minecraft:concrete:7"))
    setblocks(blocks)
    A = ["minecraft:concrete:7",
         {"mix": [["minecraft:concrete:7", 7], ["minecraft:concrete_powder:7", 2], ["minecraft:concrete_powder:15", 1]], "scale": 1},
         "minecraft:concrete_powder:7",
         {"mix": [["minecraft:concrete:7", 3], ["minecraft:stained_hardened_clay:7", 1], ["minecraft:concrete_powder:15", 1]], "scale": 1},
         {"mix": [["minecraft:concrete:7", 4], ["minecraft:concrete_powder:15", 1]], "scale": 1},
         {"mix": [["minecraft:concrete_powder:7", 1], ["minecraft:concrete_powder:15", 1]], "scale": 1}]
    ops = list(cuts)
    for i, m in enumerate(A):
        ops.append(box([(1 + 2 * i) * B, -1, 1 * B], [2 * B, 1, 2 * B], m))
    ops.append(box([1 * B, -1, 4 * B], [12 * B, 1, 2 * B], A[1]))
    # puddle films in the concrete:7 pad at z=244..247 (model z 128..192), x from 275 (model 80)
    P = [("minecraft:water", None), ("minecraft:water", "minecraft:stained_glass:15"), ("minecraft:water", "minecraft:stained_glass:7"),
         ("minecraft:water", "minecraft:stained_glass:12"), ("minecraft:concrete:15", "minecraft:stained_glass:15"), ("minecraft:concrete:15", "minecraft:stained_glass:7"),
         ("minecraft:concrete:15", "minecraft:stained_glass:11"), ("minecraft:concrete:15", "minecraft:ice"), ("minecraft:concrete:15", "minecraft:stained_glass:9"),
         ("minecraft:concrete:15", "minecraft:stained_glass:3"), ("mud", "minecraft:stained_glass:7"), ("mud", "minecraft:stained_glass:9")]
    for i, (lo, hi) in enumerate(P):
        x, z = 82 + 22 * (i % 6), 131 + 30 * (i // 6)
        ops.append(expr([x, -3, z], [20, 3, 26], "len((x-10)/9, (z-13)/12) < 1 + 0.3*noise(x/4, z/4)", op="cut"))
        ops.append(expr([x, -3, z], [20, 1, 26], "len((x-10)/9, (z-13)/12) < 1 + 0.3*noise(x/4, z/4)", lo))
        if hi:
            ops.append(expr([x, -2, z], [20, 1, 26], "len((x-10)/9, (z-13)/12) < 1 + 0.3*noise(x/4, z/4)", hi))
    detail((270, 64, 236), ops, clip=[0, -4, 0, 14 * B, 16, 36 * B], edit=True, name="test3")
    sheet("yard_t3a", [((277, 72, 239.0), (277, 63, 238.95), 60), ((279.5, 70, 246.0), (279.5, 63, 245.95), 50),
                       ((277, 65.6, 233), (277, 64, 239), 70), ((279.5, 65.6, 250.5), (279, 64, 246), 70)], nv=True, width=900)
    sheet("yard_t3b", [((277, 76, 254.5), (277, 63, 254.45), 60), ((277, 76, 263.5), (277, 63, 263.45), 60),
                       ((274, 65.6, 245), (272.5, 64, 246.5), 70), ((277, 65.6, 273), (277, 64, 262), 70)], nv=True, width=900)


PARTS = {"t3": t3}

if __name__ == "__main__":
    stand()
    for n in sys.argv[1:]:
        PARTS[n]()
