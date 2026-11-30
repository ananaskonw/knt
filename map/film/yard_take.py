#!/usr/bin/env python3
"""Take "yard": the camera comes in from the lot over the barrier, passes the box truck and goes through dock door 1
to the freight lift, while the driver walks from his cab to the guard's booth, along the footprints that are there.

usage: yard_take.py [--dry] [--day]
  Writes the camera path into the game folder (film/yard_cam.json), makes the actor's recording and the scene through
  MCP Bridge, records with Minema and prints the video file. --dry stops before recording; --day films at noon
  instead of dusk. The player is put back where he stood.

The camera path is one sample per game tick: [x, y, z, yaw, pitch, fov, roll, cut]. KEYS below are (second, eye,
look-at); positions are interpolated with a Catmull-Rom spline, so add or move a key to change the flight.
"""
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "stages"))
from common import call, cmd  # noqa: E402

MC_DIR = os.environ.get("MC_DIR", os.path.expanduser("~/mc"))
NAME, SCENE, RECORD = "yard_take", "yard", "yard_driver"
FPS = 24
KEYS = [
    (0.0, (-63.0, 104.6, 89.5), (-80.0, 101.6, 98.0)),
    (3.5, (-73.0, 102.5, 96.6), (-84.0, 101.4, 99.5)),
    (6.5, (-80.6, 102.2, 99.6), (-84.0, 101.6, 104.5)),
    (9.0, (-82.6, 102.3, 104.2), (-76.0, 102.0, 107.0)),
    (11.5, (-79.2, 102.5, 107.3), (-70.0, 102.2, 107.0)),
    (14.5, (-72.0, 102.4, 107.5), (-67.2, 102.2, 106.5)),
    (16.0, (-71.0, 102.4, 107.4), (-67.2, 102.3, 106.5)),
]
# the driver: out of the cab, to the booth door, a look back at the dock
WALK = [
    {"x": -85.7, "y": 100.0, "z": 96.3, "wait": 50},
    {"x": -83.6, "y": 100.0, "z": 96.9},
    {"x": -81.6, "y": 100.0, "z": 97.0},
    {"x": -80.1, "y": 100.0, "z": 96.5, "wait": 30},
    {"x": -80.0, "y": 100.0, "z": 96.5, "yaw": 310, "wait": 200},
]


def spline(p0, p1, p2, p3, u):
    return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def at(keys, t, k):
    """Value k (1 = eye, 2 = look-at) of the key list at second t."""
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t)
    u = (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
    u = u * u * (3 - 2 * u) if i in (0, len(keys) - 2) else u          # ease out of the start and into the end
    return spline(keys[max(0, i - 1)][k], keys[i][k], keys[i + 1][k], keys[min(len(keys) - 1, i + 2)][k], u)


def samples(keys=KEYS, fov=70):
    out, last = [], None
    for tick in range(int(keys[-1][0] * 20) + 1):
        t = min(tick / 20.0, keys[-1][0] - 1e-6)
        (x, y, z), (lx, ly, lz) = at(keys, t, 1), at(keys, t, 2)
        dx, dy, dz = lx - x, ly - y, lz - z
        yaw = math.degrees(math.atan2(-dx, dz))
        if last is not None:                                           # no jump through 360 between two samples
            yaw += 360 * round((last - yaw) / 360.0)
        last = yaw
        pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        out.append([round(x, 3), round(y, 3), round(z, 3), round(yaw, 2), round(pitch, 2), fov, 0, 0])
    return out


def main(argv):
    path = os.path.join(MC_DIR, "film", "yard_cam.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cam = samples()
    with open(path, "w") as f:
        json.dump({"samples": cam}, f)
    print("camera: %d ticks -> %s" % (len(cam), path))
    call("bb_scene_control", {"name": SCENE, "action": "stop"}, check=False)
    print(call("bb_record_create", {"name": RECORD, "waypoints": WALK, "speed": 0.11, "overwrite": True}))
    print(call("bb_scene_build", {"name": SCENE, "actors": [{"record": RECORD, "name": "Driver", "morph_snbt": '{Name:"blockbuster.fred"}'}]}))
    if "--dry" in argv:
        return 0
    me = call("status")["players"][0]
    cmd("gamemode 3 " + me["name"], "time set %d" % (6000 if "--day" in argv else 12350))
    conf = {"frame_rate": FPS, "sync_engine": True}
    if shutil.which("ffmpeg"):                                         # Minema wants the full path, not a name on PATH
        conf["encoder_path"] = shutil.which("ffmpeg")
    print(call("minema_config", conf)["changed"])
    try:
        print(call("minema_start", {"name": NAME, "camera_file": "film/yard_cam.json", "commands": ["scene play " + SCENE], "hide_gui": True}))
        for _ in range(12):
            r = call("minema_wait", {"timeout_seconds": 280}, timeout=320)
            if not (isinstance(r, dict) and r.get("recording")):
                break
        print(r)
    finally:
        call("bb_scene_control", {"name": SCENE, "action": "stop"}, check=False)
        cmd("gamemode 1 " + me["name"], "time set 9000",
            "tp %s %.1f %.1f %.1f %.1f %.1f" % (me["name"], me["x"], me["y"], me["z"], me["yaw"], me["pitch"]))
    print(json.dumps(call("minema_status", {"files": 3}))[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
