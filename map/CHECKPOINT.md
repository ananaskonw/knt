# Checkpoint

Hand-over notes for whoever continues the map. Update this file with every checkpoint commit.

## The brief

Set for a Minecraft series, deep winter everywhere:

- A gas station, wrecked inside, a little blood behind the counter, and behind the counter a vertical
  descent into a cave.
- The cave is interesting to walk through and is the way into a laboratory.
- The laboratory is interesting to look at, and ends with a portal (or whatever they experimented on).
- A road past the station with forest on both sides.
- A megamall parking lot, also very detailed.
- Everything detailed down to the pixel with small blocks (Chisels and Bits), prepared landscape.
- Checkpoints go to git with notes, so the next agent can continue.

## Environment

- Minecraft 1.12.2, Forge 14.23.5.2860, run headless by `map/tools/game.py` (Xvfb + llvmpipe). Start-up
  takes about a minute. MCP Bridge listens on `http://127.0.0.1:25580/mcp`, token `none` in this setup.
- Mods in the build game: Chisels and Bits 14.33, Chisel 1.0.2.45, CTM 1.0.2.31, Blockbuster 2.7.1,
  McLib 2.4.3, Metamorph 1.4, Aperture 1.8.2, Minema 3.7, MCP Bridge (built from this repository).
  The world itself only needs the first three.
- The save is `~/mc/saves/deepwinter`; `game.py pull` mirrors it to `map/world`.
- Shell scripts and heredocs written by the agent are blocked in this workspace. Use Python files and
  `python3 -c`.
- Tool output above about 2000 tokens is summarised, so print little and read files in small ranges.
- Screenshots: `common.shot(name, camera, look_at)` writes to `/tmp/shots` (set `SHOTS` to change).
  `film_client_settings` changes render distance, gamma and fog for a shot.

## World

- Superflat, biome cold taiga, surface snow at y=99, so the plowed ground level is y=100 (`G`).
- Layout constants live in `map/stages/common.py`. +x is east, +z is south.

| Place | Where |
|---|---|
| Road | runs east-west, centre line z=0, asphalt z=-6..6 |
| Gas station lot | x=-34..34, z=-58..-7 (north of the road) |
| Store building | x=-12..12, z=-52..-38, entrance on the south side |
| Shaft behind the counter | x=7..10, z=-47..-44, down to the cave |
| Megamall parking | x=-76..76, z=13..96 (south of the road) |
| Megamall shell | x=-76..76, z=101..126 |
| Laboratory | under the parking and the mall, floor near y=50 |
| Generated landscape | x=-232..232, z=-192..232, hills ring up to y=121 |

## Stages

| Script | State | Notes |
|---|---|---|
| `terrain.py` | built | Snow surface with snow layers, hills ring, plowed flats and berms. `terrain.height(x, z)`. |
| `forest.py` | built | About 1400 spruces, 320 pines, dead trees, saplings, boulders, fallen logs. Normal blocks. |
| `road.py` | built | Asphalt (`chisel:basalt:7`), bit-level paint, snow crust with wheel tracks for x=-128..128, slush strips. |
| `station.py` | built | Lot snow sheet, canopy with fascia, icicles and snow load, 4 islands, 8 pumps (3 and 6 wrecked), price pylon. |
| `store.py` | built | Store envelope, windows (smashed, boarded, cracked), entrance, fascia sign, roof units, yard props. |
| `interior.py` | built | Drop ceiling, coolers, gondolas, counter, debris, snow blown in, the hole and the blood, back rooms. |
| shaft and cave | todo | |
| laboratory and portal | todo | |
| megamall parking and facade | todo | |

## Texture notes (Chisel, meta numbers left to right in `catalog.py` shots)

- `chisel:factory`: 0 rusty dots, 1 rust, 3 blue riveted plate, 4 dark wireframe, 6 yellow-black hazard,
  7 orange-white hazard, 8 circuit, 9 brown crate, 12 light metal grinder, 13 grey plating, 14 rust plates.
- `chisel:laboratory`: 0 wall panel, 1 dotted panel, 2 white wall, 3 roundel, 4 wall vents, 5 large tile,
  6 small tile, 7 floor tile, 8 checker tile, 9 clear screen, 10 static screen, 11/12 dark steel studs,
  13/14 direction arrows, 15 control panel.
- `chisel:technical`: 0 scaffold, 1 caution tape, 3 large pipes, 4 fan, 5 small pipes, 7 vent,
  8 glowing vent, 11 cables, 12 rusty bolted plates, 13 grate, 15 rusty grate.
- `chisel:technicalnew`: 0 weathered green panels, 1 weathered orange panels, 2 sturdy, 3 megacell,
  4 exhaust plating, 5 makeshift panels, 6 engineering, 8 piping.
- `chisel:tyrian`: dark metal plates; 15 is bright steel plate.
- `chisel:antiblock`: flat full-bright colours (0 black, 1 red, 4 blue, 6 cyan, 11 yellow, 14 orange, 15 white).
- `chisel:voidstone`, `chisel:energizedvoidstone` (animated), `chisel:voidstonerunic`: purple portal matter.
- `chisel:iron`, `chisel:blocksteel`, `chisel:blockaluminum`: metal; meta 2 is plain, 13 of iron is vents.
- `chisel:glass` 12 and 13 are bar grids, useful for grates and cages.
- Every full cube block tried works as a bit, including glass, ice, leaves and all Chisel blocks.
  `minecraft:magma` does not.
