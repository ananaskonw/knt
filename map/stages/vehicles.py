"""Vehicle models built from bits, shared by the parking lot and the road: city bus, ambulance with its stretcher,
news van, taxi, snow plough. Every model has its nose at x = 0 (pointing west), stands on y = 0 and reports its size.

Run: python3 vehicles.py [name ...]     renders previews to $SHOTS/veh_<name>_*.png without touching the world
"""
import os
import random
import subprocess
import sys

import parking
from common import SEED, SHOTS, call
from kit import B, box, cut, cyl, expr, group, line, mats, sphere, text, text_width

M = mats(parking.M, {
    "amber": "chisel:antiblock:11",
    "blue_l": "chisel:antiblock:4",
    "red_l": "chisel:antiblock:1",
    "orange_l": "chisel:antiblock:14",
    "seat": "minecraft:wool:11",
    "sheet": "minecraft:wool:0",
    "salt": {"mix": [["minecraft:snow", 3], ["minecraft:sand", 2], ["minecraft:gravel", 1]], "scale": 2},
})


def wheels(o, xs, wd, r=7.5, y=None, hub="lgray", arch=True):
    y = r if y is None else y
    for wx in xs:
        for wz in (-0.5, wd - 4.5):
            if arch:
                o.append({"type": "cylinder", "op": "cut", "base": [wx, y, wz], "axis": "z", "r": r + 1.3, "h": 5})
            o.append(cyl([wx, y, wz + 0.5], r, 4.5, "rubber", axis="z"))
            o.append(cyl([wx, y, wz + (0.2 if wz < 0 else 4.3)], r * 0.48, 0.8, hub, axis="z"))


def bus(rng, route="7"):
    ln, wd = 180, 42
    o = [box([0, 7, 0], [ln, 13, wd], "cyan", round=2), box([0, 19, 0], [ln, 6, wd], "white"),
         box([0, 25, 0], [ln, 17, wd], "glassd"), box([1.2, 25, 1.2], [ln - 2.4, 17, wd - 2.4], "black"),
         box([0, 42, 0], [ln, 9, wd], "white", round=3), box([0, 21, -0.3], [ln, 1.5, wd + 0.6], "orange")]
    for x in range(8, ln - 6, 21):                                   # pillars between the windows
        o += [box([x, 25, 0], [2.5, 17, 1.2], "white"), box([x, 25, wd - 1.2], [2.5, 17, 1.2], "white")]
    # nose: windscreen, destination board, lamps, bumper, mirrors
    tw = text_width("MALL " + route)
    o += [box([0, 19, 0], [1.2, 24, wd], "white"), box([-0.2, 22, 3], [1.4, 19, wd - 6], "glassd"), box([1.2, 22, 3], [1, 19, wd - 6], "black"),
          box([-0.4, 43.5, 7], [1.2, 6.5, wd - 14], "black"), text("MALL " + route, [-1.0, 44.3, (wd - tw) / 2.0], "amber", facing="x", depth=0.7),
          box([-0.5, 11, 3], [0.9, 3.5, 7], "glow"), box([-0.5, 11, wd - 10], [0.9, 3.5, 7], "glow"), box([-1.5, 6, 0], [2.5, 4, wd], "gray"),
          line([1, 38, -0.5], [-3, 36, -4], 0.6, "black"), box([-4, 30, -5.5], [1, 8, 3], "black"),
          line([1, 38, wd + 0.5], [-3, 36, wd + 4], 0.6, "black"), box([-4, 30, wd + 2.5], [1, 8, 3], "black")]
    # tail
    o += [box([ln - 1.2, 19, 0], [1.2, 24, wd], "white"), box([ln - 1.0, 28, 6], [1.2, 11, wd - 12], "glassd"), box([ln - 0.4, 12, 2], [0.8, 3, 5], "red"),
          box([ln - 0.4, 12, wd - 7], [0.8, 3, 5], "red"), box([ln - 0.4, 9, 12], [0.8, 8, wd - 24], "black"), box([ln - 1, 6, 0], [2.5, 4, wd], "gray"),
          text(route, [ln + 0.2, 44, wd / 2.0 - 1.5], "amber", facing="x", depth=0.6, mirror="z")]
    # front door open (steps, dark well), middle door shut
    o += [cut([10, 8, -1], [16, 34, 8]), box([10, 8, 7], [16, 34, 1], "black"), box([10, 8, 1], [16, 4, 6], "gray"), box([10, 12, 4], [16, 4, 3], "gray"),
          box([10, 7, 0], [16, 1.2, 7], "yellow"), box([8.6, 8, -3.5], [1.2, 34, 4.5], "glassd"), box([26.2, 8, -3.5], [1.2, 34, 4.5], "glassd"),
          box([98, 9, -0.3], [17, 33, 0.8], "black"), box([99, 12, -0.5], [7, 28, 0.6], "glassd"), box([107, 12, -0.5], [7, 28, 0.6], "glassd")]
    wheels(o, (34, 142), wd)
    # advertising along the south side, a few windows gone on it
    ad = "MEGAMALL SALE -70%"
    o += [box([52, 8.5, wd - 0.3], [text_width(ad) + 6, 9.5, 0.7], "red"), text(ad, [55, 10.7, wd + 0.3], "white", depth=0.6),
          {"type": "expr", "op": "cut", "at": [44, 25, wd - 1.3], "size": [66, 17, 1.4], "inside": "noise(x/7,y/7) > 0.56"},
          {"type": "expr", "op": "cut", "at": [112, 25, -0.1], "size": [40, 17, 1.4], "inside": "noise(x/6,y/6) > 0.6"}]
    # roof: air conditioner, hatch, snow
    o += [box([70, 51, 9], [44, 5, 24], "lgray", round=2), box([20, 51, 13], [14, 2, 16], "gray"),
          expr([0, 51, 0], [ln, 9, wd], "y < 2.5+4*noise(x/11,z/11)-0.012*(z-21)*(z-21)", "snow", op="keep"),
          expr([70, 56, 9], [44, 5, 24], "y < 1.5+2.5*noise(x/5,z/5)", "snow", op="keep")]
    return o, ln, wd


