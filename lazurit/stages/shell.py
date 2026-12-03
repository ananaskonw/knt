#!/usr/bin/env python3
"""The bunker's carcass in normal blocks: every room as a concrete box in the rock, the doorways between them.

usage: shell.py [room ...]      (no argument: all of it)
It empties each room it lays, so run the room's own stage afterwards.
"""
import sys

from lz import DOORS, ROOMS, WINDOW, clear, fill, stand

WALL = "minecraft:concrete:8"
CEIL = "minecraft:concrete:7"
FLOOR = "minecraft:stone:6"

# floor block per room where it is not polished andesite
FLOORS = {"cells": "minecraft:concrete:7", "reactor": "minecraft:concrete:7", "lab": "chisel:laboratory:7",
          "medbay": "chisel:laboratory:6"}


def room(name):
    x1, y1, z1, x2, y2, z2 = ROOMS[name]
    fill((x1 - 1, y1 - 1, z1 - 1), (x2 + 1, y2 + 1, z2 + 1), WALL)
    clear((x1, y1, z1), (x2, y2, z2))
    fill((x1, y1 - 1, z1), (x2, y1 - 1, z2), FLOORS.get(name, FLOOR))
    fill((x1, y2 + 1, z1), (x2, y2 + 1, z2), CEIL)


def openings(names):
    for n, (x1, y1, z1, x2, y2, z2) in DOORS.items():
        if n in names or n == "well" and "vestibule" in names:
            clear((x1, y1, z1), (x2, y2, z2))
    if "control" in names or "reactor" in names:
        clear(WINDOW[:3], WINDOW[3:])


def build(names):
    stand()
    # the vestibule is the head of the corridor: one box, no wall between them
    for n in names:
        room(n)
    if "vestibule" in names or "corridor" in names:
        x1, y1, z1, x2, y2, z2 = ROOMS["corridor"]
        clear((x1, y1, z1 - 1), (x2, y2, z1 - 1))
        fill((x1, y1 - 1, z1 - 1), (x2, y1 - 1, z1 - 1), FLOOR)
    openings(names)


if __name__ == "__main__":
    build(sys.argv[1:] or list(ROOMS))
