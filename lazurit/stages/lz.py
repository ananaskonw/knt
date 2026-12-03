"""Shared layout, materials and helpers for the build scripts of Object "Lazurit".

Every stage script is deterministic and can be run again: it clears its own volume first, then builds.
Coordinates are world blocks: +x east, +z south, y up. Bit models count in bits, 16 to a block (B).
"""
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
os.environ.setdefault("SHOTS", "/tmp/lz")
sys.path.insert(0, os.path.join(REPO, "map", "tools"))
sys.path.insert(0, os.path.join(REPO, "map", "stages"))
import mcp  # noqa: E402
from common import _CHARS, fbm, rect_dist, rnd, smooth, vnoise  # noqa: E402,F401
from common import Vox as _Vox  # noqa: E402
from kit import B, box, cut, cyl, expr, group, line, path, sphere  # noqa: E402,F401

SHOTS = os.environ["SHOTS"]
SEED = 19860426

# ---------------------------------------------------------------- layout (block coordinates, inclusive)
G = 64                              # feet level on the surface; the top ground block is G-1
U = 39                              # feet level of the bunker, 25 below the hangar floor
CENTER = (256, 256)
LAND = (112, 112, 400, 400)         # x1, z1, x2, z2 of the shaped landscape and forest
FENCE = (226, 226, 285, 285)        # perimeter fence line, 60 x 60
HANGAR = (250, 226, 269, 255)       # outer walls of the hangar, 20 x 30; the back wall (z=226) carries the blast door
GATE = (256, 285, 263, 285)         # opening in the south fence
ROAD_X = (256, 263)                 # asphalt between the gate and the hangar apron, centre line x = 260.0
# Centre line of the road from the gate out through the forest to the south-west edge of the landscape.
ROAD = [(260, 262), (260, 286), (260, 297), (257, 310), (249, 324), (236, 337), (218, 347), (196, 353), (172, 361),
        (150, 374), (130, 391), (112, 404)]
BLAST = (258, 64, 225, 261, 67, 226)  # the 4 x 4 opening of the blast door, two blocks deep

# Stair core north of the hangar, under the mound. The stair runs once round the lift shaft.
WELL = (253, 211, 266, 224)         # inside of the stairwell
CAGE = (256, 214, 263, 221)         # outside of the shaft enclosure
SHAFT = (257, 215, 262, 220)        # inside of the lift shaft
WELL_TOP = 63                       # feet level of the top landing, one block below the hangar floor

# Underground rooms: name -> (x1, y1, z1, x2, y2, z2), the air inside. Floor block at y1-1, ceiling block at y2+1.
ROOMS = {
    "vestibule": (257, 39, 226, 261, 42, 231),
    "corridor": (257, 39, 232, 261, 42, 271),
    "barracks": (244, 39, 228, 255, 42, 241),
    "archive": (244, 39, 243, 255, 42, 254),
    "cells": (244, 39, 256, 255, 42, 271),
    "medbay": (263, 39, 228, 272, 42, 239),
    "lab": (263, 39, 241, 278, 43, 256),
    "control": (263, 39, 258, 276, 42, 271),
    "reactor": (257, 35, 273, 274, 42, 290),
}
# Door openings: name -> (x1, y1, z1, x2, y2, z2) of the hole in the wall.
DOORS = {
    "well": (258, 39, 225, 260, 41, 225),
    "barracks": (256, 39, 235, 256, 41, 236),
    "archive": (256, 39, 250, 256, 41, 251),
    "cells": (256, 39, 262, 256, 41, 263),
    "medbay": (262, 39, 233, 262, 41, 234),
    "lab": (262, 39, 247, 262, 41, 249),
    "control": (262, 39, 264, 262, 41, 265),
    "reactor": (258, 39, 272, 260, 41, 272),
}
WINDOW = (264, 40, 272, 273, 42, 272)   # control room glass over the reactor hall


