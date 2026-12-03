# Checkpoint: Object "Lazurit"

Hand-over notes for whoever builds on. Read all of it before touching the world, and update it with every
checkpoint commit. The older map in `map/` (Deep Winter) is a different world; its notes in `map/CHECKPOINT.md`
hold more experience with the same tools.

## The brief

An abandoned Soviet secret military research complex of the 1980s under a forest industrial zone, built with
Chisel blocks and Chisels and Bits (16 bits to a block) in great detail, and so that it reads as built by hand.

- Surface, 60 x 60 inside a fence: spruce and pine forest all round, tall grass, ferns, moss, fallen logs, puddles
  on a cracked asphalt road with weeds; rusted chain-link fence with angled barbed wire, broken sections, fallen
  posts; a wooden watchtower in a corner with a rusted searchlight, a broken ladder, sandbags; a brick checkpoint
  booth with a bent barrier, shattered windows, a dusty desk with a rotary phone, a fallen chair, faded warning
  signs; a wrecked rusted army truck (ZIL / Ural) with flat tyres and open bonnet, crates scattered in the mud;
  rusted oil barrels, concrete road blocks, dead trees, a crooked flickering street lamp.
- The hangar (20 x 30), concrete and rusted corrugated iron: broken skylights with beams of light, rusty trusses,
  a crane hook on chains, stacked pallets, empty fuel drums, rubble. At the back, behind false shipping
  containers, a 4 x 4 steel blast door with a giant locking wheel, half open and jammed, scorched round the frame.
- Behind it a steep concrete stair 25 blocks down with rusted handrails, leaks, moss, dim red emergency lights, and
  beside it a freight lift shaft with the crashed, tilted cage at the bottom, snapped cables, sparking panels.
- The bunker: cold brutalist, smooth grey concrete, white quartz wall panels, cyan terracotta accents, dark iron
  trim, polished andesite floors, rusted copper pipes, cracked stone bricks, battle damage. A corridor 40 long, 5 wide,
  4 high, and seven rooms off it (see "Zones" for what each must hold).

## The story (so that the details agree with each other)

Military unit 03017, cover name "СКЛАД № 4" (supply depot 4). Below it Object "ЛАЗУРИТ" studied a blue crystal
that gives off energy and acts on nerve tissue; things that had been exposed to it were kept in the holding
block. In October 1987 the specimens broke out of cell 2. The guard fought them in the corridor with experimental
plasma rifles, between the holding block and the archive; the staff fled north to the stair. The freight lift,
overloaded, fell. The blast door jammed half open. Nobody came back; it has stood for some thirty-five years.
The reactor never shut down: the blue light in its hall is the only strong light underground.
So: claw marks run from the holding block north along the corridor; scorch marks are thickest at z=250..262;
things were dropped by people running north; calendars and logs stop in ОКТЯБРЬ 1987.

Lettering is Russian stencil (`lz.text`, `kitb.sign`): СТОЙ! ЗАПРЕТНАЯ ЗОНА, ПРЕДЪЯВИ ПРОПУСК, НЕ КУРИТЬ,
НЕ ВЛЕЗАЙ - УБЬЕТ (on switchgear), ОСТОРОЖНО, ВЫХОД, ПК (fire point), СЕКТОР 1..4, ПУЛЬТ УПРАВЛЕНИЯ (control room),
ЛАБОРАТОРИЯ 3, БЛОК СОДЕРЖАНИЯ (holding block), РЕАКТОРНЫЙ ЗАЛ, АРХИВ, МЕДПУНКТ, КАРАУЛЬНОЕ ПОМЕЩЕНИЕ (guard room),
ОРУЖЕЙНАЯ (armoury), ЛИФТ НЕ РАБОТАЕТ. Keep words short; a letter is 3 to 6 bits wide and 5 high.

## Environment

