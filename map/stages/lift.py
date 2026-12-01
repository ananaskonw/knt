"""Stage 64: the freight lift B3 and the way from it to the gate hall. The lift door at the back of the receiving bay
leads into a real shaft: 49 blocks down past two sealed landings to the car, which stands at the bottom with its roof
hatch open. Out of the car's east gate is the lift lobby. From there a service tunnel with a rail runs 171 blocks north
under the forest (the link), turns east on a wagon turntable (the corner) and follows the old tunnel under the first
mall site to the west end of the balcony in the gate hall.

The way can be walked: through the gap in the bay door, onto the ladder at the south end of the sill, down to the car
roof, through the hatch, out of the east gate, north along the west wall of the link (past the niche, the derailed
wagon, over the ice in the dip, through the shored squeeze beside the roof fall, through the torn sheet), round the
corner, through bulkhead 2, under the shutter. "python3 lift.py walk" proves it with ray casts.

Three zones, each built alone and re-run without touching the others:
  shaft zone, MALL frame (common.MALL_SHIFT):  carve_shaft, shaft, lobby
  tunnel zone, WORLD frame:                    carve_tunnel, tunnel, mouth      (alcove: see below)
  link zone, WORLD frame:                      carve_link, link                 (one stretch: link_<name>, see LEGS)
A carve part empties its zone, so run the zone's other parts after it. yard.py bay rebuilds the bay side of the top
door and leaves the doorway open: run shaft after it. carve_tunnel also fills the abandoned shaft of the first site
with stone up to y=98. alcove cuts the rock between the head wall and the hall (x=7..15, the hall's west wall): it is
not part of the default run, use it only after portal.py has rebuilt that wall.

Run after yard.py and portal.py: python3 lift.py [part ...]     (default: the three zones in the order above)
other names: shaftzone tunnelzone linkzone, carve (the three carve parts), walk (the ray cast check)

Frames of the names other scripts import:
  SX1 SX2 SZ1 SZ2   inside of the shaft, MALL frame (SHAFT is the same rectangle in the world)
  TX1 TX2 TZ1 TZ2   inside of the old tunnel, WORLD frame; HW = x of its head wall, WORLD
  LINK, CORNER, LOBBY   (x1, z1, x2, z2) insides in the WORLD frame, for the plan
"""
import json
import math
import random
import sys

import cave
import yard
from cave import LAB_Y
from cave_dress import hazmat_body
from common import G, MALL_SHIFT, SEED, Vox, call, clear, detail, fill, frame, rnd, shift, to_world, world_rect
from kit import box, cut, cyl, expr, group, line, mats, path, sphere, text
from yard import CONC, CONC_D, crate, crystals, pallet

SX1, SX2, SZ1, SZ2 = -66, -63, 104, 108       # MALL frame. Inside of the shaft: 4 deep, 5 wide
TOP, B3 = G + 1, LAB_Y                        # feet levels of the two landings in use
PIT, HEAD = 48, 108                           # lowest and highest air level of the shaft
SEALED = (("B1", 85, False), ("B2", 69, True))   # landings on the way down in the east wall: name, feet level, lamp alive
LADDER = (SX1, 107, B3 + 4, TOP - 1)          # x, z, lowest and highest ladder block: from the car roof to the top sill
TX1, TX2, TZ1, TZ2 = -61, 5, 104, 108         # WORLD frame. Inside of the old tunnel, 4 high
HW = TX2 + 1                                  # head wall with the shutter; the rock east of it is cut back to the hall
LX1, LX2 = TX1, TX1 + 4                       # WORLD frame. The link has the tunnel's section and runs south from its west end
LZ1, LZ2 = TZ2 + 1, SZ1 + MALL_SHIFT[2] - 1   # first and last row of the link: 109..279
LINK, CORNER = (LX1, LZ1, LX2, LZ2), (LX1, TZ1, LX2, TZ2)
LOBBY, SHAFT = world_rect((LX1, SZ1, LX2, SZ2)), world_rect((SX1, SZ1, SX2, SZ2))
OLD_SHAFT = (SX1 - 1, TZ1 - 1, SX2 + 1, TZ2 + 1)   # WORLD frame: well of the first site with its lining, now solid
LAMPS = {-59: True, -50: False, -42: False, -34: False, -26: True, -18: False, -10: False, -2: True}   # tunnel ceiling lights: x, alive
LINK_LAMPS = dict((z, z in (124, 148, 172, 204, 228, 276)) for z in range(116, LZ2 + 1, 8))            # link ceiling lights: z, alive
MARKS = tuple(LZ2 + 1 - d for d in range(20, 161, 20))   # rows with a distance stencil on the west wall
BULKHEAD, BREACH = -27, (-15, -13)            # the pressure door half way; where the growth came through the north wall
LANTERN, DEAD, DECK = "minecraft:sea_lantern", "minecraft:concrete:15", "chisel:tyrian:7"
AIR = "minecraft:air"

M = mats(yard.M, {
    "hazard_y": {"stripes": ["yellow", "black"], "axis": "y", "size": 4},
    "hazard_ow": "chisel:factory:7",
    "weights": {"stripes": ["gray", "black"], "axis": "y", "size": [5, 1]},
    "led_y": "chisel:antiblock:11", "led_w": "chisel:antiblock:15",
    "pipe_r": "minecraft:concrete:14",
    "rime": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 2], ["none", 2]], "scale": 1},     # on walls: lacy, not a sheet
    "rubble": {"mix": [[CONC_D, 3], ["minecraft:stone", 3], ["minecraft:cobblestone", 2], ["minecraft:gravel", 1]], "scale": 3},
    "stone": "minecraft:stone", "straw": "minecraft:hay_block", "tarp": "minecraft:concrete_powder:0",
})


def by(y):
    """Bit height of a world level in the shaft model."""
    return (y - PIT) * 16


def tx(x):
    """Bit x of a world x in the tunnel model."""
    return (x - TX1) * 16


def spans(length, gaps):
    """The bit ranges of 0..length that lie outside the ranges in gaps."""
    out, a = [], 0
    for g1, g2 in sorted(gaps):
        if g1 > a:
            out.append((a, min(g1, length)))
        a = max(a, g2)
    if a < length:
        out.append((a, length))
    return out


def free(k, gaps):
    return not any(a <= k < b for a, b in gaps)


def worn(at, size, seed, mat="yellow"):
    """A painted floor line with pieces worn away."""
    u = "x" if size[0] > size[2] else "z"
    return expr(at, size, "rand(floor((%s+%d)/3),%d)>0.16" % (u, at[0] + at[2], seed), mat)


def rail(a, b, along):
    """The two rails on their tie plates from bit a to bit b along x or z; gauge 12, centred on bit 40 across."""
    o = []
    for k in range(a + 6 - a % 16, b - 3, 16):
        if k >= a:
            o += [box([k, 0, c], [3, 1, 6], "gray") if along == "x" else box([c, 0, k], [6, 1, 3], "gray") for c in (31, 43)]
    for c in (33, 45):
        o.append(box([a, 0, c], [b - a, 2, 2], "steel") if along == "x" else box([c, 0, a], [2, 2, b - a], "steel"))
    return o


def awake(x1, z1, x2, z2):
    """Loads the chunks of a rectangle (current frame) and a margin round it. The game spreads light only where the
    chunks around a block are loaded, and most of this stage lies further from the player than the game keeps loaded.
    Reading a block loads its chunk, and it stays loaded."""
    dx, _, dz = shift()
    xs = range((x1 + dx - 17) >> 4 << 4, x2 + dx + 18, 16)
    steps = [{"tool": "inspect_pos", "args": {"pos": [x, 1, z]}} for x in xs for z in range((z1 + dz - 17) >> 4 << 4, z2 + dz + 18, 16)]
    for i in range(0, len(steps), 90):
        call("batch", {"steps": steps[i:i + 90]})


def light(lamps, block=None):
    """Sets light sources (x, y, z in the current frame) off and on again. Call it after the model stands and after
    awake(), so that their light is spread through what was built."""
    cells = [dict(zip("xyz", to_world(p)), block=block or LANTERN) for p in lamps]
    if cells:
        call("batch", {"steps": [{"tool": "set_blocks", "args": {"blocks": [dict(c, block=DEAD) for c in cells]}},
                                 {"tool": "set_blocks", "args": {"blocks": cells}}]})


# ---------------------------------------------------------------- carve
def lining(y):
    return CONC if (y - B3) % 8 == 7 else CONC_D           # a lighter ring beam every 8 blocks


def tube(v, x, y, z, wall):
    """One cell of the tunnel section: lining with a lighter band at hand height, or air."""
    v.set(x, y, z, (CONC if y == B3 + 2 else CONC_D) if wall else AIR)


def carve_shaft():
    """MALL frame. The shaft well and the shell of the lift lobby east of it, with the two doorways of the lift."""
    with frame("mall"):
        v = Vox()
        for x in range(SX1 - 1, SX2 + 2):
            for z in range(SZ1 - 1, SZ2 + 2):
                wall = not (SX1 <= x <= SX2 and SZ1 <= z <= SZ2)
                for y in range(PIT - 1, HEAD + 2):
                    if x == SX1 - 1 and G <= y <= G + 5:
                        continue                             # the back wall of the receiving bay is built by yard.bay
                    v.set(x, y, z, lining(y) if wall or y in (PIT - 1, HEAD + 1) else AIR)
        for x in range(SX2 + 1, LX2 + 2):                    # lobby; its north side is the last row of the link
            for z in range(SZ1 - 1, SZ2 + 2):
                if z == SZ1 - 1 and x != SX2 + 1:
                    continue
                for y in range(B3 - 1, B3 + 5):
                    tube(v, x, y, z, x in (SX2 + 1, LX2 + 1) or z in (SZ1 - 1, SZ2 + 1) or y in (B3 - 1, B3 + 4))
        for z in range(105, 108):
            for y in range(3):
                v.set(SX2 + 1, B3 + y, z, AIR)
                v.set(SX1 - 1, TOP + y, z, AIR)
        v.flush("shaft and lobby shell")


