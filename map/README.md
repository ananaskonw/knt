# Deep Winter: map for the series

A Minecraft 1.12.2 (Forge) set. An abandoned POLAR gas station on a snowed-in road, the sealed-off megamall and
its parking lot across the road, forest and hills around. Behind the station's counter a hole drops into a cave;
the cave leads to the BOREAS laboratory, and the laboratory ends in a hall with an open gate that the cold comes
out of. On the west side of the mall a service yard is cut into the slope: the loading dock, a trailer and a box
truck that never left, and a receiving bay whose crates and freight lift belong to the laboratory below. The lift is real: its shaft goes
49 blocks down to a car that never came back up, and a service tunnel leads on from there into the gate hall, so
the way from the dock to the gate can be walked. Inside the mall the west wing is built: a shopping gallery under a
glazed roof from the lobby to the tower of that lift, the Christmas decoration still up, snow where the panes gave
way, a looted electronics store, a toy shop behind its grille, a pharmacy where somebody lived for a while, and a
service corridor back into the receiving bay. Behind the lobby, under the one shutter that still went up, is the
court: two storeys under a glazed lantern in the roof, a frozen fountain, two escalators to a balcony, the Christmas
sleigh still hanging over it all. The town's evacuation point was here: camp beds, the desks, and a wall with the
faces of the people nobody found. Fine detail is built with Chisels and Bits (16 bits per block) from vanilla and Chisel textures.

![Station at dusk](shots/00_station_dusk.jpg)

A plan of the set, drawn from the save by `map/tools/plan.py`. Red outlines are on the surface, blue is underground:

![Plan of the set](plan.png)

More pictures are in `map/shots`. The newest part is the court behind the lobby of the mall:

![Court](shots/33_court.jpg)

![Escalator and the wall of the missing](shots/36_court_escalator.jpg)

![Court from the balcony](shots/39_court_from_the_balcony.jpg)

Before it came the west gallery:

![West gallery](shots/24_west_gallery.jpg)

![ELECTRO](shots/28_electro.jpg)

And before that the service yard on the west side of the mall and the freight tunnel under it:

![Loading dock](shots/15_loading_dock.jpg)

![Freight tunnel](shots/21_freight_tunnel.jpg)

## Playing the map

1. Minecraft 1.12.2 with Forge 14.23.5.2860.
2. Mods the world needs (blocks disappear without them):
   - Chisels and Bits 14.33
   - Chisel MC1.12.2-1.0.2.45
   - CTM MC1.12.2-1.0.2.31
3. Copy `map/world` into `.minecraft/saves/` (rename the folder as you like) and open it in single player.

Cheats are on, the game mode is creative. Game rules are set for filming: no daylight or weather cycle, no mob
spawning, no fire spread, no drops, `randomTickSpeed 0` so snow and ice stay as built.

## Places

| Place | Command |
|---|---|
| Road, facing the station | `/tp -18 100 2` |
| Under the canopy | `/tp 0 100 -22` |
| Store, at the door | `/tp 1 100 -40` |
| Behind the counter, at the hole | `/tp 6 100 -43` |
| Bottom of the shaft | `/tp 9 61 -43` |
| Ice gallery | `/tp -5 57 -30` |
| Crystal grotto | `/tp 1 54 4` |
| Vault door | `/tp 22 53 22` |
| Laboratory lobby | `/tp 22 52 42` |
| Corridor | `/tp 22 52 60` |
| Gate hall, balcony | `/tp 22 52 105` |
| Gate hall, floor | `/tp 12 44 118` |
| Parking lot | `/tp -8 100 68` |
| Mall entrance | `/tp 0 100 96` |
| Service yard, at the barrier | `/tp -74 100 96` |
| Loading dock, on the platform | `/tp -78 101 109` |
| Receiving bay, inside door 1 | `/tp -75 101 106` |
| Freight lift, in the car at B3 | `/tp -65 52 106.5` |
| Freight tunnel, lift lobby | `/tp -58 52 106.5` |
| Freight tunnel, at bulkhead 2 | `/tp -30 52 107` |
| Tunnel mouth, on the balcony of the gate hall | `/tp 10 52 107` |
| Mall lobby, at the way into the west gallery | `/tp -15 100 106.5` |
| West gallery, in front of ELECTRO | `/tp -27.5 100 107` |
| West gallery, Santa's corner | `/tp -36 100 107.8` |
| West gallery, at the lift tower | `/tp -58 100 106` |
| Pharmacy, behind the counter | `/tp -20.5 100 120` |
| Service corridor, at the staff door | `/tp -58.5 100 111.5` |
| Court, inside the door from the lobby | `/tp 0 100 111.5` |
| Court, at the wall of the missing | `/tp -13 100 118.5` |
| Court, at the evacuation desks | `/tp 11.5 100 119.5` |
| Court, foot of the west escalator | `/tp -9 100 111.5` |
| Court balcony, head of the west escalator | `/tp -9 107 121.5` |
| Court balcony, at the cinema | `/tp -14 107 116` |
| Court balcony, at KIDS PLANET | `/tp 14 107 116` |
| Court balcony, at the photo booth | `/tp -2.5 107 122.5` |
| Mall roof, by the stair hut | `/tp -20 115 119` |
| East wall of the mall | `/tp 80 101 111` |
| Truck across the road (east end) | `/tp 135 100 0` |
| Road block (west end) | `/tp -150 100 0` |

The shaft has a real ladder on its north side (x=8, z=-47), so it can be climbed.

