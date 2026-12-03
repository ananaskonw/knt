"""Bake the survey into a new, portable save; never modify the input world."""
import argparse
from pathlib import Path
from anvil import World
from architecture import excavation,passage_detail,stair
from surface import buildings,lodge,perimeter,warehouse
from terrain import ground,nature
from vehicles import wrecks
from science import command,lab,cellblock,reactor
from personnel import archives,medical,barracks
from incident import last_round,period_details


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('seed_world',type=Path,help='Closed 1.12.2 Forge seed world (see the field guide)')
    ap.add_argument('output',type=Path,help='New world ZIP')
    args=ap.parse_args()
    if args.output.suffix.lower()!='.zip' or args.output.resolve().is_relative_to(args.seed_world.resolve()):
        ap.error('Write a separate .zip outside the seed world directory.')
    w=World(args.seed_world)
    heights=ground(w);nature(w,heights)
    buildings(w);excavation(w)
    warehouse(w);lodge(w);perimeter(w);wrecks(w)
    stair(w);passage_detail(w)
    command(w);lab(w);cellblock(w);reactor(w)
    archives(w);medical(w);barracks(w);period_details(w);last_round(w)
    print(f'Saved {w.finish(args.output):,} LittleTiles host positions to {args.output}')


if __name__=='__main__':main()
