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
- Shell scripts and heredocs written by the agent are blocked in this workspace, and so is `python3 -` reading from
  standard input. Use Python files and `python3 -c`.
- A command started in the background is killed with everything it started when its time is up. Start long jobs
  detached (`setsid nohup ... &`), the way `game.py` starts the game. `game.py setup` takes about ten minutes on a fresh
  machine, most of it the first Gradle build.
- Memory: this sandbox has 8 GB and kills the game at about 6.7 GB, which loses up to 45 seconds of building.
  `game.py` therefore gives Java 2560M when the machine has less than 12 GB (`MC_HEAP` overrides it). The process
  still grows with every new camera position, because software OpenGL keeps the chunk meshes in it: check
  `ps -o rss= -C java` now and then and restart the game (`game.py stop`, `game.py start --wait`) above 5.5 GB.
  For work underground or indoors `film_client_settings` with `render_distance` 4 or 5 keeps the growth small; set it
  back to 8 for pictures outdoors.
- `game.py` starts the game with jemalloc preloaded (`libjemalloc2`, installed by `setup`). With glibc's allocator
  the same four pictures in the mall took the process from 3.1 to 5.5 GB; with jemalloc it goes from 3.5 to 3.8 GB.
  A whole session of building and photographing the mall's west wing ended at 4.8 GB without a restart.
- The game works out light only where every chunk within 17 blocks is loaded, and chunks are loaded round the player.
  A lantern set while the player stands at the station, or a roof opened, leaves the place as dark as it was and
  reports no error. Move the player to the place first (`teleport`; `concourse.stand()` does it for the mall) and
  check with `inspect_pos`, which gives `block_light` and `sky_light`.
- `tools/holes.py` lists floor and wall blocks that a bit model has replaced (see "Things to know");
  `tools/walk.py x,y,z x,y,z ...` casts rays along a walking route at step, hip and head height.
- Tool output above about 2000 tokens is summarised, so print little and read files in small ranges.
- `tools/plan.py` draws `map/plan.png`: a plan of the set from the world's own columns (`heightmap` with blocks),
  shaded as relief, places outlined, what is underground in blue. Run it again after building on the surface. It
  shows the lot and the mall roof darker than they look, because snow layers do not count as the top block. Reading
  the columns loads every chunk of the landscape and adds about 1.4 GB to the game's memory until the next restart;
  `--cache file` keeps them for further runs.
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
| Service yard | floor x=-95..-77, z=93..118, west of the mall; retaining wall one block outside it |
| Loading dock | platform x=-79..-77, z=102..118 on the mall's west wall; door 1 at z=105..107, door 2 at z=112..114 |
| Receiving bay | x=-75..-68, z=104..108, floor at y=101, behind door 1 |
| Freight lift | shaft inside x=-66..-63, z=104..108, y=48..108; top landing in the bay's back wall (feet y=101), car at the bottom landing B3 (feet y=52) |
| Freight tunnel | inside x=-61..5, z=104..108, feet level y=52; head wall with the shutter at x=6, then open rock to the west end of the gate hall's balcony |
| West gallery of the mall | inside x=-61..-18, z=104..108, under the glazed ridge, open to it; its walls are the rows z=103 and z=109; low vestibule x=-22..-18; the way in is cut through the lobby's west wall (x=-17) |
| Units south of the gallery | z=110..125, five high: TOYLAND x=-55..-49, MODA x=-47..-41, ELECTRO x=-39..-25, pharmacy x=-23..-18; walls between them at x=-56, -48, -40, -24 |
| Service corridor | x=-75..-57, z=110..112; floor at the bay's level (feet y=101) west of the ramp at x=-62..-60; staff door at x=-58 and bay door at x=-72, both in the row z=109 |
| Court of the mall | inside x=-16..16, z=111..125, behind the lobby's back wall (z=110), whose middle shutter (x=-2..2) is up; open to the roof over x=-11..11, z=111..120, balcony round the other three sides at feet y=107 (slab y=106); escalators at x=-10..-9 and x=9..10, foot at z=112, head at z=121; lantern in the roof over x=-4..4, z=112..120; fountain at 0, 116; four shut units in the row z=125 |
| East wing of the mall | gallery inside x=18..75, z=104..108, from the lobby's east wall (x=17, open at z=104..108) to the fire exit in the east wall (z=106..107); wall rows z=103 and z=109, pilasters every 8; low vestibule x=18..22 and end bay x=71..75, between them the well under the glass, open to the roof; south side: a shut unit x=18..23, NORD SPORT x=25..39, the food court x=41..75 (open to the gallery between the pilasters), all z=110..125 under a ceiling at y=105; partitions at x=24 and x=40; the panes that gave way are over x=43..48 |
| Laboratory | under the parking and the mall, feet level y=52, gate hall floor y=44 |
| Generated landscape | x=-232..232, z=-192..232, hills ring up to y=121 |

