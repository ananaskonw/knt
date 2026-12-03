#!/usr/bin/env python3
"""The perimeter fence (x, z = 226 and 285) and the watchtower in the south-west corner (x=228..236, z=275..283).

status: fence under construction; tower open.

usage: fence.py [part ...]      parts: fence, tower, or section names (nA nB nC wA .. wF sA .. sE eA .. eF)

The fence is modelled in one model space (origin O) and built in sections. Each side has a frame: u runs along
the fence, y is up from feet level, w points into the compound; the mesh stands in the cells 0 <= w < 1.
"""
import math
import sys

from lz import B, box, call, cyl, detail, expr, fill, group, line, mats, rng, setblocks, sheet, stand, text, text_width

FLICKER = []
SPARKS = []

O = (225, 64, 225)                    # origin of the fence model: bits are counted from this block's min corner
MOUNT = {"n": (0, [16, 0, 24]), "s": (180, [976, 0, 969]), "w": (-90, [24, 0, 976]), "e": (90, [969, 0, 16])}
TOWER = (228, 64, 275, 236, 80, 283)

# Shell blocks inside the strip that are laid back after clearing: the two fallen trunks and the foot of the mound.
LOG_N, LOG_W = "minecraft:log:9", "minecraft:log:5"
SHELL = [(237, 64, 225, LOG_N), (237, 64, 226, LOG_N), (237, 64, 227, LOG_N),
         (225, 64, 263, LOG_W), (226, 64, 263, LOG_W), (227, 64, 263, LOG_W),
         (242, 64, 226, "minecraft:dirt"), (243, 64, 226, "minecraft:grass"), (276, 64, 226, "minecraft:grass"), (277, 64, 226, "minecraft:grass")]


# ---------------------------------------------------------------- materials
def _lattice(a, b):
    return "((floor(%s)+floor(%s))%%4==0)||((floor(%s)-floor(%s)+4000)%%4==0)" % (a, b, a, b)


TONES = {      # wire of four ages: brown rust, zinc gone grey, black-brown, fresh orange rust
    "A": [["minecraft:stained_hardened_clay:12", 4], ["chisel:factory:1", 2], ["minecraft:stained_hardened_clay:1", 1], ["minecraft:concrete:7", 1]],
    "B": [["minecraft:concrete:7", 4], ["minecraft:concrete:8", 2], ["minecraft:stained_hardened_clay:12", 2], ["minecraft:stained_hardened_clay:1", 1]],
    "C": [["minecraft:stained_hardened_clay:12", 3], ["minecraft:stained_hardened_clay:15", 3], ["chisel:factory:14", 2]],
    "D": [["minecraft:stained_hardened_clay:1", 3], ["chisel:factory:1", 3], ["minecraft:stained_hardened_clay:12", 2]],
}
FM = {
    "post": {"mix": [["chisel:blockiron:2", 4], ["chisel:factory:14", 3], ["minecraft:stained_hardened_clay:12", 2], ["chisel:factory:1", 1]], "scale": 3, "smooth": 4},
    "post_r": {"mix": [["chisel:factory:1", 3], ["chisel:factory:14", 3], ["minecraft:stained_hardened_clay:12", 2]], "scale": 3, "smooth": 3},
    "pconc": {"mix": [["minecraft:concrete:8", 4], ["minecraft:concrete_powder:8", 3], ["minecraft:stone:5", 2]], "scale": 2, "smooth": 2},
    "weed": {"mix": [["minecraft:stained_hardened_clay:13", 4], ["minecraft:stained_hardened_clay:5", 3], ["minecraft:concrete:13", 2]], "scale": 2},
    "en_w": {"mix": [["minecraft:concrete:0", 6], ["minecraft:concrete_powder:0", 2], ["minecraft:concrete:8", 1]], "scale": 3, "smooth": 2},
    "en_y": {"mix": [["minecraft:concrete:4", 6], ["minecraft:concrete_powder:4", 2], ["minecraft:stained_hardened_clay:4", 1]], "scale": 3, "smooth": 2},
    "ink": {"mix": [["minecraft:concrete:15", 4], ["minecraft:concrete:7", 1]], "scale": 2},
    "bark": {"mix": [["minecraft:log:13", 4], ["minecraft:log2:13", 2], ["minecraft:stained_hardened_clay:7", 1]], "scale": 3, "smooth": 2},
    "deadwood": {"mix": [["minecraft:log2:12", 4], ["minecraft:stained_hardened_clay:8", 2], ["minecraft:concrete_powder:8", 1]], "scale": [5, 2, 2], "smooth": 2},
    "welded": {"brick": "none", "mortar": "minecraft:concrete:8", "size": [3, 3], "gap": 1, "bond": 0},
    "tin_x": {"stripes": ["chisel:factory:1", "minecraft:stained_hardened_clay:12", "chisel:factory:14"], "axis": "x", "size": [2, 1, 1]},
    "tin_z": {"stripes": ["chisel:factory:1", "minecraft:stained_hardened_clay:12", "chisel:factory:14"], "axis": "z", "size": [2, 1, 1]},
}
for _k, _mix in TONES.items():
    FM["w" + _k] = {"mix": _mix, "scale": 4, "smooth": 4}
    FM["mx" + _k] = {"select": _lattice("x", "y"), "of": ["none", "w" + _k]}       # mesh standing along x
    FM["mz" + _k] = {"select": _lattice("z", "y"), "of": ["none", "w" + _k]}       # mesh standing along z
    FM["mf" + _k] = {"select": _lattice("x", "z"), "of": ["none", "w" + _k]}       # mesh lying flat
    FM["mc" + _k] = {"select": "(floor(x)+floor(y)+floor(z))%2==0", "of": ["none", "w" + _k]}   # rolled or curled
