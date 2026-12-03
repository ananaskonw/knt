#!/usr/bin/env python3
"""The yard and the road: apron, asphalt, west yard, east strip, the road outside (z=301..340).

STATUS: material tests only (temporary).
"""
import sys

import land
from lz import B, G, M, box, call, clear, cut, cyl, detail, expr, fill, group, line, mats, path, preview, rng, setblocks, sheet, sphere, stand, text, text_rows, text_width

TOP = G - 1


def t_materials():
    ox, oz = 275, 262
    blocks = []
    for i in range(8):
        for j in range(8):
            b = "chisel:basalt:7"
            if j == 6:
                b = ["minecraft:grass", "minecraft:grass", "minecraft:grass", "minecraft:dirt:1", "minecraft:dirt:1", "minecraft:gravel", "minecraft:gravel", "minecraft:dirt:2"][i]
            if j == 7:
                b = "minecraft:grass"
            blocks.append((ox + i, 63, oz + j, b))
            blocks.append((ox + i, 64, oz + j, "minecraft:air"))
            blocks.append((ox + i, 65, oz + j, "minecraft:air"))
    blocks.append((ox + 3, 63, oz + 5, "minecraft:water"))
    blocks.append((ox + 4, 63, oz + 5, "minecraft:water"))
    setblocks(blocks)
    ops = []
    pm = ["minecraft:concrete:15", "minecraft:coal_block", "minecraft:concrete_powder:15", "minecraft:stained_hardened_clay:15",
          "minecraft:concrete:7", "minecraft:concrete_powder:7", "chisel:basalt:0", "chisel:basalt:3"]
    for i, m in enumerate(pm):
        ops.append(box([2 + 16 * i, -1, 2], [12, 1, 12], m))
    wm = ["minecraft:concrete:0", "minecraft:concrete_powder:0", "minecraft:quartz_block", "minecraft:concrete:8", "minecraft:concrete_powder:8",
          "minecraft:stained_hardened_clay:0", {"mix": [["minecraft:concrete_powder:0", 2], ["chisel:basalt:7", 1]], "scale": 1}, "minecraft:wool:0"]
    for i, m in enumerate(wm):
        ops.append(box([7 + 16 * i, -1, 17], [2, 1, 12], m))
    ops.append(line([0.5, -0.5, 30.5], [127.5, -0.5, 33.5], 0.5, op="cut"))
    ops.append(line([0.5, -0.5, 34.5], [127.5, -0.5, 36.5], 0.5, "dirt"))
    ops.append(line([0.5, -0.5, 37.5], [127.5, -0.5, 39.5], 0.5, "black"))
    fm = ["minecraft:stained_glass:15", "minecraft:ice", "minecraft:stained_glass:8", "minecraft:stained_glass:13", "minecraft:stained_glass:12",
          "minecraft:stained_glass:11", "minecraft:stained_glass:7", "minecraft:glass"]
    for i, m in enumerate(fm):
        ops.append(cyl([8 + 16 * i, -3, 52], 6, 3, op="cut"))
        ops.append(cyl([8 + 16 * i, -3, 52], 6, 1, "mud"))
        ops.append(cyl([8 + 16 * i, -2, 52], 6, 1, m))
    gm = ["minecraft:concrete:13", "minecraft:concrete_powder:5", "minecraft:leaves:5", "minecraft:leaves:4", "minecraft:wool:13", "minecraft:wool:5",
          "minecraft:concrete_powder:13", "minecraft:stained_hardened_clay:13"]
    for i, m in enumerate(gm):
        x = 8 + 16 * i
        ops.append(line([x + 0.5, 0, 68.5], [x + 0.5, 6, 68.5], 0.5, m))
        ops.append(line([x + 2.5, 0, 69.5], [x + 4.5, 4, 70.5], 0.5, m))
        ops.append(line([x - 1.5, 0, 67.5], [x - 3.5, 5, 66.5], 0.5, m))
        ops.append(box([x - 2, 0, 73], [4, 1, 3], m))
    # shores round the real water at blocks (3..4, 5)
    ops.append(expr([32, -3, 72], [64, 3, 24], "y >= 1 && len((x-32)/30, (z-12)/11) < 1 + 0.25*noise(x/5, z/5)", "minecraft:stained_glass:15"))
    ops.append(expr([32, -3, 72], [64, 3, 24], "y < 1 && len((x-32)/30, (z-12)/11) < 1 + 0.25*noise(x/5, z/5)", "mud"))
    ops.append(expr([32, -3, 72], [64, 3, 24], "y >= 2 && len((x-32)/30, (z-12)/11) < 1 + 0.25*noise(x/5, z/5)", op="cut"))
    # cracks through grass, coarse dirt, gravel
    ops.append(line([20.5, -0.5, 100.5], [127.5, -0.5, 106.5], 0.5, op="cut"))
    ops.append(line([20.5, -0.5, 103.5], [127.5, -0.5, 109.5], 0.5, "black"))
    detail((ox, 64, oz), ops, clip=[0, -4, 0, 128, 16, 128], edit=True, name="test")
    sheet("yard_t1", [((ox + 4, 72, oz + 3.5), (ox + 4, 63, oz + 3.4), 60), ((ox + 4, 70, oz + 5.5), (ox + 4, 63, oz + 5.4), 50),
                      ((ox + 4, 65.6, oz + 9.5), (ox + 4, 64, oz + 4), 80), ((ox - 1.5, 65.6, oz + 4), (ox + 4, 63.5, oz + 4), 80)], nv=True)


