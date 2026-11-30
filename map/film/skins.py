#!/usr/bin/env python3
"""Draws the actors' skins as 64 x 64 PNG files in the standard player layout, without an image library.

usage: skins.py            writes map/film/skins/*.png
take.py copies them to config/blockbuster/models/fred/skins of the game, where a morph names one as
{Name:"blockbuster.fred",Skin:"b.a:fred/skins/hazmat.png"}.
"""
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
# limb: u, v of its box in the texture, then width, height, depth in pixels
LIMBS = {"head": (0, 0, 8, 8, 8), "body": (16, 16, 8, 12, 4), "right_arm": (40, 16, 4, 12, 4), "left_arm": (32, 48, 4, 12, 4),
         "right_leg": (0, 16, 4, 12, 4), "left_leg": (16, 48, 4, 12, 4)}


def face(limb, side):
    """Rectangle (x, y, w, h) of one side of a limb. right and left are the figure's own right and left."""
    u, v, w, h, d = LIMBS[limb]
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h), "front": (u + d, v + d, w, h),
            "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}[side]


class Skin:
    def __init__(self):
        self.px = [[(0, 0, 0, 0)] * 64 for _ in range(64)]

    def fill(self, rect, colour, x0=0, y0=0, w=None, h=None, shade=6):
        """Fills a part of a face; a little noise keeps large areas from looking flat."""
        x, y, fw, fh = rect
        for j in range(y0, y0 + (fh - y0 if h is None else h)):
            for i in range(x0, x0 + (fw - x0 if w is None else w)):
                n = ((i * 7 + j * 13 + x * 3 + y * 5) % 5 - 2) * shade // 2
                self.px[y + j][x + i] = tuple(max(0, min(255, c + n)) for c in colour) + (255,)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in self.px)

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
        print(path)


def hazmat():
    """BOREAS protective suit, the one the bodies on the set wear: yellow, black gloves and boots, dark visor, grey
    filter and chest pack, an air bottle on the back."""
    yellow, seam, black, visor, glint, grey, dark, red = (232, 190, 38), (190, 150, 26), (24, 24, 26), (34, 42, 56), (120, 150, 172), (128, 132, 136), (84, 88, 92), (188, 40, 36)
    s = Skin()
    for limb in LIMBS:
        for side in ("top", "bottom", "right", "front", "left", "back"):
            s.fill(face(limb, side), yellow)
    # hood: seam round the top, visor across the face and one pixel round each corner, filter under it
    s.fill(face("head", "top"), seam, 0, 0, 8, 1), s.fill(face("head", "top"), seam, 0, 7, 8, 1)
    s.fill(face("head", "front"), black, 1, 2, 6, 4, shade=0), s.fill(face("head", "front"), visor, 1, 2, 6, 3, shade=2)
    s.fill(face("head", "front"), glint, 2, 2, 2, 1, shade=0), s.fill(face("head", "front"), grey, 2, 6, 4, 2), s.fill(face("head", "front"), dark, 3, 6, 2, 1, shade=0)
    s.fill(face("head", "right"), visor, 7, 2, 1, 3, shade=2), s.fill(face("head", "left"), visor, 0, 2, 1, 3, shade=2)
    s.fill(face("head", "back"), seam, 3, 0, 2, 8)
    # body: zip, chest pack with a red tag, belt; the bottle and its straps on the back
    s.fill(face("body", "front"), seam, 3, 0, 2, 12), s.fill(face("body", "front"), grey, 1, 2, 6, 4), s.fill(face("body", "front"), dark, 1, 5, 6, 1, shade=0)
    s.fill(face("body", "front"), red, 5, 3, 1, 1, shade=0), s.fill(face("body", "front"), black, 0, 10, 8, 1, shade=0)
    s.fill(face("body", "back"), dark, 1, 0, 1, 10, shade=0), s.fill(face("body", "back"), dark, 6, 0, 1, 10, shade=0)
    s.fill(face("body", "back"), grey, 2, 1, 4, 8), s.fill(face("body", "back"), dark, 3, 1, 2, 1, shade=0), s.fill(face("body", "back"), black, 0, 10, 8, 1, shade=0)
    for side in ("right", "left"):
        s.fill(face("body", side), black, 0, 10, 4, 1, shade=0)
    # arms and legs: cuff seam, gloves and boots; a red band on the right arm
    for limb in ("right_arm", "left_arm", "right_leg", "left_leg"):
        for side in ("right", "front", "left", "back"):
            s.fill(face(limb, side), seam, 0, 8, 4, 1), s.fill(face(limb, side), black, 0, 9, 4, 3, shade=2)
        s.fill(face(limb, "bottom"), black, shade=2)
    for side in ("right", "front", "left", "back"):
        s.fill(face("right_arm", side), red, 0, 2, 4, 2, shade=2)
    return s


if __name__ == "__main__":
    hazmat().save(os.path.join(HERE, "skins", "hazmat.png"))
