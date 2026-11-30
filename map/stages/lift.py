"""Stage 64: the freight lift B3 and its tunnel. The lift door at the back of the receiving bay leads into a real shaft:
49 blocks down past two sealed landings to the car, which stands at the bottom with its roof hatch open. From there a
service tunnel runs east under the mall to the west end of the balcony in the gate hall.

The way down can be walked: through the gap in the bay door, onto the ladder at the south end of the sill, down to the
car roof, through the hatch, out of the east gate, along the tunnel, under the shutter.

Run after yard.py and portal.py: python3 lift.py [part ...]
parts: carve shaft tunnel mouth (default: all). carve empties the shaft and the tunnel and cuts the rock at the hall, so
run the other parts after it. yard.py bay rebuilds the bay side of the top door: run shaft after it.
"""
import random
import sys

import cave
import yard
from cave import LAB_Y
from cave_dress import hazmat_body
from common import G, SEED, Vox, call, clear, detail, fill
from kit import box, cut, cyl, expr, group, line, mats, path, text
from yard import CONC, CONC_D, crate, crystals, pallet

SX1, SX2, SZ1, SZ2 = -66, -63, 104, 108       # inside of the shaft: 4 deep, 5 wide. The tunnel has the same rows
TOP, B3 = G + 1, LAB_Y                        # feet levels of the two landings in use
PIT, HEAD = 48, 108                           # lowest and highest air level of the shaft
SEALED = (("B1", 85, False), ("B2", 69, True))   # landings on the way down in the east wall: name, feet level, lamp alive
TX1, TX2 = SX2 + 2, 5                         # the tunnel inside: x = -61..5, 4 high
HW = TX2 + 1                                  # head wall with the shutter; the rock east of it is cut back to the hall
LADDER = (SX1, 107, B3 + 4, TOP - 1)          # x, z, lowest and highest ladder block: from the car roof to the top sill
LAMPS = {-58: True, -50: True, -42: False, -34: False, -26: True, -18: False, -10: False, -2: True}   # ceiling lights: x, alive
BULKHEAD, BREACH = -27, (-15, -13)            # the pressure door half way; where the growth came through the north wall
LANTERN, DEAD, DECK = "minecraft:sea_lantern", "minecraft:concrete:15", "chisel:tyrian:7"

M = mats(yard.M, {
    "hazard_y": {"stripes": ["yellow", "black"], "axis": "y", "size": 4},
    "weights": {"stripes": ["gray", "black"], "axis": "y", "size": [5, 1]},
    "led_y": "chisel:antiblock:11", "led_w": "chisel:antiblock:15",
    "pipe_r": "minecraft:concrete:14",
    "rime": {"mix": [["minecraft:snow", 3], ["minecraft:packed_ice", 2], ["none", 2]], "scale": 1},     # on walls: lacy, not a sheet
})


def by(y):
    """Bit height of a world level in the shaft model."""
    return (y - PIT) * 16


def tx(x):
    """Bit x of a world x in the tunnel model."""
    return (x - TX1) * 16


# ---------------------------------------------------------------- carve
def lining(y):
    return CONC if (y - B3) % 8 == 7 else CONC_D           # a lighter ring beam every 8 blocks


def carve():
    """The shaft well, the tunnel and the head wall as normal blocks; then the rock between the head wall and the hall."""
    v = Vox()
    for x in range(SX1 - 1, SX2 + 2):
        for z in range(SZ1 - 1, SZ2 + 2):
            wall = not (SX1 <= x <= SX2 and SZ1 <= z <= SZ2)
            for y in range(PIT - 1, HEAD + 2):
                if x == SX1 - 1 and G <= y <= G + 5:
                    continue                                 # the back wall of the receiving bay is built by yard.bay
                v.set(x, y, z, lining(y) if wall or y in (PIT - 1, HEAD + 1) else "minecraft:air")
    for x in range(TX1, TX2 + 1):
        for z in range(SZ1 - 1, SZ2 + 2):
            for y in range(B3 - 1, B3 + 5):
                edge = z in (SZ1 - 1, SZ2 + 1) or y in (B3 - 1, B3 + 4)
                v.set(x, y, z, (CONC if y == B3 + 2 else CONC_D) if edge else "minecraft:air")
    for z in range(SZ1 - 2, SZ2 + 3):                        # head wall, one opening 5 wide and 3 high
        for y in range(B3 - 1, B3 + 7):
            v.set(HW, y, z, "minecraft:air" if SZ1 <= z <= SZ2 and B3 <= y <= B3 + 2 else CONC)
    for z in range(105, 108):                                # the two doorways of the lift
        for y in range(3):
            v.set(SX2 + 1, B3 + y, z, "minecraft:air")
            v.set(SX1 - 1, TOP + y, z, "minecraft:air")
    v.flush("lift shell")
    alcove()


