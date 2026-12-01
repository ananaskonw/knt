#!/usr/bin/env python3
"""Keeps the build game alive: restarts it before its memory runs full, and starts it again when it is gone.

With software OpenGL the game's memory grows with every new camera position, and a sandbox kills the process near its
limit, which loses the last 45 seconds of building. This loop watches the resident size and, above the limit, quits the
game the proper way (the world is saved on the way out) and starts it again. Calls made through tools/mcp.py wait for
the bridge and are repeated, so running build scripts only pause.

  watchdog.py [limit in GB, default 5.6]        start it detached: setsid nohup python3 watchdog.py > log 2>&1 &
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import mcp  # noqa: E402


def rss_gb():
    total = 0
    for p in game.game_pids():
        try:
            total += int(subprocess.run(["ps", "-o", "rss=", "-p", str(p)], capture_output=True, text=True).stdout.split()[0])
        except (IndexError, ValueError):
            pass
    return total / 1048576.0


def main(limit):
    print("watching, limit %.1f GB" % limit, flush=True)
    quiet = 0
    while True:
        size = rss_gb()
        if not game.game_pids():
            quiet += 1
            if quiet >= 3:                      # gone for 45 seconds: it was killed or it crashed
                print(time.strftime("%H:%M:%S"), "no game process: starting", flush=True)
                game.start(True)
                quiet = 0
        else:
            quiet = 0
            if size > limit and mcp.health():
                print(time.strftime("%H:%M:%S"), "%.2f GB: restarting" % size, flush=True)
                game.stop()
                game.start(True)
                print(time.strftime("%H:%M:%S"), "back, %.2f GB" % rss_gb(), flush=True)
        time.sleep(15)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 5.6)
