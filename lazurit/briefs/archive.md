# Zone: the archive and records room

Script: `lazurit/stages/archive.py` (create it).

## Must hold

12 x 12 blocks:

- A maze of tall, rusted metal shelving units packed with thousands of micro-block cardboard boxes, colour-coded
  folders, and thick binders.
- Wooden reading tables in the centre with a green-shaded banker's lamp, a magnifying glass, scattered secret
  blueprints, and spilled ink.
- Cobwebs in the corners, fallen shelves blocking one aisle, and a locked iron safe in the wall.

## Where

World blocks, +x east, +z south; `lz.ROOMS["archive"]`: air x=244..255, y=39..42, z=243..254; floor block y=38
(polished andesite), ceiling slab y=43, concrete walls one thick.

- Door: in the east wall, x=256, y=39..41, z=250..251 (`lz.DOORS["archive"]`), from the corridor. The hole is
  yours (frame and leaf: a steel door with a wire-glass pane, ajar); nothing of yours may stick out into the
  corridor.

## Direction

- Shelving nearly to the ceiling (about 58 bits) of slotted steel angle with five or six shelf boards, rust on
  uprights and edges, as a maze: runs against the west, north and south walls and three or four free-standing
  double rows with aisles one block wide that turn, so that one cannot see across the room; a clearing of about
  5 x 4 blocks near the middle, towards the door, for the tables.
- The contents make the room. Bay by bay different: rows of cardboard archive boxes with paper labels (two sizes,
  some crushed, some with lids off), runs of binders with spines in dull colours (dark red, dark blue, army
  green, ochre, black) each with a white label and a ring hole, grouped by colour in blocks as an archive files
  them, folders lying flat in stacks tied with tape, ledgers, rolled drawings in tubes, a shelf of tape reels in
  cans; then a bay half empty where files were pulled in a hurry and a heap on the floor below it; a shelf board
  sagging; dust on everything (a thin pale layer on top surfaces).
- One free-standing row has toppled against the next and blocks that aisle: uprights buckled, boards slid out, an
  avalanche of boxes and binders on the floor, burst open, papers fanned out.
- Tables: two wooden reading tables pushed together, not square to the walls; on them a banker's lamp (brass foot
  and stem, a long green glass shade, a pull chain), a magnifying glass (ring, lens, turned handle), blueprints
  (dark blue sheets with fine white line drawings: a cross-section of a shaft, a circle with coils), one hanging
  over the edge, one on the floor with a boot print; an ink bottle on its side with a black pool that ran across
  a sheet and dripped off the edge to a stain on the floor; folders stamped in red, a tea glass in a holder, a
  pencil, a slide rule. Two chairs, one pulled out. A card index cabinet with small drawers, one pulled out and
  cards spilled. A library step.
- The safe: set into the west or north wall between shelf runs: a heavy iron door flush with the wall in a frame,
  a combination dial, a handle, hinges, a maker's plate; the paint round the edge scratched by a crowbar, which
  lies on the floor with a bent chisel. It is shut.
- Cobwebs: real `minecraft:web` blocks in the upper corners and between shelf tops and ceiling where no bits are,
  plus fine threads in bits (white, thin) across aisle corners.
- Walls behind the shelving: plain board-marked concrete (`conc_b`) with a painted band; no white panels here. A
  sign "АРХИВ", a fire bucket.
- Light: one ceiling strip alive over the tables (`kitb.ceiling_light`), the others dead; deep shadow in the
  aisles.