def carve_tunnel():
    """WORLD frame. Fills the shaft of the first site, then the tunnel with the corner at its west end and the head wall."""
    x1, z1, x2, z2 = OLD_SHAFT
    fill([x1, PIT - 1, z1], [x2, 98, z2], "minecraft:stone")
    v = Vox()
    for x in range(TX1 - 1, TX2 + 1):
        for z in range(TZ1 - 1, TZ2 + 2):
            if z == TZ2 + 1 and LX1 <= x <= LX2:
                continue                                     # the first row of the link
            for y in range(B3 - 1, B3 + 5):
                tube(v, x, y, z, x == TX1 - 1 or z in (TZ1 - 1, TZ2 + 1) or y in (B3 - 1, B3 + 4))
    for z in range(TZ1 - 2, TZ2 + 3):                        # head wall, one opening 5 wide and 3 high
        for y in range(B3 - 1, B3 + 7):
            v.set(HW, y, z, AIR if TZ1 <= z <= TZ2 and B3 <= y <= B3 + 2 else CONC)
    v.flush("tunnel shell")


def carve_link():
    """WORLD frame. The plain tube of the link; niche, roof fall and dip are cut by the stretches that own them."""
    v = Vox()
    for x in range(LX1 - 1, LX2 + 2):
        for z in range(LZ1, LZ2 + 1):
            for y in range(B3 - 1, B3 + 5):
                tube(v, x, y, z, x in (LX1 - 1, LX2 + 1) or y in (B3 - 1, B3 + 4))
    v.flush("link shell")


def alcove():
    """WORLD frame. Cuts the rock back between the head wall and the gate hall, rough like the hall, and extends the
    balcony deck into it. Stays out of the blocks that hold the balcony rail and the west stair (z = 109 and the rail row)."""
    ox, oy, oz = HW + 1, B3, 102
    dist = "len(X-clamp(X,-16,96),(Y-25.6)*if(Y<25.6,1.2,1),Z-72)-52.8"
    rough = cave.ROUGH.replace("X", "(X+%d)" % (ox * 16)).replace("Y", "(Y+%d)" % (oy * 16)).replace("Z", "(Z+%d)" % (oz * 16))
    ops = []
    for at, size in (([0, 0, 0], [144, 112, 96]), ([0, 0, 96], [32, 112, 16]), ([32, 32, 96], [64, 80, 16])):
        def local(e):
            return e.replace("X", "(x+%d)" % at[0]).replace("Y", "(y+%d)" % at[1]).replace("Z", "(z+%d)" % at[2])
        ops.append({"type": "expr", "op": "cut", "at": at, "size": size, "inside": local("%s<%s" % (dist, rough))})
        ops.append({"type": "expr", "op": "paint", "only": "minecraft:stone:0", "at": at, "size": size, "inside": local("%s<%s+14" % (dist, rough)), "mat": "strata"})
    detail([ox, oy, oz], ops, materials={"strata": cave.STRATA}, vars={"wx": ox * 16, "wy": oy * 16, "wz": oz * 16}, edit=True, name="alcove")
    fill([HW + 1, B3 - 1, TZ1], [12, B3 - 1, TZ2 - 1], DECK)
    fill([HW + 1, B3 - 1, TZ1], [HW + 1, B3 - 1, TZ2], "chisel:factory:6")


# ---------------------------------------------------------------- shaft
def sealed_door(name, y0, lit):
    """The shaft side of a landing door in the east wall: header with the track, two leaves, sill and toe guard."""
    return [box([58, y0 + 48, 12], [6, 7, 56], "gray"), box([57, y0 + 50, 12], [1, 2, 56], "steel"),
            box([62, y0, 16], [2, 48, 48], "plate"), box([62, y0, 40], [1, 48, 1], "black"),
            box([63, y0 - 2, 13], [1, 52, 3], "gray"), box([63, y0 - 2, 64], [1, 52, 3], "gray"),
            box([59, y0 - 3, 14], [5, 3, 52], "gray"), box([62, y0 - 22, 16], [1, 19, 48], "gray"),
            text(name, [61, y0 + 22, 45], "yellow", pixel=2, facing="x", depth=1),
            box([61, y0 + 50, 60], [1, 2, 2], "led_r" if lit else "black"),
            box([62, y0 + 64, 32], [2, 16, 16], "gray", hollow=2, open="x"), box([62, y0 + 69, 34], [1, 1, 12], "gray"), box([62, y0 + 74, 34], [1, 1, 12], "gray")]


def fixtures():
    """Guide rails, brackets, conduit, the sheave on its beams, ropes, the counterweight near the top, the landings."""
    top = by(HEAD + 1)
    o = [box([31, 0, 11], [2, top - 52, 3], "steel"), box([29, 0, 11], [6, top - 52, 1], "steel"),
         box([31, 0, 66], [2, top - 52, 3], "steel"), box([29, 0, 68], [6, top - 52, 1], "steel"),
         box([14, 0, 3], [2, top - 52, 3], "steel"), box([48, 0, 3], [2, top - 52, 3], "steel"),
         box([52, 0, 77], [2, top - 40, 2], "lgray")]
    for y in range(40, top - 60, 48):
        o += [box([12, y, 0], [2, 2, 11], "gray"), box([50, y, 0], [2, 2, 11], "gray"), box([12, y, 9], [40, 2, 2], "gray"), box([30, y, 69], [4, 2, 11], "gray")]
    o += [box([50, y, 75], [6, 6, 5], "lgray") for y in range(120, top - 60, 192)]
    sy = by(106) + 8
    o += [box([22, sy - 12, 0], [4, 8, 80], "gray"), box([38, sy - 12, 0], [4, 8, 80], "gray"),
          cyl([29, sy, 22.5], 17.5, 6, "gray", axis="x", hollow=3), cyl([29, sy, 22.5], 4, 6, "black", axis="x"),
          box([31, sy - 16, 21.5], [2, 32, 2], "gray"), box([31, sy - 1, 6.5], [2, 2, 32], "gray"),
          cyl([20, sy, 22.5], 2, 24, "steel", axis="x"), box([21, sy - 4, 19], [6, 8, 7], "black"), box([37, sy - 4, 19], [6, 8, 7], "black")]
    cw = by(TOP - 1) + 4                                     # the car is down, so the counterweight hangs at the top door
    o += [box([16, cw, 2], [32, 62, 7], "weights"), box([15, cw - 3, 1], [34, 4, 9], "gray"), box([15, cw + 61, 1], [34, 4, 9], "gray"),
          box([15, cw, 1], [2, 62, 9], "gray"), box([47, cw, 1], [2, 62, 9], "gray"), box([29, cw + 65, 3], [6, 4, 5], "gray")]
    for i in range(3):
        o += [box([29 + 2 * i, by(B3) + 64, 39], [1, sy - by(B3) - 64, 1], "black"), box([29 + 2 * i, cw + 69, 5], [1, sy - cw - 69, 1], "black")]
    for name, fy, lit in SEALED:
        o += sealed_door(name, by(fy), lit)
    # lamp at the head on the south wall
    o += [box([32, by(HEAD - 3), 78], [16, 16, 2], "gray", hollow=2, open="z"), box([34, by(HEAD - 3) + 5, 79], [12, 1, 1], "gray"), box([34, by(HEAD - 3) + 10, 79], [12, 1, 1], "gray")]
    # the doorway at B3, in the wall block east of the shaft: reveal, sill plate, one leaf dragged half shut
    f = by(B3)
    o += [box([64, f, 16], [16, 48, 1], "gray"), box([64, f, 63], [16, 48, 1], "gray"), box([64, f + 45, 16], [16, 3, 48], "gray"), box([64, f, 16], [16, 1, 48], "plate"),
          box([70, f + 1, 50], [2, 44, 13], "plate"), box([70, f + 1, 17], [2, 44, 3], "plate"), box([70, f + 1, 49], [2, 44, 1], "black")]
    # pit: two buffers under the car, one under the counterweight, ice on the floor
    o += [cyl([x, 0, 40], 3, 36, "gray") for x in (20, 46)] + [cyl([x, 36, 40], 4.5, 3, "rubber") for x in (20, 46)] + [cyl([32, 0, 5.5], 3, 30, "gray")]
    o.append(expr([0, 0, 0], [64, 4, 80], "y < 2+step(0.7,rand(floor(x/3),floor(z/3)))", "ice", op="keep"))
    return o