def alcove():
    """Cuts the rock back between the head wall and the gate hall, rough like the hall, and extends the balcony deck
    into it. Stays out of the blocks that hold the balcony rail and the west stair (z = 109 and the rail row)."""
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
    fill([HW + 1, B3 - 1, SZ1], [12, B3 - 1, SZ2 - 1], DECK)
    fill([HW + 1, B3 - 1, SZ1], [HW + 1, B3 - 1, SZ2], "chisel:factory:6")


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
    o.append(expr([0, 0, 0], [64, 4, 80], "y < 1+2.4*noise(x/9,z/9)", "ice", op="keep"))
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
    o.append(path([[53, 504, 75.5], [53.5, 220, 75.5], [53.5, 44, 74.5], [48, 26, 66.5], [40.5, 52, 58.5]], 1.0, "black", smooth=True))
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
    o += [expr([0, 0, 0], [64, top, 2], "noise(x/5,y/6)>0.68" + more, "rime", op="keep"),
          expr([0, 0, 78], [64, top, 2], "noise(x/5,y/6,5)>0.68" + more, "rime", op="keep"),
          expr([62, 128, 0], [2, top - 128, 80], "noise(z/5,y/6,9)>0.66", "rime", op="keep")]
    # the west wall: not on the ladder, not across the doorway
    sill = by(TOP)
    for at, size in (([0, 0, 0], [2, sill + 48, 16]), ([0, 0, 16], [2, sill, 32]), ([0, 0, 64], [2, sill + 48, 16]), ([0, sill + 48, 0], [2, top - sill - 48, 80])):
        o.append(expr(at, size, "noise((z+%d)/5,(y+%d)/6,13)>0.66" % (at[2], at[1]), "rime", op="keep"))
    for _ in range(26):
        y = 40 + 48 * rng.randrange(1, 18)
        x, z = rng.choice(((rng.randrange(13, 51), 10), (rng.randrange(13, 51), 10), (32, rng.randrange(70, 79))))
        n = rng.choice((5, 7, 10, 14, 20))
        o.append({"type": "line", "op": "keep", "from": [x + 0.5, y, z + 0.5], "to": [x + 0.5, y - n, z + 0.5], "r": 1.1 if n > 9 else 0.9, "r2": 0.4, "mat": "icicle"})
    return o


def shaft():
    rng = random.Random(SEED + 640)
    clear([SX1, PIT, SZ1], [SX2, HEAD, SZ2])
    clear([SX2 + 1, B3, 105], [SX2 + 1, B3 + 2, 107])
    v = Vox()
    for name, fy, lit in SEALED:
        v.set(SX2 + 1, fy + 4, 106, LANTERN if lit else DEAD)
    v.set(-64, HEAD - 3, SZ2 + 1, LANTERN)
    v.set(-64, 90, SZ1 - 1, LANTERN)                         # inside the two big clusters
    v.set(-64, 59, SZ2 + 1, LANTERN)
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