def gurney(blood=True):
    """Stretcher on wheels, 34 x 12, the sheet thrown back."""
    o = [box([0, 9, 0], [34, 1.2, 12], "steel"), box([1, 10.2, 1], [32, 2.6, 10], "sheet"), box([1, 12.8, 1], [9, 1.6, 10], "white"),
         box([16, 12.8, 0.5], [17, 1.4, 11], "orange"), box([0, 12, 0], [1, 5, 12], "steel", hollow=1, open="x")]
    for x in (3, 30):
        o += [line([x, 9, 1], [x + (4 if x < 10 else -4), 2, 1], 0.6, "steel"), line([x, 9, 11], [x + (4 if x < 10 else -4), 2, 11], 0.6, "steel"),
              cyl([x + (4 if x < 10 else -4), 1.5, 0.5], 1.5, 1.2, "black", axis="z"), cyl([x + (4 if x < 10 else -4), 1.5, 10.5], 1.5, 1.2, "black", axis="z")]
    if blood:
        o.append({"type": "expr", "at": [9, 12.7, 2], "size": [9, 0.5, 8], "inside": "noise(x/2.5,z/2.5) > 0.45", "mat": "blood_dry"})
    return o


def ambulance(rng):
    ln, wd = 92, 34
    o = [box([0, 6, 1], [28, 15, wd - 2], "white", round=3), box([4, 20, 1], [24, 12, wd - 2], "white", round=3),
         {"type": "prism", "points": [[4, 21], [12, 32], [28, 32], [28, 21]], "axis": "z", "from": 2, "depth": wd - 4, "mat": "white"},
         {"type": "prism", "points": [[5, 22], [12.5, 31], [24, 31], [24, 22]], "axis": "z", "from": 1.2, "depth": wd - 2.4, "mat": "glassd"},
         {"type": "prism", "points": [[7, 23], [13, 30], [23, 30], [23, 23]], "axis": "z", "from": 2.4, "depth": wd - 4.8, "mat": "black"},
         box([26, 6, 0], [ln - 26, 38, wd], "white", round=1.5), box([26, 20, -0.25], [ln - 26, 4, wd + 0.5], "red"),
         box([0, 12, 0.8], [26, 2, wd - 1.6], "red")]
    # hollow box body, rear doors thrown open, bench and locker inside
    o += [cut([30, 9, 2], [ln - 30, 32, wd - 4]), box([32, 9, 2], [40, 6, 8], "lgray"), box([32, 9, wd - 9], [22, 26, 7], "steel"),
          box([32, 15, 2], [40, 1.5, 8], "seat"), box([30, 9, 2], [1, 32, wd - 4], "lgray")]
    hw = wd / 2.0 - 1
    for z0, ang in ((-hw, -22), (wd, 22)):          # leaves standing out from the rear corners, swung past square
        leaf = [box([ln - 1.5, 8, z0], [1.5, 33, hw], "white"), box([ln - 1.7, 24, z0 + 3], [1.9, 11, hw - 6], "glassd"), box([ln - 1.75, 18, z0], [2, 4, hw], "red")]
        o.append(group(leaf, rotate=[0, ang, 0], pivot=[ln, 8, 0 if z0 < 0 else wd]))
    for face_z, mir in ((wd + 0.25, None), (-0.85, "x")):
        kw = {"mirror": mir} if mir else {}
        o += [text("AMBULANCE", [44, 10, face_z], "red", depth=0.6, **kw), box([54, 28, face_z], [12, 4, 0.6], "red"), box([58, 24, face_z], [4, 12, 0.6], "red")]
    o += [box([20, 44, 5], [6, 3, wd - 10], "lgray"), box([20, 44, 5], [6, 3.6, 9], "blue_l"), box([20, 44, wd - 14], [6, 3.6, 9], "red_l"),
          box([-0.6, 9, 3], [0.8, 3, 6], "glow"), box([-0.6, 9, wd - 9], [0.8, 3, 6], "glow"), box([-1.2, 5, 0], [2, 3.5, wd], "gray"), box([-0.5, 13, 10], [0.8, 4, wd - 20], "black"),
          box([ln - 0.3, 34, 2], [0.8, 3, 5], "red"), box([ln - 0.3, 34, wd - 7], [0.8, 3, 5], "red"), box([ln - 1, 5, 0], [2.5, 3, wd], "gray")]
    wheels(o, (15, 72), wd, r=6.5)
    o += [expr([26, 44, 0], [ln - 26, 8, wd], "y < 2+3.5*noise(x/9,z/9)", "snow", op="keep"), expr([0, 21, 2], [12, 6, wd - 4], "y < 1.5+2*noise(x/5,z/5)", "snow", op="keep")]
    return o, ln, wd