MATS = mats(FM)
GREENS = ("olive", "olive", "green_army", "green_army", "grass")


def c5(v):
    """The centre of the cell that holds v."""
    return math.floor(v) + 0.5


# ---------------------------------------------------------------- parts of a bay (frame of the side)
def anchor(p, j):
    """Where strand j (0 lowest) of the barbed wire sits on the arm of post p."""
    k = (2, 6, 10)[j]
    du, dw = p.get("lean", (0, 0))
    y = p.get("g", 0) + p.get("top", 41) - 0.5
    if p.get("arm", "up") == "flat":
        return (p["u"] + du + 0.5, y + 1, dw - 0.5 - k)
    return (p["u"] + du + 0.5, y + k, dw - 0.5 - k)


def post_ops(p, rg):
    u, g, top = p["u"], p.get("g", 0), p.get("top", 41)
    du, dw = p.get("lean", (0, 0))
    kind, mat = p.get("kind", "steel"), p.get("mat", "post")
    ops = []
    if kind == "steel":
        if p.get("kink"):
            k = p["kink"]
            ops += [line([u, g, 0], [u + du * 0.15, g + k, dw * 0.15], 1.0, mat), line([u + du * 0.15, g + k, dw * 0.15], [u + du, g + top, dw], 1.0, mat)]
        else:
            ops.append(line([u, g, 0], [u + du, g + top, dw], 1.0, mat))
        if p.get("collar"):
            ops.append(box([u - 2, g, -2], [4, 1, 4], "pconc"))
    elif kind == "conc":
        ops += [box([u - 1, g, -1], [3, top, 3], "pconc"), box([u - 2, g, -2], [5, 2, 5], "pconc"),
                box([u - 1, g + 2, -1], [3, rg.randint(3, 7), 3], "lichen" if rg.random() < 0.5 else "moss", op="paint"),
                box([u + 1, g + top - rg.randint(9, 16), 1], [1, 4, 1], "rust_o"), box([u - 1, g + rg.randint(14, 22), -1], [1, 5, 1], "rust_b")]
    arm = p.get("arm", "up")
    if arm and kind in ("steel", "conc", "arm"):
        heavy = kind != "steel"
        a = [u + du + 0.5, g + top - 0.5, dw - 0.5]
        if arm == "flat":
            ops.append(line([a[0], a[1] + 1, a[2]], [a[0], a[1] + 1, a[2] - 10.5], 0.75, mat))
        else:
            b = [a[0], a[1] + 10.5, a[2] - 10.5]
            ops.append(line([a[0], a[1] - 1, a[2] + 1], b, 1.3, "pconc") if heavy else line(a, b, 0.75, mat))
    if p.get("stay"):
        d = p["stay"]
        ops.append(line([u + d * 21, g, 0.5], [u + d * 2, g + 27, 0.5], 1.0, "post_r"))
    return ops


