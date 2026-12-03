#!/usr/bin/env python3
"""Moving effects: lamps that flicker, sparks at broken switchgear, drips under the leaks.

usage: fx.py            builds the hidden machine room and one command block per effect
       fx.py off        removes it all (run before rebuilding a zone that has flicker lamps)

The zone scripts only list where: FLICKER = [(x, y, z), ...] sea lanterns that flicker, or (x, y, z, "dying")
for a lamp that is dark and only flashes; SPARKS = [(x, y, z), ...] points in the air; DRIPS likewise.
How it works: forty invisible marker armour stands stand in a room deep under the corridor. Every tick each
command block lets the game pick one of them at random and acts only when the picked one carries a certain tag,
so each effect has its own irregular rhythm and no clock circuit is needed. The blocks only run while their chunk
is loaded, that is while a player is on the site.
"""
import ast
import os
import sys

from lz import HERE, call, clear, cmd, fill, stand

ROOM = (254, 18, 246, 265, 22, 253)     # hidden in the rock under the corridor
ZONES = ["fence", "gate", "truck", "yard", "hangar", "blastdoor", "well", "corridor", "control", "lab", "cells", "reactor",
         "archive", "medbay", "barracks"]
STANDS = 40
# tag -> how many of the forty stands carry it: the chance per tick that a command tied to the tag acts.
# A lamp is switched by two commands with different chances, so it stays in each state for an irregular while:
# "blink" puts a live lamp out and "relight" brings it back (about a second alight, a sixth of a second dark);
# "flash" lights a dying lamp and "douse" puts it out again (dark, with short flashes).
TAGS = {"blink": 2, "relight": 12, "flash": 3, "douse": 16, "spark": 1, "drip": 2}
DEAD = "chisel:laboratory 5"            # what a strip light shows while it is out (command syntax: id, then meta)


def collect():
    """Reads the lists out of the zone scripts without running them: they must be plain literals."""
    out = {"FLICKER": [], "SPARKS": [], "DRIPS": []}
    for z in ZONES:
        path = os.path.join(HERE, z + ".py")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in out:
                try:
                    out[node.targets[0].id] += [tuple(p) for p in ast.literal_eval(node.value)]
                except ValueError:
                    print("  %s.%s is not a plain list: skipped" % (z, node.targets[0].id))
    return out


def off():
    x1, y1, z1, x2, y2, z2 = ROOM
    cmd("kill @e[type=armor_stand,tag=lzfx]")
    fill((x1 - 1, y1 - 1, z1 - 1), (x2 + 1, y2 + 1, z2 + 1), "minecraft:stone")


def pick(tag, command):
    return "execute @r[type=armor_stand,tag=lzfx] ~ ~ ~ execute @s[tag=%s] ~ ~ ~ %s" % (tag, command)


def build(fx=None):
    stand()
    off()
    x1, y1, z1, x2, y2, z2 = ROOM
    clear((x1, y1, z1), (x2, y2, z2))
    commands = []
    for i in range(STANDS):
        tags = ["lzfx"] + [t for k, (t, n) in enumerate(TAGS.items()) if (i + 7 * k) % STANDS < n]
        commands.append("summon armor_stand %d %d %d {Marker:1b,Invisible:1b,NoGravity:1b,Tags:[%s]}"
                        % (x1 + i % 10, y1 + 3, z1 + i // 10, ",".join('"%s"' % t for t in tags)))
    cmd(*commands)
    fx = fx or collect()
    lines = []
    for p in fx["FLICKER"]:
        x, y, z = p[:3]
        on, out = ("flash", "douse") if len(p) > 3 and p[3] == "dying" else ("relight", "blink")
        lines.append(pick(on, "setblock %d %d %d minecraft:sea_lantern" % (x, y, z)))
        lines.append(pick(out, "setblock %d %d %d %s" % (x, y, z, DEAD)))
    for x, y, z in fx["SPARKS"]:
        lines.append(pick("spark", "particle fireworksSpark %.2f %.2f %.2f 0.05 0.05 0.05 0.07 7" % (x, y, z)))
        lines.append(pick("spark", "particle lava %.2f %.2f %.2f 0.05 0.05 0.05 0 2" % (x, y, z)))
    for x, y, z in fx["DRIPS"]:
        lines.append(pick("drip", "particle dripWater %.2f %.2f %.2f 0.15 0 0.15 0 1" % (x, y, z)))
    cap = (x2 - x1 + 1) * (z2 - z1 + 1)
    if len(lines) > cap * 2:
        raise SystemExit("too many effects for the machine room: %d" % len(lines))
    blocks = []
    for i, line in enumerate(lines):
        pos = (x1 + i % (x2 - x1 + 1), y1 + (i // cap), z1 + (i // (x2 - x1 + 1)) % (z2 - z1 + 1))
        nbt = '{Command:"%s",auto:1b,TrackOutput:0b}' % line.replace("\\", "\\\\").replace('"', '\\"')
        blocks.append({"x": pos[0], "y": pos[1], "z": pos[2], "block": "minecraft:repeating_command_block", "nbt": nbt})
    for k in range(0, len(blocks), 200):
        call("set_blocks", {"blocks": blocks[k:k + 200], "updates": True})
    print("  %d flicker lamps, %d spark points, %d drips, %d command blocks" % (len(fx["FLICKER"]), len(fx["SPARKS"]), len(fx["DRIPS"]), len(blocks)))


if __name__ == "__main__":
    if sys.argv[1:] == ["off"]:
        off()
    else:
        build()
