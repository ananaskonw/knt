"""Vehicle models built from bits, shared by the parking lot and the road: city bus, ambulance with its stretcher,
news van, taxi, snow plough. Every model has its nose at x = 0 (pointing west), stands on y = 0 and reports its size.
The snow on them is crust in flat plates with broken rims (parking.cap), never a smooth lump.

Run: python3 vehicles.py [name ...]     renders previews to $SHOTS/veh_<name>_*.png without touching the world
"""
import os
import random
import subprocess
import sys

import parking
from common import SEED, SHOTS, call
from kit import B, box, cut, cyl, expr, group, line, mats, sphere, text, text_width
from parking import cap, private

M = mats(parking.M, {
    "amber": "chisel:antiblock:11",
    "blue_l": "chisel:antiblock:4",
    "red_l": "chisel:antiblock:1",
    "orange_l": "chisel:antiblock:14",
    "seat": "minecraft:wool:11",
    "sheet": "minecraft:wool:0",
    "salt": {"mix": [["minecraft:snow", 3], ["minecraft:sand", 2], ["minecraft:gravel", 1]], "scale": 2},
    "slats": {"stripes": ["black", "gray"], "axis": "y", "size": 1},
})


def paint(at, size, mat, **kw):
    return box(at, size, mat, op="paint", **kw)


def wheels(o, xs, wd, r=7.5, y=None, hub="lgray", arch=True):
    """Pairs of wheels at the given x: the arch cut into the flank and lined dark, the tyre, a rim with a dished
    centre, the hub and its ring of nuts."""
    y = r if y is None else y
    for wx in xs:
        for wz in (-0.5, wd - 4.5):
            face = 0 if wz < 0 else wd - 1          # the bit layer of the outer face
            if arch:
                o.append({"type": "cylinder", "op": "cut", "base": [wx, y, wz], "axis": "z", "r": r + 1.3, "h": 5})
                o.append(box([wx - r - 1, max(2, y - r + 2), 4 if wz < 0 else wd - 5], [2 * r + 2, 2 * r, 1], "black"))
            o += [cyl([wx, y, wz + 0.5], r, 4.5, "rubber", axis="z"), cyl([wx, y, face], r * 0.62, 1, hub, axis="z"),
                  cyl([wx, y, face], r * 0.62 - 1.2, 1, "gray" if hub != "gray" else "lgray", axis="z"), cyl([wx, y, face], 1.3, 1, "black", axis="z")]
            if r >= 7:
                for (dx, dy) in ((2.5, 0), (-3.5, 0), (-0.5, 3), (-0.5, -4)):
                    o.append(box([wx + dx, y + dy, face], [1, 1, 1], hub))


def plate(x, y, z, mat="white"):
    return {"type": "sprite", "at": [x, y, z], "rows": ["########", "#g#gg#g#"], "palette": {"#": mat, "g": "gray"}, "facing": "x", "depth": 1}


def smashed(at, size, seed, face="z"):
    """A window pane knocked out, shards left standing in the frame: a cut through the bit layers at `at`."""
    w, h, d = size
    a, half = ("x", w / 2.0) if face == "z" else ("z", d / 2.0)
    return expr(at, size, "len((%s-%g)/%g,(y-%g)/%g) < 0.75+0.4*rand(%s/3+%d,y/3)" % (a, half, half, h / 2.0, h / 2.0, a, seed % 59), op="cut")