def mesh_ops(a, b, mesh, wire, top, floor, sag=0, lift=None, topwire=True):
    """Chain link between u = a and u = b up to `top`, hanging by `sag` in the middle. floor = [(u1, u2, ground y)].
    lift = (centre, height, half width): the lower edge pushed up there."""
    span, ops = b - a, []
    for ua, ub, gy in floor:
        off = ua - a
        edge = "(%g-%g*sin(pi*(x+%g)/%g))" % (top - gy, sag, off, span)
        cond = "y<" + edge
        if lift:
            cond += "&&y>%g*exp(-((x+%g)/%g)^2)-0.4" % (lift[1], off - lift[0], lift[2])
        ops.append(expr([ua, gy, 0], [ub - ua, top - gy + 1, 1], cond, mesh))
        if topwire:
            ops.append(expr([ua, gy, 0], [ub - ua, top - gy + 1, 1], "y<%s&&y>%s-1.01" % (edge, edge), wire))
    return ops


def strand(a, b, sag, mat, rg, barbs=True):
    """One strand of barbed wire between two points, hanging by `sag`."""
    a, b = [float(v) for v in a], [float(v) for v in b]
    pts = [a, b]
    if sag:
        pts = [a, [c5((a[0] + b[0]) / 2), c5((a[1] + b[1]) / 2 - sag), c5((a[2] + b[2]) / 2)], b]
    flat = all(abs(p[2] - a[2]) < 0.01 for p in pts)
    ops = [line(p, q, 0.5 if flat else 0.62, mat) for p, q in zip(pts, pts[1:])]
    if barbs:
        for p, q in zip(pts, pts[1:]):
            n = int(abs(q[0] - p[0]) // 6)
            for k in range(n):
                t = (k + rg.uniform(0.25, 0.75)) / n
                c = [p[i] + (q[i] - p[i]) * t for i in range(3)]
                ops.append(box([math.floor(c[0]), math.floor(c[1]) + rg.choice((1, -1)), math.floor(c[2])], [1, 1, 1], mat))
    return ops


def dangle(a, d, n, mat, rg):
    """A snapped strand hanging from point a, drifting in direction d (+1 / -1 along u), n bits down, with a hook."""
    a = [float(v) for v in a]
    p1 = [a[0] + 2 * d, a[1] - n * 0.45, a[2]]
    p2 = [a[0] + 3 * d, a[1] - n, a[2] + rg.choice((0, 1))]
    p3 = [p2[0] + 2 * d, p2[1] - 1, p2[2]]
    p4 = [p3[0] + d, p3[1] + 2, p3[2]]
    pts = [a] + [[c5(v) for v in p] for p in (p1, p2, p3, p4)]
    return [line(p, q, 0.6, mat) for p, q in zip(pts, pts[1:])]


def tufts(a, b, rg, n, g=0):
    """Clumps of grass at the foot of the mesh, on both sides and through it."""
    ops = []
    for _ in range(n):
        c = rg.uniform(a + 1, b - 1)
        for _ in range(rg.randint(3, 8)):
            bu, bw = int(c + rg.gauss(0, 2.4)), rg.choice((-3, -2, -1, -1, 0, 1, 1, 2, 3))
            if not a <= bu < b:
                continue
            h, dl = rg.randint(2, 9), rg.choice((-2, -1, 0, 0, 0, 1, 2))
            ops.append(line([bu + 0.5, g, bw + 0.5], [bu + dl + 0.5, g + h, bw + 0.5], 0.5, rg.choice(GREENS)))
    return ops


def weeds(a, b, top, rg, g=0):
    """A climber that has taken the bay: thick at the foot, thinning upwards, with stems."""
    span, c, s = b - a, rg.uniform(0.3, 0.7) * (b - a), rg.randint(0, 900)
    cond = "noise((x+%d)/5,y/6)+0.7*(1-y/%d)-abs(x-%g)/%d>0.63" % (s, top - g + 6, c, span)
    ops = [expr([a - 2, g, -1], [span + 4, top - g + 9, 3], cond, "weed")]
    for _ in range(4):                                                   # woody stems up to the strands
        x0 = a + c + rg.uniform(-10, 10)
        pts = [[c5(x0), g, 1.5], [c5(x0 + rg.uniform(-5, 5)), g + 14, 1.5], [c5(x0 + rg.uniform(-9, 9)), g + 30, -0.5], [c5(x0 + rg.uniform(-12, 12)), top + rg.randint(1, 8), -1.5]]
        ops += [line(p, q, 0.6, "brown") for p, q in zip(pts, pts[1:])]
        ops.append(expr([pts[-1][0] - 4, pts[-1][1] - 3, -3], [8, 6, 4], "noise((x+%d)/2,y/2,z/2)>0.5" % s, "weed"))
    return ops


def sign_ops(lines, plate="en_w", border=None, seed=1, rust=1.0, shots=0, fade=0.76):
    """An enamel plate hung on the outer face of the mesh: local x along the fence, y up, the plate in -1 <= z < 0,
    read from outside. lines = [(text, pixel), ..] from the top. Returns (ops, width, height)."""
    pad = 3 if border else 2
    widths = [text_width(s, p) for s, p in lines]
    w, h = max(widths) + 2 * pad, sum(5 * p for _, p in lines) + 2 * (len(lines) - 1) + 2 * pad
    ops = [box([0, 0, -1], [w, h, 1], plate)]
    if border:
        ops.append({"type": "box", "at": [0, 0, -1], "size": [w, h, 1], "hollow": 1, "open": "z", "mat": border})
    y = h - pad
    for (s, p), tw in zip(lines, widths):
        y -= 5 * p
        ops.append(dict(text(s, [(w - tw) // 2, y, -1], "ink", pixel=p), op="paint", mirror="x"))
        y -= 2
    ops.append(expr([0, 0, -1], [w, h, 1], "noise((x+%d)/1.9,y/1.9)>%g" % (seed * 31, fade), plate, op="paint"))      # the paint has worn thin
    ops.append(expr([0, 0, -1], [w, h, 1], "min(min(x,%d-x),min(y,%d-y))<%g*(0.4+3.2*noise((x+%d)/3.3,y/2.9))" % (w, h, rust, seed * 17), "rust_b", op="paint"))
    ops.append(expr([0, 0, -1], [w, h, 1], "min(min(x,%d-x),min(y,%d-y))<%g*(2.4*noise((x+%d)/2.3,y/2.1)-0.3)" % (w, h, rust, seed * 7), "rust_o", op="paint"))
    for bx in (2, w - 3):                                                # the two bolts and what ran down from them
        ops += [box([bx, h - 3 - 2 * ((seed + bx) % 4), -1], [1, 1 + 2 * ((seed + bx) % 4), 1], "rust_o", op="paint"), box([bx, h - 2, -1], [1, 1, 1], "wC")]
    for k in range(shots):                                               # somebody used it for target practice
        sx, sy = 4 + (seed * 13 + k * 11) % (w - 8), 3 + (seed * 5 + k * 7) % (h - 6)
        ops += [box([sx - 1, sy - 1, -1], [3, 3, 1], "rust_b", op="paint"), box([sx, sy, -1], [1, 1, 1], op="cut")]
    return ops, w, h


def bay_ops(side, p0, p1, spec, rg):
    tone = spec.get("tone", "A")
    mesh, wire = ("mx" if side in "ns" else "mz") + tone, "w" + tone
    kind = spec.get("kind", "plain")
    u0, u1 = p0["u"], p1["u"]
    g0, g1 = p0.get("g", 0), p1.get("g", 0)
    a, b = u0 + (1 if p0.get("kind", "steel") in ("steel", "none") else 2), u1 - 1
    top = spec.get("top", max(g0, g1) + 40)
    floor = spec.get("floor", [(a, b, g0)])
    sag = spec.get("sag", rg.choice((0, 0, 1, 1, 2)))
    mid = (a + b) // 2
    ops = []
    if kind == "restrung":                                              # the mesh went; somebody closed the bay with barbed wire
        for y in (4, 10, 17, 24, 31, 37):
            ops += strand((a - 0.5, g0 + y + 0.5, 0.5), (b + 0.5, g0 + y + 0.5 + rg.choice((0, 0, 1, -1)), 0.5), rg.choice((0, 1, 2)), wire, rg)
        ops += strand((a - 0.5, g0 + 3.5, 0.5), (b + 0.5, g0 + 36.5, 0.5), 0, wire, rg) + strand((a - 0.5, g0 + 35.5, 0.5), (b + 0.5, g0 + 5.5, 0.5), 0, wire, rg)
        ops += mesh_ops(a, a + 7, mesh, wire, top, [(a, a + 7, g0)], 0, None, False)        # a rag of the old mesh on one post
        ops.append({"type": "prism", "op": "cut", "axis": "z", "from": -1, "depth": 3, "points": [[a + 2, g0], [a + 8, g0], [a + 8, g0 + 40], [a + 5, g0 + 40], [a + 3, g0 + 22]]})
    else:
        ops += mesh_ops(a, b, mesh, wire, top, floor, sag, spec.get("lift"), spec.get("topwire", True))
    for cx, cy, rx, ry in spec.get("holes", []):
        ops.append({"type": "sphere", "center": [a + cx, g0 + cy, 0.5], "radii": [rx, ry, 2], "op": "cut"})
    if kind == "overgrown":
        ops += weeds(a, b, top, rg, max(g0, g1))
    if kind == "patched":                                               # a torn place closed with a piece of welded mesh
        hx, hy = mid + rg.randint(-6, 6), g0 + rg.randint(12, 20)
        ops += [{"type": "sphere", "center": [hx, hy, 0.5], "radii": [9, 7, 2], "op": "cut"}, {"type": "sphere", "center": [hx + 5, hy - 5, 0.5], "radii": [6, 8, 2], "op": "cut"}]
        pw, ph = 26, 22
        ops.append(group([box([0, 0, 1], [pw, ph, 1], "welded", space="local")] + [box([x, y, 0], [1, 1, 2], "copper_old") for x, y in ((0, 0), (pw - 1, 0), (0, ph - 1), (pw - 1, ph - 1), (pw // 2, ph - 1))],
                         rotate=[0, 0, rg.choice((-4, 3, 5))], move=[hx - 12, hy - 13, 0]))
    if kind == "sheet":                                                 # a torn place closed with a sheet of roofing iron
        hx, hy = mid + rg.randint(-5, 5), g0 + 13
        ops.append({"type": "sphere", "center": [hx, hy, 0.5], "radii": [10, 11, 2], "op": "cut"})
        ops.append(group([box([0, 0, 1], [25, 30, 1], "tin_x" if side in "ns" else "tin_z")] + [box([x, y, 0], [1, 1, 3], "wC") for x, y in ((1, 28), (23, 28), (1, 14), (23, 3))]
                         + [{"type": "prism", "op": "cut", "axis": "z", "from": 0, "depth": 3, "points": [[25, 0], [25, 9], [17, 0]]}],
                         rotate=[0, 0, rg.choice((-3, 2))], move=[hx - 12, g0, 0]))
    if "sign" in spec:
        s = spec["sign"]
        so, w, h = sign_ops(s["lines"], s.get("plate", "en_w"), s.get("border"), s.get("seed", 1), s.get("rust", 1.0), s.get("shots", 0), s.get("fade", 0.76))
        x, y = a + (b - a - w) // 2 + s.get("dx", 0), g0 + s.get("y", 20)
        if s.get("hang"):                                              # one bolt left: it has swung down on the other
            ops.append(group(so, pivot=[2, h - 2, 0], rotate=[0, 0, s["hang"]], move=[x, y, s.get("w", 0)]))
        else:
            ops.append(group(so, move=[x, y, s.get("w", 0)]))
            ops += [box([x + 2, y + h, 0], [1, 2, 1], "wC"), box([x + w - 3, y + h, 0], [1, 2, 1], "wC")]
    sags = spec.get("strands", [rg.choice((0, 1, 1, 2)), rg.choice((0, 1, 2, 3)), rg.choice((0, 1, 2))])
    for j, sg in enumerate(sags):
        if sg is None:
            continue
        if isinstance(sg, str):                                         # "a" / "b": snapped, hanging from that post
            ops += dangle(anchor(p0 if sg[0] == "a" else p1, j), 1 if sg[0] == "a" else -1, int(sg[1:] or 12), "wC", rg)
        else:
            ops += strand(anchor(p0, j), anchor(p1, j), sg, "wC", rg)
    if spec.get("rag"):
        x = a + spec["rag"]
        ops += [box([x, top + 5, -7], [3, 1, 1], "cloth"), box([x, top + 2, -7], [2, 3, 1], "cloth"), box([x + 1, top, -7], [1, 2, 1], "cloth_w")]
    for ua, ub, gy in floor:
        ops += tufts(ua, ub, rg, spec.get("tufts", rg.randint(1, 3)) if ub - ua > 20 else 1, gy)
    return ops


def run(side, key, posts, specs):
    """A stretch of fence as items (side, u from, u to, ops)."""
    out = []
    for k, p in enumerate(posts):
        if p.get("kind") != "none":
            out.append((side, p["u"] - 24, p["u"] + 24, post_ops(p, rng("fence", key, "p", k))))
    for k, spec in enumerate(specs):
        if spec.get("kind") != "skip":
            out.append((side, posts[k]["u"] - 8, posts[k + 1]["u"] + 8, bay_ops(side, posts[k], posts[k + 1], spec, rng("fence", key, "b", k))))
    return out


def posts_at(side, coords, **kw):
    """Post dicts for a row of block coordinates along the line (x for n and s, z for w and e), in increasing u."""
    f = {"n": lambda c: (c - 226) * B + 8, "s": lambda c: (285 - c) * B + 8, "w": lambda c: (285 - c) * B + 8, "e": lambda c: (c - 226) * B + 8}[side]
    return [dict(u=f(c), at=c, **kw) for c in coords]


# ---------------------------------------------------------------- the four sides
def north():
    P = posts_at("n", [226, 229, 232, 235, 238, 241, 243])
    P[0].update(kind="conc", stay=1)
    P[2].update(collar=True, lean=(2, 0))
    P[3].update(lean=(11, 1), top=37, kink=15, mat="post_r")           # dragged down by the trunk at x=237
    P[4].update(lean=(-6, -1), top=34, mat="post_r")
    P[5].update(top=57, collar=True)
    P[6].update(u=285, g=16)
    S = [dict(tone="B", sag=1),
         dict(tone="B", sign=dict(lines=[("ЗАПРЕТНАЯ", 1), ("ЗОНА", 1)], seed=4, rust=1.7, fade=0.6, y=17)),
         dict(tone="A", sag=3, strands=[2, 3, "b9"], topwire=False),
         dict(kind="skip"),
         dict(tone="C", kind="overgrown", sag=2, strands=[1, None, 2]),
         dict(tone="C", top=56, floor=[(249, 256, 0), (256, 284, 16)], sag=0, strands=[0, 1, 0], tufts=1)]
    out = run("n", "n1", P, S)
    out.append(("n", 150, 204, crushed(P[3], P[4], rng("fence", "crush"))))
    out.append(("n", 280, 290, [box([286, 26, 0], [2, 1, 1], "post_r"), box([286, 48, 0], [2, 1, 1], "post_r"), box([287, 24, -1], [1, 5, 3], "post_r"), box([287, 46, -1], [1, 5, 3], "post_r")]))
    P = posts_at("n", [276, 279, 282, 285])
    P[0].update(u=802, g=16)
    P[1].update(top=57)
    P[2].update(lean=(-2, 0), arm="flat")
    P[3].update(kind="conc", stay=-1)
    S = [dict(tone="C", top=56, floor=[(803, 832, 16), (832, 855, 0)], sag=0, strands=[0, 0, 1], tufts=1),
         dict(tone="D", sign=dict(lines=[("СТОЙ", 2)], plate="en_y", seed=9, shots=2, y=19), strands=[2, 2, 1]),
         dict(tone="D", holes=[(30, 7, 6, 7), (35, 12, 4, 5)], strands=[1, 2, "a14"])]
    out += run("n", "n2", P, S)
    out.append(("n", 796, 806, [box([800, 27, 0], [1, 1, 1], "post_r"), box([800, 49, 0], [1, 1, 1], "post_r"), box([800, 25, -1], [1, 5, 3], "post_r"), box([800, 47, -1], [1, 5, 3], "post_r")]))
    return out


def crushed(p0, p1, rg):
    """North side, x=235..238: the trunk that lies across the line came down on this bay. The mesh and the wires
    went to the ground under it and drew the two posts over. The trunk itself (blocks at u = 176..192) is not touched."""
    ops = [{"type": "prism", "axis": "z", "from": 0, "depth": 1, "mat": "mxA", "points": [[153, 0], [154, 14], [163, 37], [170, 20], [175.9, 3], [175.9, 0]]},
           {"type": "prism", "axis": "z", "from": 0, "depth": 1, "mat": "mxA", "points": [[192.1, 0], [192.1, 4], [194, 33], [199, 0]]},
           line([163.5, 36.5, 0.5], [175.5, 2.5, 0.5], 0.5, "wA"), line([194.5, 32.5, 0.5], [192.5, 3.5, 0.5], 0.5, "wA")]
    for j in range(3):                                                  # the strands run down under the trunk
        a, b = anchor(p0, j), anchor(p1, j)
        ops += strand(a, (175.5, 1.5 + j, c5(-1 - 2 * j)), 0, "wC", rg) + strand(b, (192.5, 2.5 + j, c5(-2 - 2 * j)), 0, "wC", rg, barbs=False)
    ops += dangle((172.5, 14.5, -3.5), -1, 7, "wC", rg)
    # on the trunk: stubs of branches, moss, shelf fungus on its flank (the blocks above and beside the trunk)
    ops += [line([181, 16, -3], [179, 25, -5], 1.0, "bark"), line([179.5, 22.5, -4.5], [176.5, 27.5, -5.5], 0.6, "deadwood"),
            line([187, 16, 4], [189, 21, 5], 1.0, "bark"), line([184, 16, -16], [185, 24, -19], 1.0, "deadwood"), line([185.5, 21.5, -18.5], [189.5, 25.5, -17.5], 0.6, "deadwood"),
            expr([176, 16, -8], [16, 2, 15], "y<2.4*noise(x/3,z/3)-0.9", "moss"), expr([176, 16, -22], [16, 2, 12], "y<2.2*noise(x/3+9,z/3)-1.0", "lichen"),
            box([172, 9, 2], [4, 1, 4], "paper_y"), box([173, 10, 3], [3, 1, 2], "card_l"), box([173, 5, -5], [3, 1, 3], "paper_y"), box([192, 11, -4], [3, 1, 4], "paper_y"), box([192, 7, 3], [2, 1, 3], "card_l")]
    ops += tufts(153, 175, rg, 3) + tufts(193, 199, rg, 1)
    return ops


PARTS = {}

if __name__ == "__main__":
    pass
