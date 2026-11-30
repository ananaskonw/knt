"""Stage 31: the store building of the gas station. Envelope, windows and doors, fascia sign, roof, things along the walls.

Model origin is the min corner of the block (STORE x1, G-1, STORE z1). Y = 16 is the floor, Y = 80 the underside of the roof slab.
Run: python3 store.py [part ...]     parts: shell front roof yard (default: all)
"""
import random
import sys

from common import G, SEED, STORE, clear, detail, fill
from kit import B, box, cut, cyl, expr, group, line, mats, path, sphere, text, text_width

OX, OY, OZ = STORE[0], G - 1, STORE[1]
W = (STORE[2] - STORE[0] + 1) * B          # 400
D = (STORE[3] - STORE[1] + 1) * B          # 272
FL, CE, TOP = 16, 80, 114                  # floor, ceiling (roof slab underside), parapet top
PART_Z = (-49 - OZ) * B                    # 80: block row of the partition between the shop and the back rooms

EXTRA = {
    "panel": {"brick": {"mix": [["white", 6], ["quartz", 3], ["lgray", 1]]}, "mortar": "lgray", "size": [32, 20], "gap": 1, "bond": 0, "plane": "wall"},
    "plaster": {"mix": [["white", 8], ["quartz", 3], ["minecraft:concrete_powder:0", 2]], "scale": 6, "smooth": 4},
    "dado": {"brick": {"mix": [["lblue", 5], ["cyan", 1], ["minecraft:concrete:3", 2]]}, "mortar": "white", "size": [6, 6], "gap": 1, "bond": 0, "plane": "wall"},
    "tiles": {"brick": {"mix": [["quartz", 6], ["white", 4], ["lgray", 2], ["minecraft:concrete_powder:8", 1]]}, "mortar": "lgray", "size": [8, 8],
              "gap": 1, "bond": 0, "plane": "floor"},
    "tiles_s": {"brick": {"mix": [["white", 3], ["lblue", 2]]}, "mortar": "lgray", "size": [4, 4], "gap": 1, "bond": 0, "plane": "floor"},
    "roofing": {"mix": [["gray", 6], ["black", 2], ["minecraft:concrete_powder:7", 2]], "scale": 3, "smooth": 3},
    "bars": {"stripes": ["steel", "none"], "axis": "x", "size": [1, 2]},
    "grille": {"stripes": ["gray", "black"], "axis": "y", "size": [1, 1]},
}


def X(x):
    return (x - OX) * B


def Z(z):
    return (z - OZ) * B


# windows in the south wall: (first block, last block, state per pane)
WINDOWS = [(-10, -3, ("ok", "smashed", "boarded")), (4, 10, ("hole", "ok", "cracked"))]
DOOR = (0, 2)       # entrance, blocks x
SILL, HEAD = FL + 12, FL + 46