def newsvan(rng):
    o, ln, wd = parking.car("van", "white", rng, snow=0)
    tw = text_width("NEWS 7", 2)
    o += [box([ln * 0.34, 14, -0.2], [ln * 0.62, 15, 1.2], "white"), box([ln * 0.34, 14, wd - 1.0], [ln * 0.62, 15, 1.2], "white"),
          box([ln * 0.34, 8, -0.4], [ln * 0.62, 4, wd + 0.8], "blue"),
          text("NEWS 7", [ln * 0.65 - tw / 2.0, 17, wd + 0.2], "blue", pixel=2, depth=0.6), text("NEWS 7", [ln * 0.65 - tw / 2.0, 17, -0.8], "blue", pixel=2, depth=0.6, mirror="x"),
          box([30, 32, 5], [36, 2.5, wd - 10], "gray"), cyl([48, 34, wd / 2.0], 1.3, 44, "steel"), cyl([48, 34, wd / 2.0], 2.2, 10, "gray"),
          group([{"type": "revolve", "base": [48, 78, wd / 2.0], "axis": "y", "profile": [[0, 0], [5, 0.8], [9, 2.8], [11, 5.5]], "hollow": 1.0, "mat": "white"},
                 line([48, 78, wd / 2.0], [48, 86, wd / 2.0], 0.6, "steel")], rotate=[0, 0, 48], pivot=[48, 78, wd / 2.0]),
          expr([ln * 0.2, 32, 2], [ln * 0.78, 6, wd - 4], "y < 1.5+3*noise(x/8,z/8)", "snow", op="keep")]
    return o, ln, wd