def bus(rng, route="7"):
    ln, wd = 180, 42
    own = private(rng, "bus", route)
    o = [box([0, 7, 0], [ln, 13, wd], "cyan", round=2), box([0, 19, 0], [ln, 6, wd], "white"),
         box([0, 25, 0], [ln, 17, wd], "glassd"), box([1.2, 25, 1.2], [ln - 2.4, 17, wd - 2.4], "black"),
         box([0, 42, 0], [ln, 9, wd], "white", round=3), box([0, 21, -0.3], [ln, 1.5, wd + 0.6], "orange")]
    for x in range(8, ln - 6, 21):                                   # pillars between the windows
        o += [box([x, 25, 0], [2.5, 17, 1.2], "white"), box([x, 25, wd - 1.2], [2.5, 17, 1.2], "white")]
    for z in (0, wd - 1):        # hopper vents along the top of the side windows, skirt panels with seams, a rub rail
        o += [box([32, 37, z], [ln - 40, 1, 1], "white"), paint([2, 13, z], [ln - 4, 1, 1], "black")]
        for x in range(50, ln - 40, 30):
            o.append(paint([x, 8, z], [1, 11, 1], "gray"))
        o += [box([ln - 30, 10, z], [14, 7, 1], "slats"), paint([ln - 44, 12, z], [3, 3, 1], "gray")]     # engine louvres, filler flap
    # nose: windscreen in two panes, destination board, lamps with indicators, bumper, plate, wipers, mirrors
    tw = text_width("MALL " + route)
    o += [box([0, 19, 0], [1.2, 24, wd], "white"), box([-0.2, 22, 3], [1.4, 19, wd - 6], "glassd"), box([1.2, 22, 3], [1, 19, wd - 6], "black"),
          box([0, 22, wd / 2.0 - 1], [1, 19, 2], "white"), box([0, 22, 6], [1, 1, 12], "black"), box([0, 22, wd - 18], [1, 1, 12], "black"),
          box([-0.4, 43.5, 7], [1.2, 6.5, wd - 14], "black"), text("MALL " + route, [-1.0, 44.3, (wd - tw) / 2.0], "amber", facing="x", depth=0.7),
          box([0, 11, 3], [1, 4, 7], "lens"), box([0, 11, wd - 10], [1, 4, 7], "lens"), box([0, 11, 1], [1, 4, 2], "blinker"), box([0, 11, wd - 3], [1, 4, 2], "blinker"),
          box([0, 15, 12], [1, 3, wd - 24], "slats"), box([-1.5, 6, 0], [2.5, 4, wd], "gray"), plate(-2, 7, wd / 2.0 - 4),
          line([1, 38, -0.5], [-3, 36, -4], 0.6, "black"), box([-4, 30, -5.5], [1, 8, 3], "black"),
          line([1, 38, wd + 0.5], [-3, 36, wd + 4], 0.6, "black"), box([-4, 30, wd + 2.5], [1, 8, 3], "black")]
    # tail: rear window, lamp clusters, engine cover with its grille, bumper, plate, the route number, the exhaust
    o += [box([ln - 1.2, 19, 0], [1.2, 24, wd], "white"), box([ln - 1.0, 28, 6], [1.2, 11, wd - 12], "glassd"),
          box([ln - 1, 9, 12], [1, 9, wd - 24], "slats"), box([ln - 1, 6, 0], [2.5, 4, wd], "gray"), plate(ln + 1, 7, wd / 2.0 - 4, "yellow"),
          text(route, [ln + 0.2, 44, wd / 2.0 - 1.5], "amber", facing="x", depth=0.6, mirror="z"), box([ln - 3, 5, 6], [5, 1, 1], "steel")]
    for z in (2, wd - 7):
        o += [box([ln - 1, 11, z], [1, 3, 5], "red"), box([ln - 1, 14, z], [1, 2, 5], "blinker"), box([ln - 1, 16, z + 1], [1, 2, 3], "white"), box([ln - 1, 38, z], [1, 2, 4], "red")]
    # front door open (steps, dark well, the driver's seat and the pay box seen through it), middle door shut
    o += [cut([10, 8, -1], [16, 34, 8]), box([10, 8, 7], [16, 34, 1], "black"), box([10, 8, 1], [16, 4, 6], "gray"), box([10, 12, 4], [16, 4, 3], "gray"),
          box([10, 7, 0], [16, 1.2, 7], "yellow"), box([8.6, 8, -3.5], [1.2, 34, 4.5], "glassd"), box([26.2, 8, -3.5], [1.2, 34, 4.5], "glassd"),
          box([8.6, 8, -4], [1.2, 34, 1], "black"), box([26.2, 8, -4], [1.2, 34, 1], "black"), box([12, 16, 6], [2, 16, 1], "yellow"), box([22, 16, 5], [3, 5, 2], "steel"),
          box([98, 9, -0.3], [17, 33, 0.8], "black"), box([99, 12, -0.5], [7, 28, 0.6], "glassd"), box([107, 12, -0.5], [7, 28, 0.6], "glassd"),
          box([99, 24, 0], [15, 1, 1], "black"), box([114, 20, 0], [1, 3, 1], "red")]
    wheels(o, (34, 142), wd)
    # advertising along the south side; three panes are gone
    ad = "MEGAMALL SALE -70%"
    o += [box([52, 8.5, wd - 0.3], [text_width(ad) + 6, 9.5, 0.7], "red"), text(ad, [55, 10.7, wd + 0.3], "white", depth=0.6)]
    for k, z in ((2, wd - 2), (4, wd - 2), (5, 0)):
        o.append(smashed([8 + 21 * k + 3, 25, z], [18, 17, 2], own.randint(0, 99)))
    # roof: air conditioner with two fans, hatches, the crust, a strip swept bare
    o += [box([70, 51, 9], [44, 5, 24], "lgray", round=2), cyl([82, 55, 21], 7, 1, "black"), cyl([102, 55, 21], 7, 1, "black"), cyl([82, 55, 21], 2, 1, "gray"), cyl([102, 55, 21], 2, 1, "gray"),
          box([70, 51, 9], [44, 1, 24], "gray", hollow=1, open="y", op="paint"), box([20, 51, 13], [14, 2, 16], "gray"), box([136, 51, 13], [14, 2, 16], "gray"),
          cap([2, 51, 2], [ln - 4, 4, wd - 4], seed=own.randint(0, 99), rim=4, bare=0.25), cap([70, 56, 9], [44, 3, 24], seed=own.randint(0, 99), rim=3),
          cap([-1.5, 10, 2], [2, 1, wd - 4], seed=3, rim=0), box([-4, 38, -5.5], [1, 1, 3], "snow"), box([-4, 38, wd + 2.5], [1, 1, 3], "snow")]
    return o, ln, wd