def shell():
    clear([STORE[0], G, STORE[1]], [STORE[2], G + 8, STORE[3]])
    ops = [
        box([0, 0, 0], [W, 14, D], "conc"),
        box([0, 14, 0], [W, 2, D], "conc"),
        box([16, 14, PART_Z + 16], [W - 32, 2, D - PART_Z - 32], "tiles"),                 # shop floor
        box([X(-1), 14, 16], [X(4) - X(-1), 2, PART_Z - 16], "tiles_s"),                   # restroom floor
        box([0, 14, 0], [W, CE + 16 - 14, D], "panel", hollow=16, open="y"),               # the four walls
        box([0, 14, 0], [W, 10, D], "gray", hollow=2, open="y"),                           # plinth
        box([13, FL, 13], [W - 26, CE - FL, D - 26], "plaster", hollow=3, open="y"),       # inside skin
        box([13, FL, PART_Z + 13], [W - 26, 14, D - PART_Z - 26], "dado", hollow=3, open="y"),
        box([0, CE, 0], [W, 16, D], "conc"),                                                # roof slab
        box([0, CE + 16, 0], [W, TOP - CE - 16, D], "conc_w", hollow=8, open="y"),         # parapet
        box([-1, TOP - 2, -1], [W + 2, 2, D + 2], "steel", hollow=10, open="y"),
        # fascia band around the top, the same colours as the canopy
        box([-2, 66, -2], [W + 4, 40, D + 4], "blue", hollow=4, open="y"),
        box([-3, 66, -3], [W + 6, 3, D + 6], "orange", hollow=1, open="y"),
        # partition and room dividers
        box([16, FL, PART_Z + 5], [W - 32, CE - FL, 6], "plaster"),
        box([X(-2) + 5, FL, 16], [6, CE - FL, PART_Z - 16 + 5], "plaster"),
        box([X(4) + 5, FL, 16], [6, CE - FL, PART_Z - 16 + 5], "plaster"),
    ]
    # door openings in the partition: storage (x=-7), restroom (x=1), office (x=10); back exit in the north wall (x=-9)
    for x in (-7, 1, 10):
        ops.append(cut([X(x) + 1, FL, PART_Z + 4], [14, 34, 8]))
        ops.append(box([X(x), FL, PART_Z + 4], [16, 35, 8], "steel", hollow=1, open="z"))
        ops.append(cut([X(x) + 1, FL, PART_Z + 4], [14, 34, 8]))
    ops.append(cut([X(-9) + 1, FL, 0], [14, 34, 16]))
    ops.append(box([X(-9), FL, 2], [16, 35, 12], "steel", hollow=1, open="z"))
    ops.append(cut([X(-9) + 1, FL, 0], [14, 34, 16]))
    ops.append(box([X(-9) + 1, FL, 5], [14, 34, 3], "gray"))                 # steel back door, shut
    ops.append(box([X(-9) + 12, FL + 16, 3], [2, 2, 2], "steel"))
    ops.append(box([X(-9) + 3, FL + 26, 4], [10, 5, 1], "red"))
    detail([OX, OY, OZ], ops, materials=mats(EXTRA), name="store shell")


def pane(ops, x1, w, state, rng):
    """One window pane in the south wall. x1 in bits, glass sits in the middle of the wall."""
    zf = D - 16
    h = HEAD - SILL
    ops.append(cut([x1, SILL, zf], [w, h, 16]))
    ops.append(box([x1 - 2, SILL - 2, zf + 4], [w + 4, h + 4, 8], "alu", hollow=2, open="z"))
    ops.append(box([x1 - 3, SILL - 3, zf - 1], [w + 6, 3, 18], "conc_w"))                   # sill
    if state == "boarded":
        ops.append(box([x1, SILL, zf + 7], [w, h, 2], "glass"))
        for i, (ya, yb) in enumerate(((3, 9), (14, 11), (22, 27), (30, 24))):
            ops.append(line([x1 - 3, SILL + ya + 2.5, zf + 2.5], [x1 + w + 3, SILL + yb + 2.5, zf + 2.5], 2.6, "wood" if i % 2 else "wood_d"))
        return
    ops.append(box([x1, SILL, zf + 7], [w, h, 2], "glass"))
    if state == "smashed":      # only shards left along the frame
        ops.append({"type": "expr", "op": "cut", "at": [x1, SILL, zf + 7], "size": [w, h, 2],
                    "inside": "len((x-%f)/%f,(y-%f)/%f) < 0.78+0.5*noise(x/4,y/4)" % (w / 2.0, w / 2.0, h / 2.0, h / 2.0)})
    elif state == "hole":       # a ragged hole low in the pane
        ops.append({"type": "expr", "op": "cut", "at": [x1, SILL, zf + 7], "size": [w, h, 2],
                    "inside": "len((x-%f)/14,(y-11)/11) < 0.7+0.6*noise(x/3,y/3)" % (w * 0.45)})
        for a in range(0, 360, 40):
            ops.append({"type": "line", "op": "cut", "from": [x1 + w * 0.45, SILL + 11, zf + 8], "r": 0.5,
                        "to": [x1 + w * 0.45 + 22 * rng.uniform(0.6, 1.2) * __import__("math").cos(a * 0.01745),
                               SILL + 11 + 22 * rng.uniform(0.6, 1.2) * __import__("math").sin(a * 0.01745), zf + 8]})
    elif state == "cracked":
        for (xa, ya, xb, yb) in ((4, 30, 20, 16), (20, 16, 30, 4), (20, 16, 36, 22), (12, 23, 6, 12)):
            ops.append({"type": "line", "op": "cut", "from": [x1 + xa + 0.5, SILL + ya + 0.5, zf + 8], "to": [x1 + xb + 0.5, SILL + yb + 0.5, zf + 8], "r": 0.5})


