#!/usr/bin/env python3
"""Keeps the headless game alive while several builders work: starts it again when it has died, and restarts it
before the sandbox kills it for memory. Start it detached:

  setsid nohup python3 lazurit/watch.py > /tmp/lz/watch.log 2>&1 &

Every restart is logged with its time, so a builder can tell whether the world lost its last minute.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("MC_MAP", os.path.basename(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "map", "tools"))
import game  # noqa: E402
import mcp  # noqa: E402

LIMIT_KB = int(float(os.environ.get("WATCH_GB", "5.9")) * 1048576)


def rss():
    out = subprocess.run(["ps", "-o", "rss=", "-C", "java"], capture_output=True, text=True).stdout.split()
    return max([int(v) for v in out] or [0])


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main():
    down = 0
    while True:
        time.sleep(20)
        if mcp.health():
            down = 0
            if rss() > LIMIT_KB:
                log("restart: memory %.1f GB" % (rss() / 1048576))
                game.flush_save()
                game.stop()
                game.start(True)
                log("up again")
            continue
        down += 1
        if down >= 3 and not game.game_pids():
            log("restart: the game is gone")
            game.start(True)
            log("up again")
            down = 0
        elif down >= 30:                    # ten minutes without an answer: hung
            log("restart: no answer for ten minutes")
            game.stop()
            game.start(True)
            log("up again")
            down = 0


if __name__ == "__main__":
    main()
