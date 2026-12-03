# Zone: the medical bay

Script: `lazurit/stages/medbay.py` (create it).

## Must hold

10 x 12 blocks:

- White quartz and light grey tiled walls, dirty and cracked.
- 3 rusty hospital beds with stained mattresses, privacy curtains on metal rails, IV drip stands, and an old
  X-ray lightbox on the wall.
- Cabinets with shattered glass doors, spilled pill bottles, bandages, and an operating table under a large
  broken surgical lamp.

## Where

World blocks, +x east, +z south; `lz.ROOMS["medbay"]`: air x=263..272, y=39..42, z=228..239; floor block y=38
(`chisel:laboratory:6` small white tiles), ceiling slab y=43, concrete walls one thick.

- Door: in the west wall, x=262, y=39..41, z=233..234 (`lz.DOORS["medbay"]`), from the corridor. The hole is yours
  (a white double door with round panes, one leaf off its hinge); nothing of yours may stick out into the
  corridor.

## Direction

- Walls: tiled to door height in small light grey and white tiles with dark joints (the `brick` material with a
  small size), quartz panels above; tiles fallen in patches showing the concrete, cracks running from corners,
  brown water marks under the ceiling, a green tide line near the floor. Build your own wall finish in the wall
  frame of `kitb` (`mount`, `room_walls`), in the same layering as `kitb.cladding`.
- Ward end (the north half): three iron beds with tube frames and bar ends, flaking white enamel and rust,
  standing heads to the east wall but not parallel to the bit: one pushed askew, one with its mattress half off.
  Mattresses of striped ticking, yellowed, with brown stains that have a shape (a body, a pool by the pillow), a
  grey blanket thrown back, a pillow on the floor. Between them curtains on ceiling rails with rings: pale green
  cloth in folds, one drawn shut, one torn down at one end, one pushed open. A drip stand by each bed (a thin
  pole on a tripod foot with a glass bottle hanging and a tube), one fallen. Bedside lockers, an enamel chamber
  pot, slippers.
- Treatment end (the south half): an operating table (a steel column, a padded top in three hinged parts, arm
  boards, straps) under a large surgical lamp on a ceiling arm: a dish with seven lamp heads, hanging tilted,
  glass broken, one cable out. An instrument trolley beside it with a tray upset, instruments on the floor; an
  anaesthesia machine with cylinders; a kick bucket; dark dried stains on the tiles by the table and a trail of
  drops to the door.
- Along the walls: two glass-fronted medicine cabinets (steel frames, the glass broken to shards in the corners,
  glass below), shelves with brown bottles and jars, some fallen; pill bottles spilled over the floor with their
  small white tablets; rolls of bandage, one unrolled across the floor; cotton wool; a sterilizer drum; a sink
  with a cracked mirror; a desk with a patients' ledger and a lamp; an X-ray light box on the wall, its white
  panel still glowing (`led_w`) with two dark films on it showing a chest and a hand; a weighing scale with a
  height rod; a screen; a wheelchair or a stretcher on wheels by the door; a red cross plate, a poster about hand
  washing, a wall clock.
- Light: the light box, one ceiling strip alive at the treatment end (`kitb.ceiling_light`), the rest dead.