- Minecraft 1.12.2, Forge, run headless by `python3 lazurit/game.py` (`setup`, `start --wait`, `stop`, `status`,
  `pull`, `push`); MCP Bridge answers on `http://127.0.0.1:25580/mcp`. The save is `~/mc/saves/lazurit`,
  `game.py pull` mirrors it to `lazurit/world` (only region `r.0.0.mca` is kept: the whole site lies in it).
  The world needs Chisels and Bits 14.33, Chisel 1.0.2.45 and CTM 1.0.2.31 in the player's game.
- `lazurit/watch.py` (started detached) restarts the game when it dies or grows past 5.9 GB; `lz.call` waits and
  sends the call again. The game autosaves every 45 s, so a crash can lose the last minute: every stage script
  must be able to build its zone again from nothing.
- Shell scripts, heredocs and `python3 -` from standard input are blocked here. Write Python files, run
  `python3 file.py` or `python3 -c "..."`.
- Tool output above about 2000 tokens is summarised: print little, read files in ranges of 60 lines.
- `/tmp/lz/detail_help.txt` is the reference of `detail_build` (shapes, materials, transforms). Read it once.
- The player hangs at `lz.HOME` (260.5, 80, 250.5); every chunk of the site is loaded from there, which the game
  needs to work out light. Do not move the player (`lz.stand()` with no arguments is fine), do not change time,
  weather, game rules or client settings while others build.

## World

Superflat, biome swampland (olive grass, murky water), ground top block y=63, feet level `G` = 64. The bunker's
feet level `U` = 39. +x east, +z south. Constants live in `lazurit/stages/lz.py`.

| Place | Where |
|---|---|
| Landscape and forest | x, z = 112..400; rim of hills beyond 105 blocks from the centre (256, 256) |
| Fence line | x = 226 and 285, z = 226 and 285 |
| Gate | in the south fence, x=256..263; road centre line x = 260.0 |
| Road | from the hangar apron south through the gate, then winding south-west (`lz.ROAD`, 8 wide) |
| Apron | concrete slabs x=250..269, z=256..262 |
| Hangar | outer walls x=250..269, z=226..255; inside x=251..268, z=227..254; floor block y=63 |
| Hangar back wall | z=225..226, two thick, y=63..71; wing walls x=244..249 and x=270..275 at z=226 |
| Blast door opening | x=258..261, y=64..67, z=225..226; two steps down inside it to the top landing |
| Mound | the wooded hillock north of the hangar, over the stair core, top y=70..71 |
| Stairwell | inside x=253..266, z=211..224, y=39..67; slab y=68 |
| Lift shaft | cage outside x=256..263, z=214..221 (posts, ring beams, iron bars); inside x=257..262, z=215..220; pit floor y=36; gates on the south face at the top (y=63..65) and at the bottom (y=39..41), x=258..261 |
| Stair | top landing: south side and SW corner, feet y=63; west flight down to the NW landing (feet 55); north flight to the NE landing (47); east flight to the floor (39). Each flight is 16 steps of 8 bits. Under the flights the well is open to the floor |
| Vestibule and corridor | x=257..261, y=39..42, z=226..271 (the corridor proper is z=232..271) |
| Barracks and armoury | x=244..255, z=228..241; door in the corridor's west wall (x=256) at z=235..236 |
| Archive | x=244..255, z=243..254; door x=256, z=250..251 |
| Holding cells | x=244..255, z=256..271; door x=256, z=262..263 |
| Medical bay | x=263..272, z=228..239; door in the east wall (x=262) at z=233..234 |
| Crystal laboratory | x=263..278, z=241..256, 5 high (y=39..43); door x=262, z=247..249 |
| Control room | x=263..276, z=258..271; door x=262, z=264..265; window to the reactor hall in its south wall, x=264..273, y=40..42, z=272 |
| Reactor hall | x=257..274, z=273..290, y=35..42 (8 high: catwalk level = corridor level 39, pit floor feet 35); door in its north wall at x=258..260, z=272 |

Rooms are given as the air inside; walls, floor and ceiling are one block of concrete round it (floor block at
y1-1, ceiling at y2+1). Doors are 3 high. `lz.ROOMS`, `lz.DOORS`, `lz.WINDOW` hold the boxes.