def tunnel():
    rng = random.Random(SEED + 641)
    n = tx(TX2 + 1)                                          # length in bits
    clear([TX1, B3, SZ1], [TX2, B3 + 3, SZ2])
    v = Vox()
    for x, alive in LAMPS.items():
        v.set(x, B3 + 4, 106, LANTERN if alive else DEAD)
    for x in range(BREACH[0], BREACH[1] + 1):                # the hole in the north wall: ice, and a light behind the crystals
        for y in range(B3, B3 + 3):
            v.set(x, y, SZ1 - 1, LANTERN if (x, y) == (BREACH[0] + 1, B3 + 1) else "minecraft:packed_ice")
    v.flush("tunnel lamps", updates=True)
    bx, br = tx(BULKHEAD), tx(BREACH[0])
    # floor: edge lines, the rail with a buffer stop at each end, hatching at the lift and at the shutter
    o = [box([26, 0, 6], [n - 50, 1, 2], "yellow"), box([26, 0, 72], [n - 50, 1, 2], "yellow"),
         box([30, 0, 33], [n - 62, 2, 2], "steel"), box([30, 0, 45], [n - 62, 2, 2], "steel"),
         box([2, 0, 14], [22, 1, 52], "hazard_x"), box([n - 24, 0, 8], [24, 1, 64], "hazard_x")]
    for x in (26, n - 32):
        o += [box([x, 0, 31], [4, 9, 18], "red"), box([x - 1, 5, 30], [6, 3, 20], "hazard_z")]
    # ribs, cable tray on the north wall, two pipes on the south wall
    for x in range(60, n - 16, 64):
        if abs(x - bx) > 40 and not br - 16 < x < br + 64:
            o += [box([x, 0, 0], [4, 60, 2], "gray"), box([x, 0, 78], [4, 60, 2], "gray"), box([x, 60, 0], [4, 4, 80], "gray")]
    o += [box([4, 46, 0], [n - 4, 1, 8], "gray"), box([4, 47, 7], [n - 4, 2, 1], "gray"),
          box([4, 47, 1], [n - 4, 2, 2], "black"), box([4, 47, 3], [n - 4, 1, 2], "blue"), box([4, 47, 5], [n - 4, 1, 1], "yellow")]
    o += [box([x, 40, 0], [2, 6, 7], "gray") for x in range(28, n, 64)]
    o += [cyl([0, 40, 76], 2.5, n, "pipe_r", axis="x"), cyl([0, 49, 77], 1.6, n, "lgray", axis="x")]
    o += [box([x, 36, 73], [1, 16, 7], "gray") for x in range(44, n, 64)]
    o += [{"type": "torus", "center": [tx(-38), 40, 71], "axis": "z", "R": 3.5, "r": 0.9, "mat": "red"}, box([tx(-38) - 1, 39, 71], [2, 2, 3], "steel")]
    for x, alive in LAMPS.items():
        o.append(box([tx(x) - 2, 62, 30], [20, 2, 20], "gray", hollow=2, open="y"))
        if not alive:
            o.append(line([tx(x) + 3, 62, 36], [tx(x) + 14, 51, 45], 1.0, "lgray"))
    # lift lobby: frame and sign of the door, call panel, the level on the wall, a pallet waiting
    o += [box([0, 0, 12], [2, 52, 4], "hazard_y"), box([0, 0, 64], [2, 52, 4], "hazard_y"), box([0, 48, 12], [2, 4, 56], "hazard_z"),
          box([0, 53, 18], [1, 9, 44], "black"), text("FREIGHT B3", [1, 55, 21], "yellow", facing="x", depth=1, mirror="z"),
          box([0, 22, 70], [2, 12, 6], "black"), box([2, 29, 72], [1, 2, 2], "led_r"), box([2, 24, 72], [1, 2, 2], "lgray"),
          text("B3", [136, 22, 0], "yellow", pixel=4, depth=1), box([134, 18, 0], [32, 2, 1], "yellow"),
          group(pallet(30, 20) + [group(crate(), move=[2, 4, 1])], move=[30, 0, 3])]
    # the train on the rail: tug towards the lift, a wagon with a crate, a wagon with a burst dewar
    dewar = [cyl([0, 6, 6], 5.5, 20, "plate", axis="x"), cyl([20, 6, 6], 3, 3, "gray", axis="x"), box([4, 0, 2], [3, 3, 8], "gray"), box([14, 0, 2], [3, 3, 8], "gray"),
             group(crystals(rng, 4, 0.6), move=[9, 10, 6])]
    o += [group(tug(), move=[tx(-47), 2, 33]), group(wagon(crate("BOREAS", 23, 13, 12)), move=[tx(-47) + 28, 2, 33]), group(wagon(dewar), move=[tx(-47) + 58, 2, 33])]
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
    o += [cut([br - 4, 40, 0], [56, 12, 10]), path([[br - 4, 47, 2], [br + 10, 22, 8], [br + 20, 3, 15]], 1.0, "black", smooth=True),
          path([[br + 52, 47, 3], [br + 46, 30, 7], [br + 47, 16, 9]], 1.0, "blue", smooth=True),
          group(crystals(rng, 10, 1.7), move=[br + 24, 20, 1], rotate=[78, 0, 0]), group(crystals(rng, 6, 0.9), move=[br + 44, 0, 12]),
          group(crystals(rng, 4, 0.7), move=[br + 2, 0, 9])]
    for _ in range(10):
        o.append(box([br - 8 + rng.uniform(0, 70), 0, rng.uniform(4, 40)], [rng.choice((3, 4, 6)), rng.choice((2, 3, 4)), rng.choice((3, 5))], "conc_d", rotate=rng.uniform(0, 90)))
    # small growth hanging from the tray west of the bulkhead, more on the floor east of it
    for x in (40, 150, 260, 345, 430, 500):
        o.append(group(crystals(rng, 3, 0.5), move=[x + rng.uniform(-8, 8), 46, 4], rotate=[180 + rng.uniform(-25, 25), 0, rng.uniform(-25, 25)]))
    for _ in range(9):
        o.append(group(crystals(rng, rng.choice((2, 3, 4)), rng.uniform(0.4, 0.8)), move=[rng.uniform(bx + 30, n - 40), 0, rng.choice((rng.uniform(3, 20), rng.uniform(60, 70)))]))
    # the east end: shutter housing with the sign, beacon, notice, cartons
    o += [box([n - 8, 50, 2], [8, 12, 76], "gray"), box([n - 9, 51, 0], [9, 13, 2], "black"), box([n - 9, 51, 78], [9, 13, 2], "black"),
          text("GATE HALL", [n - 9, 54, 22], "yellow", facing="x", depth=1), box([n - 12, 44, 4], [3, 4, 3], "amber")]
    for i in range(6):
        w, h, d = rng.choice((10, 12, 14)), rng.choice((8, 10, 12)), rng.choice((8, 10))
        o.append(box([tx(2) + (i % 3) * 15 + rng.uniform(-1, 1), (i // 3) * 12, 79 - d - (6 if i // 3 else 0)], [w, h, d], "card"))
    # frost: on the floor none at the lift and thick towards the hall, where the snow of the ring drifts in under the
    # shutter; on the walls it creeps up from the floor
    o += [expr([0, 0, 0], [n, 5, 80], "y < 3.2*noise(x/11,z/11)*smoothstep(380,1000,x)+2.5*smoothstep(%d,%d,x)*noise(x/6,z/6,3)-0.9" % (n - 150, n), "frost", op="keep"),
          expr([0, 0, 0], [n, 64, 2], "noise(x/5,y/5)>0.78-0.3*smoothstep(30,0,y)-0.22*smoothstep(380,1000,x)", "rime", op="keep"),
          expr([0, 0, 78], [n, 64, 2], "noise(x/5,y/5,7)>0.78-0.3*smoothstep(30,0,y)-0.22*smoothstep(380,1000,x)", "rime", op="keep")]
    o.append(cut([n - 12, 1, 8], [12, 5, 64]))               # swept where the shutter comes down, so a man can pass under it
    # the notice on the north wall goes on last, so the rime stops at its edge and it can be read
    o += [cut([tx(1), 22, 0], [63, 18, 2]), box([tx(1), 22, 0], [63, 18, 1], "yellow"),
          text("NO ENTRY DURING", [tx(1) + 2, 32, 1], "black"), text("GATE OPERATION", [tx(1) + 4, 25, 1], "black")]
    detail([TX1, B3, SZ1], o, materials=M, name="lift tunnel")


# ---------------------------------------------------------------- mouth
def mouth():
    """The shutter in the head wall, jammed two blocks up with its south corner torn out of the guide; sign and beacon
    on the hall side."""
    o = [box([4, 0, 0], [8, 48, 2], "gray"), box([4, 0, 78], [8, 48, 2], "gray"), box([6, 34, 2], [3, 14, 76], "shutter"), box([5, 32, 2], [5, 3, 76], "hazard_z"),
         {"type": "prism", "op": "cut", "points": [[78, 30], [52, 30], [78, 46]], "axis": "x", "from": 3, "depth": 8}]
    detail([HW, B3, SZ1], o, materials=M, name="shutter")
    sign = [box([0, 1, 9], [1, 9, 62], "black"), text("B3 FREIGHT LIFT", [1, 3, 11], "yellow", facing="x", depth=1, mirror="z"),
            box([0, 11, 37], [1, 5, 6], "black"), box([1, 11, 38], [3, 4, 4], "amber")]
    detail([HW + 1, B3 + 3, SZ1], sign, materials=M, edit=True, name="hall side sign")


PARTS = {"carve": carve, "shaft": shaft, "tunnel": tunnel, "mouth": mouth}

if __name__ == "__main__":
    for part in (sys.argv[1:] or list(PARTS)):
        PARTS[part]()
