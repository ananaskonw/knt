#!/usr/bin/env python3
"""The stair core behind the blast door: a concrete well under the mound, the stair once round the lift shaft,
the shaft's cage, and the hangar's back wall with the opening of the blast door. Structure only; well.py dresses it.

usage: core.py
The stair: top landing on the south side (feet y=63, two steps below the door sill), down the west side to the
north-west landing (55), along the north side to the north-east landing (47), down the east side to the floor (39).
Under the flights the well is open down to the floor, so from below one looks up at all of them.
"""
from lz import BLAST, CAGE, DOORS, G, SHAFT, U, WELL, WELL_TOP, Vox, call, clear, detail, expr, fill, stand

WALL = "minecraft:concrete:8"
DARK = "minecraft:concrete:7"
ROOF = WELL_TOP + 5                 # the slab over the well
STEP = "(y-16) < (floor(%s/8)+1)*8 && (y-16) >= %s-14"


def carcass():
    x1, z1, x2, z2 = WELL
    fill((x1 - 1, U - 1, z1 - 1), (x2 + 1, ROOF, z2 + 1), WALL)
    clear((x1, U, z1), (x2, ROOF - 1, z2))
    fill((x1, U - 1, z1), (x2, U - 1, z2), DARK)
    # Earth over the slab. The mound stands 68 to 71 here and the slab lies at 68: raise what is lower.
    r = call("heightmap", {"from": [x1 - 2, z1 - 2], "to": [x2 + 2, z2]})
    v = Vox()
    for dz, row in enumerate(r["rows"]):
        for dx, top in enumerate(row.split()):
            x, z, top = x1 - 2 + dx, z1 - 2 + dz, int(top)
            over = x1 - 1 <= x <= x2 + 1 and z >= z1 - 1
            want = ROOF + 2 if over else ROOF + 1
            if top >= want:
                continue
            for y in range(top if (top > ROOF or not over) else top + 1, want):
                v.set(x, y, z, "minecraft:dirt")
            v.set(x, want, z, "minecraft:grass")
            v.set(x, want + 1, z, "minecraft:air")      # the upper half of a tall plant that stood here
    v.flush("cover")


def back_wall():
    """The hangar's back wall, two thick, the wing walls that hold the mound at its corners, the hangar's floor slab."""
    fill((250, G - 1, 225), (269, ROOF + 3, 226), WALL)
    fill((244, G - 1, 226), (249, G + 4, 226), WALL)
    fill((270, G - 1, 226), (275, G + 4, 226), WALL)
    fill((251, G - 1, 227), (268, G - 1, 254), WALL)
    x1, y1, z1, x2, y2, z2 = BLAST
    clear((x1, y1, z1), (x2, y2, z2))
    # two steps down inside the passage, from the sill (feet 64) to the landing (feet 63)
    fill((x1, G - 1, z1), (x2, G - 1, z1), "minecraft:air")
    detail((x1, G - 1, z1), [{"type": "box", "at": [0, 0, 8], "size": [(x2 - x1 + 1) * 16, 8, 8], "mat": DARK}], name="sill steps")


def landings():
    x1, z1, x2, z2 = WELL
    cx1, cz1, cx2, cz2 = CAGE
    fill((x1, WELL_TOP - 1, cz2 + 1), (cx2, WELL_TOP - 1, z2), DARK)            # top landing: south side and south-west corner
    fill((x1, WELL_TOP - 9, z1), (cx1 - 1, WELL_TOP - 9, cz1 - 1), DARK)        # north-west
    fill((cx2 + 1, WELL_TOP - 17, z1), (x2, WELL_TOP - 17, cz1 - 1), DARK)      # north-east


def flights():
    x1, z1, x2, z2 = WELL
    cx1, cz1, cx2, cz2 = CAGE
    mat = "minecraft:concrete:8"
    # The clip keeps each flight above the surface of its lower landing, so it never eats the floor under its foot.
    # west side, high end south
    detail((x1, WELL_TOP - 9, cz1), [expr([0, 0, 0], [48, 144, 128], STEP % ("z", "z"), mat, clip=[0, 16, 0, 48, 144, 128])],
           name="flight west")
    # north side, high end west
    detail((cx1, WELL_TOP - 17, z1), [expr([0, 0, 0], [128, 144, 48], STEP % ("(127-x)", "(127-x)"), mat, clip=[0, 16, 0, 128, 144, 48])],
           name="flight north")
    # east side, high end north
    detail((cx2 + 1, WELL_TOP - 25, cz1), [expr([0, 0, 0], [48, 144, 128], STEP % ("(127-z)", "(127-z)"), mat, clip=[0, 16, 0, 48, 144, 128])],
           name="flight east")


def cage():
    """Corner posts, ring beams at the landings, bars between them; the gates on the south face are left open."""
    cx1, cz1, cx2, cz2 = CAGE
    sx1, sz1, sx2, sz2 = SHAFT
    fill((cx1, U, cz1), (cx2, ROOF - 1, cz2), "minecraft:iron_bars")
    clear((sx1, U - 2, sz1), (sx2, ROOF - 1, sz2))
    fill((sx1, U - 3, sz1), (sx2, U - 3, sz2), DARK)                           # pit floor, two below the lobby
    for x, z in ((cx1, cz1), (cx2, cz1), (cx1, cz2), (cx2, cz2)):
        fill((x, U, z), (x, ROOF - 1, z), DARK)
    for y in (WELL_TOP - 1, WELL_TOP - 9, WELL_TOP - 17, ROOF - 1):
        for a, b in (((cx1, cz1), (cx2, cz1)), ((cx1, cz2), (cx2, cz2)), ((cx1, cz1), (cx1, cz2)), ((cx2, cz1), (cx2, cz2))):
            fill((a[0], y, a[1]), (b[0], y, b[1]), DARK)
    clear((258, U, cz2), (261, U + 2, cz2))                                     # bottom gate
    clear((258, WELL_TOP, cz2), (261, WELL_TOP + 2, cz2))                       # top gate


def build():
    stand()
    carcass()
    back_wall()
    landings()
    cage()
    flights()
    x1, y1, z1, x2, y2, z2 = DOORS["well"]
    clear((x1, y1, z1), (x2, y2, z2))


if __name__ == "__main__":
    build()
