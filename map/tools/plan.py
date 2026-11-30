#!/usr/bin/env python3
"""Draws a plan of the set from the world itself: the top block and the surface height of every column, shaded as
relief, with the places outlined in red. What lies underground (cave, laboratory, gate hall, freight lift and its
tunnel) is drawn in blue.

usage: plan.py [out.png] [--cache file]      default out: map/plan.png; 2 pixels per block, north is up
  --cache keeps the columns read from the game in a file and uses it on the next run, so the drawing can be changed
  without the game.
"""
import json
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "stages"))
import cave  # noqa: E402
import lab  # noqa: E402
import lift  # noqa: E402
import portal  # noqa: E402
from common import GAS_LOT, LOT, MALL, STORE, TERRAIN, YARD, call  # noqa: E402
from kit import text_rows  # noqa: E402

S = 2                                           # pixels per block
X1, Z1, X2, Z2 = TERRAIN
SURFACE, BELOW, PLATE, WHITE = (214, 64, 38), (0, 124, 196), (22, 26, 32), (245, 247, 250)
# first match on the block id wins
COLOURS = [
    ("snow", (224, 230, 238)), ("leaves", (58, 92, 66)), ("log", (96, 74, 50)), ("basalt", (62, 64, 70)), ("chiseled_rock", (86, 88, 94)),
    ("chiseled_iron", (150, 156, 166)), ("glass", (128, 168, 196)), ("ice", (156, 196, 236)), ("chiseled_wood", (140, 106, 72)),
    ("planks", (140, 106, 72)), ("chiseled_cloth", (206, 206, 210)), ("wool", (206, 206, 210)), ("concrete_white", (206, 208, 210)),
    ("concrete_lightgray", (150, 152, 154)), ("concrete_gray", (98, 100, 104)), ("lantern", (255, 236, 160)), ("glowstone", (255, 236, 160)),
    ("end_rod", (255, 236, 160)), ("factory", (104, 100, 96)), ("technical", (96, 100, 106)), ("tyrian", (84, 90, 100)),
    ("laboratory", (176, 182, 188)), ("blocksteel", (160, 164, 170)), ("aluminum", (176, 180, 186)), ("iron", (170, 172, 176)),
    ("hardened_clay", (150, 92, 66)), ("stone", (124, 124, 126)), ("gravel", (130, 126, 122)), ("dirt", (112, 84, 58)), ("water", (62, 92, 160)),
]
DYES = {"white": (207, 213, 214), "silver": (125, 125, 115), "gray": (55, 58, 62), "black": (12, 14, 18), "red": (142, 33, 33),
        "yellow": (240, 175, 21), "orange": (224, 97, 1), "cyan": (21, 119, 136), "blue": (45, 47, 143), "light_blue": (36, 137, 199),
        "lime": (94, 169, 25), "green": (73, 91, 36), "brown": (96, 60, 32), "pink": (214, 101, 143), "purple": (100, 32, 156)}


def colour(name, unknown):
    if name.startswith("minecraft:concrete") and "color=" in name:
        return DYES.get(name.split("color=")[1].split("]")[0].split(",")[0], (128, 128, 128))
    for key, c in COLOURS:
        if key in name:
            return c
    unknown[name.split("[")[0]] = unknown.get(name.split("[")[0], 0) + 1
    return (128, 128, 128)


def columns(cache=None):
    """Surface height and top block of every column of the landscape: (heights[z][x], blocks[z][x], names)."""
    if cache and os.path.exists(cache):
        with open(cache) as f:
            d = json.load(f)
        return d["h"], d["b"], d["names"]
    w, d = X2 - X1 + 1, Z2 - Z1 + 1
    h, b, names = [[0] * w for _ in range(d)], [[0] * w for _ in range(d)], []
    for tz in range(Z1, Z2 + 1, 256):
        for tx in range(X1, X2 + 1, 256):
            r = call("heightmap", {"from": [tx, tz], "to": [min(X2, tx + 255), min(Z2, tz + 255)], "with_blocks": True})
            ids = {}
            for ch, name in r["top_block_palette"].items():
                if name not in names:
                    names.append(name)
                ids[ch] = names.index(name)
            for j, (row, top) in enumerate(zip(r["rows"], r["top_blocks"])):
                ys = [int(v) for v in row.split()]
                if len(ys) != len(top):
                    sys.exit("heightmap: %d heights for %d blocks in one row" % (len(ys), len(top)))
                for i, y in enumerate(ys):
                    h[tz - Z1 + j][tx - X1 + i] = y
                    b[tz - Z1 + j][tx - X1 + i] = ids.get(top[i], 0)
            print("  columns from x=%d z=%d" % (tx, tz), flush=True)
    if cache:
        with open(cache, "w") as f:
            json.dump({"h": h, "b": b, "names": names}, f)
    return h, b, names


