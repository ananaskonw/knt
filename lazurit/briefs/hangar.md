# Zone: the hangar

The depot shed that camouflages the bunker entrance. Script: `lazurit/stages/hangar.py` (create it).

## Must hold

A large, decaying concrete and corrugated rusted iron industrial hangar, 20 x 30 blocks; broken skylight windows
in the roof letting dim light beams through; rusty metal trusses; an overhead crane hook hanging from chains;
stacked wooden pallets; empty rusted fuel drums; piles of rubble.

## Where

World blocks, +x east, +z south, ground top block y=63, feet level 64.

- Footprint: outer walls x=250 and x=269 (z=226..255), south gable wall z=255 (x=250..269). Inside: x=251..268,
  z=227..254. The floor slab (`minecraft:concrete:8` at y=63) is laid already.
- The back wall (z=225..226, x=250..269, y=63..71, concrete, two thick, with the blast door opening) is built and
  is NOT yours. Your north gable starts on top of it at y=72.
- NOT yours: the back zone inside, x=251..268, z=227..233, y=64..71 (shipping containers and the blast door,
  `blastdoor.py`). Above it, from y=72 up, the roof space is yours: trusses and the crane rails may pass over it.
- Yours: the two side walls and the south wall from the ground up, everything from y=72 up over the whole
  footprint (roof, gables, trusses), the inside for z=234..254 (floor blocks included), and the crane.
- Outside round the hangar is `yard.py`'s: stay within x=250..269, z=226..255, apart from the roof's eaves
  overhang (one block).
- The mound behind the hangar reaches y=70..71 against the back wall, so only the roof shows from the north.

## Direction

- Suggested section: eaves at y=71, ridge along z at about y=76. Side walls: a concrete plinth three blocks high
  (stained, crazed, a strip of faded paint), above it rusted corrugated iron in sheets (vertical ribs, sheets
  overlapping, several loose or missing so that light comes in), a band of high windows with broken panes. Steel
  columns inside every 5 blocks carrying the crane rail on brackets and the trusses.
- South gable: the main sliding doors in an opening 6 wide and 5 high at x=257..262: one leaf slid open, the other
  off its top rail and leaning; a wicket door; over the opening a faded board "СКЛАД № 4"; a lamp bracket with no
  lamp.
- Roof: corrugated sheets in rust tones that change sheet by sheet, purlins, two runs of skylights (wired glass in
  steel frames) with panes broken and holes where sheets are gone; under the holes the floor is wet, mossy and
  littered with glass and bits of sheet. Sky light must really enter: holes are real air. Beams of light: under
  two or three of the broken skylights a slanting shaft of very pale translucent material (try
  `minecraft:stained_glass:0`, `minecraft:glass` or `minecraft:ice` in a thin tapering prism; judge it in real
  light, keep it subtle, and drop it if it reads as a solid object).
- Trusses: riveted steel angles, a truss every 5 blocks, rust and bird droppings, one bottom chord bent. Hanging
  things: old lamp shades on rods, a chain hoist.
- Crane: a travelling bridge crane, its rails on brackets along both side walls just under the eaves, the bridge
  girder across the hall at about z=243, a trolley, and the hook block hanging on chains to about y=66, pulled a
  little to one side; a pendant control box on a cable.
- Floor, z=234..254: stacks of pallets (one stack collapsed), empty fuel drums in a group and one rolled away,
  heaps of rubble under the roof holes, a work bench with a vice, steel shelving with a few boxes, oil stains,
  tyre tracks from the door towards the back, dust. Posters and plates on the plinth: "НЕ КУРИТЬ", "ТЕХНИКА
  БЕЗОПАСНОСТИ", a fire point (red board with bucket, axe, hook). Leave the middle of the hall open from the door
  to the back zone: a lorry once drove through.
- No artificial light: daylight through door, holes and skylights only.
- Model in sections (walls per bay, roof in strips, interior groups) so each call stays fast. A chiseled block
  only stops light when completely full: the walls will leak daylight a little where sheets are thin, which suits
  a ruin.
