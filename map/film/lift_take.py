#!/usr/bin/env python3
"""Take "lift": goes on where the yard take ends. The camera slips through the forced door of the freight lift, tips
over the sill and falls the 49 blocks of the shaft past the sealed landings and the growth on the walls, drops through
the roof hatch into the car, leaves by its east gate and follows the tunnel: the tug, bulkhead 2, the breach, the
shutter. It comes out on the balcony of the gate hall and turns to the ring. Someone in a protective suit has been
standing at the end of the tunnel all along; he walks off ahead of the camera, along the gantry and into the gate.

usage: lift_take.py [--dry] [--check] [--day]        (see take.py; 55 seconds of video take about four minutes here)
"""
import sys

import take

# the drop keeps to x = -63.25, z = 105.5: between the north guide rail and the ropes, past the crystals
KEYS = [
    (0.0, (-71.0, 102.4, 107.4), (-67.2, 102.3, 106.5)),       # where the yard take stops, south of the crate in the way
    (3.0, (-68.9, 102.1, 106.5), (-66.0, 101.9, 106.5)),
    (4.6, (-67.4, 102.0, 106.5), (-65.0, 100.6, 106.2)),
    (6.4, (-65.4, 101.6, 106.1), (-63.6, 96.0, 105.7)),
    (8.0, (-63.4, 100.2, 105.6), (-63.0, 90.0, 105.6)),
    (12.0, (-63.25, 85.0, 105.5), (-62.9, 74.0, 105.7)),
    (16.0, (-63.25, 69.5, 105.5), (-62.9, 58.5, 106.2)),
    (18.5, (-63.25, 59.5, 105.6), (-62.8, 55.0, 107.0)),
    (20.5, (-62.85, 56.9, 107.42), (-62.6, 54.0, 107.45)),     # over the hatch
    (21.6, (-62.85, 55.2, 107.42), (-62.4, 53.8, 107.0)),      # in it
    (22.3, (-62.88, 54.62, 107.3), (-61.5, 53.8, 106.6)),      # under the roof, a hand above the crates
    (23.0, (-62.7, 54.55, 106.62), (-60.0, 53.6, 106.5)),      # off them to the north
    (24.0, (-62.9, 53.8, 106.6), (-58.0, 53.5, 106.6)),        # down between the crates and the pallet
    (25.5, (-61.3, 53.6, 106.5), (-56.0, 53.4, 107.0)),        # the doorway at B3
    (27.5, (-58.0, 53.6, 107.2), (-50.0, 53.3, 107.0)),
    (31.0, (-47.0, 53.5, 107.5), (-40.0, 53.2, 107.0)),        # beside the tug
    (35.0, (-30.0, 53.5, 107.3), (-24.0, 53.4, 107.2)),        # bulkhead 2
    (38.0, (-22.0, 53.6, 107.4), (-15.0, 53.0, 105.8)),        # a look at the breach
    (41.0, (-10.0, 53.5, 107.0), (0.0, 53.3, 106.6)),
    (44.5, (3.5, 53.2, 106.6), (9.0, 53.2, 107.0)),            # under the shutter
    (46.5, (8.0, 53.4, 106.9), (16.0, 53.6, 110.0)),
    (50.0, (13.5, 54.0, 106.6), (22.5, 53.5, 124.5)),          # the ring
    (55.0, (15.5, 54.3, 106.3), (22.5, 53.5, 124.5)),
]
# the watcher: stands inside the shutter facing the lift until the camera has turned from the breach to him (41 s),
# then goes, about ten blocks ahead of it all the way
WATCH = [
    {"x": 4.9, "y": 52.0, "z": 106.9, "yaw": 90, "wait": 820},
    {"x": 9.0, "y": 52.0, "z": 107.0},
    {"x": 15.0, "y": 52.0, "z": 106.3},
    {"x": 21.0, "y": 52.0, "z": 106.3},
    {"x": 22.5, "y": 52.0, "z": 108.5},
    {"x": 22.5, "y": 52.2, "z": 113.0},
    {"x": 22.5, "y": 52.6, "z": 118.0},
    {"x": 22.5, "y": 53.0, "z": 122.5, "wait": 100},
]
ACTORS = [{"record": "lift_watcher", "name": "Watcher", "morph": '{Name:"blockbuster.fred",Skin:"b.a:fred/skins/hazmat.png"}', "waypoints": WATCH, "speed": 0.13}]

if __name__ == "__main__":
    sys.exit(take.shoot("lift_take", "lift", KEYS, ACTORS, sys.argv[1:]))
