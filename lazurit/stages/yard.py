#!/usr/bin/env python3
"""The yard and the road: apron, asphalt, west yard, east strip, the road outside (z=301..340).

STATUS: material tests only (temporary).
"""
import sys

import land
from lz import B, G, M, box, call, clear, cut, cyl, detail, expr, fill, group, line, mats, path, preview, rng, setblocks, sheet, sphere, stand, text, text_rows, text_width

TOP = G - 1


def t5():
    blocks = []
    for x in range(270, 284):
        for z in range(236, 250):
            blocks.append((x, 63, z, "minecraft:grass"))
            blocks.append((x, 64, z, "minecraft:air"))
            blocks.append((x, 65, z, "minecraft:air"))
    cand = ["chisel:concrete_lightgray:0", "chisel:concrete_lightgray:7", "chisel:concrete_lightgray:15", "chisel:concrete_gray:7", "minecraft:concrete:8",
            "minecraft:concrete_powder:8", "minecraft:stone", "minecraft:stone:5", "chisel:concrete_lightgray:3", "chisel:concrete_lightgray:10",
            "minecraft:stained_hardened_clay:9", "minecraft:clay"]
    ops = []
    for i, m in enumerate(cand):
        x, z = 271 + 2 * (i % 6), 237 + 3 * (i // 6)
        for dx in range(2):
            for dz in range(2):
                blocks.append((x + dx, 63, z + dz, m))
        ops.append(box([(x - 270) * B + 20, -1, (z - 236) * B + 20], [3, 1, 3], op="cut"))
    setblocks(blocks)
    # bit material samples standing on the grass: wood, bark, greens
    S = ["minecraft:log:13", "minecraft:log:14", "minecraft:log2:13", "minecraft:log:12", "minecraft:stained_hardened_clay:8", "minecraft:stained_hardened_clay:0",
         "minecraft:planks:1", "minecraft:planks:2", "minecraft:planks:5", "minecraft:concrete_powder:8", "minecraft:brown_mushroom_block", "minecraft:stained_hardened_clay:1",
         "minecraft:stained_hardened_clay:13", "minecraft:concrete_powder:13", "minecraft:concrete:13", "minecraft:stained_hardened_clay:5", "minecraft:stained_hardened_clay:4",
         "minecraft:mossy_cobblestone", "minecraft:leaves:5", "minecraft:leaves:4", "minecraft:leaves:2", "minecraft:hay_block", "minecraft:sponge", "minecraft:melon_block"]
    for i, m in enumerate(S):
        ops.append(cyl([12 + 9 * (i % 12) * 2, 0, 110 + 20 * (i // 12)], 3.5, 12, m))
    detail((270, 64, 236), ops, clip=[0, -4, 0, 14 * B, 16, 14 * B], edit=True, name="test5")
    sheet("yard_t5", [((277, 72, 240.0), (277, 63, 239.95), 60), ((277, 65.6, 248.5), (277, 64, 243.5), 60),
                      ((274.5, 65.2, 246), (274.5, 64.3, 243.2), 50), ((280.5, 65.2, 246), (280.5, 64.3, 243.2), 50)], nv=True, width=900)


PARTS = {"t5": t5}

if __name__ == "__main__":
    stand()
    for n in sys.argv[1:]:
        PARTS[n]()
