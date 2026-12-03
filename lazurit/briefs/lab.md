# Zone: the blue crystal containment and interrogation laboratory

Script: `lazurit/stages/lab.py` (create it).

## Must hold

16 x 16 blocks:

- Centrepiece: a heavy metal interrogation / experimentation chair bolted to the floor, covered in leather
  straps, surrounded by articulated metal arms holding neural sensors, needles, and thick cables connected to a
  monitoring terminal.
- Containment chambers: 4 reinforced glass cylinders (3 x 3 x 4 blocks) framed in dark iron. Two are intact and
  contain glowing, floating blue lapis lazuli crystal clusters suspended in energy beams; two are shattered from
  the inside with jagged glass on the floor and blue scorch marks.
- Side tables: microscopes, racks of tiny glass test tubes with blue liquid, syringes, surgical trays, and open
  metal briefcases.

## Where

World blocks, +x east, +z south; `lz.ROOMS["lab"]`: air x=263..278, y=39..43 (5 high), z=241..256; floor block
y=38 (`chisel:laboratory:7` tiles), ceiling slab y=44, concrete walls one thick.

- Door: in the west wall, x=262, y=39..41, z=247..249 (`lz.DOORS["lab"]`), 3 wide, from the corridor. The hole is
  yours (a heavy laboratory door, frame and leaf); nothing of yours may stick out into the corridor.

## Direction

- Seen from the door: the chair in the middle of the room, the four cylinders behind it along the east wall.
  Tables along the north and south walls, the monitoring terminal to one side of the chair.
- Cylinders: outer diameter 46 to 48 bits, 64 high: a dark iron plinth with pipe stubs and a cable trunk, a glass
  tube (a hollow cylinder of glass, 1 or 2 thick) held by four iron ribs and two hoops, a cap with an emitter and
  a duct into the ceiling. The two whole ones (choose two that are not symmetrical in the row, for example the
  first and second from the north): a thin beam of bright light on the axis (`led_w`, `led_lb`), and in it a
  cluster of crystal hanging free: lapis bits with facets, `led_b` and `led_lb` glare at the edges, small shards
  orbiting. Real light: hide a `minecraft:sea_lantern` block in the plinth and one in the cap of each (keep the
  model out of those blocks; light passes through blocks that are not completely full).
- The two burst ones: the tube gone but for a jagged ring at the plinth and teeth under the cap; ribs bent
  outwards; glass on the floor thrown away from the cylinder in a fan, densest near it; blue scorch marks on
  floor, ceiling and the wall behind (a radial stain of dark blue and black with a bleached centre); crystal
  splinters driven into the wall panels; the plinth's lamp dead.
- The chair: a heavy steel frame on a column bolted to a floor plate, padded seat and back in cracked brown
  leather, straps with buckles at wrists, ankles, chest and forehead (one cut), a head ring carrying a crown of
  sensor pins; four or five articulated arms on a ceiling boom or pedestals round it (joints, needles, a lamp, a
  sensor disc), each in a different pose; a floor drain; thick cables from the chair over the floor to the
  terminal: a console with an oscilloscope (a green trace in led bits), a strip-chart recorder with paper run out,
  a reel recorder, switches.
- Tables (steel with enamel tops, different lengths): two microscopes, racks of test tubes with blue liquid (some
  fallen and broken, a blue stain), syringes in a kidney dish, a surgical tray with instruments laid in a row and
  two out of place, two open metal cases lined with foam holding vials of crystal dust (one case on the floor,
  upset), a centrifuge, notebooks, a tape recorder with a microphone, rubber gloves. On the wall a light board
  with charts of brain waves, a safety shower, a sign "ОПАСНО".
- Walls: use `kitb.cladding`, with more damage on the east side behind the burst cylinders.
- Light: mostly the blue of the two live chambers; one ceiling strip alive near the door, the rest dead.
