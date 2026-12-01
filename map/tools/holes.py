#!/usr/bin/env python3
"""Checks that no bit model has eaten into the normal blocks around it: floors, walls, pilasters.

usage: holes.py            lists boxes that should hold no chiseled block but do
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcp  # noqa: E402

# name: (from, to) of boxes that must be free of chiseled blocks
BOXES = {
    "lobby floor": ([-16, 99, 102], [16, 99, 109]),
    "gallery floor": ([-61, 99, 104], [-18, 99, 108]),
    "lift tower wall": ([-62, 100, 103], [-62, 113, 109]),
    "gallery walls above the fronts": ([-61, 105, 103], [-18, 113, 103]),
    "gallery south wall above the fronts": ([-61, 105, 109], [-18, 113, 109]),
    "unit floors": ([-61, 99, 110], [-18, 99, 125]),
    "unit ceilings": ([-61, 105, 110], [-18, 105, 125]),
    "mall back wall": ([-75, 100, 126], [-18, 113, 126]),
    "corridor raised floor": ([-75, 100, 110], [-63, 100, 112]),
    "corridor south wall": ([-75, 100, 113], [-57, 104, 113]),
    "vestibule ceiling": ([-22, 105, 104], [-18, 105, 108]),
    "court floor": ([-16, 99, 111], [16, 99, 125]),
    "court west wall": ([-17, 100, 111], [-17, 113, 125]),
    "court east wall": ([17, 100, 111], [17, 113, 125]),
    "court north wall above the door": ([-16, 104, 110], [16, 113, 110]),
    "balcony slab, west arm": ([-16, 106, 111], [-12, 106, 125]),
    "balcony slab, east arm": ([12, 106, 111], [16, 106, 125]),
    "balcony slab, south arm": ([-11, 106, 121], [11, 106, 125]),
    "mall back wall behind the court": ([-17, 100, 126], [17, 113, 126]),
    "east gallery floor": ([18, 99, 104], [75, 99, 108]),
    "east gallery north wall above the fronts": ([18, 105, 103], [75, 113, 103]),
    "east gallery south wall above the fronts": ([18, 105, 109], [75, 113, 109]),
    "east wing, backing of the facade": ([18, 100, 102], [75, 113, 102]),
    "east unit floors": ([18, 99, 110], [75, 99, 125]),
    "east unit ceilings": ([18, 105, 110], [75, 105, 125]),
    "east vestibule ceiling": ([18, 105, 104], [22, 105, 108]),
    "east end bay ceiling": ([71, 105, 104], [75, 105, 108]),
    "roof slab beside the east well": ([22, 114, 103], [71, 114, 103]),
    "roof slab beside the east well, south": ([22, 114, 109], [71, 114, 109]),
    "lobby east wall above the way in": ([17, 105, 102], [17, 113, 109]),
    "mall back wall, east": ([18, 100, 126], [75, 113, 126]),
    "mall east wall": ([76, 100, 102], [76, 113, 125]),
}
COLUMNS = [(x, z) for x in (-56, -48, -40, -32, -24) for z in (103, 109)] + [(x, z) for x in (-56, -48, -40, -24) for z in range(110, 126)] + \
          [(x, 125) for x in (-16, -8, 0, 8, 16)] + \
          [(x, z) for x in (24, 32, 40, 48, 56, 64, 72) for z in (103, 109)] + [(x, z) for x in (24, 40) for z in range(110, 126)]


def chiseled(a, b):
    r = mcp.call("count_blocks", {"from": a, "to": b})
    return sum(n for k, n in r["counts"].items() if k.startswith("chiselsandbits"))


def main():
    bad = 0
    for name, (a, b) in BOXES.items():
        n = chiseled(a, b)
        if n:
            bad += n
            where = mcp.call("locate_blocks", {"blocks": ["chiselsandbits:*"], "from": a, "to": b, "limit": 12})
            print("%-36s %3d  %s" % (name, n, where.get("positions")))
    cols = []
    for (x, z) in COLUMNS:
        if chiseled([x, 100, z], [x, 104, z]):
            cols.append((x, z))
    if cols:
        bad += len(cols)
        print("pilasters and partitions:", cols)
    print("holes:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
