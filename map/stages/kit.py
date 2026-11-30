"""Building kit for bit models: op helpers, shared materials, a pixel font.

All sizes are bits (16 per block). Shapes follow MCP Bridge's detail_build (see detail_help).
"""

B = 16

MATS = {
    "snow": "minecraft:snow",
    "ice": "minecraft:packed_ice",
    "icicle": "minecraft:ice",
    "asphalt": "chisel:basalt:7",
    "conc": "chisel:concrete_lightgray:7",
    "conc_w": "chisel:concrete_white:7",
    "lgray": "minecraft:concrete:8",
    "gray": "minecraft:concrete:7",
    "black": "minecraft:concrete:15",
    "white": "minecraft:concrete:0",
    "quartz": "minecraft:quartz_block",
    "blue": "minecraft:concrete:11",
    "lblue": "minecraft:concrete:3",
    "cyan": "minecraft:concrete:9",
    "orange": "minecraft:concrete:1",
    "red": "minecraft:concrete:14",
    "yellow": "minecraft:concrete:4",
    "green": "minecraft:concrete:13",
    "lime": "minecraft:concrete:5",
    "brown": "minecraft:concrete:12",
    "pink": "minecraft:concrete:6",
    "purple": "minecraft:concrete:10",
    "steel": "chisel:blocksteel:2",
    "alu": "chisel:blockaluminum:2",
    "iron": "minecraft:iron_block",
    "rust": "chisel:factory:1",
    "rust2": "chisel:factory:14",
    "hazard": "chisel:factory:6",
    "glass": "minecraft:glass",
    "tint": "minecraft:stained_glass:15",
    "wood": "minecraft:planks:1",
    "wood_l": "minecraft:planks:2",
    "wood_d": "minecraft:planks:5",
    "card": "minecraft:stained_hardened_clay:12",   # cardboard
    "paper": "minecraft:concrete_powder:0",
    "rubber": "minecraft:coal_block",
    "lamp": "minecraft:sea_lantern",
    "glow": "minecraft:glowstone",
    "blood": {"mix": [["minecraft:nether_wart_block", 3], ["minecraft:concrete:14", 2], ["minecraft:stained_hardened_clay:14", 2]], "scale": 1},
    "blood_dry": {"mix": [["minecraft:stained_hardened_clay:14", 3], ["minecraft:nether_wart_block", 1]], "scale": 1},
    # mixed shelf stock: small packs in loud colours
    "goods": {"mix": ["minecraft:concrete:14", "minecraft:concrete:4", "minecraft:concrete:11", "minecraft:concrete:1", "minecraft:concrete:5",
                      "minecraft:concrete:0", "minecraft:concrete:3", "minecraft:concrete:10", "minecraft:concrete:13"], "scale": [3, 4, 3]},
    "bottles": {"mix": ["minecraft:stained_glass:5", "minecraft:stained_glass:14", "minecraft:stained_glass:1", "minecraft:stained_glass:3",
                        "minecraft:stained_glass:12", "minecraft:concrete:0", "minecraft:stained_glass:4"], "scale": [2, 5, 2]},
    "packs": {"mix": ["minecraft:concrete:14", "minecraft:concrete:0", "minecraft:concrete:11", "minecraft:gold_block", "minecraft:concrete:15",
                      "minecraft:concrete:13"], "scale": [2, 3, 2]},
}


def mats(*extra):
    """A copy of the shared materials, updated with dicts given as arguments."""
    m = dict(MATS)
    for e in extra:
        m.update(e)
    return m


# ---------------------------------------------------------------- op helpers
def box(at, size, mat=None, **kw):
    o = {"type": "box", "at": list(at), "size": list(size)}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def cut(at, size, **kw):
    return box(at, size, op="cut", **kw)


def cyl(base, r, h, mat=None, axis="y", **kw):
    o = {"type": "cylinder", "base": list(base), "r": r, "h": h, "axis": axis}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def sphere(center, r, mat=None, **kw):
    o = {"type": "sphere", "center": list(center)}
    if isinstance(r, (list, tuple)):
        o["radii"] = list(r)
    else:
        o["r"] = r
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def line(a, b, r=0.5, mat=None, **kw):
    o = {"type": "line", "from": list(a), "to": list(b), "r": r}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def path(points, r=0.5, mat=None, **kw):
    o = {"type": "path", "points": [list(p) for p in points], "r": r}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def expr(at, size, inside, mat=None, **kw):
    o = {"type": "expr", "at": list(at), "size": list(size), "inside": inside}
    if mat:
        o["mat"] = mat
    o.update(kw)
    return o


def group(ops, move=None, rotate=None, pivot=None, **kw):
    o = {"type": "group", "ops": ops}
    if move:
        o["move"] = list(move)
    if rotate is not None:
        o["rotate"] = rotate
    if pivot:
        o["pivot"] = list(pivot)
    o.update(kw)
    return o


# ---------------------------------------------------------------- 3 x 5 pixel font
_FONT = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110", "E": "111100110100111",
    "F": "111100110100100", "G": "011100101101011", "H": "101101111101101", "I": "111010010010111", "J": "001001001101010",
    "K": "101101110101101", "L": "100100100100111", "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101110011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101", "Y": "101101010010010",
    "Z": "111001010100111", "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
    "4": "101101111001001", "5": "111100110001110", "6": "011100110101010", "7": "111001010010010", "8": "111101111101111",
    "9": "111101111001110", " ": "000000000000000", "-": "000000111000000", ".": "000000000000010", "!": "010010010000010",
    "/": "001001010100100", ":": "000010000010000", "+": "000010111010000", "&": "010101010101011", "%": "101001010100101",
    "$": "011110010011110", "?": "110001010000010", "'": "010010000000000", ">": "100010001010100", "<": "001010100010001",
}


def text_rows(text):
    rows = ["", "", "", "", ""]
    for i, ch in enumerate(text.upper()):
        g = _FONT.get(ch, _FONT[" "])
        for r in range(5):
            rows[r] += ("" if i == 0 else ".") + g[r * 3:r * 3 + 3].replace("1", "#").replace("0", ".")
    return rows


def text_width(text, pixel=1):
    return (4 * len(text) - 1) * pixel


def text(s, at, mat, pixel=1, facing="z", depth=1, **kw):
    """Pixel text. at = min corner of the text box. facing z: readable from the south; facing x: readable from the west."""
    o = {"type": "sprite", "at": list(at), "rows": text_rows(s), "palette": {"#": mat}, "facing": facing, "depth": depth, "pixel": pixel}
    o.update(kw)
    return o
