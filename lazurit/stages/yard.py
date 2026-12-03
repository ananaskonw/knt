#!/usr/bin/env python3
"""The yard and the road: apron, asphalt, west yard, east strip, the road outside (z=301..340).

STATUS: material tests only (temporary).
"""
import sys

import land
from lz import B, G, M, box, call, clear, cut, cyl, detail, expr, fill, group, line, mats, path, preview, rng, setblocks, sheet, sphere, stand, text, text_rows, text_width

TOP = G - 1


def t4():
    blocks = []
    for x in range(270, 284):
        for z in range(236, 272):
            blocks.append((x, 63, z, "minecraft:grass"))
            blocks.append((x, 64, z, "minecraft:air"))
            blocks.append((x, 65, z, "minecraft:air"))
    for z in range(237, 247):
        for x in range(271, 275):
            blocks.append((x, 63, z, "chisel:basalt:7"))
        for x in range(275, 279):
            blocks.append((x, 63, z, "chisel:basalt2:7"))
        for x in range(279, 283):
            blocks.append((x, 63, z, "chisel:basalt2:8"))
    setblocks(blocks)
    ops = [line([16.5, -0.5, 24.5], [207.5, -0.5, 30.5], 0.5, op="cut"),
           line([16.5, -0.5, 40.5], [207.5, -0.5, 34.5], 0.5, "dirt")]
    # puddles on the basalt2:7 pad (model x 80..144), z from 52
    P = [(2, None, "minecraft:water"), (3, "minecraft:concrete:15", "minecraft:water"), (3, "mud", "minecraft:water"), (3, "minecraft:water", "minecraft:water"),
         (3, "minecraft:coal_block", "minecraft:water"), (3, "minecraft:concrete:15", "minecraft:ice"), (2, None, "minecraft:ice"), (3, "minecraft:water", "minecraft:ice")]
    for i, (d, lo, hi) in enumerate(P):
        x, z = 82 + 30 * (i % 4), 50 + 30 * (i // 4)
        f = "len((x-13)/12, (z-13)/12) < 1 + 0.3*noise(x/4, z/4)"
        ops.append(expr([x, -d, z], [26, d, 26], f, op="cut"))
        if lo:
            ops.append(expr([x, -3, z], [26, 1, 26], f, lo))
        ops.append(expr([x, -2, z], [26, 1, 26], f, hi))
    pm = ["minecraft:coal_block", "minecraft:concrete_powder:15", "minecraft:concrete:15", "minecraft:concrete:7", "minecraft:concrete_powder:7",
          "minecraft:stained_hardened_clay:15", "minecraft:stained_hardened_clay:7", "chisel:basalt2:9"]
    for i, m in enumerate(pm):
        ops.append(box([82 + 15 * i, -1, 114], [13, 1, 20], m))
    wm = ["minecraft:concrete:8", "minecraft:concrete_powder:8", "minecraft:concrete_powder:0",
          {"mix": [["minecraft:concrete:8", 2], ["minecraft:concrete_powder:0", 1], ["chisel:basalt2:7", 2]], "scale": 1}]
    for i, m in enumerate(wm):
        ops.append(box([86 + 12 * i, -1, 138], [2, 1, 20], m))
    detail((270, 64, 236), ops, clip=[0, -4, 0, 14 * B, 16, 36 * B], edit=True, name="test4")
    sheet("yard_t4", [((277, 73, 242.0), (277, 63, 241.95), 60), ((278.5, 69, 241.5), (278.5, 63, 241.45), 50),
                      ((277, 65.6, 233), (277, 64, 240), 70), ((277, 65.6, 250.5), (278, 64, 243), 70)], nv=True, width=900)
    sheet("yard_t4r", [((277, 65.6, 233), (277, 64, 240), 70), ((277, 65.6, 250.5), (278, 64, 243), 70)], nv=False, width=900)


PARTS = {"t4": t4}

if __name__ == "__main__":
    stand()
    for n in sys.argv[1:]:
        PARTS[n]()
