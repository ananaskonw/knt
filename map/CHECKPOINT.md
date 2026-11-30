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
- The save is `~/mc/saves/deepwinter`; `game.py pull` mirrors it to `map/world`. A single-player world has no
  `save-all` command, so `pull` and `save` wait for the game's own autosave (every 45 seconds) before copying.
- `tools/sheet.py out.jpg cam:look ...` tiles several small screenshots into one picture: the cheapest way to check
  a whole area. Model previews without the game window: `detail_build` with `dry_run` and `preview`.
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
| Store building | x=-12..12, z=-54..-38, entrance on the south side |
| Shaft behind the counter | x=7..10, z=-47..-44, down to the cave |
| Megamall parking | x=-76..76, z=13..96 (south of the road) |
| Megamall shell | x=-76..76, z=101..126 |
| Laboratory | under the parking and the mall, feet level y=52, gate hall floor y=44 |
| Generated landscape | x=-232..232, z=-192..232, hills ring up to y=121 |

## Stages

Build order when starting from an empty world: `terrain`, `forest`, `road`, `roadside`, `trees`, `undergrowth`, `station`, `store`,
`interior`, `cave`, `cave_dress`, `lab`, `lab_rooms`, `portal`, `parking`, `parking_extra`, `mall`. Most scripts take part names
as arguments, so one piece can be rebuilt alone. Parts that carve (`cave.py`, `portal.py carve`) must be followed
by the stages that dress the same space.

| Script | State | Notes |
|---|---|---|
| `terrain.py` | built | Snow surface with snow layers, hills ring, plowed flats and berms. `terrain.height(x, z)`. |
| `forest.py` | built | About 1400 spruces, 320 pines, dead trees, saplings, boulders, fallen logs. Normal blocks. |
| `road.py` | built | Asphalt (`chisel:basalt:7`), bit-level paint, snow crust with wheel tracks for x=-128..128, slush strips. |
| `roadside.py` | built | Power line on 16 poles (two broken) on the south verge, street lamps, signs, marker posts, guard rail with a car through it, bus shelter, jackknifed truck in the east, road block in the west. |
| `trees.py` | built | 16 bare birches and oaks built from bits near the station, the road and the mall, snow on every branch. `trees.tree(h, species, rng)` is reused by other stages. |
| `undergrowth.py` | built | About 230 bit pieces in front of the block forest: young firs under snow, bare shrubs, stumps, fallen trunks, boulders, dead grass, on the road verges, round the station and beside the lot. A scatter: it only uses free ground, so running it again adds more. |
| `station.py` | built | Lot snow sheet, canopy with fascia, icicles and snow load, 4 islands, 8 pumps (3 and 6 wrecked), price pylon, pad markings, tank vents, air tower, car at pump 2, wheel ruts and footprints. |
| `store.py` | built | Store envelope, windows (smashed, boarded, cracked), entrance, fascia sign, roof units, yard props. |
| `interior.py` | built | Drop ceiling, coolers, gondolas, counter, debris, snow blown in, the hole and the blood, back rooms. |
| `cave.py` | built | Shaft (with a real ladder at x=8, z=-47) and cave carved at bit resolution from a chain of capsules; rock strata painted. About 80 s. |
| `cave_dress.py` | built | Floor fill, dripstone, ice gallery with the lit pond and the thing in the ice, mine timbers, claw marks, crystal grotto with the crack and bridge, cables, camp, blood trail. |
| `lab.py` | built | Vault door in the antechamber, airlock, security lobby, corridor, shells of six rooms. Feet level y=52. |
| `lab_rooms.py` | built | Wet lab, specimen hall, holding cells, control room, crew room, cryo plant. |
| `portal.py` | built | Hall carved like the cave (about 50 s), balcony, gantry, the ring with its field, emitters, snow fan, particle command blocks. |
| `parking.py` | built | Lot surface with stall lines in wind-swept lanes, snow layers, 24 lamp posts, 27 cars, cart corrals and strays, fence, entry with gates and the MEGA MALL pylon, quarantine checkpoint with tent and army truck. |
| `vehicles.py` | library | Bit models used by other stages: city bus, ambulance, stretcher, news van, taxi, snow plough. Run it alone to render previews of them without touching the world. |
| `parking_extra.py` | built | Run after `parking.py`. 16 kerbed islands at the row ends with row signs (A1..D4), shrubs, bins and bare trees; 26 more parked cars, thick near the mall; the evacuation that stopped: bus 7 at its stop with luggage, ambulance with stretcher, body bags and a wheelchair by the tent, news van with dish and fallen camera, taxi, snow plough and its pile in the south-west corner; the 20 block Christmas tree at x=-38, z=90 (glowstone inside); dropped luggage, bags, cones, papers. |
| `mall.py` | built | Mall shell with colour band and dark shop windows, entrance block with smashed glass and a revolving door, lobby set, MEGAMALL letters, tenant signs, roof snow, icicles. Only the lobby can be entered. |

