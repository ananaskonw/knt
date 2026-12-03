# Zone: the stairwell and the freight lift shaft

Between the hangar and the bunker. Script: `lazurit/stages/well.py` (create it). Read `lazurit/stages/core.py` as
well: it built the structure.

## Must hold

A steep reinforced concrete staircase descending 25 blocks with rusted metal handrails, water leaks, moss on damp
walls and dim emergency red lights; next to the stairs a deep industrial freight lift shaft with a crashed, tilted
metal cage at the bottom, snapped steel cables hanging down, and sparking broken control panels.

## What stands

World blocks, +x east, +z south.

- The well: inside x=253..266, z=211..224, y=39..67; concrete walls, floor block y=38, slab y=68.
- In its middle the shaft. The cage outside is x=256..263, z=214..221: concrete corner posts, ring beams at y=46,
  54, 62 and 67, `minecraft:iron_bars` between them; inside x=257..262, z=215..220, pit floor block y=36 (two below
  the lobby). Gates are left open in the cage's south face at x=258..261: top y=63..65, bottom y=39..41.
- The stair goes once round the shaft, 3 wide: the top landing is the south side and the south-west corner (floor
  blocks y=62, feet 63; x=253..263, z=222..224), reached from the hangar through the blast door passage
  (x=258..261, z=225) by two steps; the west flight (x=253..255, z=221 down to 214) to the north-west landing
  (floor y=54); the north flight (z=211..213, x=256 to 263) to the north-east landing (floor y=46); the east flight
  (x=264..266, z=214 to 221) down to the floor (feet 39). Flights are bit models, 16 steps of 8 bits each, as
  slabs: under them the well is open to the floor. Keep flights, landings, posts and beams as they are (you may
  wear and stain their surfaces with `edit=True`, and replace bars where they are torn).
- At the bottom the south side (x=256..263, z=222..224) is the lift lobby, open 23 blocks up to the underside of
  the top landing. The doorway to the bunker (x=258..260, y=39..41, z=225) is `corridor.py`'s: leave it.
- Your box: the well's air, y=37..67, with the shaft. Your script must not clear the structure when it empties its
  air: remove only what you added (keep a list of your own real blocks), or rebuild core.py's parts after
  clearing: `core.cage()`, `core.landings()`, `core.flights()`.

## Direction

- Handrails: tube rails on stanchions along the outer wall of every flight and landing, rusted, one length torn
  loose and hanging; a railing where the top landing ends over the void (x=263/264, z=222..224) with one bar
  missing; at the top gate a folding lattice gate half drawn and a chain across.
- Water: this well leaks. Cracks in the walls with dark wet streaks below them that widen downwards, lime runs,
  moss and green slime where the streaks are (more of it lower down and on the north wall), drips of stalactite
  from the ring beams and the undersides of the flights, puddles on the landings and the lobby floor (a thin film
  of dark glass or ice), and the shaft pit flooded: real water blocks in the pit (y=37), the cage standing in it.
  List drip points in `DRIPS` (points in the air under a leak).
- Emergency lights: real `minecraft:redstone_torch` blocks as small red lamps, one at each landing and two down
  the tall void, each in a wire guard built in the blocks next to it; paint a faint red wash on the wall round
  each (thin patches of red terracotta fading out) so the red reads. Keep it dim: this place is nearly dark. One
  dead white bulkhead lamp per landing.
- The tall void over the lobby: pipes and a cable tray running straight down the south wall, brackets, one pipe
  broken off and dripping; a rung ladder; level marks stencilled on the wall ("ОТМ. -8.0", "-16.0", "-25.0").
- The shaft: guide rails of steel T-section on the east and west walls with brackets, head beams and two big
  sheaves at y=66..67, snapped steel cables hanging from them to different depths (thin dark lines through cell
  centres, frayed ends), one coiled on the wreck; the counterweight stuck two thirds of the way up. At the bottom
  the cage: an open steel frame platform about 5.5 x 5.5 and 3 high with mesh sides and a folding gate, crashed
  and tilted (about 10 degrees on two axes), one corner down in the pit water, the roof frame buckled, a floor
  plate sprung; what it carried thrown about: crates, a filing cabinet, a hand cart, papers. The posts at the
  bottom gate scraped and bent.
- Control panels: a call box at each gate (lobby side and top landing), cover hanging open, wires out: list a
  point in the air at each in `SPARKS`. A plate "ЛИФТ НЕ РАБОТАЕТ" at the top, "ВЫХОД" with an arrow up in the
  lobby.
- Under the flights on the west and north sides of the floor: what collects in such a place: fallen concrete from
  the ceiling, a broken stretcher, lockers on their side, a boot, dropped files.
- It is a tall space: take pictures looking down from the top landing, up from the lobby, and along each flight.