def gurney(blood=True):
    """Stretcher on wheels, 34 x 12, the sheet thrown back."""
    o = [box([0, 9, 0], [34, 1.2, 12], "steel"), box([1, 10.2, 1], [32, 2.6, 10], "sheet"), box([1, 12.8, 1], [9, 1.6, 10], "white"),
         box([16, 12.8, 0.5], [17, 1.4, 11], "orange"), box([0, 12, 0], [1, 5, 12], "steel", hollow=1, open="x"),
         # side rails folded down, two straps with buckles, the push bar, a cross brace under the bed
         box([10, 8, 0], [16, 1, 1], "steel"), box([10, 8, 11], [16, 1, 1], "steel"), box([20, 13, 0], [2, 2, 12], "black"), box([28, 13, 0], [2, 2, 12], "black"),
         box([20, 14, 5], [2, 1, 2], "steel"), box([28, 14, 5], [2, 1, 2], "steel"), box([33, 12, 0], [1, 6, 1], "steel"), box([33, 12, 11], [1, 6, 1], "steel"),
         box([33, 17, 0], [1, 1, 12], "black"), box([7, 5, 1], [20, 1, 1], "steel"), box([7, 5, 10], [20, 1, 1], "steel")]
    for x in (3, 30):
        o += [line([x, 9, 1], [x + (4 if x < 10 else -4), 2, 1], 0.6, "steel"), line([x, 9, 11], [x + (4 if x < 10 else -4), 2, 11], 0.6, "steel"),
              cyl([x + (4 if x < 10 else -4), 1.5, 0.5], 1.5, 1.2, "black", axis="z"), cyl([x + (4 if x < 10 else -4), 1.5, 10.5], 1.5, 1.2, "black", axis="z")]
    if blood:
        o.append({"type": "expr", "at": [9, 12.7, 2], "size": [9, 0.5, 8], "inside": "rand(x/2,z/2) > 0.45", "mat": "blood_dry"})
    return o


