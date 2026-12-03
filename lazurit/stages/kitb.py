"""The bunker's house style in bits: the wall finish, ceiling lights, doors, pipes and signs that every room shares.

Wall pieces are drawn in a wall frame: x runs along the wall, y is up, z comes out of the wall into the room, the
wall's face is z = 0. mount() turns such a piece onto one of the four walls of a room. All sizes are bits.
"""
from lz import B, box, cut, cyl, group, line, rng, text, text_width

_TURN = {"n": 0, "s": 180, "w": -90, "e": 90}


def mount(ops, wall, at):
    """Places wall-frame ops. wall = the side of the room the piece hangs on: "n" (the wall at the room's lowest z),
    "s", "w" (lowest x), "e". at = [x, y, z] in model bits of the piece's origin: a point on the wall's face.
    Seen from inside the room the piece's x always runs to the right, so its origin is its left end: the west end
    on the north wall, the east end on the south wall, the south end on the west wall, the north end on the east."""
    return group(ops, rotate=[0, _TURN[wall], 0], move=at)


def gaps(room, wall, doors):
    """The doorways in one wall of a room as wall-frame spans [(x1, x2), ..], from boxes like lz.DOORS.values()."""
    x1, y1, z1, x2, y2, z2 = room
    out = []
    for d in doors:
        if wall == "w" and d[0] == d[3] == x1 - 1 and z1 <= d[2] <= z2:
            out.append(((z2 - d[5]) * B, (z2 + 1 - d[2]) * B))
        elif wall == "e" and d[0] == d[3] == x2 + 1 and z1 <= d[2] <= z2:
            out.append(((d[2] - z1) * B, (d[5] + 1 - z1) * B))
        elif wall == "n" and d[2] == d[5] == z1 - 1 and x1 <= d[0] <= x2:
            out.append(((d[0] - x1) * B, (d[3] + 1 - x1) * B))
        elif wall == "s" and d[2] == d[5] == z2 + 1 and x1 <= d[0] <= x2:
            out.append(((x2 - d[3]) * B, (x2 + 1 - d[0]) * B))
    return out


def room_walls(room, parts):
    """parts = {"n": ops, "s": ops, "e": ops, "w": ops} in the wall frame, each as long as its wall.
    Returns ops for a model whose origin is the room's min corner."""
    x1, y1, z1, x2, y2, z2 = room
    lx, lz_ = (x2 - x1 + 1) * B, (z2 - z1 + 1) * B
    at = {"n": [0, 0, 0], "s": [lx, 0, lz_], "w": [0, 0, lz_], "e": [lx, 0, 0]}
    return [mount(ops, w, at[w]) for w, ops in parts.items() if ops]


def wall_len(room, wall):
    x1, y1, z1, x2, y2, z2 = room
    return (x2 - x1 + 1) * B if wall in "ns" else (z2 - z1 + 1) * B