def car(rng):
    """The car at B3: platform, two side walls, bar gate shut on the west, east gate up, sling and crosshead, the roof
    hatch open over the crates someone piled up to reach it."""
    f = by(B3)
    o = [box([5, f - 6, 14], [58, 6, 52], "gray"), box([5, f - 1, 16], [3, 1, 48], "hazard_z"), box([60, f - 1, 16], [3, 1, 48], "hazard_z"),
         box([5, f, 14], [58, 48, 2], "plate"), box([5, f, 64], [58, 48, 2], "plate"),
         box([5, f, 14], [58, 7, 2], "gray"), box([5, f, 64], [58, 7, 2], "gray"), box([5, f + 48, 14], [58, 3, 52], "gray")]
    for y in (f + 13, f + 29):
        o += [box([6, y, 16], [56, 3, 1], "wood_d"), box([6, y, 63], [56, 3, 1], "wood_d")]
    o += [box([5, f, 16 + 4 * i], [1, 48, 1], "gray") for i in range(12)] + [box([5, f + 22, 16], [1, 2, 48], "gray"), box([5, f + 44, 16], [1, 4, 48], "gray")]
    o += [box([59, f + 42, 16], [4, 6, 48], "gray"), box([62, f, 16], [1, 42, 1], "gray"), box([62, f, 63], [1, 42, 1], "gray")]
    o += [box([30, f - 6, 12], [4, 62, 2], "steel"), box([30, f - 6, 66], [4, 62, 2], "steel"), box([29, f + 55, 9], [6, 6, 62], "steel"),
          box([28, f + 61, 36], [8, 3, 8], "black")]
    o += [box([29, y, z], [6, 4, 5], "black") for y in (f - 8, f + 52) for z in (9, 66)]
    # hatch, its rim, the lid standing against the gate housing
    o += [cut([44, f + 47, 48], [14, 5, 14]), box([43, f + 51, 47], [16, 1, 1], "steel"), box([43, f + 51, 62], [16, 1, 1], "steel"),
          box([43, f + 51, 47], [1, 1, 16], "steel"), box([58, f + 51, 47], [1, 1, 16], "steel"), box([59, f + 51, 48], [1, 14, 14], "plate")]
    o += [group(crate("", 16, 17, 14), move=[27, f, 48]), group(crate("", 14, 17, 14), move=[44, f, 48]), group(crate("", 14, 17, 14), move=[44, f + 17, 48])]
    # the load that never left: a pallet with a crate; panel by the east gate; a torch dropped on the roof
    o += [group(pallet(26, 16) + [group(crate("BOREAS", 23, 16, 14), move=[1.5, 4, 1])], move=[10, f, 19]),
          box([48, f + 18, 16], [10, 14, 1], "black"), box([50, f + 28, 17], [2, 2, 1], "led_y"), box([54, f + 28, 17], [2, 2, 1], "lgray"),
          box([50, f + 24, 17], [2, 2, 1], "lgray"), box([54, f + 24, 17], [2, 2, 1], "lgray"), box([50, f + 20, 17], [6, 2, 1], "led_r"),
          box([14, f + 51, 28], [6, 2, 2], "black"), box([20, f + 51, 28], [1, 2, 2], "led_w")]
    # travelling cable from a junction box half way up, looping under the car
    o.append(path([[53, 504, 75.5], [53.5, 220, 75.5], [53.5, 44, 74.5], [48, 26, 66.5], [40.5, 52, 58.5]], 1.0, "black", ))
    return o


def growth(rng):
    """What grew up the shaft: clusters on the walls (two of them lit from inside the wall), rime, icicles."""
    top = by(HEAD + 1)
    o = []
    for x, y, z, rot, n, size in ((4, by(97), 30, [0, 0, -50], 7, 1.3),            # under the top sill, reaching for the door
                                  (34, by(90), 2, [70, 0, 0], 8, 1.6),             # north wall, round the counterweight rails
                                  (62, by(69) + 12, 40, [0, 0, 80], 6, 1.2),       # through the seam of the B2 doors
                                  (40, by(59), 78, [-65, 0, 0], 7, 1.4),           # south wall above the car
                                  (40, by(77), 77, [-50, 0, 20], 5, 1.0), (56, by(82), 6, [50, 0, 30], 4, 0.9), (56, by(62), 20, [0, 0, 60], 4, 0.8)):
        o.append(group(crystals(rng, n, size), move=[x, y, z], rotate=rot))
    more = "-0.14*smoothstep(520,0,y)"
    o += [expr([0, 0, 0], [64, top, 2], "noise(x/5,y/6)+0.12*rand(x,y)>0.74" + more, "rime", op="keep"),
          expr([0, 0, 78], [64, top, 2], "noise(x/5,y/6,5)+0.12*rand(x,y)>0.74" + more, "rime", op="keep"),
          expr([62, 128, 0], [2, top - 128, 80], "noise(z/5,y/6,9)+0.12*rand(z,y)>0.72", "rime", op="keep")]
    # the west wall: not on the ladder, not across the doorway
    sill = by(TOP)
    for at, size in (([0, 0, 0], [2, sill + 48, 16]), ([0, 0, 16], [2, sill, 32]), ([0, 0, 64], [2, sill + 48, 16]), ([0, sill + 48, 0], [2, top - sill - 48, 80])):
        o.append(expr(at, size, "noise((z+%d)/5,(y+%d)/6,13)+0.12*rand(z,y)>0.72" % (at[2], at[1]), "rime", op="keep"))
    for _ in range(26):
        y = 40 + 48 * rng.randrange(1, 18)
        x, z = rng.choice(((rng.randrange(13, 51), 10), (rng.randrange(13, 51), 10), (32, rng.randrange(70, 79))))
        n = rng.choice((5, 7, 10, 14, 20))
        o.append({"type": "line", "op": "keep", "from": [x + 0.5, y, z + 0.5], "to": [x + 0.5, y - n, z + 0.5], "r": 1.1 if n > 9 else 0.9, "r2": 0.4, "mat": "icicle"})
    return o


def shaft():
    """MALL frame. Dresses the well: fixtures, car, growth, lamps, ladder, and the shaft side of the top doorway."""
    rng = random.Random(SEED + 640)
    with frame("mall"):
        awake(SX1, SZ1, SX2, SZ2)
        clear([SX1, PIT, SZ1], [SX2, HEAD, SZ2])
        clear([SX2 + 1, B3, 105], [SX2 + 1, B3 + 2, 107])
        lamps = [(-64, HEAD - 3, SZ2 + 1), (-64, 90, SZ1 - 1), (-64, 59, SZ2 + 1)]      # head lamp; inside the two big clusters
        v = Vox()
        for name, fy, lit in SEALED:
            v.set(SX2 + 1, fy + 4, 106, DEAD)
            lamps += [(SX2 + 1, fy + 4, 106)] if lit else []
        v.flush("shaft lamps", updates=True)
        detail([SX1, PIT, SZ1], fixtures() + car(rng) + growth(rng), materials=M, name="lift shaft")
        # the doorway in the bay wall: reveal and sill plate, added to what the bay model left in these blocks
        reveal = [box([0, 0, 0], [16, 48, 1], "gray"), box([0, 0, 47], [16, 48, 1], "gray"), box([0, 45, 0], [16, 3, 48], "gray"), box([0, 0, 0], [16, 1, 48], "plate")]
        detail([SX1 - 1, TOP, 105], reveal, materials=M, edit=True, name="bay doorway")
        x, z, y1, y2 = LADDER
        blocks = [{"x": x, "y": y, "z": z, "block": "minecraft:ladder:5"} for y in range(y1, y2 + 1)]
        # the light in the car: two end rods end to end under the roof
        blocks += [{"x": -65, "y": B3 + 2, "z": 106, "block": "minecraft:end_rod[facing=east]"}, {"x": -64, "y": B3 + 2, "z": 106, "block": "minecraft:end_rod[facing=west]"}]
        call("set_blocks", {"blocks": blocks})
        light(lamps)


def lobby():
    """MALL frame. The lift lobby east of the car: door frame and sign, call panel, the end of the rail with its buffer
    stop, the level on the south wall, freight that was waiting. The lane along the west wall stays clear."""
    with frame("mall"):
        awake(LX1, SZ1, LX2, SZ2)
        clear([LX1, B3, SZ1], [LX2, B3 + 3, SZ2])
        o = [worn([6, 0, 0], [2, 1, 74], 1), worn([72, 0, 0], [2, 1, 74], 2), worn([6, 0, 72], [68, 1, 2], 3)]
        o += rail(0, 60, "z") + [box([31, 0, 60], [18, 9, 4], "red"), box([30, 5, 59], [20, 3, 6], "hazard_x")]
        # the door of the lift in the west wall
        o += [box([0, 0, 12], [2, 52, 4], "hazard_y"), box([0, 0, 64], [2, 52, 4], "hazard_y"), box([0, 48, 12], [2, 4, 56], "hazard_z"),
              box([0, 53, 18], [1, 9, 44], "black"), text("FREIGHT B3", [1, 55, 21], "yellow", facing="x", depth=1, mirror="z"),
              box([0, 22, 70], [2, 12, 6], "black"), box([2, 29, 72], [1, 2, 2], "led_r"), box([2, 24, 72], [1, 2, 2], "lgray"),
              box([2, 0, 14], [22, 1, 52], "hazard_x")]
        o.append(box([30, 62, 30], [20, 2, 20], "gray", hollow=2, open="y"))
        # pipes into the south wall, the level, the load notice
        o += [cyl([76, 40, 0], 2.5, 80, "pipe_r", axis="z"), cyl([77, 49, 0], 1.6, 80, "lgray", axis="z"), box([73, 36, 44], [7, 16, 1], "gray"),
              text("B3", [26, 24, 79], "yellow", pixel=4, depth=1, mirror="x"), box([24, 20, 79], [32, 2, 1], "yellow"),
              box([79, 14, 6], [1, 18, 36], "yellow"), text("MAX LOAD", [78, 23, 8], "black", facing="x", depth=1),
              text("4000 KG", [78, 16, 10], "black", facing="x", depth=1)]
        # freight: a crate on its pallet, empty pallets, an extinguisher, consignment notes on the floor
        o += [group(pallet(30, 20) + [group(crate(), move=[2, 4, 1], rotate=180, pivot=[13, 0, 9])], move=[49, 0, 50]),
              group(pallet(24, 18), move=[52, 0, 22]), group(pallet(24, 18), move=[53, 4, 23]), group(pallet(24, 18), move=[52, 8, 22], rotate=7),
              cyl([76.5, 3, 48], 2.5, 11, "red"), box([75.5, 14, 47], [2, 3, 2], "black"), box([78, 8, 46], [2, 2, 4], "gray"),
              box([26, 0, 68], [4, 1, 5], "paper", rotate=20), box([21, 1, 40], [5, 1, 4], "paper", rotate=50), box([56, 0, 44], [4, 1, 5], "paper", rotate=75)]
        detail([LX1, B3, SZ1], o, materials=M, edit=True, name="lift lobby")
        light([(LX1 + 2, B3 + 4, SZ1 + 2)])