def taxi(rng):
    o, ln, wd = parking.car("sedan", "yellow", rng, snow=2, door=True)
    o += [box([ln * 0.24, 9, -0.25], [ln * 0.54, 2, wd + 0.5], {"checker": ["black", "yellow"], "size": 2}),
          box([ln * 0.5 - 4, 24.5, wd / 2.0 - 6], [8, 4, 12], "amber"), text("TAXI", [ln * 0.5 + 4.1, 25, wd / 2.0 - 7.5], "black", facing="x", depth=0.5, mirror="z"),
          text("TAXI", [ln * 0.5 - 4.6, 25, wd / 2.0 - 7.5], "black", facing="x", depth=0.5)]
    return o, ln, wd


def plough(rng):
    ln, wd = 124, 38
    o = [box([4, 8, 6], [ln - 6, 5, wd - 12], "black"), box([4, 12, 4], [18, 14, wd - 8], "orange", round=2), box([20, 12, 2], [26, 28, wd - 4], "orange", round=3),
         box([19.4, 26, 5], [1, 11, wd - 10], "glassd"), box([24, 26, 1.4], [16, 11, 1], "glassd"), box([24, 26, wd - 2.4], [16, 11, 1], "glassd"),
         box([21, 26, 4], [23, 11, wd - 8], "black"), box([3.4, 14, 8], [0.8, 8, wd - 16], "black"), box([3.5, 16, 4.5], [0.8, 3, 4], "glow"), box([3.5, 16, wd - 8.5], [0.8, 3, 4], "glow"),
         box([30, 40, wd / 2.0 - 4], [6, 3, 8], "orange_l"), text("CITY WORKS", [22, 15, wd - 1.4], "black", depth=0.7), text("CITY WORKS", [22, 15, 0.7], "black", depth=0.7, mirror="x"),
         # tipping body with a load of grit, spreader at the tail
         box([50, 13, 0], [70, 24, wd], "gray", hollow=2, open="top"), box([50, 13, 0], [70, 3, wd], "steel"), box([48, 13, 2], [2, 30, wd - 4], "gray"),
         expr([52, 15, 2], [66, 26, wd - 4], "y < 17+6*noise(x/12,z/12)-0.02*(z-17)*(z-17)", "salt"),
         {"type": "cylinder", "base": [ln + 3, 8, wd / 2.0], "r": 7, "r2": 3, "h": 10, "mat": "steel"}, box([ln - 4, 14, wd / 2.0 - 5], [8, 6, 10], "yellow")]
    for x in range(54, 118, 11):
        o.append(box([x, 16, -0.6], [2, 21, wd + 1.2], "steel"))
    wheels(o, (14, 78, 100), wd, r=8.5, hub="orange")
    # blade: concave plate on two arms, black wear strip along the bottom
    o += [{"type": "expr", "at": [-18, 1, -8], "size": [14, 26, wd + 16], "inside": "abs(x-(4+7*sin(3.1416*y/26))) < 1.2", "mat": "yellow"},
          box([-14, 1, -8], [2.4, 2.5, wd + 16], "black"), line([4, 9, 8], [-8, 12, 8], 1.3, "steel"), line([4, 9, wd - 8], [-8, 12, wd - 8], 1.3, "steel"),
          line([6, 22, wd / 2.0], [-9, 20, wd / 2.0], 1.0, "steel"),
          {"type": "expr", "at": [-18, 1, -8], "size": [14, 26, wd + 16], "inside": "abs(x-(4+7*sin(3.1416*y/26))) < 0.4 && abs(mod(z,16)-8) < 0.8 && y > 3", "mat": "rust"}]
    o += [expr([20, 40, 2], [26, 6, wd - 4], "y < 1.5+3*noise(x/7,z/7)", "snow", op="keep"), expr([4, 26, 4], [16, 5, wd - 8], "y < 1+2.5*noise(x/5,z/5)", "snow", op="keep")]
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