def cladding(length, height, key, gaps=(), wear=0.25, band="cyan", panel="quartz", top=6):
    """The standard finish of a wall `length` long and `height` high: iron skirting, the painted band to 20 bits,
    an iron rail, white panels above with open joints, bare concrete for the last `top` bits under the ceiling.
    wear = share of panels that are missing, cracked or hanging. gaps = [(x1, x2), ..] left bare (doorways, niches).
    key seeds the damage, so give every wall its own."""
    rg = rng("clad", key)
    ops = [box([0, 0, 0], [length, 3, 1], "iron_d"), box([0, 3, 0], [length, 17, 1], band), box([0, 20, 0], [length, 1, 2], "iron_d")]
    y0, ph = 23, height - 23 - top
    x = rg.randint(1, 6)
    while x + 14 <= length - 1:
        w = min(rg.choice((28, 30, 30, 30, 32)), length - 1 - x)
        r = rg.random()
        if r < wear * 0.3:                                           # gone: four anchor bolts and the ghost of the panel
            for bx, by in ((x + 2, y0 + 2), (x + w - 3, y0 + 2), (x + 2, y0 + ph - 3), (x + w - 3, y0 + ph - 3)):
                ops.append(box([bx, by, 0], [1, 1, 1], "rust_d"))
        else:
            ops.append(box([x, y0, 0], [w, ph, 1], panel if rg.random() > 0.3 else "offwhite"))
            if r < wear * 0.65:                                       # cracked across
                a = rg.randint(4, ph - 8)
                ops.append(line([x - 0.5, y0 + a + 0.5, 0.5], [x + w + 0.5, y0 + a + rg.randint(-9, 9) + 0.5, 0.5], 0.6, op="cut"))
            elif r < wear:                                            # a corner broken off
                c = rg.randint(5, 11)
                side = rg.random() < 0.5
                ops.append({"type": "prism", "op": "cut", "axis": "z", "from": 0, "depth": 2,
                            "points": [[x + (0 if side else w), y0 + ph], [x + (c if side else w - c), y0 + ph], [x + (0 if side else w), y0 + ph - c - 3]]})
        x += w + 2
    for a, b in gaps:
        ops.append(cut([a, 0, 0], [b - a, height, 3]))
    return ops


def ceiling_light(at, long="x", n=3, state="on"):
    """A recessed strip light, n blocks long. at = [x, y, z] in model bits of the min corner of the first ceiling
    block's underside (y = the ceiling's face). Returns (ops, cells): ops is the frame that hangs 2 bits below the
    ceiling; cells is [(dx, dy, dz, block), ..] of normal blocks to put INTO the ceiling slab, in blocks from the
    block above `at`: sea lanterns when "on", dead panels when "off", a black hole with hanging tubes when "broken".
    Put the cells with lz.setblocks after the model: a real block cannot share its block with bits."""
    x, y, z = at
    lx, lz_ = (n * B, B) if long == "x" else (B, n * B)
    ops = [{"type": "box", "at": [x - 1, y - 2, z - 1], "size": [lx + 2, 2, lz_ + 2], "hollow": 1, "open": "y", "mat": "iron_d"}]
    for i in range(1, n):                                            # bars between the panels
        ops.append(box([x + i * B - 0.5, y - 1, z], [1, 1, B], "iron_d") if long == "x" else box([x, y - 1, z + i * B - 0.5], [B, 1, 1], "iron_d"))
    block = {"on": "minecraft:sea_lantern", "off": "chisel:laboratory:5", "broken": "minecraft:concrete:15"}[state]
    cells = [((i, 0, 0, block) if long == "x" else (0, 0, i, block)) for i in range(n)]
    if state == "broken":
        a = [x + 3, y - 1.5, z + 6.5] if long == "x" else [x + 6.5, y - 1.5, z + 3]
        b = [x + lx - 9, y - 9.5, z + 9.5] if long == "x" else [x + 9.5, y - 9.5, z + lz_ - 9]
        ops.append(line(a, b, 0.8, "offwhite"))                      # a tube hanging by one end
        ops.append(line(b, [b[0], b[1] - 4, b[2]], 0.5, "rubber"))
    return ops, cells


def door_frame(w=32, h=48, depth=16, mat="iron_d"):
    """Steel lining of a doorway w wide and h high through a wall `depth` thick. Wall frame, origin at the doorway's
    lower left corner on the room side; the lining runs back into the wall (z from -depth to 1)."""
    return [box([0, 0, -depth], [2, h, depth + 1], mat), box([w - 2, 0, -depth], [2, h, depth + 1], mat),
            box([0, h - 2, -depth], [w, 2, depth + 1], mat), box([0, 0, -depth], [w, 1, depth + 1], "steel")]


