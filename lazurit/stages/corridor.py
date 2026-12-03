#!/usr/bin/env python3
"""The main corridor and the vestibule at its head (z=226..271, x=257..261), 4 high.

usage: corridor.py [part ...]      parts: finish
"""
import sys

from kitb import ceiling_light, cladding, gaps, room_walls, wall_len
from lz import B, DOORS, ROOMS, bits, clear, detail, setblocks, stand

V, C = ROOMS["vestibule"], ROOMS["corridor"]
HALL = (C[0], C[1], V[2], C[3], C[4], C[5])        # vestibule and corridor as one room
H = (HALL[4] - HALL[1] + 1) * B
# strip lights along the middle of the ceiling: (first z, state)
LIGHTS = [(228, "on"), (236, "off"), (243, "on"), (250, "broken"), (257, "on"), (263, "broken"), (268, "off")]


def finish():
    """Wall finish and ceiling lights."""
    walls = {w: cladding(wall_len(HALL, w), H, "hall" + w, gaps=gaps(HALL, w, DOORS.values())) for w in "we"}
    ops = room_walls(HALL, walls)
    cells = []
    for z, state in LIGHTS:
        o, c = ceiling_light([2 * B, H, (z - HALL[2]) * B], long="z", n=3, state=state)
        ops += o
        cells += [(HALL[0] + 2 + dx, HALL[4] + 1 + dy, z + dz, b) for dx, dy, dz, b in c]
    detail(HALL[:3], ops, clip=bits(HALL), name="corridor finish")
    setblocks(cells)


PARTS = {"finish": finish}

if __name__ == "__main__":
    stand()
    names = sys.argv[1:] or list(PARTS)
    if not sys.argv[1:]:
        clear(HALL[:3], HALL[3:])
    for n in names:
        PARTS[n]()