def ambulance(rng):
    ln, wd = 92, 34
    own = private(rng, "ambulance")
    o = [box([0, 6, 1], [28, 15, wd - 2], "white", round=3), box([4, 20, 1], [24, 12, wd - 2], "white", round=3),
         {"type": "prism", "points": [[4, 21], [12, 32], [28, 32], [28, 21]], "axis": "z", "from": 2, "depth": wd - 4, "mat": "white"},
         {"type": "prism", "points": [[5, 22], [12.5, 31], [24, 31], [24, 22]], "axis": "z", "from": 1.2, "depth": wd - 2.4, "mat": "glassd"},
         {"type": "prism", "points": [[7, 23], [13, 30], [23, 30], [23, 23]], "axis": "z", "from": 2.4, "depth": wd - 4.8, "mat": "black"},
         box([26, 6, 0], [ln - 26, 38, wd], "white", round=1.5), box([26, 20, -0.25], [ln - 26, 4, wd + 0.5], "red"),
         box([0, 12, 0.8], [26, 2, wd - 1.6], "red")]
    # cab: door seams and handles, pillars, mirrors on arms, wipers, a step
    for z, out in ((1, -1), (wd - 2, 1)):
        o += [paint([12, 8, z], [1, 14, 1], "lgray"), paint([24, 8, z], [1, 22, 1], "lgray"), paint([20, 19, z], [2, 1, 1], "black"),
              box([15.5, 22, z], [1.5, 9, 1], "white"), box([8, 22, z + out], [2, 4, 1], "black"), box([8, 22, z + 2 * out], [1, 4, 1], "black"), box([13, 5, z], [10, 1, 1], "steel")]
    o += [box([5, 22, 5], [1, 1, 10], "black"), box([5, 22, wd - 15], [1, 1, 10], "black")]
    # hollow box body, rear doors thrown open, bench and locker inside
    o += [cut([30, 9, 2], [ln - 30, 32, wd - 4]), box([32, 9, 2], [40, 6, 8], "lgray"), box([32, 9, wd - 9], [22, 26, 7], "steel"),
          box([32, 15, 2], [40, 1.5, 8], "seat"), box([30, 9, 2], [1, 32, wd - 4], "lgray"),
          # locker doors, an oxygen bottle, the ceiling rail, a red bag left on the bench, the floor
          paint([32, 9, wd - 9], [22, 26, 1], "lgray", hollow=1, open="z"), paint([43, 9, wd - 9], [1, 26, 1], "gray"), box([40, 20, wd - 10], [1, 3, 1], "black"), box([46, 20, wd - 10], [1, 3, 1], "black"),
          cyl([76, 9, wd - 6], 2.2, 16, "green"), cyl([76, 25, wd - 6], 1, 2, "steel"), box([34, 39, wd / 2.0 - 1], [50, 1, 1], "steel"), box([50, 16.5, 3], [9, 5, 6], "red"),
          box([31, 8, 2], [ln - 32, 1, wd - 4], "gray")]
    hw = wd / 2.0 - 1
    for z0, ang in ((-hw, -22), (wd, 22)):          # leaves standing out from the rear corners, swung past square
        leaf = [box([ln - 1.5, 8, z0], [1.5, 33, hw], "white"), box([ln - 1.7, 24, z0 + 3], [1.9, 11, hw - 6], "glassd"), box([ln - 1.75, 18, z0], [2, 4, hw], "red")]
        o.append(group(leaf, rotate=[0, ang, 0], pivot=[ln, 8, 0 if z0 < 0 else wd]))
    for face_z, mir in ((wd + 0.25, None), (-0.85, "x")):
        kw = {"mirror": mir} if mir else {}
        o += [text("AMBULANCE", [44, 10, face_z], "red", depth=0.6, **kw), box([54, 28, face_z], [12, 4, 0.6], "red"), box([58, 24, face_z], [4, 12, 0.6], "red")]
    for z in (0, wd - 1):        # side window of the box, locker seams, the marker lamps along the roof edge
        o += [box([32, 27, z], [14, 8, 1], "glassd"), paint([31, 26, z], [16, 10, 1], "lgray", hollow=1, open="z"), paint([74, 8, z], [1, 12, 1], "lgray"), paint([86, 8, z], [1, 12, 1], "lgray"),
              box([28, 42, z], [2, 1, 1], "blinker"), box([ln - 4, 42, z], [2, 1, 1], "red")]
    o += [box([20, 44, 5], [6, 3, wd - 10], "lgray"), box([20, 44, 5], [6, 3.6, 9], "blue_l"), box([20, 44, wd - 14], [6, 3.6, 9], "red_l"),
          box([0, 9, 3], [1, 3, 6], "lens"), box([0, 9, wd - 9], [1, 3, 6], "lens"), box([0, 9, 1], [1, 3, 2], "blinker"), box([0, 9, wd - 3], [1, 3, 2], "blinker"),
          box([-1.2, 5, 0], [2, 3.5, wd], "gray"), box([0, 13, 10], [1, 4, wd - 20], "slats"), plate(-2, 6, wd / 2.0 - 4),
          box([ln - 0.3, 34, 2], [0.8, 3, 5], "red"), box([ln - 0.3, 34, wd - 7], [0.8, 3, 5], "red"), box([ln - 1, 5, 0], [2.5, 3, wd], "gray"), box([ln + 1, 3, 4], [5, 1, wd - 8], "steel"),
          box([60, 44, wd / 2.0 - 4], [8, 2, 8], "lgray"), box([ln - 2, 44, wd / 2.0 - 3], [2, 3, 6], "blue_l")]
    wheels(o, (15, 72), wd, r=6.5)
    o += [cap([28, 44, 1], [ln - 29, 4, wd - 2], seed=own.randint(0, 99), rim=3, bare=0.3), cap([1, 21, 3], [11, 3, wd - 6], seed=own.randint(0, 99), rim=2),
          cap([31, 9, 3], [14, 2, wd - 6], seed=5, rim=0, bare=0.4, yaw=180)]
    return o, ln, wd