class Image:
    def __init__(self, w, h):
        self.w, self.h, self.b = w, h, bytearray(w * h * 3)

    def dot(self, x, y, c, t=1):
        for j in range(int(y), int(y) + t):
            for i in range(int(x), int(x) + t):
                if 0 <= i < self.w and 0 <= j < self.h:
                    self.b[(j * self.w + i) * 3:(j * self.w + i) * 3 + 3] = bytes(c)

    def line(self, a, b, c, t=2):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for k in range(n + 1):
            self.dot(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, c, t)

    def rect(self, a, b, c, t=2):
        """Outline of the box from pixel a to pixel b, drawn inwards."""
        (x1, y1), (x2, y2) = a, (b[0] - t, b[1] - t)
        for p, q in (((x1, y1), (x2, y1)), ((x1, y2), (x2, y2)), ((x1, y1), (x1, y2)), ((x2, y1), (x2, y2))):
            self.line(p, q, c, t)

    def circle(self, centre, r, c, t=2):
        n = int(2 * math.pi * r) + 8
        for k in range(n):
            self.dot(centre[0] + r * math.cos(2 * math.pi * k / n), centre[1] + r * math.sin(2 * math.pi * k / n), c, t)

    def text(self, at, s, c=WHITE, plate=PLATE, scale=3, right=False):
        """Pixel text on a plate; at is its top left corner, or its top right one with right=True."""
        rows = text_rows(s)
        if right:
            at = (at[0] - len(rows[0]) * scale, at[1])
        for j in range(-3, 5 * scale + 3):
            for i in range(-3, len(rows[0]) * scale + 3):
                self.dot(at[0] + i, at[1] + j, plate)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == "#":
                    self.dot(at[0] + i * scale, at[1] + j * scale, c, scale)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.b[y * self.w * 3:(y + 1) * self.w * 3]) for y in range(self.h))

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def px(x, z):
    """Pixel of the north-west corner of a block column."""
    return int((x - X1) * S), int((z - Z1) * S)


def box(img, r, c, t=2):
    img.rect(px(r[0], r[1]), px(r[2] + 1, r[3] + 1), c, t)


def draw(h, b, names):
    w, d = len(h[0]), len(h)
    img, unknown = Image(w * S, d * S), {}
    base = [colour(n, unknown) for n in names]
    for z in range(d):
        for x in range(w):
            # light from the north-west, and a little brighter with height
            slope = h[max(0, z - 1)][max(0, x - 1)] - h[min(d - 1, z + 1)][min(w - 1, x + 1)]
            k = max(0.5, min(1.1, 1 - 0.06 * slope)) + 0.003 * (h[z][x] - 100)
            img.dot(x * S, z * S, [max(0, min(255, int(v * k))) for v in base[b[z][x]]], S)
    if unknown:
        print("  no colour for:", ", ".join("%s (%d)" % kv for kv in sorted(unknown.items(), key=lambda kv: -kv[1])[:12]))
    # underground: the cave from the shaft to the vault door, the laboratory, the gate hall, the lift and its tunnel
    for a, c, _, _ in cave.SEGS:
        if a != c and not a.startswith("K"):
            img.line(px(cave.P[a][0], cave.P[a][2]), px(cave.P[c][0], cave.P[c][2]), BELOW, 3)
    for name in ("C", "F", "H"):
        img.circle(px(cave.P[name][0], cave.P[name][2]), cave.P[name][3] * S, BELOW)
    for r in lab.ROOMS.values():
        box(img, r, BELOW, 1)
    img.circle(px(portal.HX, portal.HZ), portal.R * S, BELOW)
    img.circle(px(portal.RING[0], portal.RING[2]), 5, BELOW, 3)
    box(img, (lift.SX1, lift.SZ1, lift.SX2, lift.SZ2), BELOW, 3)
    box(img, (lift.TX1, lift.SZ1, lift.HW + 2, lift.SZ2), BELOW, 1)
    # on the surface
    for r in (GAS_LOT, STORE, LOT, MALL, YARD):
        box(img, r, SURFACE)
    # labels: block x, z of the plate's corner, text, colour, True when the plate ends there instead of starting
    for x, z, s, c, right in ((GAS_LOT[0], GAS_LOT[1] - 12, "GAS STATION", SURFACE, False), (X1 + 4, -4.5, "ROAD", PLATE, False),
                              (LOT[0] + 3, LOT[1] + 3, "PARKING LOT", SURFACE, False), (MALL[2], MALL[3] + 3, "MEGAMALL", SURFACE, True),
                              (YARD[0] - 4, YARD[1] + 6, "SERVICE YARD", SURFACE, True), (-20, -32, "CAVE", BELOW, True),
                              (40, 60, "LABORATORY", BELOW, False), (45, 110, "GATE HALL", BELOW, False), (-58, 110.5, "FREIGHT LIFT B3", BELOW, False)):
        img.text(px(x, z), s, WHITE, c, right=right)
    # north arrow and scale
    img.line((26, 70), (26, 22), PLATE, 3), img.line((26, 20), (15, 36), PLATE, 3), img.line((26, 20), (37, 36), PLATE, 3)
    img.text((46, 24), "N")
    img.line((14, d * S - 22), (14 + 100 * S, d * S - 22), PLATE, 4)
    img.text((24 + 100 * S, d * S - 30), "100 BLOCKS")
    return img


def main(argv):
    cache = argv[argv.index("--cache") + 1] if "--cache" in argv else None
    rest = [a for a in argv if a != "--cache" and a != cache]
    out = rest[0] if rest else os.path.join(os.path.dirname(HERE), "plan.png")
    img = draw(*columns(cache))
    img.save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
