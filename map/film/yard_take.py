#!/usr/bin/env python3
"""Take "yard": the camera comes in from the lot over the barrier, passes the box truck and goes through dock door 1
to the freight lift, while the driver walks from his cab to the guard's booth, along the footprints that are there.

usage: yard_take.py [--dry] [--check] [--day]
  Writes the camera path into the game folder (film/yard_take_cam.json), makes the actor's recording and the scene
  through MCP Bridge, records with Minema and prints the video file. --dry stops before recording; --check tests the
  camera path against the set first; --day films at noon instead of dusk. The player is put back where he stood.

KEYS are (second, eye, look-at); take.py turns them into the camera path. lift_take.py goes on where this one ends.
"""
import sys

import take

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
ACTORS = [{"record": "yard_driver", "name": "Driver", "morph": '{Name:"blockbuster.fred"}', "waypoints": WALK, "speed": 0.11}]

if __name__ == "__main__":
    sys.exit(take.shoot("yard_take", "yard", KEYS, ACTORS, sys.argv[1:]))