## Stages

Order from an empty world: `land.py` (terrain, yard, forest, flora, road), `shell.py`, `core.py`, then the zones in
any order. `land.py terrain`, `yard` and `shell.py` flatten what the zones built, so the zones follow them.

| Script | State | Notes |
|---|---|---|
| `lz.py` | library | Layout, game calls that survive a restart, `detail`, `preview`, `sheet`, materials `M`, stencil font (Latin and Cyrillic). |
| `kitb.py` | library | House style of the bunker: `cladding`, `ceiling_light`, `door_frame`, `door_leaf`, `pipe`, `valve`, `sign`, `stripes`, `mount` / `room_walls` for the four walls. |
| `land.py` | built | Relief, mound, 3300 trees, 29000 plants, road bed. Normal blocks. `land.relay(x1, z1, x2, z2)` puts a box of ground and its plants back for a zone that builds again. |
| `shell.py` | built | The rooms as concrete boxes, doorways, the window opening. |
| `core.py` | built | Stairwell, flights (bits), landings, shaft cage, hangar back wall, sill steps, hangar floor slab. |
| `fx.py` | built, run last | Flicker, sparks and drips from the lists `FLICKER`, `SPARKS`, `DRIPS` in the zone scripts: command blocks and forty marker armour stands in a hidden room under the corridor (x=254..265, y=18..22, z=246..253). `fx.py off` removes them. |
| `corridor.py` | started | Wall finish and seven strip lights only. |
| `fence.py`, `gate.py`, `yard.py` | started | Partial scripts of builders that were cut off; nothing of theirs stands in the world. |

## Zones

Each zone is one script in `lazurit/stages`, owned by one builder, and has a full brief in `lazurit/briefs`
(what it must hold, where, how it should look). `lazurit/BUILDERS.md` is the common instruction for a builder.
A zone is a box; build only inside yours.

