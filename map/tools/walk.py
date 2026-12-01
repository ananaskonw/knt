#!/usr/bin/env python3
"""Checks a walking route against the set with ray casts, which see bit models.

usage: walk.py x,y,z x,y,z ...      feet positions; y is the level the feet stand on (interpolated along a ramp)
Between each pair of points three rays are cast: just above what a player steps over, at the hip and at the head.
Prints what is in the way. A ray is thin and a player 0.6 wide, so keep a little room on both sides.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcp  # noqa: E402

HEIGHTS = (0.7, 1.2, 1.7)


def check(points):
    steps, legs = [], []
    for a, b in zip(points, points[1:]):
        for h in HEIGHTS:
            p, q = [a[0], a[1] + h, a[2]], [b[0], b[1] + h, b[2]]
            steps.append({"tool": "raycast", "args": {"from": p, "to": q, "max_distance": math.dist(p, q)}})
            legs.append((a, b, h, math.dist(p, q)))
    bad = 0
    for k in range(0, len(steps), 90):
        text = mcp.call("batch", {"steps": steps[k:k + 90], "stop_on_error": False}, raw=True)[0]
        lines = [ln for ln in text.split("\n") if ln.startswith("[")]
        for (a, b, h, d), ln in zip(legs[k:k + 90], lines):
            r = json.loads(ln.split(" raycast: ", 1)[1])
            if r.get("hit") and math.dist([a[0], a[1] + h, a[2]], r["hit_point"]) <= d + 0.02:
                bad += 1
                print("  %s -> %s at %.1f: %s at %s" % (a, b, h, r.get("block"), [round(v, 2) for v in r["hit_point"]]))
    print("walk check: %d of %d rays blocked" % (bad, len(steps)))
    return bad


if __name__ == "__main__":
    pts = [[float(c) for c in a.split(",")] for a in sys.argv[1:]]
    if len(pts) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(1 if check(pts) else 0)
