#!/usr/bin/env python3
"""Texture catalog: puts every variant of the given block families on a wall and photographs it.

usage: catalog.py <out prefix> <family> [family ...]      e.g. catalog.py /tmp/cat1 chisel:factory chisel:laboratory
Row = family (first family at the top), column = meta 0..15 from left to right. The wall is removed afterwards.
"""
import os
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mcp  # noqa: E402

# The wall must stand in chunks that are loaded: CATALOG_AT=x,y,z moves it near the player of another map.
X0, Y0, Z0 = [int(c) for c in os.environ.get("CATALOG_AT", "400,101,400").split(",")]


def main(argv):
    out, fams = argv[0], argv[1:]
    rows = len(fams)
    blocks = []
    for i, fam in enumerate(fams):
        r = mcp.call("find_blocks", {"query": fam.split(":")[-1], "limit": 200})
        variants = {}
        for b in r.get("blocks", []):
            if b["id"] == fam:
                variants = b.get("variants") or {fam + ":0": ""}
        y = Y0 + 2 * (rows - 1 - i)
        for key in variants:
            parts = key.split(":")
            meta = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            blocks.append({"x": X0 + 2 * meta, "y": y, "z": Z0, "block": key if len(parts) > 2 else fam})
        print(i, fam, len(variants))
    h = 2 * rows + 1
    mcp.call("fill", {"from": [X0 - 2, Y0 - 1, Z0 - 1], "to": [X0 + 32, Y0 + h, Z0 - 1], "block": "minecraft:concrete:7"})
    mcp.call("set_blocks", {"blocks": blocks})
    cx, cy = X0 + 15.5, Y0 + rows - 0.5
    dist = max(33 / 2.3, (2 * rows + 1) / 1.3)
    res = mcp.call("screenshot", {"camera": [cx, cy, Z0 + 1 + dist], "look_at": [cx, cy, Z0], "max_width": 1280, "settle_ms": 2500, "quality": 0.92}, out=out)
    print(res)
    mcp.call("fill", {"from": [X0 - 2, Y0 - 1, Z0 - 1], "to": [X0 + 32, Y0 + h, Z0], "block": "minecraft:air"})


if __name__ == "__main__":
    main(sys.argv[1:])