| Script | Box (blocks) | Must hold |
|---|---|---|
| `fence.py` | the fence line, one block either side; watchtower box x=228..236, z=275..283. Not the gate span x=255..264 at z=285, not the hangar's wing walls | Rusted chain-link fence, angled barbed wire on top, several broken sections, fallen posts, faded warning signs; the wooden watchtower in the SW corner with rusted searchlight, broken ladder, sandbags |
| `gate.py` | x=250..272, z=276..300, ground included | Gate posts and leaves; brick checkpoint booth (east of the road, about x=265..270, z=277..283) with shattered windows, dusty desk, rotary phone, fallen chair, faded warning signs; the bent barrier across the road; concrete road blocks outside; the crooked street lamp (its light flickers: see "Effects") |
| `truck.py` | x=234..249, z=257..273, ground included | The wrecked army truck (ZIL-131 / Ural-375: cab, bonnet open, flat tyres, wooden or canvas body, rust), crates scattered in the mud behind it, barrels, ruts, a puddle |
| `yard.py` | the rest inside the fence (x=227..284, z=227..284) outside the hangar and the three boxes above; and the road outside from z=301 to z=340 | Cracks, patches, weeds and puddles on the asphalt and the apron, rusted oil barrels, dead trees, fallen logs, moss, rubble and scrap, overgrowth. Normal plants are already there (`land.py flora`) |
| `hangar.py` | hangar walls x=250 and x=269, south wall z=255, everything from y=72 up over the whole footprint, and the inside for z=234..254. Not the back zone (x=251..268, z=227..233, y=64..71), not the back wall below y=72 | The shed: concrete plinth, rusted corrugated iron above, sliding doors in the south gable (one off its rail), roof with broken skylights and beams of light, rusty trusses, the travelling crane with its hook on chains, pallets, empty fuel drums, rubble, dust. Suggested: eaves y=71, ridge y=76 along z |
| `blastdoor.py` | x=251..268, z=227..233, y=64..71; the door opening x=258..261, y=64..67, z=225..226 | A row of shipping containers along the back wall; the middle stack (two wide, two high, door ends south) is false: a hollow shell on a welded frame that hides the blast door. The door: 4 x 4, thick steel, giant locking wheel, radial bolts, hinged, swung half open into the shell and jammed; scorch marks round the frame |
| `well.py` | the stairwell x=253..266, z=211..224, y=37..67 with the shaft. The structure of `core.py` stays (flights, landings, posts); bars may be replaced where they are torn | Rusted handrails on flights and landings, leaks and wet streaks, moss, puddles on the floor, dim red emergency lights, pipes and cables down the tall void over the lobby; in the shaft the crashed cage, tilted, at the bottom, snapped cables hanging from the head beams, guide rails, sparking control panels at the gates |
| `corridor.py` | x=257..261, z=226..271, y=39..42, its ceiling slab, the well door opening (z=225). Not the other doorways | Ceiling: bundles of black cables, rusted ducts with grates, iron water pipes with valves, strip lights (half dead or flickering). Walls: sector numbers, yellow-black warning stripes, fire extinguishers, breaker boxes with open doors, deep claw and scorch marks. Floor: cracked tiles, overturned carts, clipboards, broken glass, dust, tangled cables. Door labels on the corridor side |
| `control.py` | the control room, its doorway, the window opening | Curved command desk of dark iron and white quartz; on it boxy CRT monitors with green and blue screens, keyboards, dozens of red, green and amber buttons, toggle switches, microphones, coffee mugs. Back (north) wall: mainframe racks floor to ceiling with indicator lights and tape reels, bundles of coloured wires across the floor. The glass window over the reactor hall |
| `lab.py` | the laboratory, its doorway | Centre: heavy metal chair bolted to the floor with leather straps, articulated arms holding neural sensors and needles, thick cables to a monitoring terminal. Four glass cylinders 3 x 3 x 4 framed in dark iron: two whole, each with a glowing floating cluster of blue crystal in a beam; two burst from inside, glass on the floor, blue scorch marks. Side tables: microscopes, racks of test tubes with blue liquid, syringes, surgical trays, open metal cases |
| `cells.py` | the holding block, its doorway | Three heavy cells in a row with thick bars, armoured doors and feeding slots. One door torn off its hinges and bent outwards; inside scratched concrete, broken chains, a shattered trough, dark stains. Outside the cells heavy emitters on tripods (cylinders with copper coils and dishes) aimed at the doors |
| `reactor.py` | the reactor hall, its doorway. Not the window blocks | Two levels: the pit and iron grating catwalks with railings. In the middle the core, 5 x 5 x 7, dark iron, copper coils, glass, a blindingly bright blue crystal matrix. Thick insulated pipes and glowing blue conduits from the core into walls and ceiling. A control podium on the catwalk: big red emergency levers, pressure gauges, sparking fuse boxes |
| `archive.py` | the archive, its doorway | A maze of tall rusted steel shelving packed with cardboard boxes, colour-coded folders, thick binders. Wooden reading tables in the middle: green-shaded banker's lamp, magnifying glass, scattered secret blueprints, spilled ink. Cobwebs in the corners, fallen shelves blocking one aisle, a locked iron safe in the wall |
| `medbay.py` | the medical bay, its doorway | White quartz and light grey tiled walls, dirty and cracked. Three rusty hospital beds with stained mattresses, curtains on rails, drip stands, an X-ray light box on the wall. Cabinets with shattered glass doors, spilled pill bottles, bandages, an operating table under a large broken surgical lamp |
| `barracks.py` | the barracks, its doorway | Bunk beds with messy blankets, steel lockers (some forced, clothes spilling out), a small table with playing cards and empty tins. The armoury cage: racks, mostly empty, a few plasma rifles and shotguns left, open ammunition crates, tactical vests on stands, a gun-cleaning bench |

Rules that keep fourteen builders out of each other's way:

- A room's doorway (the hole in the wall) belongs to the room: frame and leaf stand in the hole and inside the room,
  never out into the corridor. The corridor owns its own two long walls' faces and puts the door labels there.