def t2():
    ox, oz = 272, 262
    blocks = []
    for i in range(8):
        for j in range(12):
            blocks.append((ox + i, 64, oz + j, "minecraft:air"))
            blocks.append((ox + i, 65, oz + j, "minecraft:air"))
            blocks.append((ox + i, 63, oz + j, "chisel:basalt:7"))
    cand = ["minecraft:concrete:15", "minecraft:concrete_powder:15", "minecraft:coal_block", "minecraft:concrete:7", "minecraft:concrete_powder:7",
            "minecraft:stained_hardened_clay:15", "minecraft:stained_hardened_clay:7", "chisel:basalt2:0"]
    for i, m in enumerate(cand):
        blocks.append((ox + i, 63, oz + 3, m))
    for k in range(16):
        blocks.append((ox + k % 8, 63, oz + 5 + k // 8, "chisel:basalt:%d" % k))
        if k < 10:
            blocks.append((ox + k % 8, 63, oz + 7 + k // 8, "chisel:basalt1:%d" % k))
        if k < 1:
            blocks.append((ox + k % 8, 63, oz + 9 + k // 8, "chisel:basalt2:%d" % k))
    setblocks(blocks)
    ops = [box([2 * B + 0, -1, 0], [1, 1, 1], op="cut"), box([3 * B + 0, -1, 0], [1, 1, 1], op="cut"), box([4 * B + 0, -1, 0], [1, 1, 1], op="cut"),
           box([5 * B + 0, -1, 0], [1, 1, 1], op="cut")]
    ops += [box([2 * B, -1, B], [B, 1, B], "minecraft:concrete_powder:15"), box([3 * B, -1, B], [B, 1, B], "minecraft:concrete:7"),
            box([4 * B + 1, -1, B + 1], [B - 2, 1, B - 2], "minecraft:concrete_powder:15")]
    for m, x in (("minecraft:water", 6 * B + 3), ("minecraft:flowing_water", 7 * B + 3)):
        try:
            detail((ox, 64, oz), [box([x, -2, B + 3], [10, 2, 10], op="cut"), box([x, -2, B + 3], [10, 1, 10], m)], clip=[0, -4, 0, 128, 16, 192], edit=True, name="water " + m)
        except Exception as e:
            print("water bits:", m, str(e)[:300])
    detail((ox, 64, oz), ops, clip=[0, -4, 0, 128, 16, 192], edit=True, name="test2")
    sheet("yard_t2", [((ox + 4, 70, oz + 2.0), (ox + 4, 63, oz + 1.95), 50), ((ox + 4, 71.5, oz + 8.0), (ox + 4, 63, oz + 7.95), 60),
                      ((ox + 4, 65.6, oz - 3), (ox + 4, 64, oz + 2), 70), ((ox + 4, 65.6, oz + 14), (ox + 4, 64, oz + 8), 70)], nv=True, width=900)


PARTS = {"t": t_materials, "t2": t2}

if __name__ == "__main__":
    stand()
    for n in sys.argv[1:]:
        PARTS[n]()
