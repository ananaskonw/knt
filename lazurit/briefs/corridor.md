# Zone: the main corridor and the vestibule

Script: `lazurit/stages/corridor.py`. It exists as a small start (wall finish and seven strip lights); take it
over and extend it.

## Must hold

The main central corridor, 40 long, 5 wide, 4 high:

- Ceiling: exposed bundles of black rubber cables, rusted ventilation ducts with metal grates, thick iron water
  pipes with valves, and recessed fluorescent light strips (half of them broken or flickering).
- Walls: numbered sector markings, warning stripes (yellow and black), wall-mounted fire extinguishers,
  electrical breaker boxes with open doors, and deep claw and scorch marks from plasma weapons.
- Floor: cracked tiles, overturned metal carts, scattered clipboards, broken glass, dust piles, and tangled
  cables.

## Where

World blocks, +x east, +z south; feet level 39, floor block y=38 (polished andesite `minecraft:stone:6`), ceiling
slab y=43.

- Your air: x=257..261, y=39..42, z=226..271. z=226..231 is the vestibule under the stairwell's door; the corridor
  proper is z=232..271. The stairwell lies north: its doorway x=258..260, y=39..41, z=225 is yours (frame and
  door). The reactor hall's door is at the south end (x=258..260, z=272), not yours.
- Doorways in your long walls belong to the rooms (do not build in the holes): west wall x=256: guard room
  z=235..236, archive z=250..251, holding block z=262..263. East wall x=262: medical bay z=233..234, laboratory
  z=247..249, control room z=264..265.
- Your floor blocks and your ceiling slab are yours.

## Direction

- The story decides where things are: the specimens broke out of the holding block (door z=262..263, west) and
  went north; the guard fired plasma rifles at them between the archive door and the holding block; everybody
  else ran north to the stair. So: claw marks start at the holding block door and run north along the west wall
  and across the floor in groups of three or four parallel gouges, cut through panel, band and into the concrete;
  scorch marks (a black star with a pale burnt centre, blistered paint, a molten run below) are thick on walls,
  ceiling and floor between z=250 and z=262 and stop north of it; a barricade of two overturned carts and a steel
  cabinet at about z=246..249, pushed through at one side; things dropped by people running lie north of it,
  pointing north: clipboards with papers, a shoe, a gas mask, a torch, folders burst open.
- Vestibule: a pressure bulkhead between it and the corridor at z=231/232: a massive steel frame across the
  passage with a round-cornered opening and the heavy door swung flat against the wall, a wheel on it; a guard's
  desk or turnstile; the stairwell door with a plate "ВЫХОД".
- Sectors: big stencilled "СЕКТОР 1" to "СЕКТОР 4" on the walls (a new sector every 10 blocks from z=232), a
  yellow-black band across the floor and up both walls at each boundary, worn where feet crossed. Door plates
  beside or above each doorway: "КАРАУЛ", "АРХИВ", "БЛОК СОДЕРЖАНИЯ", "МЕДПУНКТ", "ЛАБОРАТОРИЯ 3", "ПУЛЬТ
  УПРАВЛЕНИЯ", and at the south end "РЕАКТОРНЫЙ ЗАЛ" with a radiation trefoil.
- Ceiling, in the top block of the air (y=42): along the east side a tray with bundles of black cables, some
  sagging out of it, one bundle cut and hanging; along the west side a rectangular duct of rusted sheet with
  grated openings, one section torn open from inside and hanging down near z=240; between them two iron pipes
  with flanges, valves with hand wheels, a branch turning off over each door, a leak with a stain and a
  stalactite of lime. Lights: keep or rearrange the seven strips; at most three alive; name the ones that flicker
  in `FLICKER`.
- Walls: three fire extinguishers on brackets (one gone from its bracket and lying on the floor further north), a
  fire point "ПК" with a hose reel, three breaker boxes with doors open (switches, fuses, a burnt one with soot
  above it, wires out: `SPARKS`), a wall telephone, a notice board with curled papers, an evacuation plan.
- Floor: make the andesite read as tiles and break them where it makes sense (under the barricade, where
  something heavy fell, along the claw marks): cracked, a corner gone, one tile lifted. Broken glass under the
  dead lights. Dust lies in drifts along the skirting and in the corners, trodden away down the middle. Cables
  that fell from the tray lie in loops.
- The corridor is 46 blocks long: do not repeat. Each sector should have its own event and its own state of light.
