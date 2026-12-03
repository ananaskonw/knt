# Zone: the reactor and power core hall

Script: `lazurit/stages/reactor.py` (create it).

## Must hold

18 x 18 blocks, 8 blocks high:

- A multi-level room with a lower pit and upper iron grating catwalks with railings.
- Centre: a massive vertical cylindrical energy reactor core (5 x 5 x 7 blocks) made of dark iron, copper coils,
  glass, and a blindingly bright blue lapis lazuli crystal matrix in the middle.
- Thick insulated pipes and glowing blue energy conduits running from the core into the walls and ceiling.
- A control podium on the catwalk with big red emergency shutoff levers, pressure gauges, and sparking fuse boxes.

## Where

World blocks, +x east, +z south; `lz.ROOMS["reactor"]`: air x=257..274, y=35..42, z=273..290; pit floor block y=34
(`minecraft:concrete:7`), ceiling slab y=43, concrete walls one thick.

- Door: in the north wall, x=258..260, y=39..41, z=272 (`lz.DOORS["reactor"]`), at the end of the corridor, whose
  feet level is 39. So the catwalk level is feet 39 (its deck is the top of block row y=38) and the pit floor is 4
  below, feet 35. The door hole is yours (a heavy shielded door, frame and leaf, standing open); nothing of yours
  may stick out into the corridor.
- The control room's window is in the same north wall: x=264..273, y=40..42, z=272. Those blocks are NOT yours
  (`control.py` glazes them). Keep the view from that window to the core free: decks and railings in front of it
  are fine, nothing taller than a railing.

## Direction

- Catwalk: a deck of iron grating one can see through (a lattice material: `brick` with `"none"` as the brick and
  dark iron as the mortar, plus the bearers under it) along the north wall from the door, down the east and west
  sides, with a bridge or a ring close round the core; brackets and columns that carry it; tube railings with a
  kick plate, one stretch broken and hanging into the pit. A steel stair down to the pit (the `stairs` shape, so
  that it can be climbed) and a caged ladder somewhere else. The deck must be walkable: check it with ray casts
  off the cell grid.
- Core in the middle (centre x=266.0, z=282.0), 80 bits across, standing on the pit floor and 7 blocks tall, a
  true cylinder in stages: a ribbed dark iron base on a concrete plinth with bolted flanges; a belt of copper
  coils (torus rings, some green with age); the middle a glass barrel in an iron cage of ribs and hoops through
  which the crystal matrix is seen: a lattice of lapis and blue crystal round a column of light; a second coil
  belt; a domed head from which conduits go up into the ceiling. The matrix must be blindingly bright in real
  light: a column of real `minecraft:sea_lantern` blocks inside it (keep the model out of those blocks; light
  passes through blocks that are not completely full), wrapped in `led_w`, `led_lb`, `led_b` and glass. The hall
  is the one bright place underground; the light should reach the control room's window.
- Blue energy conduits: glass tubes with a bright core (`led_b`, `led_lb`) from the core's head and waist to the
  ceiling and into the east and west walls, on saddles; one cracked, with the glow leaking and a scorch round it.
  Thick insulated pipes (r 4 to 6, pale lagging with bands, patches fallen off showing rusty steel) from the base
  into the walls at pit level, with valves, pumps on plinths, a puddle of coolant.
- Control podium on the catwalk at the north side between the door and the window end (or on the west side): a
  raised desk with two or three big levers with red handles in gates (one pulled down), a row of round pressure
  gauges (needles in the red), annunciator lamps, a plate "АВАРИЙНЫЙ СТОП"; beside it fuse boxes with doors open
  and wires out (points for `SPARKS`). A radiation trefoil and "ОСТОРОЖНО" on the wall.
- Pit: cable trenches with lifted covers, a fallen grating panel, tools left, a drum, a trolley with a spare
  coil, a wet floor round a drain. Walls: board-marked concrete with pilasters, pipe runs, a large painted number.
  Ceiling: a crane rail or lifting beam over the core.
- A few red beacon lamps (real redstone torches) low in the pit. No white room lights: the core lights
  everything.
