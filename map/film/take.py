"""Shared by the scripted takes in this folder: the camera path from a list of keys, a check of that path against
the set, the actors' recordings and scene, and the Minema recording, all through MCP Bridge.

A take is KEYS (second, eye, look-at) and a list of actors; see yard_take.py and lift_take.py. The camera path is one
sample per game tick: [x, y, z, yaw, pitch, fov, roll, cut]. Positions are interpolated with a Catmull-Rom spline,
so add or move a key to change the flight.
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
FPS = 24


def spline(p0, p1, p2, p3, u):
    return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def at(keys, t, k):
    """Value k (1 = eye, 2 = look-at) of the key list at second t."""
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t)
    u = (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
    u = u * u * (3 - 2 * u) if i in (0, len(keys) - 2) else u          # ease out of the start and into the end
    return spline(keys[max(0, i - 1)][k], keys[i][k], keys[i + 1][k], keys[min(len(keys) - 1, i + 2)][k], u)


def samples(keys, fov=70):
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


def check(cam, step=2):
    """Ray casts from sample to sample: prints where the camera would fly through something. Bit models count."""
    steps, ticks = [], []
    for i in range(0, len(cam) - step, step):
        a, b = cam[i][:3], cam[i + step][:3]
        if math.dist(a, b) > 1e-3:
            steps.append({"tool": "raycast", "args": {"from": a, "to": b, "max_distance": math.dist(a, b)}})
            ticks.append(i)
    bad = 0
    for k in range(0, len(steps), 100):
        text = call("batch", {"steps": steps[k:k + 100], "stop_on_error": False}, raw=True)[0]
        lines = [ln for ln in text.split("\n") if ln.startswith("[")]
        for tick, ln in zip(ticks[k:k + 100], lines):
            r = json.loads(ln.split(" raycast: ", 1)[1])
            # the ray may reach further than the next sample: only a hit before it counts
            if r.get("hit") and math.dist(cam[tick][:3], r["hit_point"]) <= math.dist(cam[tick][:3], cam[tick + step][:3]) + 0.02:
                bad += 1
                print("  %5.1f s  camera %s  through %s at %s" % (tick / 20.0, [round(v, 1) for v in cam[tick][:3]], r.get("block"), [round(v, 2) for v in r["hit_point"]]))
    print("path check: %d of %d steps blocked" % (bad, len(steps)))
    return bad


def install_skins():
    """Copies map/film/skins/*.png to the game's Blockbuster folder, where a morph finds them as b.a:fred/skins/<file>."""
    src, dst = os.path.join(HERE, "skins"), os.path.join(MC_DIR, "config", "blockbuster", "models", "fred", "skins")
    if not os.path.isdir(src):
        return
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith(".png"):
            shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))


def shoot(name, scene, keys, actors, argv, dusk=12350, fov=70):
    """Runs a take. actors: [{"record", "name", "morph", "waypoints", "speed"}]. Flags in argv: --dry stops before the
    recording, --check tests the camera path first and stops if it is blocked, --day films at noon instead of dusk.
    The player is put back where he stood. Prints the newest files of the capture folder."""
    cam_file = "film/%s_cam.json" % name
    path = os.path.join(MC_DIR, cam_file)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cam = samples(keys, fov)
    with open(path, "w") as f:
        json.dump({"samples": cam}, f)
    print("camera: %d ticks -> %s" % (len(cam), path))
    if "--check" in argv and check(cam):
        return 1
    install_skins()
    call("bb_scene_control", {"name": scene, "action": "stop"}, check=False)
    for a in actors:
        print(call("bb_record_create", {"name": a["record"], "waypoints": a["waypoints"], "speed": a.get("speed", 0.11), "overwrite": True}))
    print(call("bb_scene_build", {"name": scene, "actors": [{"record": a["record"], "name": a["name"], "morph_snbt": a["morph"]} for a in actors]}))
    # building over a scene that exists leaves it marked as playing with its actors frozen: stop it, or the play
    # command of the recording answers that it is playing already and nobody moves
    call("bb_scene_control", {"name": scene, "action": "stop"}, check=False)
    if "--dry" in argv:
        return 0
    me = call("status")["players"][0]
    cmd("gamemode 3 " + me["name"], "time set %d" % (6000 if "--day" in argv else dusk))
    conf = {"frame_rate": FPS, "sync_engine": True}
    if shutil.which("ffmpeg"):                                         # Minema wants the full path, not a name on PATH
        conf["encoder_path"] = shutil.which("ffmpeg")
    made = call("minema_config", conf)
    print(made["changed"])
    # ffmpeg does not overwrite: with a video of this name in the capture folder the new take is lost without an error
    video = os.path.join(MC_DIR, made.get("settings", {}).get("capture_path") or "movies", name + ".mp4")
    if os.path.exists(video):
        os.remove(video)
    r = None
    try:
        print(call("minema_start", {"name": name, "camera_file": cam_file, "commands": ["scene play " + scene], "hide_gui": True}))
        for _ in range(20):
            r = call("minema_wait", {"timeout_seconds": 280}, timeout=320)
            if not (isinstance(r, dict) and r.get("recording")):
                break
        print(r)
    finally:
        call("bb_scene_control", {"name": scene, "action": "stop"}, check=False)
        cmd("gamemode 1 " + me["name"], "time set 9000",
            "tp %s %.1f %.1f %.1f %.1f %.1f" % (me["name"], me["x"], me["y"], me["z"], me["yaw"], me["pitch"]))
    if not os.path.exists(video):
        print("no video at %s: see the encoder's log beside it" % video)
        return 1
    print("video: %s (%.1f MB)" % (video, os.path.getsize(video) / 1e6))
    return 0
