# Zone: the false containers and the blast door

At the back of the hangar. Script: `lazurit/stages/blastdoor.py` (create it).

## Must hold

Hidden at the back of the warehouse behind false shipping containers, a massive, heavy steel blast door (4 x 4
blocks) with a giant locking wheel, half open and jammed, with scorch marks around the frame.

## Where

World blocks, +x east, +z south, hangar floor block y=63, feet level 64.

- Your box: x=251..268, z=227..233, y=64..71 (the back seven blocks of the hangar's inside, under the roof space),
  plus the door opening itself: x=258..261, y=64..67, z=225..226.
- The hangar's back wall is z=225..226 (concrete, two thick); its inner face is the plane between z=226 and z=227.
  The opening in it is 4 wide and 4 high. Inside the opening, at x=258..261, y=63, z=225, lie two steps down to a
  landing (bits, built by `core.py`): leave that block alone. Beyond is the stairwell (`well.py`).
- The hangar's side walls are x=250 and x=269; the rest of the hangar (z>=234, and everything from y=72 up) is
  `hangar.py`'s.
- The floor blocks under your box are yours to mark (drag marks, stains, soot) with `edit=True`.

## Direction

- A row of 20-foot containers stands along the back wall, door ends facing south into the hall. A container is
  about 98 bits long, 39 wide and 41 high: corrugated sides (ribs), corner castings, bottom rails, two door leaves
  with four locking bars and handles, a data plate, stencilled codes in white ("ГЛАВСНАБ", "ЦСКУ 204817", "МАКС.
  БРУТТО 20320 КГ"), each in its own colour (rust red, a faded blue, a dull green, a grey), rust in streaks from
  the roof edge and at the bottom rail, dents.
- The middle of the row, in front of the door (about x=257.5..262.5, two containers wide and two high, so 5 wide
  and a little over 5 high), is false: from the hall it shows four ordinary door ends, but it is one hollow shell:
  no partition, no floors, a welded frame of angle iron carrying sheet and plywood, seen plainly from inside. One
  lower door leaf stands ajar, wide enough to walk in; a rusted padlock, cut, on the floor.
- Left and right of it real containers, not symmetrical: for example two side by side and one on top to the west,
  one alone to the east with a second lying a little askew, a gap with pallets and a drum. Keep under y=72.
- The blast door: a steel collar set in the concrete round the opening, with a warning edge; the leaf 64 x 64 bits
  and about 12 thick, hung on three massive hinges on the west jamb, swung some 50 degrees open into the shell
  (rotate the leaf group about its hinge line) and jammed: a bent hinge, the leaf's corner dug into the floor with
  a gouge behind it. On its hall-side face a giant locking wheel (about 12 radius, five spokes, a hub), eight
  radial locking bolts running to the rim in guides, rivets, a gauge, the stencil "ГЕРМОДВЕРЬ № 1", grey-green
  paint flaking to rust. The inner face plain with stiffening ribs.
- Scorch marks: a fan of soot on the wall face round the opening and on the leaf's inner face and edge, densest at
  the top, with the paint blistered and a few bright molten scars, as from fire or energy weapons coming out of
  the opening. Draw it as thin layers on the wall face inside your box and on the leaf; no uniform speckle.
- In the passage (z=225..226): steel lining, a cable duct, a dead warning lamp over the door.
- Light: daylight from the hall only; it is dim back here. At most one dim red emergency lamp (a real
  `minecraft:redstone_torch` on the wall inside the shell).
- Check that a player can walk from the hall (z=234) through the ajar container door, across the shell and through
  the gap of the blast door into the passage: two blocks of headroom, a gap at least 12 bits wide. Test with ray
  casts off the cell grid, and say in your report how the way goes.