## Stages

Build order when starting from an empty world: `terrain`, `forest`, `road`, `roadside`, `trees`, `undergrowth`, `station`, `store`,
`interior`, `cave`, `cave_dress`, `lab`, `lab_rooms`, `portal`, `parking`, `parking_extra`, `mall`, `yard`, `lift`, `concourse`, `court`, `eastwing`. Most scripts take part names
as arguments, so one piece can be rebuilt alone. Parts that carve (`cave.py`, `portal.py carve`, `yard.py cut`, `lift.py carve`, `concourse.py shell`, `court.py shell`, `eastwing.py shell`) must be followed
by the stages that dress the same space.

| Script | State | Notes |
|---|---|---|
| `terrain.py` | built | Snow surface with snow layers, hills ring, plowed flats and berms. `terrain.height(x, z)`. Running it again flattens everything on the plowed surfaces, so only on an empty world. `CUTS` lists what was dug out later (the yard); `planted=True` asks for the landscape before the cuts. |
| `forest.py` | built | About 1400 spruces, 320 pines, dead trees, saplings, boulders, fallen logs. Normal blocks. `forest.remove(inside)` takes single items out of the standing forest by replaying the scatter; the neighbours keep their shape. |
| `road.py` | built | Asphalt (`chisel:basalt:7`), bit-level paint, snow crust with wheel tracks for x=-128..128, slush strips. |
| `roadside.py` | built | Power line on 16 poles (two broken) on the south verge, street lamps, signs, marker posts, guard rail with a car through it, bus shelter, jackknifed truck in the east, road block in the west. |
| `trees.py` | built | 16 bare birches and oaks built from bits near the station, the road and the mall, snow on every branch. `trees.tree(h, species, rng)` is reused by other stages. `trees.build(only=[(x, z)], edit=True)` builds single trees. |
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
| `mall.py` | built | Mall shell with colour band and dark shop windows, entrance block with smashed glass and a revolving door, lobby set, MEGAMALL letters, tenant signs, roof snow, icicles. Part `roofworks`: a glazed ridge over each wing (z=104..108, partly under snow, some panes fallen in), three air handling units, a duct, vents, the stair hut with a dish, the red and white mast at x=66, z=121. Part `sides`: fire doors, louvres and downpipes on the east and back walls, a caged ladder to the roof and the flaking EVERYTHING UNDER ONE ROOF on the east wall. Of the inside, this script builds the lobby only; `shell` empties the whole mall, the west wing included. |
| `yard.py` | built | Run after `mall.py`. The service yard: 18 scatter items of the forest taken out, the slope dug away (`cut`), a retaining wall 2 to 8 blocks high with ribs, a fence and frozen seeps (`walls`), the loading dock with platform, canopy, door 1 open and door 2 shut (`dock`), the receiving bay with BOREAS crates and the door of freight lift B3, forced apart wide enough to squeeze through (`bay`; the doorway behind it is left open for `lift.py`), the BOREAL trailer at door 2 and a grey box truck stopped short of the barrier (`trucks`), skips, pallets, gas cage, grit bin (`props`), barrier, guard's booth and sign (`gate`), the truck's ruts and two lines of footprints (`tracks`). `cut` empties the court, so run the other parts after it. |
| `lift.py` | built | Run after `yard.py` and `portal.py`. The freight lift behind the bay door and its tunnel to the gate hall. `carve`: the concrete shaft, the tunnel shell, the head wall at x=6 and the rock cut back from there to the balcony (bit carved like the hall, strata painted). `shaft`: guide rails, brackets, sheave, ropes, the counterweight up at the top door, sealed landings B1 and B2 in the east wall, the car at B3 with its roof hatch open over a pile of crates, crystal clusters (two lit by a lantern in the wall behind them), rime, icicles; a real ladder at x=-66, z=107 from the top sill (y=100) down to the car roof (y=56); two end rods as the car light. `tunnel`: rail with buffer stops, ribs, cable tray, pipes, eight ceiling lights (four dead), the lift lobby, a battery tug with two wagons, a plant room door, bulkhead 2 half open at x=-27, a body in a yellow suit, the breach in the north wall at x=-15..-13, frost that thickens towards the hall. `mouth`: the jammed shutter and the sign on the hall side. `carve` empties all of it, so run the other parts after it; `yard.py bay` rebuilds the bay side of the top door, so run `shaft` after that. |
| `concourse.py` | built | Run after `mall.py`, `yard.py` and `lift.py`. The mall's west wing; the player is moved into the gallery first, for the light. `shell` (normal blocks; empties the wing): gallery floor and walls with a band of dark glazing for a level 2 that cannot be entered, the units and their ceilings, the corridor, the roof slab opened under the glazing so that daylight falls in, the way in through the lobby's west wall. `gallery`: all that stands on the floor, one model: poster, crystals and frost at the lift tower, vending machines, benches, tubs with dead trees, the snow heap under the broken panes (x=-49..-45), Santa's corner on the north side (x=-39..-33), a cart of looted boxes, the health check and the stuck grille in the vestibule, litter. `overhead`: trusses with lamp cubes (those at x=-40 and x=-24 are alive), garlands, sale banners, stars, MERRY XMAS over the lobby end, the stopped clock, icicles. `service`: the corridor from the staff door up a ramp to the door cut into the receiving bay's south wall; pipes, doors PLANT, SECURITY (taped) and CLEANER that are only faces, a hand truck with a BOREAS crate, frost and crystals from the bay door and through the tower wall; it also cuts the cartons that stood before the bay door, so run it after `yard.py bay`. `electro`: the looted ELECTRO, with a blue screen and a snowing one on its wall of screens. `shops`: TOYLAND (grille down, seen through it), MODA (shut, untouched), the pharmacy (somebody lived behind its counter). `fronts`: the unit fronts in the two wall rows, five shutters and the florist's window on the north side, glazed fronts on the south; built with `edit` because open door leaves reach into the neighbouring rows, so run it last. Each part clears its own volume first. |
| `court.py` | built | Run after `mall.py` and `concourse.py` (it uses that script's pieces). The court behind the lobby; the player is moved into it first, for the light. `shell` (normal blocks; empties the court): floor with a ring round the fountain, east wall, the balcony slab round three sides. `lantern`: a glazed pyramid on a kerb over a 9 x 9 opening in the roof slab, snow on it, icicles under the kerb. `court`: one model from the floor to the roof: the frozen fountain, both escalators (the `stairs` shape: they can be climbed), round piers, camp beds under the west balcony and the wall of the missing behind them, the desks, banner, water and blankets of EVACUATION POINT B under the east one, a stretcher, tubs; and over the fountain the sleigh with two reindeer, hung from the roof, Rudolph's nose alight. It lays the slab again afterwards and hangs two end rods under it. `balcony`: level 2 as one model, cut clear of the open middle: glass balustrade with garlands, CINEMA 1-6 on the west wall (bulbs, three posters, chained doors, ticket hatch), KIDS PLANET on the east wall (rainbow, shutter, rocket ride, ball machine), photo booth, benches and a drinks machine along the south wall; one ceiling panel alive at x=-14, z=118. Both are only faces: nothing lies behind them. `fronts`: SHOES, PERFUME, JEWELS and BAGS, shuttered, in the row z=125 under the south balcony. `door`: cuts the lobby's middle shutter and the wall behind it and puts the run-up shutter in the opening; `mall.py lobby` or `shell` close it again, `mall.py roof` snows the lantern in: run `door` and `lantern` after them. |
| `eastwing.py` | built | Run after `mall.py`, `concourse.py` and `court.py` (it uses the first's pieces: fronts, benches, rails, `room`). The east wing; the player is moved into the gallery first, for the light. `shell` (normal blocks; empties the wing): floors, the two wall rows, partitions and ceilings, the opening in the lobby wall, and it opens the roof slab under the glazed ridge. `gallery`: one model on the floor: the board HOT MEALS in the vestibule, the queue roped off along the north side with a wheelchair left in it, benches, the snow under the broken panes, a cash machine, planters and the Christmas tree down the middle of the far half, a coin ride, the fire exit with snow under the door. `overhead`: trusses and six lamp cubes (two alive, x=24 and x=56), garlands, stars, HAPPY NEW YEAR over the lobby end, the board XMAS IN 12 DAYS at the other, the letters FOOD COURT on the south wall (only FOOD glows), icicles. `sport`: NORD SPORT looted: bare dummies, the ski wall, shelves, the display tent pitched in the shop with a stove, a kayak under the ceiling, SKI SERVICE at the back. `food`: the food court: four counters with their kitchens (BURGER BOX turned soup kitchen, PIZZA + PASTA, NOODLE BAR, POLAR ICE), a queue along the west wall, seats, two rows of tables pushed together, and behind a wall of tables in the east corner the camp with its drum stove, three beds and the days counted on the wall. `fronts` (run last): seven fronts in the north row (SUN TRAVEL's window, the side entrance with its chain), PHONES and NORD SPORT's two bays in the south row, the frame and sign of the way in from the lobby. |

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
| Freight lift, top landing in the receiving bay | -67, 101, 106 |
| Freight lift, car at B3 | -65, 52, 106 |
| Freight tunnel: lift lobby, bulkhead 2, breach | -58 / -27 / -14, 52, 106 |
| Tunnel mouth on the balcony | 9, 52, 107 |

## Places in the mall

Feet level y=100 unless given. The walk from the lobby to the receiving bay was checked with `tools/walk.py`.

| Place | Where (x, y, z) |
|---|---|
| Lobby, at the way into the gallery | -15.5, 100, 106.5 |
| Vestibule: health check on the north side, free lane on the south side | -20, 100, 108 |
| Gallery, in front of ELECTRO's open door | -27.5, 100, 107 |
| Santa's corner | -36, 100, 105 |
| Snow heap under the broken panes | -47.5, 100, 105.5 |
| Lift tower wall: poster, crystals, clock | -60, 100, 106 |
| Staff door | -57.5, 100, 109 |
| Corridor: foot and head of the ramp | -59.5 / -62.9, 100 / 101, 111.5 |
| Bay door (crystals reach across the corridor at x=-65: pass on the south side) | -71.5, 101, 109 |
| Pharmacy, behind the counter | -20.5, 100, 120 |
| Court, inside the door from the lobby | 0, 100, 111.5 |
| Fountain | 0, 100, 116 |
| West escalator: foot / head (the east one mirrors it at x=9) | -9, 100 / 107, 112.5 / 120.5 |
| Wall of the missing, camp beds | -15, 100, 116 |
| Evacuation desks | 14, 100, 115 |
| Balcony: cinema doors / KIDS PLANET / photo booth | -15.5 / 15.5 / -2.5, 107, 116 / 116 / 123 |
| East gallery: way in from the lobby / under the broken panes / fire exit | 17.5, 100, 106.5 / 45.5, 100, 105.4 / 75.5, 100, 107 |
| East gallery, the queue (posts along z=105.6, x=24.5..40.5) | 30, 100, 105 |
| NORD SPORT: door / tent / service counter | 28.5, 100, 109.5 / 32.5, 100, 119 / 36, 100, 123 |
| Food court: soup counter (BURGER BOX) / the long tables / camp / fire exit | 45, 100, 122 / 56, 100, 116 / 70, 100, 114 / 75.9, 100, 119 |

## Things to know

- `detail_build` with `only` takes any spelling of a block now: `"minecraft:stone"`, `"minecraft:stone:0"` and
  `"minecraft:stone[variant=stone]"` are the same material (fixed in `detail/Palette.java`; it needs a bridge jar built
  from this commit or later).
- A sprite (text) or thin box only appears when it covers the centre of a cell. Text at `z = 17.7` with depth 0.8 covers
  none and vanishes without an error; put it at a whole coordinate with depth 1.
- A model replaces the snow layers of every block it touches, also with `edit`. Models that stand on snow start with
  that snow as bit boxes: `parking.ground_snow`, `yard.floor_snow`, `mall.roof_snow`, `mall.ground_bits`,
  `undergrowth.surface`.
- Inside the mall shell keep away from the north wall (z=101) and the black backing of its shop windows (z=102).
- The forest is one random sequence. To clear ground use `forest.remove`; a new entry in `forest.blocked` or in
  `terrain.FLATS` would shift every tree planted after it.
- A bit model leaves normal blocks where a whole block is one material (the inside of a trailer body). Clearing a
  volume by removing `chiselsandbits:*` alone leaves those behind; `forest.remove(..., clear=box)` empties a box
  and keeps the branches of the trees that stay.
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
- `rotate` on a group turns it about its own origin, then `move` places it: `[90, 0, 0]` lays +y over to +z (south),
  `[-90, 0, 0]` to north, `[0, 0, 90]` to west, `[0, 0, -90]` to east. That is how clusters grow out of walls
  (`lift.growth`). Text read from the east is `facing="x"` with `mirror="z"`.
- A real block (ladder, end rod, lantern) cannot share its block with bits: keep models out of those blocks and
  set the real blocks after the model, as `lift.shaft` does. A `yard.crystals` cluster glows when the wall block
  behind it is a sea lantern.
- `raycast` sees bit models. A walking route can be tested with rays at foot, hip and head height; the way down the
  lift was checked like that (door gap, sill, ladder, car roof, hatch, crates, east gate, tunnel, bulkhead, shutter).
- Never leave `/weather rain` on while building: in this biome snow layers settle on every bare top surface
  within minutes. After a snowy screenshot, clear the weather and remove the new layers from the road and the
  station lot with `replace_blocks` (`minecraft:snow_layer` to air at y=100), and re-run `parking.py`.
- A model replaces every block it touches, also a block of the floor or of a wall. A crystal cluster roots two bits
  deep, a bag laid on its side dips under the floor, a rotated leaf leans into a pilaster: each leaves a block that
  holds nothing but those few bits, a hole. `detail_build` takes `clip` [x1,y1,z1,x2,y2,z2] in model units now
  (`detail/Model.java`; it needs a bridge jar from this commit or later): give every model the box of its own room.
  `clip` on a group does nothing; on a single shape it uses that shape's own coordinates. `tools/holes.py` finds what
  has been eaten in the mall. The lobby floor had ten such holes; `mall.lobby` lays its tiles again now.
- The other way round, a model replaces only the blocks it touches: what an earlier version built in other blocks
  stays. So every part of `concourse.py` clears its volume first.
- To lay a thing flat, turn it by -90 about x or by +90 about z; +90 about x and -90 about z take it under the floor.
  +90 about y turns what looks east to look south. A fallen piece that pivots on its lower edge stays above ground.
- `brick` with `"none"` as the brick and steel as the mortar is a lattice one can see through: the roller grilles.
- A thin sign needs whole coordinates on both faces: plate at x, text at x+1 with depth 1 (see the note on sprites).
- The `stairs` shape makes steps a player climbs: the escalators are 28 steps of 4 bits. Leave a clear block in front
  of the foot; with glass on both sides and a wall in front nobody gets on.
- `scale` on a group works (the sleigh is drawn small and scaled by 1.7); parts thinner than 2 then stay whole when
  the group is turned as well.
- A gradient is anchored to the model: inside a group that is moved, give it `"space": "local"` (the cinema posters).
- `map/plan.png` was drawn before the lantern stood on the mall roof. Run `tools/plan.py` again when next building
  on the surface (restart the game first: it adds 1.4 GB).
- How a group turns (seen in the bounds of a dry run): `rotate: [90, 0, 0]` lays what stood up (+y) down towards
  +z, `[0, 90, 0]` turns +x to +z, `[0, 0, 90]` turns +x up to +y; negative angles the other way. A chair on its
  back is `rotate=[90, 0, 0]` and a move up by its depth.
- Which way lettering reads: `text` with `facing: "z"` is read by somebody looking north, with `mirror: "x"` by
  somebody looking south; `facing: "x"` is read looking east, with `mirror: "z"` looking west. The mirrored text keeps
  its place, so in a line of two words the first one stands at the larger coordinate.
- The palettes differ from stage to stage (`court.M` has the blankets, `concourse.M` has not), and an unknown name
  fails the whole model. Names can be checked without the game: call the part with `detail` replaced by a function
  that collects the ops.
- `./gradlew build` fails when `java` on the path is the game's Java 8 (Gradle needs 17 or newer to run):
  `tools/game.py bridge` builds with the JDK 25 that mise installs and puts the jar into `mods`.

## What could still be improved

Ordered by how much it would show on camera.

1. Done: the gate field. The glare in the arms of the vortex and the swirl edges are white and blue concrete lit by
   the lanterns behind, so no grid shows any more (see the note on texture frames above).
2. Done: the laboratory lobby has its reception counter, seats, monitors and debris.
3. Done: wet lab and crew room looked at closely, nothing to repair. The fridge across the crew room door is
   meant: they shut themselves in.
4. Done: the mall has its loading dock in a service yard on the west side (`yard.py`), roof works and dressed
   east and back walls, and the freight lift is real (`lift.py`): shaft, car and a tunnel to the gate hall, so the
   mall and the laboratory are one set that can be walked from the dock to the ring. Done as well: the mall's west
   wing (`concourse.py`), a gallery from the lobby to the lift tower with four units, and a service corridor from it
   into the receiving bay, so the lot, the lobby, the gallery, the bay and the lift are one walk too; and the court
   behind the lobby (`court.py`) with its lantern, fountain, escalators and balcony; and the east wing
   (`eastwing.py`): the second gallery, NORD SPORT and the food court. Still open in the mall, in the order it would
   show: the cinema and KIDS PLANET on level 2, which are fronts with nothing behind (over the east wing's units the
   space from y=106 to the roof is empty and dark, x=18..75, z=110..125: KIDS PLANET could go there, behind its
   front in the court's east wall); the rooms behind the corridor's doors and the stair up to the hut on the roof
   (x=-24..-22, z=122..124); landings B1 and B2, which are only doors in the shaft wall; the unit PHONES
   (x=18..23), which is a shutter with nothing behind.
5. Done: cracks and patches in the road asphalt. More variety in the wind crust is still possible.
6. Done: bare birches and oaks from bits (`trees.py`), also on the parking islands.
7. Animation: two takes exist, and they join. `map/film/yard_take.py` (16 seconds): from the lot over the barrier and
   through dock door 1 to the freight lift, while the driver walks from his cab to the booth (recording
   `yard_driver`, scene `yard`, morph `blockbuster.fred`). `map/film/lift_take.py` (55 seconds) starts where that one
   stops: through the forced lift door, down the shaft, through the roof hatch into the car, along the tunnel and out
   on the balcony of the gate hall. A figure in a protective suit stands at the end of the tunnel all that time and
   then walks off ahead of the camera, along the gantry to the ring (recording `lift_watcher`, scene `lift`).
   A take is a list of camera keys and a list of actors; `map/film/take.py` does the rest: the camera path file, a
   check of that path against the set with ray casts (`--check`), recordings, scene, Minema. `map/film/skins.py`
   draws the actors' skins (so far the BOREAS suit, `skins/hazmat.png`); `take.py` copies them to
   `config/blockbuster/models/fred/skins` of the game, where a morph names one as `Skin:"b.a:fred/skins/hazmat.png"`.
   Recording runs at 4 to 8 frames a second here; the sync engine keeps game ticks and frames in step. The scenes and
   recordings are part of the save (`map/world/blockbuster`); the videos (`~/mc/movies`) are not in the repository.
   Three things that each cost a take: Minema needs the full path of ffmpeg (`encoder_path`); ffmpeg does not
   overwrite, so a video of the same name has to be gone before the recording starts or the new one is lost without
   an error; and `bb_scene_build` over a scene that exists leaves it marked as playing with its actors frozen, so
   the scene is stopped once more after it is built. `take.py` does all three. A take through new places adds about
   1 GB to the game's memory: restart the game before a long one.
   Still to do: takes at the station, in the cave and in the laboratory, more actors, Aperture profiles.
8. Done: the `only` filter treats `minecraft:stone` and `minecraft:stone:0` as the same material.
9. The game draws 8 chunks. From the west entry of the lot or from the yard the east end of the mall and the mast
   (x=66) are beyond that; a long shot of the whole building needs `film_client_settings` with a larger
   `render_distance` (watch the memory).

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
- `chisel:tyrian`: dark metal plates; 15 is bright steel plate. As bits, 0 reads as dark cobbles rather than steel.
  `chisel:factory:13` as bits shows dark slots and reads as masonry; for steel panels use `chisel:tyrian:15`.
- `chisel:antiblock`: flat full-bright colours (0 black, 1 red, 4 blue, 6 cyan, 11 yellow, 14 orange, 15 white).
- `chisel:voidstone`, `chisel:energizedvoidstone` (animated), `chisel:voidstonerunic`: purple portal matter.
- `chisel:iron`, `chisel:blocksteel`, `chisel:blockaluminum`: metal; meta 2 is plain, 13 of iron is vents.
  `chisel:blockaluminum:2` still draws a frame per block on a large surface (the deck of the dock canopy uses that).
- `chisel:glass` 12 and 13 are bar grids, useful for grates and cages.
- Every full cube block tried works as a bit, including glass, ice, leaves and all Chisel blocks.
  `minecraft:magma` does not.