def newsvan(rng):
    o, ln, wd = parking.car("van", "white", rng, snow=0, flat=False, rack=False)
    own = private(rng, "newsvan")
    tw = text_width("NEWS 7", 2)
    mid = wd / 2.0
    o += [paint([22, 9, 0], [ln - 24, 3, 1], "blue"), paint([22, 9, wd - 1], [ln - 24, 3, 1], "blue"), paint([22, 12, 0], [ln - 24, 1, 1], "red"), paint([22, 12, wd - 1], [ln - 24, 1, 1], "red"),
          text("NEWS 7", [35, 19, wd - 2], "blue", pixel=2, depth=1, op="paint"), text("NEWS 7", [35, 19, 1], "blue", pixel=2, depth=1, op="paint", mirror="x"),
          # roof platform with a rail, the telescopic mast in three sections, the dish and its feed, a cable drum
          box([30, 33, 5], [38, 2, wd - 10], "gray"), box([30, 35, 5], [38, 3, wd - 10], "steel", hollow=1, open="y"), cut([31, 35, 6], [36, 2, wd - 12]),
          cyl([48, 35, mid], 2.4, 14, "gray"), cyl([48, 49, mid], 1.8, 16, "steel"), cyl([48, 65, mid], 1.2, 13, "lgray"), cyl([48, 48, mid], 2.8, 1, "black"), cyl([48, 64, mid], 2.2, 1, "black"),
          group([{"type": "revolve", "base": [48, 78, mid], "axis": "y", "profile": [[0, 0], [5, 0.8], [9, 2.8], [11, 5.5]], "hollow": 1.0, "mat": "white"},
                 line([48, 78, mid], [48, 86, mid], 0.6, "steel"), box([47, 86, mid - 1], [2, 2, 2], "black")], rotate=[0, 0, 48], pivot=[48, 78, mid]),
          cyl([60, 35, mid - 6], 4, 3, "black", axis="z"), cyl([60, 35, mid - 7], 5, 1, "orange", axis="z"), cyl([60, 35, mid - 3], 5, 1, "orange", axis="z"),
          line([60, 36, mid - 4], [49, 36, mid + 3], 0.6, "black"),
          cap([31, 35, 6], [12, 2, wd - 12], seed=own.randint(0, 99), rim=1), cap([2, 13, 2], [5, 2, wd - 4], seed=7, rim=1),
          cap([19, 33, 2], [10, 3, wd - 4], seed=own.randint(0, 99), rim=2, bare=0.3), cap([69, 33, 2], [12, 3, wd - 4], seed=own.randint(0, 99), rim=2)]
    return o, ln, wd