# ---------------------------------------------------------------- tunnel
def tug():
    """Battery tug for the rail in the tunnel, lights at the low x end. 24 x 14 bits."""
    o = [box([0, 2, 0], [24, 3, 14], "black"), box([2, 5, 1], [13, 8, 12], "yellow"), box([2, 5, 1], [13, 2, 12], "hazard_x"),
         box([15, 5, 2], [8, 2, 10], "gray"), box([16, 7, 3], [6, 2, 8], "seat"), box([14, 5, 6], [2, 14, 2], "steel"), box([12, 18, 3], [3, 1, 8], "black"),
         box([1, 9, 3], [1, 3, 3], "led_w"), box([1, 9, 8], [1, 3, 3], "led_w"), box([24, 3, 6], [4, 1, 2], "steel")]
    return o + [cyl([x, 2, z], 2, 1, "rubber", axis="z") for x in (5, 19) for z in (0, 13)]


def wagon(load):
    o = [box([0, 3, 0], [26, 2, 14], "steel"), box([26, 3, 6], [4, 1, 2], "steel")] + [cyl([x, 2, z], 2, 1, "rubber", axis="z") for x in (5, 21) for z in (0, 13)]
    o += [box([x, 5, z], [1, 6, 1], "steel") for x in (0, 25) for z in (0, 13)]
    return o + [group(load, move=[2, 5, 1])]


def turntable():
    """Wagon turntable in the corner, flush with the floor and set north-south: deck, rim, the rails across it, lock lever."""
    return [cyl([40, 0, 40], 26, 1, "yellow", hollow=2), cyl([40, 0, 40], 23, 1, "gray"), cyl([40, 0, 40], 23, 2, "steel", hollow=2),
            box([33, 0, 18], [2, 2, 44], "steel"), box([45, 0, 18], [2, 2, 44], "steel"), box([35, 1, 26], [10, 1, 2], "black"), box([35, 1, 52], [10, 1, 2], "black"),
            cyl([40, 0, 40], 3, 3, "black"), cyl([40, 3, 40], 1.5, 1, "steel"),
            box([56, 0, 22], [3, 2, 3], "black"), line([57.5, 2, 23.5], [61.5, 11, 20.5], 0.75, "red"), sphere([61.5, 12, 20.5], 1.5, "black")]