The freight lift can be walked too. Squeeze through the gap in the lift door at the back of the receiving bay,
step to the south end of the sill and walk off it onto the ladder (x=-66, z=107). It ends on the roof of the car;
climb over the crosshead to the open hatch in the south-east corner and drop onto the crates. The east gate of the
car opens on the tunnel: past the tug, through bulkhead 2, past the breach and under the shutter onto the balcony
of the gate hall. The way back up is the same: crates, hatch, ladder.

The mall can be walked from the lot to the dock. Through the smashed front into the lobby, left through the opening
in its west wall and under the grille that stuck two thirds of the way down (keep to the south side, past the health
check). The gallery runs west to the wall of the lift tower; round the snow heap under the broken panes on its
south side. ELECTRO and the pharmacy stand open, TOYLAND and MODA are shut. At the far end the staff door on the
south side opens on a service corridor: up the ramp, past the crystals that reach across it (south side again) and
through the door on the right into the receiving bay, with the freight lift on one hand and the dock on the other.

The court is straight on from the lobby: under the middle shutter of its back wall, the only one that is up. Both
escalators stand still and can be climbed, a step at a time. They come out on the balcony that runs round the west,
south and east side: the cinema on the west, KIDS PLANET on the east, both shut, a photo booth on the south side.
The four units under the balcony's south arm (BAGS, JEWELS, PERFUME, SHOES) are shut as well.

## Filming notes

- Snowfall: `/weather rain`. The biome is cold taiga, so it snows. Snow then also settles on bare asphalt within
  minutes and stays. Film those shots last, or put the surfaces back afterwards with
  `/fill -128 100 -6 127 100 6 air 0 replace snow_layer` (road) and by re-running `parking.py` (lot),
  or simply copy `map/world` again.
- Dusk as in the picture: `/time set 12600`. Night: `/time set 18000`.
- Lights that work at night: two canopy fixtures, two fixtures in the store, one lot lamp at the station, street
  lamps at the entries, eight lamp heads on the mall lot, the flood lamp at the checkpoint, one panel in the mall
  lobby, the lamp over dock door 1. Underground: the pond in the ice gallery, the crystals, lamps in the approach tunnel, ceiling panels in
  the laboratory, the gate; in the lift three lamps, the car light and two lit clusters; in the freight tunnel four
  of the eight ceiling lights and the breach. In the mall's west wing: two of the five lamp cubes under the gallery
  roof (by day the gallery is lit through the glass), one ceiling panel in ELECTRO and its blue screen, one panel
  behind the pharmacy counter and the green cross, one panel in the service corridor at the bay door. In the court
  (by day lit through the lantern in the roof): a rod lamp under each arm of the balcony, over the camp beds and
  over the desks, and one ceiling panel over the west balcony. Rudolph's nose glows but lights nothing.
- The laboratory and the cave are dark on purpose. For building or scouting: `/effect @p night_vision 100000 0 true`.
- Particles at the gate come from three command blocks under the hall floor (21..23, 40, 119). They run while the
  redstone blocks at z=118 are there: `/fill 21 40 118 23 40 118 air` stops them,
  `/fill 21 40 118 23 40 118 redstone_block` starts them again.
- With MCP Bridge, `film_client_settings` sets fog for a shot (`fog_density 0.02` is a light winter haze).
- Two takes are scripted, and the second starts where the first stops. `map/film/yard_take.py` (16 seconds): the
  camera comes in over the barrier of the service yard and ends at the freight lift, while the driver of the box
  truck walks to the guard's booth. `map/film/lift_take.py` (55 seconds): through the lift door, down the shaft, into
  the car, along the tunnel and out into the gate hall, where a figure in a protective suit walks ahead of the
  camera to the ring. They need Blockbuster and Minema in the game. The save carries their scenes
  (`/scene play yard`, `/scene play lift`) and recordings (`yard_driver`, `lift_watcher`). The suit is a skin drawn
  by `map/film/skins.py`; without it in `config/blockbuster/models/fred/skins` the figure wears the default skin.

## How it is built

Everything is placed through MCP Bridge by the scripts in `map/stages`. They are deterministic and can be re-run.
`map/world` is the resulting save.

| Path | What |
|---|---|
| `map/tools/game.py` | Sets up and runs a headless game (Xvfb, software OpenGL) with MCP Bridge inside. |
| `map/tools/mcp.py` | Small MCP client, usable as a library and from the shell. |
| `map/tools/catalog.py` | Photographs every variant of given block families, to pick textures. |
| `map/stages/common.py`, `kit.py` | Layout constants and helpers: `detail`, `Vox`, `shot`, noise, op builders, pixel font. |
| `map/stages/*.py` | One script per stage, listed in `CHECKPOINT.md` in build order. |
| `map/tools/shots.py` | Takes the picture set in `map/shots` again, always from the same places. |
| `map/tools/plan.py` | Draws `map/plan.png`, the plan of the set, from the columns of the world. |
| `map/tools/walk.py` | Checks a walking route with ray casts at step, hip and head height. |
| `map/tools/holes.py` | Lists floor and wall blocks that a bit model has replaced by mistake. |
| `map/film/*_take.py` | Scripted takes: camera keys and actors. `take.py` turns them into the camera path, the recordings, the scene and the Minema recording; `skins.py` draws the actors' skins. |

To continue the work on a fresh machine:

```
python3 map/tools/game.py setup      # packages, launcher, Forge client, mods, MCP Bridge jar, save
python3 map/tools/game.py start --wait
python3 map/stages/<stage>.py [part ...]
python3 map/tools/game.py pull       # copies the save back to map/world before a commit
```