def door_leaf(w=28, h=45, mat="steel", window=True, wheel=False, label=None):
    """A steel door leaf 3 bits thick standing in the x-y plane, hinge edge at x = 0, its room side at z = 3.
    Turn it with group(ops, rotate=[0, angle, 0]) about its hinge to open it."""
    ops = [box([0, 0, 0], [w, h, 3], mat), {"type": "box", "at": [1, 1, 3], "size": [w - 2, h - 2, 1], "hollow": 1, "open": "z", "mat": "iron_d"}]
    for y in (5, h // 2, h - 7):                                     # hinges
        ops.append(box([-1, y, 0], [2, 4, 4], "iron_d"))
    if window:
        ops += [cut([w // 2 - 4, h - 15, -1], [8, 8, 6]), box([w // 2 - 4, h - 15, 1], [8, 8, 1], "glass_g"),
                {"type": "box", "at": [w // 2 - 5, h - 16, 3], "size": [10, 10, 1], "hollow": 1, "open": "z", "mat": "iron_d"}]
    if wheel:
        ops += [{"type": "torus", "center": [w // 2, h // 2 - 2, 6], "axis": "z", "R": 5, "r": 1, "mat": "iron_d"},
                cyl([w // 2, h // 2 - 2, 3], 1.2, 4, "iron_d", axis="z"), line([w // 2 - 4, h // 2 - 2, 6], [w // 2 + 4, h // 2 - 2, 6], 0.6, "iron_d"),
                line([w // 2, h // 2 - 6, 6], [w // 2, h // 2 + 2, 6], 0.6, "iron_d")]
    else:
        ops += [box([w - 6, h // 2 - 2, 3], [4, 1, 2], "iron_d"), box([w - 6, h // 2 - 2, 4], [1, 1, 2], "iron_d")]
    if label:
        ops.append(text(label, [max(1, (w - text_width(label)) // 2), h - 24, 3], "white"))
    return ops


def pipe(points, r=2, mat="rusty_iron", flange=None, every=28):
    """A pipe through the given points (bits), with a flange ring every `every` bits along its straight runs."""
    ops = [{"type": "path", "points": [list(p) for p in points], "r": r, "mat": mat}]
    for a, b in zip(points, points[1:]):
        d = [b[i] - a[i] for i in range(3)]
        n = max(abs(c) for c in d)
        axis = "xyz"[[abs(c) for c in d].index(n)]
        if n < every or sum(1 for c in d if c) != 1:
            continue
        k = every * 0.6
        while k < n - 3:
            p = [a[i] + d[i] * k / n for i in range(3)]
            ops.append(cyl(p, r + 1, 2, flange or "iron_d", axis=axis))
            k += every
    return ops


def valve(at, axis="z", r=4, mat="red_d"):
    """A hand wheel on a stem, standing off a pipe along `axis`."""
    x, y, z = at
    tip = {"x": [x + 5, y, z], "y": [x, y + 5, z], "z": [x, y, z + 5]}[axis]
    return [line([x, y, z], tip, 0.8, "iron_d"), {"type": "torus", "center": tip, "axis": axis, "R": r, "r": 0.9, "mat": mat},
            {"type": "sphere", "center": tip, "r": 1.3, "mat": mat}]


def sign(label, at, plate="white", ink="black", pixel=1, pad=2, frame=None):
    """An enamel plate with stencil lettering, flat on the wall (wall frame, at = lower left corner on the wall)."""
    w, h = text_width(label, pixel) + 2 * pad, 5 * pixel + 2 * pad
    x, y, z = at
    ops = [box([x, y, z], [w, h, 1], plate), text(label, [x + pad, y + pad, z + 1], ink, pixel=pixel)]
    if frame:
        ops.insert(0, box([x - 1, y - 1, z], [w + 2, h + 2, 1], frame))
    return ops


def stripes(at, size, a="yellow", b="black", step=4):
    """Diagonal warning stripes painted in a box (any thickness)."""
    return [{"type": "box", "at": list(at), "size": list(size), "mat": {"select": "floor((x+y+z)/%d)%%2" % step, "of": ["minecraft:concrete:4" if a == "yellow" else a,
                                                                                                             "minecraft:concrete:15" if b == "black" else b]}}]