def taxi(rng):
    o, ln, wd = parking.car("sedan", "taxi", rng, snow=2, door=True, flat=False, rack=False)
    band = {"checker": ["black", "p_taxi"], "size": 2}
    o += [paint([22, 9, 0], [27, 2, 1], band, only="p_taxi"), paint([22, 9, wd - 1], [27, 2, 1], band, only="p_taxi"),
          # roof sign on two feet, lettered on both faces
          box([35, 23, 8], [1, 3, 1], "black"), box([35, 23, 19], [1, 3, 1], "black"), box([34, 26, 6], [4, 7, 16], "amber"), box([34, 26, 6], [4, 1, 16], "black"),
          text("TAXI", [33.5, 27, 6.5], "black", facing="x", depth=1, op="paint"), text("TAXI", [37.5, 27, 6.5], "black", facing="x", depth=1, op="paint", mirror="z"),
          cap([34, 33, 6], [4, 1, 16], seed=2, rim=0)]
    return o, ln, wd


def plough(rng):
    ln, wd = 124, 38
    own = private(rng, "plough")
    o = [box([4, 8, 6], [ln - 6, 5, wd - 12], "black"), box([4, 12, 4], [18, 14, wd - 8], "orange", round=2), box([20, 12, 2], [26, 28, wd - 4], "orange", round=3),
         box([19.4, 26, 5], [1, 11, wd - 10], "glassd"), box([24, 26, 1.4], [16, 11, 1], "glassd"), box([24, 26, wd - 2.4], [16, 11, 1], "glassd"),
         box([21, 26, 4], [23, 11, wd - 8], "black"), box([3.4, 14, 8], [0.8, 8, wd - 16], "slats"), box([3.5, 16, 4.5], [0.8, 3, 4], "lens"), box([3.5, 16, wd - 8.5], [0.8, 3, 4], "lens"),
         box([30, 40, wd / 2.0 - 4], [6, 3, 8], "orange_l"), text("CITY WORKS", [22, 15, wd - 3], "black", depth=1, op="paint"), text("CITY WORKS", [22, 15, 2], "black", depth=1, op="paint", mirror="x"),
         # tipping body with a load of grit, spreader at the tail
         box([50, 13, 0], [70, 24, wd], "gray", hollow=2, open="top"), box([50, 13, 0], [70, 3, wd], "steel"), box([48, 13, 2], [2, 30, wd - 4], "gray"),
         expr([52, 15, 2], [66, 26, wd - 4], "y < 15+2*floor(2.5*rand(x/9,z/8))+2*floor(1.7*rand(x/5+3,z/5))-0.02*(z-17)*(z-17)", "salt"),
         {"type": "cylinder", "base": [ln + 3, 8, wd / 2.0], "r": 7, "r2": 3, "h": 10, "mat": "steel"}, box([ln - 4, 14, wd / 2.0 - 5], [8, 6, 10], "yellow")]
    for x in range(54, 118, 11):
        o.append(box([x, 16, -0.6], [2, 21, wd + 1.2], "steel"))
    # cab: door seams, handles and steps, windscreen pillar and wipers, mirrors on long arms, exhaust stack, grab rails,
    # work lamps on the roof, the bumper with tow hooks and a plate, hazard tape on the tail
    for z, out in ((2, -1), (wd - 3, 1)):
        o += [paint([25, 13, z], [1, 25, 1], "black"), paint([40, 13, z], [1, 25, 1], "black"), paint([37, 23, z], [2, 1, 1], "black"),
              box([27, 9, z + out], [10, 1, 2], "steel"), box([27, 5, z + out], [10, 1, 2], "steel"), box([22, 28, z + 2 * out], [1, 8, 1], "black"), box([22, 31, z + out], [1, 1, 1], "black"),
              box([45, 20, z + out], [1, 14, 1], "steel")]
    o += [box([19, 26, wd / 2.0 - 1], [1, 11, 2], "orange"), box([19, 26, 7], [1, 1, 9], "black"), box([19, 26, wd - 16], [1, 1, 9], "black"),
          box([46, 12, 3], [2, 36, 2], "steel"), box([46, 48, 3], [2, 2, 2], "black"), box([24, 40, 6], [3, 2, 3], "lens"), box([24, 40, wd - 9], [3, 2, 3], "lens"),
          box([2, 9, 5], [3, 4, wd - 10], "gray"), plate(1, 10, wd / 2.0 - 4), box([1, 9, 8], [1, 2, 2], "red"), box([1, 9, wd - 10], [1, 2, 2], "red"),
          box([ln - 1, 13, 0], [1, 3, wd], {"stripes": ["red", "white"], "axis": "z", "size": 4}), box([ln - 1, 17, 2], [1, 3, 4], "red"), box([ln - 1, 17, wd - 6], [1, 3, 4], "red"),
          box([76, 4, 2], [1, 8, 5], "black"), box([76, 4, wd - 7], [1, 8, 5], "black"), box([110, 4, 2], [1, 8, 5], "black"), box([110, 4, wd - 7], [1, 8, 5], "black")]     # mud flaps
    wheels(o, (14, 78, 100), wd, r=8.5, hub="orange")
    # blade: concave plate on two arms, black wear strip along the bottom, ribs behind it, the lifting ram, marker poles
    o += [{"type": "expr", "at": [-18, 1, -8], "size": [14, 26, wd + 16], "inside": "abs(x-(4+7*sin(3.1416*y/26))) < 1.2", "mat": "yellow"},
          box([-14, 1, -8], [2.4, 2.5, wd + 16], "black"), line([4, 9, 8], [-8, 12, 8], 1.3, "steel"), line([4, 9, wd - 8], [-8, 12, wd - 8], 1.3, "steel"),
          line([6, 22, wd / 2.0], [-9, 20, wd / 2.0], 1.0, "steel"), line([5, 24, wd / 2.0], [-6, 12, wd / 2.0], 1.5, "lgray"),
          {"type": "expr", "at": [-18, 1, -8], "size": [14, 26, wd + 16], "inside": "abs(x-(4+7*sin(3.1416*y/26))) < 0.4 && abs(mod(z,16)-8) < 0.8 && y > 3", "mat": "rust"},
          box([-13, 27, -8], [1, 12, 1], "orange"), box([-13, 27, wd + 7], [1, 12, 1], "orange"), box([-13, 37, -8], [1, 2, 1], "red"), box([-13, 37, wd + 7], [1, 2, 1], "red")]
    for z in range(0, wd + 1, 12):
        o.append(box([-9, 4, z - 0.5], [5, 18, 1], "yellow"))
    # packed snow still on the blade, crust on the cab and the bonnet
    o += [expr([-22, 1, -6], [8, 16, wd + 12], "y < 2*floor(4*rand(z/6+%d,1))+2 && x > 5-0.3*y" % own.randint(0, 50), "snow", op="keep"),
          cap([21, 40, 3], [24, 3, wd - 6], seed=own.randint(0, 99), rim=2, bare=0.3), cap([5, 26, 5], [14, 3, wd - 10], seed=own.randint(0, 99), rim=2),
          cap([54, 37, 0], [64, 1, 2], seed=4, rim=0), cap([54, 37, wd - 2], [64, 1, 2], seed=6, rim=0)]
    return o, ln, wd


MODELS = {"bus": bus, "ambulance": ambulance, "newsvan": newsvan, "taxi": taxi, "plough": plough,
          "gurney": lambda rng: (gurney(), 34, 12)}


def preview(names):
    files = []
    for n in names:
        o, ln, wd = MODELS[n](random.Random(SEED))
        r = call("detail_build", {"origin": [0, 200, 0], "target": "chisel", "grid": 16, "materials": M, "ops": [group(o, move=[24, 0, 24])],
                                  "dry_run": True, "preview": ["iso4", "iso2"], "preview_size": 560}, out=os.path.join(SHOTS, "veh_" + n))
        files += r.get("_images", [])
    out = os.path.join(SHOTS, "veh_sheet.jpg")
    subprocess.run(["montage"] + files + ["-tile", "4x", "-geometry", "+2+2", "-background", "black", out], check=True)
    print(out)


if __name__ == "__main__":
    preview(sys.argv[1:] or list(MODELS))