def front():
    rng = random.Random(SEED + 32)
    ops = []
    zf = D - 16
    for a, b, states in WINDOWS:
        x1, x2 = X(a), X(b + 1)
        n = len(states)
        pw = (x2 - x1 - 3 * (n - 1)) // n
        for i, st in enumerate(states):
            pane(ops, x1 + i * (pw + 3), pw, st, rng)
    # posters behind the glass
    ops.append(box([X(-10) + 4, SILL + 6, zf + 9], [26, 18, 1], "yellow"))
    ops.append(text("SALE", [X(-10) + 10, SILL + 16, zf + 9.2], "red", pixel=1, depth=1.2))
    ops.append(text("-50%", [X(-10) + 10, SILL + 9, zf + 9.2], "black", pixel=1, depth=1.2))
    ops.append(box([X(7) + 6, SILL + 4, zf + 9], [30, 14, 1], "white"))
    ops.append(text("COFFEE", [X(7) + 9, SILL + 11, zf + 9.2], "brown", pixel=1, depth=1.2))
    ops.append(text("0.99", [X(7) + 13, SILL + 5, zf + 9.2], "red", pixel=1, depth=1.2))
    # entrance: frame, transom, one leaf hanging open inward, the other one only a frame with shards
    dx1, dw = X(DOOR[0]) + 2, (DOOR[1] - DOOR[0] + 1) * B - 4
    ops.append(cut([dx1, FL, zf], [dw, 42, 16]))
    ops.append(box([dx1 - 2, FL, zf + 3], [dw + 4, 44, 10], "alu", hollow=2, open="z"))
    ops.append(cut([dx1, FL, zf + 3], [dw, 2, 10]))
    ops.append(box([dx1, FL + 36, zf + 6], [dw, 2, 4], "alu"))
    ops.append(box([dx1, FL + 38, zf + 7], [dw, 4, 2], "glass"))
    leaf = [box([0, 0, 0], [21, 36, 2], "alu", hollow=2, open="z"), box([2, 2, 0.5], [17, 32, 1], "glass"),
            box([15, 16, -1], [1.5, 6, 4], "steel")]
    ops.append(group(leaf, move=[dx1, FL, zf + 7], rotate=[0, 68, 0], pivot=[0, 0, 1]))
    leaf2 = [box([0, 0, 0], [21, 36, 2], "alu", hollow=2, open="z"), box([2, 2, 0.5], [17, 32, 1], "glass"),
             {"type": "expr", "op": "cut", "at": [2, 2, 0], "size": [17, 32, 2], "inside": "len((x-8)/9,(y-17)/16) < 0.8+0.5*noise(x/3,y/3)"},
             box([4, 16, -1], [1.5, 6, 4], "steel")]
    ops.append(group(leaf2, move=[dx1 + dw - 21, FL, zf + 7], rotate=[0, -12, 0], pivot=[21, 0, 1]))
    # OPEN sign, dark, hanging askew in the transom
    ops.append(group([box([0, 0, 0], [20, 8, 1], "black"), text("OPEN", [2.5, 1.5, 0.6], "red", pixel=1, depth=1)],
                     move=[dx1 + 14, FL + 27, zf + 5], rotate=[0, 0, -9]))
    # fascia lettering
    name = "POLAR MART"
    tw = text_width(name, 3)
    ops.append(text(name, [(W - tw) // 2, 80, D + 2], "white", pixel=3, depth=1))
    flake = ["..#.#..", "#..#..#", ".#.#.#.", "..###..", ".#.#.#.", "#..#..#", "..#.#.."]
    ops.append({"type": "sprite", "at": [(W - tw) // 2 - 24, 79, D + 2], "rows": flake, "palette": {"#": "orange"}, "facing": "z", "depth": 1, "pixel": 2})
    # light box over the door, wall lamps
    ops.append(box([dx1 - 4, FL + 46, D], [dw + 8, 6, 5], "steel"))
    ops.append(box([dx1 - 2, FL + 46, D + 1], [dw + 4, 1, 3], "lamp"))
    for wx in (X(-11) + 4, X(3) + 4, X(11) + 4):
        ops.append(box([wx, FL + 44, D], [6, 4, 4], "gray"))
        ops.append(box([wx + 1, FL + 43, D + 1], [4, 1, 3], "glow"))
    detail([OX, OY, OZ], ops, materials=mats(EXTRA), name="store front")


def roof():
    rng = random.Random(SEED + 33)
    ops = []
    y = CE + 16
    ops.append(box([8, y, 8], [W - 16, 1, D - 16], "roofing"))
    # rooftop unit, vents, hatch, dish
    u = [box([0, 0, 0], [44, 22, 30], "lgray"), box([-1, 22, -1], [46, 2, 32], "steel"),
         box([4, 4, -1], [16, 14, 1], "grille"), box([26, 4, -1], [14, 14, 1], "grille"),
         cyl([22, 24, 15], 9, 2, "black"), cyl([22, 24, 15], 10, 3, "steel", hollow=1),
         box([44, 3, 8], [26, 10, 12], "steel"), box([66, 0, 8], [8, 13, 12], "steel")]
    ops.append(group(u, move=[X(-8), y + 1, Z(-48)]))
    for (vx, vz, r, h) in ((X(3), Z(-51), 3, 14), (X(5), Z(-51), 2, 10), (X(8), Z(-43), 4, 9)):
        ops.append(cyl([vx, y, vz], r, h, "steel"))
        ops.append(cyl([vx, y + h, vz], r + 1.5, 2, "gray"))
    ops.append(box([X(9), y, Z(-52)], [18, 6, 18], "steel"))
    ops.append(box([X(9) - 1, y + 6, Z(-52) - 1], [20, 2, 20], "gray"))
    ops.append(line([X(0), y, Z(-41)], [X(0), y + 16, Z(-41)], 1.2, "steel"))
    ops.append({"type": "dome", "center": [X(0), y + 20, Z(-41) + 4], "r": 9, "hollow": 1, "mat": "lgray", "rotate": [100, 0, 0]})
    # snow load with a drift along the north and west parapets
    sn = ("y < 7+5*noise(x/70,z/70)+2*noise(x/19,z/19)+9*exp(-z/26)+7*exp(-x/30)-5*exp(-min(%d-x,%d-z)/10)" % (W - 16, D - 16))
    ops.append(expr([8, y + 1, 8], [W - 16, 24, D - 16], sn, "snow"))
    ops.append(expr([-2, TOP, -2], [W + 4, 8, D + 4], "y < 2+3.5*noise(x/9,z/9) && min(x,%d-x,z,%d-z) < 11" % (W + 4, D + 4), "snow"))
    # snow caps on the units
    ops.append(expr([X(-8) - 1, y + 25, Z(-48) - 1], [46, 8, 32], "y < 3+3*noise(x/8,z/8)", "snow"))
    # icicles from the fascia
    for _ in range(230):
        side = rng.randint(0, 3)
        t = rng.random()
        n = rng.choice((3, 4, 5, 6, 8, 10, 13, 18))
        if side == 0:
            px, pz = -2 + t * (W + 4), D + 2.5
        elif side == 1:
            px, pz = -2 + t * (W + 4), -2.5
        elif side == 2:
            px, pz = -2.5, -2 + t * (D + 4)
        else:
            px, pz = W + 2.5, -2 + t * (D + 4)
        px, pz = int(px) + 0.5, int(pz) + 0.5
        ops.append(line([px, 66, pz], [px, 66 - n, pz], 1.0 if n > 7 else 0.75, "icicle", r2=0.4))
    detail([OX, OY, OZ], ops, materials=mats(EXTRA), name="store roof")


def yard():
    """Things along the walls: sidewalk, ice box, propane cage, paper boxes, bin, meters, dumpster, pallets, drums, tyres, graffiti."""
    rng = random.Random(SEED + 34)
    ops = []
    # sidewalk in front, 3 blocks deep, with a curb
    ops.append(box([-16, FL, D], [W + 32, 3, 44], "conc"))
    ops.append(box([-16, FL, D + 44], [W + 32, 3, 4], "lgray"))
    for i in range(0, W + 32, 48):
        ops.append(box([-16 + i, FL + 2, D], [1, 1, 44], "lgray"))
    ops.append(expr([-16, FL + 3, D], [W + 32, 20, 48],
                    "y < (5+4*noise((x+7)/40,z/20))*(1-0.85*smoothstep(60,20,abs(x-%d))*smoothstep(0,30,z))+9*exp(-z/7)*noise(x/30,3)" % (X(1) + 24), "snow"))
    # ice merchandiser east of the door
    ice = [box([0, 0, 0], [44, 30, 15], "white"), box([-1, 30, -1], [46, 2, 17], "steel"), box([2, 3, 15], [19, 24, 1], "lgray"),
           box([23, 3, 15], [19, 24, 1], "lgray"), box([19, 12, 16], [1.5, 6, 1], "steel"), box([24, 12, 16], [1.5, 6, 1], "steel"),
           text("ICE", [9, 20, 15.6], "lblue", pixel=2, depth=1), expr([-1, 32, -1], [46, 8, 17], "y < 3+3*noise(x/9,z/5)", "snow")]
    ops.append(group(ice, move=[X(4) + 4, FL + 3, D + 1]))
    # propane cage west of the windows
    cage = [box([0, 0, 0], [34, 30, 14], "bars", hollow=1), box([0, 0, 0], [34, 1, 14], "steel"), box([0, 29, 0], [34, 2, 14], "steel"),
            box([0, 14, 0], [34, 1, 14], "steel")]
    for i in range(4):
        for lvl in (1, 15):
            if rng.random() < 0.75:
                cage.append(cyl([5 + i * 8, lvl, 7], 3, 9, "white"))
                cage.append(cyl([5 + i * 8, lvl + 9, 7], 1.2, 2, "gray"))
    cage.append(box([4, 20, 14], [26, 7, 0.6], "white"))
    cage.append(text("PROPANE", [5.5, 21, 14.3], "red", pixel=1, depth=0.8))
    ops.append(group(cage, move=[X(-11) - 8, FL + 3, D + 1]))
    # newspaper boxes and a bin by the door
    for i, col in enumerate(("red", "blue")):
        ops.append(group([box([0, 4, 0], [9, 14, 8], col), box([1, 0, 1], [7, 4, 6], "gray"), box([1, 9, 8], [7, 7, 0.6], "glass"),
                          box([1, 6, 8], [7, 2, 0.6], "white"), expr([0, 18, 0], [9, 5, 8], "y < 2+2*noise(x/3,z/3)", "snow")],
                         move=[X(-2) - 4 - i * 11, FL + 3, D + 2]))
    ops.append(cyl([X(3) + 8, FL + 3, D + 8], 4.5, 13, "gray", hollow=1))
    ops.append(cyl([X(3) + 8, FL + 16, D + 8], 5, 1.5, "black"))
    # wheel stops in front of the sidewalk
    for wx in range(X(-10), X(11), 56):
        ops.append(box([wx, FL, D + 56], [28, 3, 5], "yellow", round=1))
    # east wall: meters, conduits, payphone
    ops.append(box([W, FL + 14, Z(-50)], [5, 12, 8], "lgray"))
    ops.append(box([W, FL + 16, Z(-50) + 12], [4, 8, 6], "gray"))
    ops.append(line([W + 1.5, FL + 26, Z(-50) + 3.5], [W + 1.5, 66, Z(-50) + 3.5], 1.0, "steel"))
    ops.append(line([W + 1.5, FL, Z(-50) + 14.5], [W + 1.5, FL + 16, Z(-50) + 14.5], 1.0, "steel"))
    ops.append(group([box([0, 0, 0], [3, 22, 12], "blue"), box([3, 6, 2], [3, 10, 8], "steel"), box([3, 18, 1], [1, 3, 10], "white"),
                      box([4, 9, 3], [1.5, 5, 2], "black"), path([[5.5, 9.5, 4.5], [7.5, 2, 6.5], [6.5, -6, 5.5]], r=0.75, mat="rubber", smooth=True)],
                     move=[W, FL + 12, Z(-42)]))
    # west wall: warning scrawled in red, AC condenser, roof ladder
    ops.append(text("DONT GO", [-1.6, FL + 34, Z(-46)], "blood_dry", pixel=2, facing="x", depth=1))
    ops.append(text("DOWN", [-1.6, FL + 20, Z(-46) + 10], "blood_dry", pixel=2, facing="x", depth=1))
    ops.append(group([box([0, 0, 0], [12, 16, 22], "lgray"), cyl([-0.5, 8, 11], 6, 1, "black", axis="x"), box([0, 16, 0], [12, 1, 22], "steel"),
                      expr([0, 17, 0], [12, 6, 22], "y < 2+3*noise(x/5,z/7)", "snow")], move=[-13, FL, Z(-52)]))
    for lz in (Z(-40), Z(-40) + 9):
        ops.append(line([-2.5, FL, lz + 0.5], [-2.5, TOP + 6, lz + 0.5], 0.9, "steel"))
    for ry in range(FL + 6, TOP + 4, 6):
        ops.append(box([-3, ry, Z(-40) + 1], [1, 1, 9], "steel"))
    # back yard: dumpster, pallets, drums, tyres
    dump = [box([0, 3, 0], [46, 20, 24], "green", hollow=2, open="top"), box([2, 0, 2], [4, 3, 4], "black"), box([40, 0, 2], [4, 3, 4], "black"),
            box([2, 0, 18], [4, 3, 4], "black"), box([40, 0, 18], [4, 3, 4], "black"), box([0, 23, 0], [22, 2, 24], "black"),
            group([box([0, 0, 0], [22, 2, 24], "black")], move=[24, 23, 0], rotate=[0, 0, 70], pivot=[22, 0, 0]),
            box([-1, 12, 8], [1, 3, 8], "steel"), box([46, 12, 8], [1, 3, 8], "steel"),
            expr([2, 14, 2], [42, 10, 20], "y < 3+4*noise(x/7,z/7)", {"mix": ["black", "gray", "card", "white", "blue"], "scale": 3}),
            expr([0, 25, 0], [22, 6, 24], "y < 2+3*noise(x/6,z/6)", "snow")]
    ops.append(group(dump, move=[X(-4), FL, -40]))
    for i in range(3):
        ops.append(group([box([0, 0, 0], [20, 1, 20], {"stripes": ["wood_l", "none"], "axis": "x", "size": [3, 1]}),
                          box([0, 1, 0], [20, 2, 3], "wood_l"), box([0, 1, 9], [20, 2, 3], "wood_l"), box([0, 1, 17], [20, 2, 3], "wood_l"),
                          box([0, 3, 0], [20, 1, 20], {"stripes": ["wood_l", "none"], "axis": "x", "size": [3, 1]})],
                         move=[X(4) + i, FL + i * 4, -30 + i], rotate=[0, i * 7, 0]))
    ops.append(expr([X(4) - 1, FL + 12, -31], [24, 7, 24], "y < 3+3*noise(x/6,z/6)", "snow"))
    for i, (col, lean) in enumerate((("blue", 0), ("red", 0), ("rust", 86))):
        d = [cyl([0, 0, 0], 5, 15, col), cyl([0, 4, 0], 5.4, 1, "gray"), cyl([0, 10, 0], 5.4, 1, "gray"), cyl([0, 15, 0], 5.3, 0.8, "gray")]
        ops.append(group(d, move=[X(8) + i * 13, FL + (5 if lean else 0), -22 - (i % 2) * 6], rotate=[lean, 20 * i, 0], pivot=[0, 0, 0]))
    for i in range(4):
        ops.append({"type": "torus", "center": [X(11) + 2 + (i % 2), FL + 2.5 + i * 5, -34], "axis": "y", "R": 5, "r": 2.5, "mat": "rubber"})
    ops.append(expr([X(11) - 6, FL + 20, -42], [16, 7, 16], "y < 3+3*noise(x/5,z/5) && len(x-8,z-8) < 7.5", "snow"))
    # snow drifted against the north wall
    ops.append(expr([-16, FL, -48], [W + 32, 36, 48], "y < (10+16*noise(x/45,2))*smoothstep(-6,40,z)+3*noise(x/11,z/11)", "snow", op="keep"))
    detail([OX, OY, OZ], ops, materials=mats(EXTRA), name="store yard")


PARTS = {"shell": shell, "front": front, "roof": roof, "yard": yard}

if __name__ == "__main__":
    for n in (sys.argv[1:] or list(PARTS)):
        PARTS[n]()
