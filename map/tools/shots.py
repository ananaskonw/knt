#!/usr/bin/env python3
"""Takes the picture set in map/shots: the same views every time, so progress can be compared.

usage: shots.py [name ...]        without names: all views
The snowy dusk view turns the weather on for a moment and removes the snow that settles meanwhile.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "stages"))
os.environ.setdefault("SHOTS", os.path.join(os.path.dirname(HERE), "shots"))
from common import call, cmd, shot  # noqa: E402

# name: (camera, look_at, fov, mode)   mode: day, dusk (snowfall at dusk), dark (as lit underground)
VIEWS = {
    "00_station_dusk": ([14, 103, -4], [-4, 102.5, -32], 85, "dusk"),
    "01_forecourt": ([-22, 104.5, -3], [-2, 101.5, -30], 80, "day"),
    "02_store_inside": ([-1.5, 102.6, -39.6], [8, 100.6, -46], 80, "day"),
    "03_hole_behind_counter": ([6.6, 102.8, -42.6], [10.5, 100.3, -45.5], 80, "day"),
    "04_ice_gallery": ([-3.5, 58.6, -31.5], [-10, 57, -26.5], 85, "dark"),
    "05_crystal_grotto": ([0.2, 55.2, 2.6], [6.5, 53.2, 8], 85, "dark"),
    "06_lab_corridor": ([22, 54.5, 56], [22, 53.2, 90], 80, "dark"),
    "08_portal": ([22.5, 54.6, 104.5], [22.5, 53.5, 124], 90, "dark"),
    "09_megamall": ([-8, 104, 68], [0, 107, 101], 85, "day"),
    "10_parking_overview": ([-30, 112, 22], [5, 100, 62], 75, "day"),
    "11_road": ([-58, 102.5, 3], [-46, 101.5, 10], 75, "day"),
    "14_service_yard": ([-74.5, 103.4, 95.5], [-88, 101.6, 104.5], 85, "day"),
    "15_loading_dock": ([-92, 106.5, 97.5], [-80, 101.5, 108.5], 80, "day"),
    "16_receiving_bay": ([-74.6, 103.2, 106.5], [-67, 102.2, 106.5], 95, "day"),
    "17_mall_roof": ([-28, 131, 76], [-66, 105, 111], 80, "day"),
    "18_mall_east_wall": ([84, 105.5, 111], [77, 105.5, 111], 95, "day"),
    "19_lift_shaft": ([-63.4, 79, 105.3], [-64.7, 56, 106.9], 85, "dark"),
    "20_lift_car": ([-65.6, 53.7, 106.9], [-60, 53.3, 106.2], 95, "dark"),
    "21_freight_tunnel": ([-33, 53.6, 106.7], [-27, 53.4, 106.2], 85, "dark"),
    "22_tunnel_breach": ([-23.2, 54.5, 107.9], [-14.5, 52.5, 104.9], 85, "dark"),
    "23_tunnel_mouth": ([15, 53.7, 107.3], [6.5, 53.4, 106.5], 85, "dark"),
    "24_west_gallery": ([-56.5, 101.7, 105.3], [-22, 103.5, 106.6], 80, "day"),
    "25_gallery_to_the_lift": ([-27.2, 102.7, 106.2], [-60, 104.0, 106.0], 80, "day"),
    "26_santas_corner": ([-32.6, 101.9, 108.2], [-37, 101.6, 104.6], 80, "day"),
    "27_lift_tower_wall": ([-52, 101.8, 106.3], [-61, 103.2, 106.3], 85, "day"),
    "28_electro": ([-27.4, 101.8, 110.9], [-36, 101.2, 120], 90, "day"),
    "29_pharmacy": ([-22.2, 102.6, 117.4], [-19.4, 100.4, 123], 90, "dark"),
    "30_service_corridor": ([-73.4, 102.7, 111.4], [-58, 101.6, 111.5], 85, "dark"),
    "31_toyland": ([-50.4, 101.7, 106.2], [-52.4, 101.5, 111.5], 80, "day"),
    "32_lobby_to_the_gallery": ([-9.5, 101.8, 104.2], [-21, 101.6, 107.2], 80, "day"),
    "33_court": ([0, 101.7, 109.2], [0, 103.2, 120], 90, "day"),
    "34_court_the_missing": ([-13.5, 101.6, 119.5], [-16, 102.2, 114], 75, "day"),
    "35_court_evacuation_point": ([11.5, 101.7, 119.5], [16, 101.8, 113], 90, "day"),
    "36_court_escalator": ([-6, 101.7, 111.4], [-9, 104.5, 119], 90, "day"),
    "37_court_sleigh": ([0, 108.6, 123.5], [0, 107.2, 113], 95, "day"),
    "38_court_cinema": ([-12.2, 108.7, 122.5], [-17, 108.9, 116], 90, "day"),
    "39_court_from_the_balcony": ([-14, 108.7, 112.5], [10, 106.5, 124], 95, "day"),
    "40_mall_roof_lantern": ([10, 122, 131], [0, 116, 116], 80, "day"),
    "41_east_gallery": ([23.2, 101.7, 107.4], [50, 103.5, 105.8], 90, "day"),
    "42_east_gallery_queue": ([40.5, 102.2, 107.9], [30, 101, 104.5], 85, "day"),
    "43_east_gallery_side_entrance": ([47.6, 101.8, 108.6], [44.6, 102, 103], 90, "day"),
    "44_nord_sport": ([28.2, 101.7, 111.3], [33.5, 101.2, 121], 95, "day"),
    "45_food_court": ([42.5, 101.8, 109.6], [58, 101.2, 120], 100, "day"),
    "46_food_court_soup_kitchen": ([48.5, 101.7, 116.3], [45.3, 102.2, 123], 85, "day"),
    "47_food_court_camp": ([74.2, 101.9, 111.2], [68, 100.8, 115.2], 95, "day"),
    "48_east_gallery_from_the_exit": ([70.5, 102, 107.6], [45, 103.5, 105.8], 90, "day"),
}

SNOW_FREE = ([-128, 100, -6], [127, 100, 6]), ([-34, 100, -58], [34, 108, -7]), ([-12, 100, 6], [30, 113, 12])


def main(names):
    for name in names or list(VIEWS):
        cam, look, fov, mode = VIEWS[name]
        if mode == "dusk":
            cmd("time set 12600", "weather rain 100000")
            call("wait", {"seconds": 4})
        print(shot(name, cam, look, width=1280, fov=fov, settle=6000))
        if mode == "dusk":
            cmd("weather clear 1000000", "time set 9000")
            for a, b in SNOW_FREE:
                call("replace_blocks", {"from": a, "to": b, "map": {"minecraft:snow_layer": "minecraft:air"}})
            print("  weather cleared; re-run stages/parking.py to put the lot's bare lanes back")


if __name__ == "__main__":
    main(sys.argv[1:])
