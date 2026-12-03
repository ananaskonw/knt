#!/usr/bin/env python3
"""The headless game for this map: map/tools/game.py with MC_MAP=lazurit.

  python3 lazurit/game.py setup | start --wait | stop | status | save | pull | push | bridge
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("MC_MAP", os.path.basename(HERE))
sys.argv[0] = os.path.join(os.path.dirname(HERE), "map", "tools", "game.py")
runpy.run_path(sys.argv[0], run_name="__main__")