## Places underground

| Place | Where (x, y, z) |
|---|---|
| Bottom of the shaft, camp | 9, 60, -45 |
| Ice gallery | -9, 56, -27 |
| Squeeze under the road | -7, 55, -2 |
| Crystal grotto, crack and bridge | 5, 53, 7 |
| Vault door | 22, 52, 25 |
| Lobby | 22, 52, 46 |
| Corridor | x=20..24, z=54..96 |
| Rooms west: lab 1, specimens, holding | x=8..18, z=56..95 |
| Rooms east: control, crew, cryo plant | x=26..36, z=56..95 |
| Portal hall, balcony | 22, 52, 105 |
| Ring centre | 22.5, 53.5, 124.5, hall floor y=44 |

## Things to know

- `detail_build` with `only` needs the meta spelled out for blocks read from the world: `"only": "minecraft:stone:0"`
  matches, `"minecraft:stone"` does not.
- Text made with the `sprite` shape reads correctly from the south (facing z) or from the west (facing x). For the
  other two directions add `mirror`.
- A line or path thinner than radius 0.75 loses cells unless it runs through cell centres (x.5 coordinates).
- Chiseled blocks do not emit light, whatever bits they hold. Light comes from normal blocks: sea lanterns
  (ceiling panels, under the pond ice, inside crystal clusters, inside the ring's field), end rods, a redstone torch.
- A chiseled block only stops light when it is completely filled. Walls and roofs that must be dark inside are full.
- A bit shows the part of its block's texture that lies at its place in the block. Textures with a frame
  (`minecraft:sea_lantern`, every `chisel:antiblock`, stained glass, glass) therefore draw a dark grid along the block
  edges on any large surface. Use frameless textures for large areas: concrete, wool, snow, quartz, packed ice.
- Screenshots from a camera far from the player used to come back with rows of the world missing. That was a
  bug in the bridge (render chunks moved by the camera were never rebuilt) and is fixed in `ClientCapture`.
- Chisel generates marble and limestone in the stone of new chunks; the pale patches in cave walls are that.
- Particles at the ring come from three repeating command blocks at 21..23, 40, 119, powered by redstone blocks at
  z=118. Remove those to stop the effect.
- Never leave `/weather rain` on while building: in this biome snow layers settle on every bare top surface
  within minutes. After a snowy screenshot, clear the weather and remove the new layers from the road and the
  station lot with `replace_blocks` (`minecraft:snow_layer` to air at y=100), and re-run `parking.py`.

## What could still be improved

Ordered by how much it would show on camera.

1. Done: the gate field. The glare in the arms of the vortex and the swirl edges are white and blue concrete lit by
   the lanterns behind, so no grid shows any more (see the note on texture frames above).
2. Done: the laboratory lobby has its reception counter, seats, monitors and debris.
3. Wet lab and crew room were built but not yet looked at closely. Check them by eye.
4. Mall: only the entrance lobby exists behind the facade. Side and back walls are plain panels; a loading
   dock on the west side and a few roof details would help long shots.
5. Done: cracks and patches in the road asphalt. More variety in the wind crust is still possible.
6. Done: bare birches and oaks from bits (`trees.py`), also on the parking islands.
7. Animation: nothing is recorded yet. Blockbuster 2.7.1, Aperture and Minema are installed in the build
   game, so actors (`bb_record_create`, `bb_scene_build`) and camera paths can be added through MCP Bridge.
8. MCP Bridge itself: the `only` filter should treat `minecraft:stone` and `minecraft:stone:0` as the same
   material.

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
