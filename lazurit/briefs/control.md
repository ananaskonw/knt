# Zone: the main control and monitoring room

Script: `lazurit/stages/control.py` (create it).

## Must hold

14 x 14 blocks:

- A large curved central command desk made of dark iron and white quartz.
- Micro-block details on the desk: retro boxy CRT monitors with green and blue code screens, mechanical
  keyboards, dozens of tiny glowing red, green and amber buttons, toggle switches, microphones, and coffee mugs.
- Back wall: floor-to-ceiling mainframe server racks with blinking indicator lights, tape reels, and thick bundles
  of colourful wires snaking across the floor.
- A large glass observation window overlooking the reactor room.

## Where

World blocks, +x east, +z south; `lz.ROOMS["control"]`: air x=263..276, y=39..42, z=258..271; floor block y=38
(polished andesite), ceiling slab y=43, concrete walls one block thick.

- Door: in the west wall, x=262, y=39..41, z=264..265 (`lz.DOORS["control"]`), from the corridor. The hole is
  yours (frame, leaf); nothing of yours may stick out into the corridor.
- Window: the opening in the south wall, x=264..273, y=40..42, z=272 (`lz.WINDOW`), is yours: glaze it. South of
  it lies the reactor hall (`reactor.py`), 8 high, whose glowing blue core stands about 10 blocks south of the
  glass; its light should fall in through your window, so glaze with glass bits or real glass blocks, not with
  anything opaque.
- The north wall is the back wall for the mainframes. The laboratory lies behind it.

## Direction

- The desk faces the window: an arc open to the north, centred about x=269.5, z=266, some 9 blocks across, in
  three sections with a gap to walk through. A body of dark iron with kick space and cable ducts, a top of white
  quartz 12 bits up, and behind the top a raked console in the same arc carrying the instruments. Make the curve
  true (cylinder or torus arcs), not a staircase of boxes.
- On it, placed as people use things, not in a row: five or six CRT terminals of two sizes (beige and grey cases
  with vents, a curved dark screen with lines of green or blue characters in led bits, one dead, one with a
  cracked screen), keyboards with rows of keys, groups of round buttons in red, green and amber (`led_r`,
  `led_g`, `led_o`, `led_y`) with engraved plates above them, a bank of toggle switches, round gauges, two
  goose-neck microphones, mugs (white enamel, one tipped over with a dry brown stain running to the edge), a tea
  glass in a holder, an ashtray, a log book and pencils, a red telephone under a clear cover. Three swivel chairs,
  one fallen, one pushed back.
- Mainframes along the north wall, floor to ceiling, as a row of cabinets that differ: tape drives with two reels
  behind glass doors (one door open, tape spilled on the floor), a processor frame with rows of indicator lamps
  (some lit: led bits), a card reader, a printer with a concertina of paper run out onto the floor, a cabinet
  with its side off showing boards and wire looms. From them bundles of coloured wires (red, yellow, blue, green,
  white) run over the floor to the desk in curves, in places under lifted floor plates.
- Under the window a sill console with gauges; on the east wall a mimic panel of the plant (a diagram in lines
  with lamps at the nodes, a few lit red), a wall clock stopped at 03:17, a board with keys; a red rotating beacon
  on the ceiling (dead). A coat on a hook, a newspaper.
- Window: steel mullions every two blocks, a sill, one pane crazed from an impact.
- Light: the blue of the reactor through the glass, the glow of the screens, at most two real lights (one strip
  in the ceiling alive over the mainframes, see `kitb.ceiling_light`). The rest dead.
