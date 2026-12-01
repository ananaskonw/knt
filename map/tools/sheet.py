#!/usr/bin/env python3
"""Contact sheet for checking work: several small screenshots tiled into one image.

usage: sheet.py <out.jpg> [--nv] [--rd N] [--gamma G] x,y,z:x,y,z[:fov] ...
       camera:look_at[:fov] per view; --nv gives night vision meanwhile; --rd and --gamma set the render distance and
       the brightness for these pictures (default 8 and 0.5; the settings are shared, so every sheet states its own)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "stages"))
from common import cmd, shot  # noqa: E402


def main(argv):
    out = argv[0]
    nv = "--nv" in argv
    client = {"render_distance": 8, "gamma": 0.5}
    views, rest = [], list(argv[1:])
    while rest:
        a = rest.pop(0)
        if a == "--rd":
            client["render_distance"] = int(rest.pop(0))
        elif a == "--gamma":
            client["gamma"] = float(rest.pop(0))
        elif a != "--nv":
            views.append(a)
    if nv:
        cmd("effect Builder minecraft:night_vision 100000 0 true")
    files = []
    try:
        for i, v in enumerate(views):
            parts = v.split(":")
            cam = [float(c) for c in parts[0].split(",")]
            look = [float(c) for c in parts[1].split(",")]
            fov = float(parts[2]) if len(parts) > 2 else 85
            files.append(shot("_sheet_%d_%d" % (os.getpid(), i), cam, look, width=640, fov=fov, settle=3500 if i else 6000, client=client))
    finally:
        if nv:
            cmd("effect Builder clear")
    cols = 2 if len(files) <= 4 else 3
    subprocess.run(["montage"] + files + ["-tile", "%dx" % cols, "-geometry", "+2+2", "-background", "black", out], check=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