def tunnel():
    """WORLD frame. The old tunnel from the corner to the shutter: turntable and signs, rail, ribs, tray, pipes, lamps, the
    plant room door, bulkhead 2, the body, the breach, the shutter housing, frost."""
    rng = random.Random(SEED + 641)
    n = tx(TX2 + 1)                                          # length in bits
    awake(TX1, TZ1, TX2, TZ2)
    clear([TX1, B3, TZ1], [TX2, B3 + 3, TZ2])
    v = Vox()
    for x, alive in LAMPS.items():
        v.set(x, B3 + 4, 106, DEAD)
    for x in range(BREACH[0], BREACH[1] + 1):                # the hole in the north wall: ice, and a light behind the crystals
        for y in range(B3, B3 + 3):
            v.set(x, y, TZ1 - 1, "minecraft:packed_ice")
    v.flush("tunnel lamps", updates=True)
    lamps = [(x, B3 + 4, 106) for x, alive in LAMPS.items() if alive] + [(BREACH[0] + 1, B3 + 1, TZ1 - 1)]
    bx, br = tx(BULKHEAD), tx(BREACH[0])
    # floor: edge lines round the corner, the turntable, the rail with a buffer stop at the shutter, hatching there
    o = [worn([6, 0, 6], [n - 30, 1, 2], 4), worn([6, 0, 8], [2, 1, 72], 5), worn([74, 0, 72], [n - 98, 1, 2], 6), box([72, 0, 72], [2, 1, 8], "yellow"),
         box([n - 24, 0, 8], [24, 1, 64], "hazard_x")]
    o += rail(63, n - 32, "x") + rail(63, 80, "z") + turntable()
    o += [box([n - 32, 0, 31], [4, 9, 18], "red"), box([n - 33, 5, 30], [6, 3, 20], "hazard_z")]
    # ribs, cable tray on the north wall and round to the west wall, two pipes on the south wall and round to the east wall
    for x in [82] + list(range(124, n - 16, 64)):
        if abs(x - bx) > 40 and not br - 16 < x < br + 64:
            o += [box([x, 0, 0], [4, 60, 2], "gray"), box([x, 0, 78], [4, 60, 2], "gray"), box([x, 60, 0], [4, 4, 80], "gray")]
    o += [box([0, 46, 0], [n, 1, 8], "gray"), box([7, 47, 7], [n - 7, 2, 1], "gray"),
          box([1, 47, 1], [n - 1, 2, 2], "black"), box([3, 47, 3], [n - 3, 1, 2], "blue"), box([5, 47, 5], [n - 5, 1, 1], "yellow"),
          box([0, 46, 8], [8, 1, 72], "gray"), box([7, 47, 8], [1, 2, 72], "gray"),
          box([1, 47, 1], [2, 2, 79], "black"), box([3, 47, 3], [2, 1, 77], "blue"), box([5, 47, 5], [1, 1, 75], "yellow")]
    o += [box([x, 40, 0], [2, 6, 7], "gray") for x in range(28, n, 64)] + [box([0, 40, 44], [7, 6, 2], "gray")]
    o += [cyl([76, 40, 76], 2.5, n - 76, "pipe_r", axis="x"), cyl([77, 49, 77], 1.6, n - 77, "lgray", axis="x"),
          cyl([76, 40, 76], 2.5, 4, "pipe_r", axis="z"), cyl([77, 49, 77], 1.6, 3, "lgray", axis="z"),
          box([73, 37, 73], [6, 6, 6], "pipe_r"), box([75, 47, 75], [4, 4, 4], "lgray")]
    o += [box([x, 36, 73], [1, 16, 7], "gray") for x in range(108, n, 64)]
    o += [{"type": "torus", "center": [tx(-38), 40, 71], "axis": "z", "R": 3.5, "r": 0.9, "mat": "red"}, box([tx(-38) - 1, 39, 71], [2, 2, 3], "steel")]
    for x, alive in LAMPS.items():
        o.append(box([tx(x) - 2, 62, 30], [20, 2, 20], "gray", hollow=2, open="y"))
        if not alive:
            o.append(line([tx(x) + 3, 62, 36], [tx(x) + 14, 51, 45], 1.0, "lgray"))
    # a plant room door in the north wall
    px = tx(-43)
    o += [box([px, 0, 0], [20, 36, 1], "plate"), box([px - 2, 0, 0], [2, 38, 2], "gray"), box([px + 20, 0, 0], [2, 38, 2], "gray"), box([px - 2, 36, 0], [24, 2, 2], "gray"),
          box([px + 16, 16, 1], [2, 1, 1], "black"), text("B3 PLANT", [px - 5, 39, 0], "yellow", depth=1)]
    # the bulkhead: frame across the tunnel, the door slid half open, stencils on both faces
    o += [box([bx, 0, 0], [12, 64, 14], "gray"), box([bx, 0, 66], [12, 64, 14], "gray"), box([bx, 50, 14], [12, 14, 52], "gray"), box([bx, 0, 14], [12, 1, 52], "hazard_z"),
          box([bx - 1, 0, 12], [1, 52, 2], "hazard_y"), box([bx - 1, 0, 66], [1, 52, 2], "hazard_y"), box([bx - 1, 50, 12], [1, 2, 56], "hazard_z"),
          box([bx + 4, 1, 14], [5, 49, 26], "plate"), box([bx + 4, 1, 38], [5, 49, 2], "hazard_y"),
          cyl([bx + 3, 34, 26], 4, 7, "tint", axis="x"), {"type": "torus", "center": [bx + 3, 20, 26], "axis": "x", "R": 4, "r": 0.9, "mat": "red"},
          box([bx - 1, 54, 18], [1, 9, 44], "black"), text("BULKHEAD 2", [bx - 2, 56, 21], "yellow", facing="x", depth=1),
          box([bx + 12, 54, 22], [1, 9, 36], "black"), text("LIFT B3", [bx + 13, 56, 27], "yellow", facing="x", depth=1, mirror="z")]
    # east of it: someone who did not reach the door, what he carried
    o += [group(hazmat_body(), move=[tx(-19), 1, 68], rotate=[0, 195, 0]), box([tx(-22), 1, 54], [5, 1, 4], "white"), box([tx(-22) + 9, 1, 60], [3, 3, 5], "yellow"),
          box([tx(-22) + 9, 4, 61], [3, 1, 1], "led_r")]
    # the breach: crystals through the north wall, rubble of the lining, the tray torn, its cables hanging
    o += [cut([br - 4, 40, 0], [56, 12, 10]), path([[br - 4, 47, 2], [br + 10, 22, 8], [br + 20, 3, 15]], 1.0, "black"),
          path([[br + 52, 47, 3], [br + 46, 30, 7], [br + 47, 16, 9]], 1.0, "blue"),
          group(crystals(rng, 10, 1.7), move=[br + 24, 20, 1], rotate=[78, 0, 0]), group(crystals(rng, 6, 0.9), move=[br + 44, 0, 12]),
          group(crystals(rng, 4, 0.7), move=[br + 2, 0, 9])]
    for _ in range(10):
        o.append(box([br - 8 + rng.uniform(0, 70), 0, rng.uniform(4, 40)], [rng.choice((3, 4, 6)), rng.choice((2, 3, 4)), rng.choice((3, 5))], "conc_d", rotate=rng.uniform(0, 90)))
    # small growth hanging from the tray west of the bulkhead, more on the floor east of it
    for x in (40, 150, 260, 345, 430, 500):
        o.append(group(crystals(rng, 3, 0.5), move=[x + rng.uniform(-8, 8), 46, 4], rotate=[180 + rng.uniform(-25, 25), 0, rng.uniform(-25, 25)]))
    for _ in range(9):
        o.append(group(crystals(rng, rng.choice((2, 3, 4)), rng.uniform(0.4, 0.8)), move=[rng.uniform(bx + 30, n - 40), 0, rng.choice((rng.uniform(3, 20), rng.uniform(68, 74)))]))
    # the east end: shutter housing with the sign, beacon, notice, cartons
    o += [box([n - 8, 50, 2], [8, 12, 76], "gray"), box([n - 9, 51, 0], [9, 13, 2], "black"), box([n - 9, 51, 78], [9, 13, 2], "black"),
          text("GATE HALL", [n - 9, 54, 22], "yellow", facing="x", depth=1), box([n - 12, 44, 4], [3, 4, 3], "amber")]
    for i in range(6):
        w, h, d = rng.choice((10, 12, 14)), rng.choice((8, 10, 12)), rng.choice((8, 10))
        o.append(box([tx(2) + (i % 3) * 15 + rng.uniform(-1, 1), (i // 3) * 12, 79 - d - (6 if i // 3 else 0)], [w, h, d], "card"))
    # frost in flat sheets with ragged edges, more of it and thicker towards the hall, where the snow of the ring drifts
    # in under the shutter; on the walls it creeps up from the floor
    N, T = "(noise(x/9,z/9)+0.3*rand(x,z))", "(0.95-0.5*x/%d)" % n
    o += [expr([0, 0, 0], [n, 6, 80], "y < step(%s,%s)+step(%s+0.28,%s)+step(%s+0.5,%s)+step(%d+50*rand(floor(z/5),3),x)*(1+step(0.55,rand(floor(x/3),floor(z/3))))"
               % (T, N, T, N, T, N, n - 130), "frost", op="keep"),
          expr([0, 0, 0], [n, 64, 2], "noise(x/5,y/5)+0.15*rand(x,y)>0.86-0.3*smoothstep(30,0,y)-0.3*x/%d" % n, "rime", op="keep"),
          expr([80, 0, 78], [n - 80, 64, 2], "noise(x/5,y/5,7)+0.15*rand(x,y)>0.86-0.3*smoothstep(30,0,y)-0.3*x/%d" % n, "rime", op="keep"),
          expr([0, 0, 2], [2, 64, 78], "noise(z/5,y/5,3)+0.15*rand(z,y)>0.86-0.3*smoothstep(30,0,y)", "rime", op="keep")]
    o.append(cut([n - 12, 1, 8], [12, 5, 64]))               # swept where the shutter comes down, so a man can pass under it
    # the notices go on last, so the rime stops at their edges and they can be read
    o += [cut([tx(1), 22, 0], [63, 18, 2]), box([tx(1), 22, 0], [63, 18, 1], "yellow"),
          text("NO ENTRY DURING", [tx(1) + 2, 32, 1], "black"), text("GATE OPERATION", [tx(1) + 4, 25, 1], "black")]
    # the corner: which way is what, read from the leg you come out of
    o += [cut([0, 33, 20], [2, 9, 41]), box([0, 33, 20], [1, 9, 41], "black"), text("< LIFT B3", [1, 35, 23], "yellow", facing="x", depth=1, mirror="z"),
          cut([17, 33, 0], [47, 9, 2]), box([17, 33, 0], [47, 9, 1], "black"), text("GATE HALL >", [19, 35, 1], "yellow", depth=1),
          cut([1, 11, 0], [16, 14, 2]), text("B3", [2, 14, 0], "yellow", pixel=2, depth=1), box([1, 11, 0], [16, 2, 1], "yellow")]
    detail([TX1, B3, TZ1], o, materials=M, name="lift tunnel")
    light(lamps)


# ---------------------------------------------------------------- mouth
def mouth():
    """WORLD frame. The shutter in the head wall, jammed two blocks up with its south corner torn out of the guide; sign
    and beacon on the hall side."""
    o = [box([4, 0, 0], [8, 48, 2], "gray"), box([4, 0, 78], [8, 48, 2], "gray"), box([6, 34, 2], [3, 14, 76], "shutter"), box([5, 32, 2], [5, 3, 76], "hazard_z"),
         {"type": "prism", "op": "cut", "points": [[78, 30], [52, 30], [78, 46]], "axis": "x", "from": 3, "depth": 8}]
    detail([HW, B3, TZ1], o, materials=M, name="shutter")
    sign = [box([0, 1, 9], [1, 9, 62], "black"), text("B3 FREIGHT LIFT", [1, 3, 11], "yellow", facing="x", depth=1, mirror="z"),
            box([0, 11, 37], [1, 5, 6], "black"), box([1, 11, 38], [3, 4, 4], "amber")]
    detail([HW + 1, B3 + 3, TZ1], sign, materials=M, edit=True, name="hall side sign")


# ---------------------------------------------------------------- link
class Leg(object):
    """One stretch of the link while it is built. Bits are counted from the north-west floor corner of the stretch:
    x 0..80 from the west wall to the east wall, z southwards. The lane x 8..19 along the west wall stays walkable."""

    def __init__(self, name, z1, z2):
        self.name, self.z1, self.z2, self.L = name, z1, z2, (z2 - z1 + 1) * 16
        self.off = (z1 - LZ1) * 16                           # bits from the north end of the link
        self.rng = random.Random(SEED + 650 + z1)
        self.v, self.lamps = Vox(), []                       # normal blocks: dead lamps, niche, cavity; light sources
        self.o, self.late = [], []                           # the set piece: drawn before the frost, after it
        self.gap, self.bare = [], []                         # bit ranges without ribs, tray, clamps, lamps / without rail, lines, frost
        self.tray_end = self.L

    def gz(self, z):
        return (z - self.z1) * 16


def leg_base(s):
    """What every stretch has: edge lines, rail, ribs, the tray on the west wall, the pipes on the east wall, lamps."""
    L, rng, o = s.L, s.rng, []
    for a, b in spans(L, s.bare):
        o += [worn([6, 0, a], [2, 1, b - a], 7), worn([72, 0, a], [2, 1, b - a], 8)] + rail(a, b, "z")
    for zw in range(s.z1, s.z2 + 1):
        k, m = s.gz(zw), (zw - LZ1) % 4
        if not free(k, s.gap):
            continue
        if m == 2:                                           # rib: posts, beam, haunches, foot plates
            o += [box([0, 0, k + 6], [2, 60, 4], "gray"), box([78, 0, k + 6], [2, 60, 4], "gray"), box([0, 60, k + 6], [80, 4, 4], "gray"),
                  box([2, 56, k + 7], [3, 4, 2], "gray"), box([75, 56, k + 7], [3, 4, 2], "gray"),
                  box([0, 0, k + 5], [4, 1, 6], "black"), box([76, 0, k + 5], [4, 1, 6], "black")]
        if m == 0 and k + 14 <= s.tray_end:
            o.append(box([0, 40, k + 12], [7, 6, 2], "gray"))
        if m == 1:                                           # pipe clamp, rust run down the wall under some
            o.append(box([73, 36, k + 12], [7, 16, 1], "gray"))
            if rng.random() < 0.45:
                n = rng.randrange(6, 22)
                o.append(box([79, 36 - n, k + 12], [1, n, 1], "rust"))
        if (zw - LZ1) % 8 == 5:
            o.append(cyl([76, 40, k + 4], 3.5, 2, "pipe_r", axis="z"))
        if zw in LINK_LAMPS:
            s.v.set(LX1 + 2, B3 + 4, zw, DEAD)
            s.lamps += [(LX1 + 2, B3 + 4, zw)] if LINK_LAMPS[zw] else []
            o.append(box([30, 62, k - 2], [20, 2, 20], "gray", hollow=2, open="y"))
            if not LINK_LAMPS[zw] and rng.random() < 0.4:
                o.append(line([36, 62, k + 3], [45, 51, k + 14], 1.0, "lgray"))
    for a, b in spans(min(L, s.tray_end), s.gap):
        o += [box([0, 46, a], [8, 1, b - a], "gray"), box([7, 47, a], [1, 2, b - a], "gray"),
              box([1, 47, a], [2, 2, b - a], "black"), box([3, 47, a], [2, 1, b - a], "blue"), box([5, 47, a], [1, 1, b - a], "yellow")]
    return o + [cyl([76, 40, 0], 2.5, L, "pipe_r", axis="z"), cyl([77, 49, 0], 1.6, L, "lgray", axis="z")]


def leg_frost(s):
    """Frost in flat sheets with ragged edges and rime on the walls: none at the lift, more towards the corner. Icicles
    under the pipes and the tray."""
    L, rng, total, o = s.L, s.rng, (LZ2 + 1 - LZ1) * 16, []
    for a, b in spans(L, s.bare):
        zg = "(z+%d)" % (s.off + a)
        N, T = "(noise(x/9,%s/9)+0.3*rand(x,%s))" % (zg, zg), "(1.5-0.55*clamp(1-%s/%d.0,0,1))" % (zg, total)
        o.append(expr([0, 0, a], [80, 2, b - a], "y < step(%s,%s)+step(%s+0.28,%s)" % (T, N, T, N), "frost", op="keep"))
    zg = "(z+%d)" % s.off
    for x0, seed in ((0, 3), (78, 7)):
        o.append(expr([x0, 0, 0], [2, 64, L], "noise(%s/5,y/5,%d)+0.15*rand(%s,y)>1.2-0.3*smoothstep(30,0,y)-0.5*clamp(1-%s/%d.0,0,1)"
                      % (zg, seed, zg, zg, total), "rime", op="keep"))
    for k in range(4, L - 2, 6):
        f = 1 - (k + s.off) / float(total)
        for x, y, ok in ((76.5, 37.5, True), (7.5, 46, free(k, s.gap) and k < s.tray_end)):
            if ok and rng.random() < 0.3 * f:
                n = rng.choice((4, 6, 8, 11, 15))
                o.append({"type": "line", "op": "keep", "from": [x, y, k + 0.5], "to": [x, y - n, k + 0.5], "r": 1.1 if n > 9 else 0.9, "r2": 0.4, "mat": "icicle"})
    return o


def leg_marks(s):
    """Distance to the lift, stencilled on the west wall every 20 blocks. Drawn after the rime so it can be read."""
    o = []
    for zw in MARKS:
        if s.z1 + 2 <= zw <= s.z2 - 1:
            k = s.gz(zw) - 22
            o += [cut([0, 24, k], [2, 11, 45]), box([0, 24, k], [1, 11, 45], "black"), box([1, 25, k + 1], [1, 1, 43], "yellow"),
                  text("< LIFT %03d" % (LZ2 + 1 - zw), [1, 28, k + 3], "yellow", facing="x", depth=1, mirror="z")]
    return o


DRAG = ((66, 226.2), (69, 229.5), (63, 233.0), (60, 238.5), (45, 243.5), (31, 247.5), (27, 250.2))   # bit x, world z: from the spill to the stretcher


def drag(s):
    """The part of the drag marks inside this stretch: two heel lines, and what dripped."""
    o = []
    for (xa, za), (xb, zb) in zip(DRAG, DRAG[1:]):
        lo, hi = max(za, s.z1), min(zb, s.z2 + 1)
        if lo >= hi:
            continue
        (pxa, pza), (pxb, pzb) = [(xa + (xb - xa) * (q - za) / (zb - za), (q - s.z1) * 16) for q in (lo, hi)]
        for d in (-2, 2):
            o.append(line([pxa + d, 0.5, pza], [pxb + d, 0.5, pzb], 0.75, "black"))
        n = max(1, int((hi - lo) * 16 / 9))
        for i in range(n):
            if s.rng.random() < 0.6:
                t = (i + 0.5) / n
                o.append(box([int(pxa + (pxb - pxa) * t) + s.rng.choice((-1, 0, 1)), 0, int(pza + (pzb - pza) * t)], [2, 1, 2], "blood_dry"))
    return o


def growth_leg(s):
    """109..130. What came through the breach has crept round the corner, along the tray and the pipes."""
    rng, g = s.rng, s.gz
    s.lamps.append((LX2 + 1, B3 + 1, 119))                   # behind the big cluster on the east wall
    o = [group(crystals(rng, 9, 1.5), move=[79, 24, g(119) + 8], rotate=[0, 0, 90]),
         group(crystals(rng, 5, 0.9), move=[40, 62, g(116) + 8], rotate=[180, 0, 0])]
    for zw in range(110, 131, 3):                            # hanging from the tray, smaller southwards
        o.append(group(crystals(rng, 3, 0.6 - 0.01 * (zw - 110)), move=[4 + rng.uniform(-1, 1), 46, g(zw) + rng.uniform(0, 16)],
                       rotate=[180 + rng.uniform(-20, 20), 0, rng.uniform(-20, 20)]))
    for i in range(12):                                      # on the floor east of the lane, thinning southwards
        zw = 109.5 + 20 * (i / 12.0) ** 1.5
        o.append(group(crystals(rng, rng.choice((2, 3, 4)), rng.uniform(0.45, 0.95 - 0.02 * (zw - 109))), move=[rng.uniform(42, 74), 0, g(zw)]))
    for zw in (111.5, 114, 123, 127.5):                      # on the pipes
        o.append(group(crystals(rng, 3, 0.6), move=[76, 42, g(zw)], rotate=[0, 0, 60]))
    s.o += o


def seal_leg(s):
    """131..152. A sheet across the tunnel to stop the growth, torn off its west post; south of it what the crew left."""
    rng, g = s.rng, s.gz
    k = g(144)
    o = [box([2, 0, k], [3, 60, 3], "wood"), box([75, 0, k], [3, 60, 3], "wood"), box([2, 57, k], [76, 3, 3], "wood"), box([40, 0, k], [2, 57, 3], "wood"),
         box([5, 0, k + 3], [70, 57, 1], "tarp"),
         expr([5, 0, k + 3], [26, 57, 1], "x < 22-6*rand(floor(y/4),5)-0.6*max(0,y-30)", op="cut"),
         box([9, 0, k + 8], [15, 1, 24], "tarp", rotate=14), box([14, 1, k + 14], [9, 1, 12], "tarp", rotate=-20),            # the torn piece on the floor
         line([75, 37, k + 5.5], [56, 1, k + 14.5], 1.0, "hazard_x"), box([49, 0, k + 13], [8, 1, 3], "hazard_x"),            # tape, snapped
         box([30, 39, k + 4], [45, 11, 1], "yellow"), text("QUARANTINE", [33, 42, k + 5], "black", depth=1),
         box([30, 31, k + 4], [45, 7, 1], "white"), text("NO ENTRY", [37, 32, k + 5], "red", depth=1)]
    b = g(147)
    o += [box([50, 0, b], [24, 3, 16], "gray", hollow=1, open="top"), box([51, 1, b + 1], [22, 1, 14], "ice"),                # boot bath, frozen
          cyl([58, 0, b + 30], 3, 10, "blue"), cyl([58, 10, b + 30], 1.5, 2, "black"), line([58.5, 11.5, b + 30.5], [66.5, 0.5, b + 36.5], 0.75, "black"),
          cyl([70, 0, b + 46], 5, 15, "yellow"), cyl([70, 6, b + 46], 5.4, 2, "black", hollow=1), cyl([70, 15, b + 46], 4, 1, "black")]
    for zz in (b + 20, b + 60):                              # two suits hung over the pipe
        o += [box([75, 16, zz], [3, 20, 9], "hazmat"), box([75, 2, zz], [3, 14, 4], "hazmat"), box([75, 2, zz + 5], [3, 14, 4], "hazmat"),
              box([75, 36, zz + 2], [3, 6, 5], "hazmat"), box([74, 37, zz + 3], [1, 3, 3], "tint"), box([74, 0, zz], [4, 2, 4], "black"), box([74, 0, zz + 5], [4, 2, 4], "black")]
    o += [group(crystals(rng, 3, 0.6), move=[62, 0, g(138)]), group(crystals(rng, 2, 0.5), move=[48, 0, g(134)]),               # it got through
          group(crystals(rng, 3, 0.5), move=[4, 46, g(136)], rotate=[180, 0, 12]), group(crystals(rng, 2, 0.45), move=[4, 46, g(147) + 4], rotate=[190, 0, 0])]
    s.o += o


def fall_leg(s):
    """153..182. The roof came down on rows 162..169. Someone shored a way past it along the west wall and began to
    clear the heap onto a wagon."""
    rng, g = s.rng, s.gz
    fa, fb = g(162), g(170)
    zc, n = (fa + fb) // 2, fb - fa
    s.gap.append((fa, fb))
    for zw in range(162, 170):                               # the cavity: the ceiling and up to three blocks of rock
        d = abs(zw - 165.5)
        for x in range(LX1 + 1, LX2 + 1):                    # the lining held over the west row
            for i in range((3 if d < 1.6 else 2 if d < 2.6 else 1) - (1 if rnd(x, zw, 64) < 0.3 else 0)):
                s.v.set(x, B3 + 4 + i, zw, AIR)
    o, tops = [], {}
    for zi in range(fa, fb, 8):                              # the heap: columns of loose rock, highest in the middle and against the east wall
        H = max(7.0, 62 * (1 - abs((zi + 4 - zc) / (n / 2.0)) ** 1.4))
        for xi in range(24, 80, 8):
            tops[xi, zi] = h = max(3, int(H * (0.42 + 0.58 * min(1.0, (xi - 24) / 30.0)) + rng.uniform(-6, 4)))
            o.append(box([xi, 0, zi], [8, h, 8], "rubble"))
    for _ in range(70):                                      # slabs of the lining and blocks of rock lying on it
        xi, zi = rng.randrange(24, 80, 8), rng.randrange(fa, fb, 8)
        o.append(box([xi + rng.uniform(-3, 3), tops[xi, zi] + rng.uniform(-3, 1), zi + rng.uniform(-3, 3)],
                     rng.choice(((14, 4, 10), (10, 5, 8), (8, 6, 7), (16, 3, 12), (6, 5, 6), (5, 4, 4))),
                     rng.choice(("conc_d", "conc_d", "stone", "conc")), rotate=[rng.uniform(-28, 28), rng.uniform(0, 90), rng.uniform(-28, 28)]))
    for _ in range(16):                                      # what rolled off it
        z = rng.choice((rng.uniform(fa - 26, fa - 2), rng.uniform(fb, fb + 22)))
        o.append(box([rng.uniform(22, 74), 0, z], [rng.choice((3, 4, 6)), rng.choice((2, 3, 4)), rng.choice((3, 5))], rng.choice(("conc_d", "stone")), rotate=rng.uniform(0, 90)))
    for _ in range(9):                                       # reinforcement hanging out of the broken lining
        x, z = rng.uniform(22, 76), rng.uniform(fa + 8, fb - 8)
        o.append(line([x, 70, z], [x + rng.uniform(-6, 6), 70 - rng.uniform(10, 26), z + rng.uniform(-6, 6)], 0.75, "rust"))
    o += [box([18, 34, zc - 34], [62, 4, 4], "gray", rotate=[0, 28, -22]),                                                     # a rib beam on the heap
          path([[2.5, 47.5, fa - 1], [3.5, 30.5, fa + 2.5], [2.5, 12.5, fa + 1.5]], 1.0, "black"),                             # the tray's cables, torn
          path([[3.5, 47.5, fb + 1], [2.5, 34.5, fb - 2.5], [3.5, 22.5, fb - 1.5]], 1.0, "blue")]
    # the way past: a slot cut through the edge of the heap, timber frames, boards against the heap and overhead
    o.append(cut([4, 0, fa - 6], [19, 47, n + 12]))
    for k in range(fa - 4, fb + 4, 26):
        o += [box([4, 0, k], [3, 44, 3], "wood"), box([19, 0, k], [3, 44, 3], "wood"), box([3, 44, k], [20, 3, 3], "wood_d")]
    o += [box([22, y, fa - 6], [1, 6, n + 12], "wood_l") for y in (3, 12, 21, 30, 39)]
    o += [box([x, 47, fa - 6], [5, 1, n + 12], "wood_l") for x in (4, 10, 16)]
    o += [box([3, 48, zi], [20, rng.randrange(3, 13), 8], "rubble") for zi in range(fa + 8, fb - 8, 8)]
    # the work: a wagon half loaded, props and boards, a lamp on a tripod aimed at the heap, tools against the wall
    load = [box([0, 0, 0], [22, 6, 12], "rubble"), box([4, 6, 2], [9, 4, 7], "stone", rotate=20), box([14, 6, 4], [6, 3, 6], "conc_d", rotate=50)]
    t, fz = g(176), g(172)
    o.append(group(wagon(load), rotate=270, move=[33, 2, g(173) + 30]))
    o += [box([60 + 4 * i, 0, t], [3, 3, 46], "wood") for i in range(4)] + [box([62 + 4 * i, 3, t + 3], [3, 3, 46], "wood") for i in range(3)]
    o += [box([50, 0, t + 6], [8, 1, 38], "wood_l"), box([51, 1, t + 4], [8, 1, 38], "wood_l"), box([50, 2, t + 8], [8, 1, 38], "wood_l"),
          {"type": "dome", "center": [66, 6, t + 12], "r": 3.5, "mat": "yellow"},
          line([27, 30, fz], [22, 0.5, fz - 5], 0.75, "steel"), line([27, 30, fz], [32, 0.5, fz - 5], 0.75, "steel"), line([27, 30, fz], [27, 0.5, fz + 7], 0.75, "steel"),
          box([22, 30, fz - 2], [10, 7, 4], "yellow"), box([23, 31, fz - 3], [8, 5, 1], "led_w"),
          path([[27.5, 30.5, fz + 2.5], [28.5, 0.5, fz + 9.5], [24.5, 0.5, fz + 24.5]], 0.75, "black"), box([20, 0, fz + 24], [9, 6, 6], "black"),
          box([21, 6, fz + 25], [2, 1, 2], "red"), box([26, 6, fz + 25], [2, 1, 2], "lgray"),
          line([78.5, 30, t - 12.5], [70.5, 0.5, t - 12.5], 0.75, "wood"), box([67, 0, t - 15], [5, 1, 5], "steel"),
          line([78.5, 26, t - 20.5], [72.5, 0.5, t - 22.5], 0.75, "wood"), box([70, 0, t - 25], [2, 1, 9], "steel")]
    s.o += o


def dip_leg(s):
    """183..215. The floor slab sank on rows 204..213 and the seepage from a crack in the west wall froze in the hollow:
    a level sheet two bits under the floor, the rail and the edge lines gone under it."""
    rng, g = s.rng, s.gz
    d, n = g(204), 160
    s.bare.append((d + 4, d + n - 4))
    e1, e2 = "(4+7*rand(floor(x/5),1))", "(%d-7*rand(floor(x/5),2))" % (n - 4)
    o = [cut([0, -16, d], [80, 16, n]),
         expr([0, -16, d], [80, 16, n], "y < 16-6*clamp(min(z-%s,%s-z)/3,0,1)" % (e1, e2), "conc_d"),      # the slab, broken along two ragged lines
         expr([0, -16, d], [80, 14, n], "1", "seep", op="keep"),                                            # the sheet
         expr([0, -3, d + 14], [80, 1, n - 28], "rand(floor(x/4),floor(z/4))<0.45", "icicle", op="paint"),  # clear patches in it
         expr([0, 0, d - 12], [80, 1, 24], "z-12 < %s && rand(floor(x/2),floor(z/2)) < 0.1+0.05*z" % e1, "seep", op="keep"),      # what ran over the rims
         expr([0, 0, d + n - 12], [80, 1, 24], "z+%d > %s && rand(floor(x/2),floor(z/2)) < 0.1+0.05*(24-z)" % (n - 12, e2), "seep", op="keep")]
    for c in (34, 46):                                       # the rails go down into it
        o += [line([c, 1, d + 4], [c, -4, d + 15], 1.0, "steel"), line([c, 1, d + n - 4], [c, -4, d + n - 15], 1.0, "steel")]
    for zw in (207, 211):                                    # the ribs here stand on the sunken slab
        o += [box([0, -6, g(zw) + 6], [2, 6, 4], "gray"), box([78, -6, g(zw) + 6], [2, 6, 4], "gray")]
    zi = g(208) + 8
    for i in range(-6, 7):                                   # the seep: a curtain of columns from under the tray down to the sheet
        mid = abs(i) < 3
        ln = 49 if mid else rng.randrange(14, 40 - 3 * abs(i))
        o.append({"type": "line", "from": [3 if mid else 2, 45, zi + 2.5 * i], "to": [4 if mid else 2, 45 - ln, zi + 2.5 * i],
                  "r": 1.6 if abs(i) < 4 else 1.1, "r2": 1.3 if mid else 0.4, "mat": "seep"})
    o += [box([0, -2, zi - 14], [7, 3, 28], "seep"), box([0, 1, zi - 9], [6, 3, 18], "seep"), box([0, 4, zi - 5], [5, 4, 10], "seep"),        # its foot, in steps
          box([0, 47, zi - 10], [8, 3, 20], "seep"),
          path([[0.5, 63.5, zi + 4.5], [0.5, 58.5, zi + 1.5], [0.5, 53.5, zi + 3.5], [0.5, 50.5, zi - 0.5]], 0.75, "black"),                 # the crack
          {"type": "dome", "center": [54, -2, d + 70], "r": 4, "mat": "yellow"},                                                              # frozen in: a helmet, a crate
          box([24, -6, d + 104], [14, 9, 12], "wood_l", rotate=[14, 30, 0]),
          box([28, 0, g(192)], [6, 2, 2], "yellow"), box([34, 0, g(192)], [1, 2, 2], "led_w"), box([44, 0, g(196) + 5], [16, 1, 16], "lgray", hollow=2, open="y", rotate=25)]
    s.o += o


def derail_leg(s):
    """216..241. The train came south over the ice. The last wagon left the rail where it comes out of the sheet and its
    crates went over the floor; tug and first wagon stopped a few blocks on. Somebody was dragged away from here."""
    rng, g = s.rng, s.gz
    a, b, c = g(217), g(221), g(224)
    o = [cut([45, 0, a], [2, 2, b - a]), path([[46, 1, a], [50.5, 1, a + 30], [46, 1, b]], 1.0, "steel"),                     # the east rail sprung out of its plates
         line([47.5, 0.5, a + 34], [58.5, 0.5, g(221) + 4], 0.75, "lgray"), line([35.5, 0.5, a + 40], [50.5, 0.5, g(222)], 0.75, "lgray")]   # wheel scores
    o.append(group(wagon([group(crate("BOREAS", 23, 13, 12), move=[1, 0, 1], rotate=9)]), rotate=244, move=[62, 0, g(223) + 6]))
    o += [group([group(crate("BOREAS", 23, 13, 12), rotate=[90, 0, 0], move=[0, 12, 0])], rotate=24, move=[50, 0, c + 10]),    # one on its side
          group(crate("BOREAS", 23, 13, 12), rotate=-38, move=[26, 0, g(230) + 8]),                                           # one thrown on, across the rail
          expr([58, 0, c + 26], [14, 1, 12], "rand(x,z) < 0.95-len(x-7,z-6)/8", "blood", op="keep"),
          line([44.5, 0.5, c + 36.5], [62.5, 6.5, c + 30.5], 0.75, "steel"),                                                   # the bar they levered it with
          box([70, 0, c + 38], [5, 2, 2], "yellow"), box([75, 0, c + 38], [1, 2, 2], "led_w")]
    q = c + 40                                               # one burst: boards, straw, the flasks that were in it
    o += [box([34, 0, q], [22, 1, 14], "wood_l", rotate=12), box([38, 1, q + 3], [2, 11, 13], "wood_l", rotate=12),
          expr([24, 0, q - 8], [36, 1, 40], "rand(x,z) < 0.75-len(x-18,z-20)/26", "straw", op="keep")]
    for _ in range(7):
        o.append(box([rng.uniform(26, 56), rng.choice((0, 1)), q + rng.uniform(-8, 26)], [rng.choice((10, 13)), 1, 2], rng.choice(("wood", "wood_l")), rotate=rng.uniform(0, 180)))
    o += [cyl([30, 0, q + 6], 2.5, 8, "plate"), cyl([30, 8, q + 6], 1.5, 2, "gray"), cyl([57, 0, q + 20], 2.5, 8, "plate"), cyl([57, 8, q + 20], 1.5, 2, "gray"),
          cyl([38, 2.5, q + 27], 2.5, 9, "plate", axis="x"), group(crystals(rng, 4, 0.55), move=[49, 1, q + 27]),              # one cracked, and it has started
          expr([36, 0, q + 16], [26, 1, 22], "rand(x,z) < 0.9-len(x-12,z-11)/13", "frost", op="keep")]
    zs = g(238)
    o += [group(tug(), rotate=270, move=[33, 2, zs]), group(wagon(crate("BOREAS", 23, 13, 12)), rotate=270, move=[33, 2, zs - 28])]
    s.o += o + drag(s)


def niche_leg(s):
    """242..261. An emergency niche in the west wall: the phone off its hook, the first aid box emptied on the floor,
    the stretcher they did not use. The drag marks end here."""
    g = s.gz
    for z in (250, 251, 252, 253):
        for y in range(B3 - 1, B3 + 4):
            s.v.set(LX1 - 2, y, z, CONC_D)
            if z in (251, 252) and B3 <= y <= B3 + 2:
                s.v.set(LX1 - 1, y, z, AIR)
    s.lamps.append((LX1 - 1, B3 + 3, 251))                   # the lit sign over it
    nz = g(251)
    o = [box([0, 0, nz - 3], [2, 46, 3], "hazard_ow"), box([0, 0, nz + 32], [2, 46, 3], "hazard_ow"),
         box([-16, 20, nz + 4], [3, 12, 8], "red"), box([-13, 28, nz + 5], [1, 2, 6], "black"), box([-13, 22, nz + 6], [1, 4, 4], "lgray"),
         line([-12.5, 27.5, nz + 6.5], [-12.5, 8.5, nz + 6.5], 0.5, "black"), box([-13, 2, nz + 5], [2, 6, 3], "black"),
         box([-16, 35, nz + 3], [1, 9, 15], "green"), text("SOS", [-15, 37, nz + 5], "white", facing="x", depth=1, mirror="z"),
         box([-16, 18, nz + 18], [4, 12, 11], "white"), box([-12, 20, nz + 22], [1, 8, 2], "green"), box([-12, 23, nz + 19], [1, 2, 8], "green"),
         box([-12, 11, nz + 18], [1, 7, 11], "white"),
         box([-15, 0, nz + 2], [9, 2, 13], "lblue"), box([-14, 2, nz + 4], [6, 1, 8], "blood_dry"),                           # a blanket
         cyl([-7, 0, nz + 21], 1.5, 3, "white"), cyl([-4, 0, nz + 26], 1.5, 3, "white"), box([-10, 0, nz + 25], [4, 1, 3], "paper"), box([-3, 0, nz + 16], [3, 1, 4], "paper"),
         box([-16, 4, nz + 12], [1, 13, 3], "blood_dry"), box([-15, 22, nz + 9], [1, 3, 2], "blood_dry"),
         box([0, 51, nz + 1], [1, 11, 14], "green"), text("SOS", [1, 54, nz + 2], "white", facing="x", depth=1, mirror="z"),
         box([21, 1, nz - 4], [10, 1, 38], "orange"), box([20, 0, nz - 8], [1, 2, 46], "steel"), box([31, 0, nz - 8], [1, 2, 46], "steel"),   # the stretcher
         box([23, 2, nz + 8], [5, 1, 8], "blood"), box([10, 0, nz + 6], [4, 1, 3], "paper", rotate=30), box([14, 0, nz + 20], [5, 1, 3], "blood_dry", rotate=60)]
    s.o += o + drag(s)
    s.late.append(cut([0, 0, nz], [2, 46, 32]))              # no rime across the opening


def power_leg(s):
    """262..279. The last stretch before the lobby: the tray ends in the lift's switch cabinet, freight stands along
    the east wall."""
    g, e = s.gz, s.L
    s.tray_end = e - 12
    c = g(268)
    s.o += [box([0, 6, e - 26], [5, 36, 22], "plate"), box([5, 8, e - 15], [1, 32, 1], "black"), box([5, 26, e - 12], [1, 3, 2], "black"),
            box([5, 30, e - 23], [1, 5, 5], "yellow"), box([5, 31, e - 21], [1, 3, 1], "black"), box([5, 36, e - 8], [1, 2, 2], "led_g"),
            box([1, 42, e - 18], [2, 5, 2], "black"), box([3, 42, e - 15], [2, 5, 2], "blue"), box([0, 42, e - 20], [5, 1, 10], "gray"),
            group(crate(), move=[50, 0, c]), group(crate("BOREAS", 22, 14, 16), move=[53, 18, c + 1], rotate=8),
            group(crate("", 20, 16, 16), move=[54, 0, c + 26]),
            group(pallet(30, 20) + [group(crate(), move=[2, 4, 1])], move=[46, 0, c + 60]),
            box([24, 0, c + 50], [4, 1, 5], "paper", rotate=35)]


LEGS = (("growth", 109, 130, growth_leg), ("seal", 131, 152, seal_leg), ("fall", 153, 182, fall_leg), ("dip", 183, 215, dip_leg),
        ("derail", 216, 241, derail_leg), ("niche", 242, 261, niche_leg), ("power", 262, 279, power_leg))


def leg_ops(name):
    z1, z2, piece = [l[1:] for l in LEGS if l[0] == name][0]
    s = Leg(name, z1, z2)
    piece(s)
    return s, leg_base(s) + s.o + leg_frost(s) + leg_marks(s) + s.late


def leg(name):
    """WORLD frame. One stretch of the link: empties it, sets its normal blocks, then the model. edit keeps the lining
    whole where a part of the model reaches into it."""
    s, ops = leg_ops(name)
    awake(LX1, s.z1, LX2, s.z2)
    clear([LX1, B3, s.z1], [LX2, B3 + 3, s.z2])
    s.v.flush("link %s" % name, updates=True)
    detail([LX1, B3, s.z1], ops, materials=M, edit=True, name="link " + name)
    light(s.lamps)


def link():
    for l in LEGS:
        leg(l[0])


# ---------------------------------------------------------------- walk
ROUTE = ((-63.2, 282.25), (-60.15, 282.25), (-60.15, 107.3), (9.6, 107.3))   # WORLD x, z at feet level B3: car, lobby, corner, mouth


def walk():
    """Ray casts along ROUTE at four heights from just above what a step takes to the top of the head, each on the
    centre line and at both shoulders. Prints every hit; a clear route prints none."""
    hits = 0
    for (xa, za), (xb, zb) in zip(ROUTE, ROUTE[1:]):
        ln = math.hypot(xb - xa, zb - za)
        nx, nz = (zb - za) / ln * 0.31, -(xb - xa) / ln * 0.31      # not 0.3: a whole number would be read as a block
        for h in (0.6, 1.0, 1.4, 1.85):
            for side in (-1, 0, 1):
                a, b = [xa + side * nx, B3 + h, za + side * nz], [xb + side * nx, B3 + h, zb + side * nz]
                r = call("raycast", {"from": a, "to": b, "max_distance": ln + 1})
                if r.get("hit"):
                    hits += 1
                    print("  HIT  %s -> %s  %s" % (a, b, json.dumps(r)[:260]), flush=True)
        print("  leg (%.2f, %.2f) -> (%.2f, %.2f): %.1f blocks checked" % (xa, za, xb, zb, ln), flush=True)
    print("walk: %s" % ("clear" if not hits else "%d rays blocked" % hits), flush=True)
    return hits


PARTS = {"carve_shaft": carve_shaft, "shaft": shaft, "lobby": lobby, "carve_tunnel": carve_tunnel, "tunnel": tunnel, "mouth": mouth,
         "carve_link": carve_link, "link": link, "alcove": alcove, "walk": walk}
for _l in LEGS:
    PARTS["link_" + _l[0]] = (lambda name: lambda: leg(name))(_l[0])
ZONES = {"shaftzone": ("carve_shaft", "shaft", "lobby"), "tunnelzone": ("carve_tunnel", "tunnel", "mouth"), "linkzone": ("carve_link", "link"),
         "carve": ("carve_shaft", "carve_tunnel", "carve_link")}
DEFAULT = ZONES["shaftzone"] + ZONES["tunnelzone"] + ZONES["linkzone"]

if __name__ == "__main__":
    for name in (sys.argv[1:] or DEFAULT):
        for part in ZONES.get(name, (name,)):
            PARTS[part]()