- Nobody rebuilds a wall block that is shared with another zone. Finish goes on the air side, as `kitb.cladding`
  does. Your own floor and ceiling blocks are yours (tiles, lights, holes).
- A script run without arguments rebuilds its whole zone: it empties its own air first (`lz.clear`) and lays back
  the shell blocks it changed. Parts can be run alone by name.
- Do not run git, do not stop or start the game, do not edit `lz.py`, `kitb.py` or another zone's script. Need a
  helper? Put it in your own script.

## How to build a zone

```python
from lz import *                       # ROOMS, DOORS, M, detail, preview, sheet, clear, fill, setblocks, text, box, cyl, ...
from kitb import *
R = ROOMS["medbay"]
ops = room_walls(R, {w: cladding(wall_len(R, w), 64, "medbay" + w, gaps=gaps(R, w, DOORS.values())) for w in "nsew"})
ops += [...]                           # everything else, in bits from the room's min corner
detail(R[:3], ops, clip=bits(R), name="medbay")
sheet("medbay", [((x, y, z), (x, y, z), fov), ...], nv=True)    # then look at /tmp/lz/medbay.jpg with the Read tool
```

- Build a prop as a function that returns ops round its own origin; look at it alone with
  `preview(ops, "name")` (no game window needed, files `/tmp/lz/pv_name_N.png`), then place it with
  `group(ops, move=[...], rotate=[0, angle, 0])`.
- Put a whole room into ONE `detail` call, or add later with `edit=True`. A model replaces every block it touches:
  a second model without `edit` wipes the cladding in each block it shares with the first.
- Always give `clip`. A shape that dips into the floor or leans into a wall turns that block into a block holding
  only those bits: a hole in the room. `bits(room)` is the room's own air.
- Real blocks (lanterns, end rods, redstone torches, iron bars, ladders, plants) cannot share a block with bits.
  Keep the model out of their blocks and set them afterwards with `setblocks`.
- Chiseled blocks give no light, whatever they hold, and stop light only when completely full. Light comes from
  real blocks: `minecraft:sea_lantern` 15, `minecraft:glowstone` 15, `minecraft:end_rod` 14, `minecraft:redstone_torch`
  7 (a small red lamp by itself: the emergency light). Hide them in the ceiling slab, in a wall, inside a housing.
  The bunker is dim: a room has two to five working lights and dark corners. Judge with `nv=True`, then check the
  real light with `nv=False`. `call("inspect_pos", {"pos": [x, y, z]})` gives `block_light`.
- `led_*` materials (chisel:antiblock) are full bright: they look lit in the dark and light nothing. Use them for
  indicator lamps, screens, the glare of crystals. Like glass and sea lanterns they have a dark line along the
  block edges, which shows on anything larger than a block.
- A sprite, a thin box or lettering only appears where it covers the centre of a cell: whole coordinates, depth 1.
  A line or path thinner than r=0.75 must run through cell centres (x.5).
- `rotate: [rx, ry, rz]` turns a group about its own origin, then `move` places it. `[0, 90, 0]` turns +x to +z;
  `[90, 0, 0]` lays what stood up (+y) down towards +z, `[-90, 0, 0]` towards -z; `[0, 0, 90]` turns +x up to +y.
  To lay a thing flat without sinking it use -90 about x or +90 about z, and check the bounds in a dry run.
- `brick` with `"none"` as the brick and a metal as the mortar is a lattice one sees through (mesh, grilles).
  `{"mix": [...], "scale": 3, "smooth": 3}` gives patches; scale 1 is speckle and is slow.
- `expr` takes any formula of x, y, z with `noise(a, b)`: heaps of rubble, dust drifts, puddles with ragged edges.
- A ray cast exactly along a cell boundary can miss a bit model; test walkability with off-grid coordinates.
- Sizes in bits: door 32 x 48, table top at 12, chair seat at 7, bed 32 x 13 with the mattress top at 8, a man 29
  tall, monitor 8 x 7 x 7, keyboard 7 x 1 x 3, mug 2, barrel r 5 h 14, crate 12 to 16, locker 10 x 30 x 8,
  pipe r 1.5 to 3, cable r 0.5 to 1.