# ---------------------------------------------------------------- game calls
def call(tool, args=None, **kw):
    """One tool call. If the game is being restarted the call waits for it and is sent again."""
    for attempt in range(3):
        try:
            return mcp.call(tool, args, **kw)
        except mcp.McpError:
            raise
        except Exception as e:      # connection refused or dropped: the game is down or restarting
            print("  game not reachable (%s), waiting" % type(e).__name__, flush=True)
            t0 = time.time()
            while not mcp.health() and time.time() - t0 < 900:
                time.sleep(5)
            time.sleep(8)
    raise RuntimeError("the game did not come back")


def cmd(*commands):
    return call("run_commands", {"commands": list(commands)})


def fill(a, b, block, **kw):
    args = {"from": list(a), "to": list(b), "block": block, "updates": False}
    args.update(kw)
    return call("fill", args)


def clear(a, b):
    """Air-fills a box in slabs that stay under the per-call block limit."""
    x1, y1, z1 = [min(a[i], b[i]) for i in range(3)]
    x2, y2, z2 = [max(a[i], b[i]) for i in range(3)]
    step = max(1, 400000 // ((x2 - x1 + 1) * (z2 - z1 + 1)))
    y = y1
    while y <= y2:
        fill([x1, y, z1], [x2, min(y2, y + step - 1), z2], "minecraft:air")
        y += step


def setblocks(blocks):
    """blocks = [(x, y, z, id), ...] of normal blocks."""
    for k in range(0, len(blocks), 4000):
        call("set_blocks", {"blocks": [{"x": b[0], "y": b[1], "z": b[2], "block": b[3]} for b in blocks[k:k + 4000]], "updates": False})


HOME = (260.5, 80.0, 250.5)         # where the player hangs while the site is built: every chunk of the site is loaded


def stand(x=HOME[0], y=HOME[1], z=HOME[2], ticks=30):
    """Moves the player. The game works out light only in loaded chunks, and they are loaded round the player
    (128 blocks each way), so work that lies further out needs the player near it."""
    call("set_player", {"player": "Builder", "fly": True})
    call("teleport", {"target": "Builder", "to": [x, y, z]})
    call("wait", {"ticks": ticks})


class Vox(_Vox):
    """The sparse block buffer of the Deep Winter scripts. follow=True moves the player to each tile before it is
    sent, for work on the far parts of the landscape."""

    def flush(self, name="", updates=False, follow=False):
        tiles = {}
        for (x, y, z), b in self.cells.items():
            tiles.setdefault((x // self.tile, z // self.tile), []).append((x, y, z, b))
        t0, n, at = time.time(), 0, None
        for (tx, tz), cells in sorted(tiles.items()):
            ys = [c[1] for c in cells]
            y0, y1 = min(ys), max(ys)
            x0, z0 = tx * self.tile, tz * self.tile
            if follow:
                here = (min(336, max(176, x0 + self.tile // 2)), min(336, max(176, z0 + self.tile // 2)))
                if at is None or abs(here[0] - at[0]) + abs(here[1] - at[1]) > 60:
                    stand(here[0], 120, here[1], ticks=40)
                    at = here
            palette, rev = {}, {}
            grid = [[["."] * self.tile for _ in range(self.tile)] for _ in range(y1 - y0 + 1)]
            for x, y, z, b in cells:
                ch = rev.get(b)
                if ch is None:
                    ch = _CHARS[len(rev)]
                    rev[b] = ch
                    palette[ch] = b
                grid[y - y0][z - z0][x - x0] = ch
            layers = [["".join(row) for row in layer] for layer in grid]
            call("build_voxels", {"origin": [x0, y0, z0], "voxels": {"palette": palette, "layers": layers}, "updates": updates})
            n += len(cells)
        print("  blocks %-22s %7d in %d tiles %5.1fs" % (name, n, len(tiles), time.time() - t0), flush=True)
        self.cells = {}


def detail(origin, ops, materials=None, parts=None, vars=None, edit=False, name="", quiet=False, **kw):
    """One Chisels and Bits model. Coordinates are bits (16 per block) from the min corner of origin.
    Pass clip=[x1,y1,z1,x2,y2,z2] in bits: a model replaces every block it touches, also floor and wall blocks."""
    args = {"origin": list(origin), "target": "chisel", "grid": 16, "ops": ops, "materials": materials if materials is not None else M}
    if parts:
        args["parts"] = parts
    if vars:
        args["vars"] = vars
    if edit:
        args["edit"] = True
    args.update(kw)
    t = time.time()
    r = call("detail_build", args)
    if not quiet:
        print("  detail %-24s %6s blocks %5.1fs" % (name, r.get("blocks_changed", r.get("blocks")), time.time() - t), flush=True)
    return r


def preview(ops, name, views=("iso", "front"), materials=None, size=560, **kw):
    """Renders a model without the game window and without touching the world: /tmp/lz/pv_<name>_N.png"""
    args = {"origin": [300, 150, 300], "target": "chisel", "grid": 16, "ops": ops, "materials": materials if materials is not None else M,
            "dry_run": True, "preview": list(views), "preview_size": size}
    args.update(kw)
    r = call("detail_build", args, out=os.path.join(SHOTS, "pv_" + name))
    return r.get("_images") if isinstance(r, dict) else None


def shot(name, camera, look_at, width=1280, fov=None, settle=1500, quality=0.88):
    args = {"camera": list(camera), "look_at": list(look_at), "max_width": width, "settle_ms": settle, "quality": quality}
    if fov:
        args["fov"] = fov
    r = call("screenshot", args, out=os.path.join(SHOTS, name))
    return r.get("_images", [None])[0] if isinstance(r, dict) else None


def sheet(name, views, nv=False, width=640):
    """Several small pictures tiled into one: views = [(camera, look_at) or (camera, look_at, fov), ...].
    nv=True gives the player night vision, so that dark rooms can be judged; nv=False shows the real light.
    Builders share one game: a lock makes the sheets take turns, so each is taken in the light it asked for."""
    import fcntl
    import subprocess
    files = []
    os.makedirs(SHOTS, exist_ok=True)
    with open(os.path.join(SHOTS, ".camera.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        cmd("effect Builder minecraft:night_vision 100000 0 true" if nv else "effect Builder clear")
        for i, v in enumerate(views):
            files.append(shot("_%s_%d" % (name, i), v[0], v[1], width=width, fov=v[2] if len(v) > 2 else 85, settle=2500 if i else 4000))
    out = os.path.join(SHOTS, name + ".jpg")
    cols = 1 if len(files) == 1 else 2 if len(files) <= 4 else 3
    subprocess.run(["montage"] + files + ["-tile", "%dx" % cols, "-geometry", "+2+2", "-background", "black", out], check=True)
    for f in files:
        os.remove(f)
    print(out)
    return out


def rng(*key):
    """A random generator that depends only on its key: the same script builds the same thing every time."""
    return random.Random("%d:%s" % (SEED, ":".join(str(k) for k in key)))


def bits(room, pad=0):
    """Clip box in bits for a model whose origin is the room's min corner: the air of the room, grown by pad bits."""
    x1, y1, z1, x2, y2, z2 = room
    return [-pad, -pad, -pad, (x2 - x1 + 1) * B + pad, (y2 - y1 + 1) * B + pad, (z2 - z1 + 1) * B + pad]


# ---------------------------------------------------------------- materials
# Every full cube works as a bit. A bit shows the part of the block's texture that lies at its place in the block,
# so textures with a frame (glass, sea lantern, chisel:antiblock, most chisel metal variants but 2) draw a line
# along the block edges on a large surface. Chiseled blocks give no light: light comes from normal blocks.
M = {
    # concrete and masonry
    "conc": "minecraft:concrete:8",                 # smooth grey concrete, the bunker's walls
    "conc_d": "minecraft:concrete:7",               # darker concrete: ceilings, plinths
    "conc_b": "chisel:concrete_lightgray:15",       # board-marked concrete, horizontal lines
    "conc_p": "chisel:concrete_lightgray:7",        # pale raw concrete
    "conc_x": "chisel:concrete_lightgray:0",        # crazed concrete
    "cement": "minecraft:concrete_powder:8",        # rough cement, dust
    "dust": "minecraft:concrete_powder:8",
    "sbrick": "minecraft:stonebrick",
    "sbrick_x": "minecraft:stonebrick:2",           # cracked
    "sbrick_m": "minecraft:stonebrick:1",           # mossy
    "cobble": "minecraft:cobblestone",
    "moss": "minecraft:mossy_cobblestone",
    "stone": "minecraft:stone",
    "andesite": "minecraft:stone:6",                # polished andesite, the floors
    "andesite_r": "minecraft:stone:5",
    "brick": "minecraft:brick_block",
    "brick_d": "chisel:bricks:7",
    "quartz": "minecraft:quartz_block",             # white wall panels
    "white": "minecraft:concrete:0",
    "offwhite": "minecraft:concrete_powder:0",
    "tile_w": "chisel:laboratory:6",
    "tile_g": "chisel:laboratory:7",
    "cyan": "minecraft:stained_hardened_clay:9",    # cyan terracotta: the painted band of the walls
    "cyan_l": "minecraft:concrete_powder:9",
    "asphalt": "chisel:basalt:7",
    "gravel": "minecraft:gravel",
    "dirt": "minecraft:dirt",
    "mud": "minecraft:concrete_powder:12",
    "grass": "minecraft:concrete:13",               # dark green that needs no biome tint, for tufts and moss
    "lichen": "minecraft:concrete_powder:5",
    "leaf": "minecraft:leaves:5",
    # metal
    "iron": "minecraft:iron_block",
    "iron_d": "chisel:blockiron:2",                 # dark iron trim
    "steel": "chisel:blocksteel:2",
    "steel_l": "chisel:tyrian:15",                  # bright steel plate
    "alu": "chisel:blockaluminum:2",
    "tin": "chisel:blocktin:2",
    "lead": "chisel:blocklead:2",
    "copper": "chisel:blockcopper:2",
    "bronze": "chisel:blockbronze:2",
    "gold": "minecraft:gold_block",
    "rust": "chisel:factory:1",
    "rust_d": "chisel:factory:14",
    "rust_o": "minecraft:stained_hardened_clay:1",  # orange rust without a pattern
    "rust_b": "minecraft:stained_hardened_clay:12",
    "rusty": {"mix": [["chisel:factory:1", 3], ["chisel:factory:14", 2], ["minecraft:stained_hardened_clay:12", 2],
                      ["minecraft:stained_hardened_clay:1", 1]], "scale": 3, "smooth": 3},
    "rusty_iron": {"mix": [["chisel:blockiron:2", 5], ["chisel:factory:14", 2], ["minecraft:stained_hardened_clay:12", 1]], "scale": 3, "smooth": 4},
    "copper_old": {"mix": [["chisel:blockcopper:2", 5], ["minecraft:stained_hardened_clay:12", 2], ["minecraft:prismarine:2", 1]], "scale": 3, "smooth": 3},
    "verdigris": "minecraft:prismarine:2",
    "grate": "chisel:technical:13",
    "black": "minecraft:concrete:15",
    "gray": "minecraft:concrete:7",
    "lgray": "minecraft:concrete:8",
    "rubber": "minecraft:coal_block",               # cables, tyres
    "soot": "minecraft:concrete_powder:15",
    "char": "minecraft:coal_block",
    # paint
    "red": "minecraft:concrete:14",
    "red_d": "minecraft:stained_hardened_clay:14",
    "orange": "minecraft:concrete:1",
    "yellow": "minecraft:concrete:4",
    "ochre": "minecraft:stained_hardened_clay:4",
    "green": "minecraft:concrete:13",
    "green_army": "minecraft:stained_hardened_clay:13",
    "olive": "minecraft:stained_hardened_clay:5",
    "lime": "minecraft:concrete:5",
    "blue": "minecraft:concrete:11",
    "blue_d": "minecraft:stained_hardened_clay:11",
    "lblue": "minecraft:concrete:3",
    "brown": "minecraft:concrete:12",
    "khaki": "minecraft:stained_hardened_clay:0",
    "pink": "minecraft:stained_hardened_clay:6",
    "hazard": {"select": "floor((x+y+z)/3)%2", "of": ["minecraft:concrete:4", "minecraft:concrete:15"]},
    "hazard_o": {"select": "floor((x+y+z)/3)%2", "of": ["minecraft:concrete:1", "minecraft:concrete:0"]},
    # wood, paper, cloth
    "wood": "minecraft:planks:1",                   # spruce
    "wood_l": "minecraft:planks:2",                 # birch
    "wood_o": "minecraft:planks",                   # oak
    "wood_d": "minecraft:planks:5",                 # dark oak
    "log": "minecraft:log:1",
    "log_d": "minecraft:log2:1",
    "card": "minecraft:stained_hardened_clay:12",   # cardboard
    "card_l": "minecraft:stained_hardened_clay:4",
    "paper": "minecraft:concrete_powder:0",
    "paper_y": "minecraft:stained_hardened_clay",   # yellowed
    "cloth": "minecraft:wool:8",
    "cloth_g": "minecraft:wool:13",
    "cloth_w": "minecraft:wool",
    "cloth_k": "minecraft:wool:12",
    "leather": "minecraft:stained_hardened_clay:12",
    "sack": "minecraft:wool:12",
    # glass and light
    "glass": "minecraft:glass",
    "glass_g": "minecraft:stained_glass:8",
    "glass_k": "minecraft:stained_glass:15",
    "glass_b": "minecraft:stained_glass:11",
    "glass_c": "minecraft:stained_glass:3",
    "glass_r": "minecraft:stained_glass:14",
    "glass_n": "minecraft:stained_glass:13",
    "ice": "minecraft:ice",
    "lamp": "minecraft:sea_lantern",
    "glow": "minecraft:glowstone",
    # full-bright colours: they look lit in the dark but light nothing (indicator lamps, screens, crystal glare)
    "led_r": "chisel:antiblock:1",
    "led_g": "chisel:antiblock:10",
    "led_y": "chisel:antiblock:11",
    "led_o": "chisel:antiblock:14",
    "led_b": "chisel:antiblock:4",
    "led_c": "chisel:antiblock:6",
    "led_lb": "chisel:antiblock:12",
    "led_w": "chisel:antiblock:15",
    "led_k": "chisel:antiblock:0",
    "screen": "chisel:laboratory:10",
    # the blue crystal
    "lapis": "minecraft:lapis_block",
    "lapis_s": "chisel:lapis:1",
    "lapis_r": "chisel:lapis:0",
    "crystal": {"mix": [["minecraft:lapis_block", 4], ["chisel:antiblock:4", 2], ["chisel:antiblock:12", 1], ["minecraft:stained_glass:11", 2]], "scale": 2},
    "stain": {"mix": [["minecraft:stained_hardened_clay:14", 3], ["minecraft:nether_wart_block", 1], ["minecraft:stained_hardened_clay:12", 2]], "scale": 1},
}


def mats(*extra):
    m = dict(M)
    for e in extra:
        m.update(e)
    return m


# ---------------------------------------------------------------- stencil lettering, Latin and Cyrillic, 5 rows high
_G = {
    "A": ".#./#.#/###/#.#/#.#", "B": "##./#.#/##./#.#/##.", "C": ".##/#../#../#../.##", "D": "##./#.#/#.#/#.#/##.",
    "E": "###/#../##./#../###", "F": "###/#../##./#../#..", "G": ".##/#../#.#/#.#/.##", "H": "#.#/#.#/###/#.#/#.#",
    "I": "###/.#./.#./.#./###", "J": "..#/..#/..#/#.#/.#.", "K": "#.#/#.#/##./#.#/#.#", "L": "#../#../#../#../###",
    "M": "#...#/##.##/#.#.#/#...#/#...#", "N": "#..#/##.#/#.##/#..#/#..#", "O": ".#./#.#/#.#/#.#/.#.", "P": "##./#.#/##./#../#..",
    "Q": ".#./#.#/#.#/##./.##", "R": "##./#.#/##./#.#/#.#", "S": ".##/#../.#./..#/##.", "T": "###/.#./.#./.#./.#.",
    "U": "#.#/#.#/#.#/#.#/###", "V": "#.#/#.#/#.#/#.#/.#.", "W": "#...#/#...#/#.#.#/##.##/#...#", "X": "#.#/#.#/.#./#.#/#.#",
    "Y": "#.#/#.#/.#./.#./.#.", "Z": "###/..#/.#./#../###",
    "0": "###/#.#/#.#/#.#/###", "1": ".#./##./.#./.#./###", "2": "##./..#/.#./#../###", "3": "##./..#/.#./..#/##.",
    "4": "#.#/#.#/###/..#/..#", "5": "###/#../##./..#/##.", "6": ".##/#../##./#.#/.#.", "7": "###/..#/.#./.#./.#.",
    "8": "###/#.#/###/#.#/###", "9": "###/#.#/###/..#/##.",
    " ": "../../../../..", "-": ".../.../###/.../...", ".": "./././././#", ",": "../../../.#/#.", "!": "#/#/#/./#", ":": "././#/./#",
    "/": "..#/..#/.#./#../#..", "+": ".../.#./###/.#./...", "=": ".../###/.../###/...", "%": "#.#/..#/.#./#../#.#",
    "?": "##./..#/.#./.../.#.", "\"": "#.#/#.#/.../.../...", "(": ".#/#./#./#./.#", ")": "#./.#/.#/.#/#.", "№": "#..#.##/##.#.##/#.##.../#..#.##/#..#...",
    "А": ".#./#.#/###/#.#/#.#", "Б": "###/#../##./#.#/##.", "В": "##./#.#/##./#.#/##.", "Г": "###/#../#../#../#..",
    "Д": ".###./.#.#./.#.#./#####/#...#", "Е": "###/#../##./#../###", "Ё": "###/#../##./#../###", "Ж": "#.#.#/#.#.#/.###./#.#.#/#.#.#",
    "З": "##./..#/.#./..#/##.", "И": "#..#/#..#/#.##/##.#/#..#", "Й": ".##./#..#/#.##/##.#/#..#", "К": "#.#/#.#/##./#.#/#.#",
    "Л": ".##/#.#/#.#/#.#/#.#", "М": "#...#/##.##/#.#.#/#...#/#...#", "Н": "#.#/#.#/###/#.#/#.#", "О": ".#./#.#/#.#/#.#/.#.",
    "П": "###/#.#/#.#/#.#/#.#", "Р": "##./#.#/##./#../#..", "С": ".##/#../#../#../.##", "Т": "###/.#./.#./.#./.#.",
    "У": "#.#/#.#/.##/..#/##.", "Ф": ".###./#.#.#/.###./..#../..#..", "Х": "#.#/#.#/.#./#.#/#.#", "Ц": "#.#./#.#./#.#./###./...#",
    "Ч": "#.#/#.#/.##/..#/..#", "Ш": "#.#.#/#.#.#/#.#.#/#.#.#/#####", "Щ": "#.#.#./#.#.#./#.#.#./#####./.....#",
    "Ъ": "##../.#../.##./.#.#/.##.", "Ы": "#...#/#...#/##..#/#.#.#/##..#", "Ь": "#../#../##./#.#/##.", "Э": "##./..#/.##/..#/##.",
    "Ю": "#.###/#.#.#/###.#/#.#.#/#.###", "Я": ".##/#.#/.##/#.#/#.#",
}


def text_rows(s):
    rows = ["", "", "", "", ""]
    for i, ch in enumerate(s.upper()):
        g = _G.get(ch, _G[" "]).split("/")
        for r in range(5):
            rows[r] += ("" if i == 0 else ".") + g[r]
    return rows


def text_width(s, pixel=1):
    return len(text_rows(s)[0]) * pixel


def text(s, at, mat, pixel=1, facing="z", depth=1, **kw):
    """Stencil lettering as a sprite; at = min corner of the text box, 5 * pixel high.
    facing "z" is read by somebody looking north, with mirror="x" by somebody looking south;
    facing "x" is read looking east, with mirror="z" looking west. Both faces of the plate need whole coordinates."""
    o = {"type": "sprite", "at": list(at), "rows": text_rows(s), "palette": {"#": mat}, "facing": facing, "depth": depth, "pixel": pixel}
    o.update(kw)
    return o