## Making it look built by hand

- Nothing is scattered evenly. Things lie where somebody worked, dropped them or kicked them: by doors, under
  shelves, in corners, along the way out. Leave floor empty between the groups.
- Every group of things has a cause, and it can be told from the picture: the chair fell backwards from this desk,
  the cart was pushed across this door, water ran down from that joint.
- No two of a kind alike: one locker ajar, one dented, one with a strip of tape; monitors of two sizes; stacks of
  different heights. Never an array of identical copies without touching some of them afterwards.
- Loose things stand a few degrees off the grid (`rotate` 3 to 15); built-in things are true.
- Few materials per room, four to six that carry it, and one accent used sparingly.
- Wear follows use and gravity: rust runs down from fixings, dirt gathers along skirtings and in corners, paint
  is rubbed off at handles, stains spread under pipe joints. No uniform noise over a whole surface.
- Layers: wall, conduit, bracket, device, label. A wall with only one layer looks generated.
- Soviet 1980s things: rotary telephones, green enamel lamps, tea glasses in holders, enamel mugs, wall newspapers
  and safety posters, red fire points with bucket, axe and hook, portraits and slogans in frames, tear-off
  calendars, reel tape drives, toggle switches, bakelite.

## Effects

Sparks and flicker are made at the end by one script from lists in the zone scripts: give your script
`FLICKER = [(x, y, z), ...]` (sea lanterns that should flicker) and `SPARKS = [(x, y, z), ...]` (points in the air
where sparks jump: broken panels, fuse boxes, torn cables). Build those lanterns as ordinary sea lanterns.

## Texture notes

Whole blocks or bits. Chisel families (meta 0..15): `chisel:factory` 0 rusty dots, 1 rust, 3 blue-grey riveted
plate, 4 dark wire frame, 5 dark grate, 6 yellow-black hazard, 7 orange-white hazard, 8 circuit, 9 column, 12 pale
metal, 13 grey slotted plate, 14 dark rust plates. `chisel:technical` 0 scaffold, 1 caution, 3 large pipes, 4 fan,
5 small pipes, 7 vent, 8 glowing vent, 11 cables, 12 rusty bolted plates, 13 grate, 15 rusty grate.
`chisel:technicalnew` 0 weathered green panels, 1 weathered orange panels, 3 megacell, 4 exhaust plating, 5 makeshift
panels, 8.. white piping. `chisel:laboratory` 0 wall panel, 1 dotted panel, 2 white, 4 wall vents, 5 large tile,
6 small tile, 7 floor tile, 8 checker, 9 clear screen, 10 fuzzy screen, 11/12 dark studded steel, 13/14 arrows,
15 control panel. `chisel:tyrian` dark plates, 15 bright steel. Metal blocks `chisel:blocksteel`, `blockiron`,
`blockcopper`, `blocklead`, `blockbronze`, `blocktin`, `blockaluminum`: 0 caution stripes, 1 ribbed like a shipping
container, 2 plain, 3 to 5 machine faces, 6.. scaffold frames. `chisel:iron` 3 bricks, 4 plates, 5 rivets, 6/7
fine mesh, 8/9 crates, 13 vents. `chisel:concrete_<colour>` 0 crazed, 7 plain, 15 board lines. `chisel:bookshelf_*`
0 coloured books, 3 red tomes, 4 papers, 7 files, 9..15 grey boxes on shelves. `chisel:planks-*` 12..15 crates.
`chisel:lapis` 0 raw chunks, 1 smooth shiny, 3 gold framed, 8.. blue masonry. `chisel:antiblock` 0 black, 1 red,
2 green, 4 blue, 6 cyan, 10 lime, 11 yellow, 12 light blue, 14 orange, 15 white, all full bright.
`chisel:glass` 12/13 bar grids. `chisel:waterstone` stone over bright water. `tools/catalog.py` photographs any
family (`CATALOG_AT=290,120,300`).

## Still open

See the stage table; everything marked other than "built".
