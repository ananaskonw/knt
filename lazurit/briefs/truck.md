# Zone: the wrecked army truck

Script: `lazurit/stages/truck.py` (create it).

## Must hold

A wrecked, rusted Soviet military truck (ZIL-131 or Ural-375 style) with flat tyres and an open bonnet, wooden
crates scattered in the mud, rusted oil barrels.

## Where

World blocks, +x east, +z south, ground top block y=63, feet level 64.

- Your box: x=234..249, z=257..273, ground block included, any height. It is the yard west of the road, in front
  of the hangar (hangar door and concrete apron lie north-east at x>=250, z<=262; the road is x=256..263).
- The ground is earth, gravel and grass with normal plants (tall grass, ferns); remove plants where you build
  (fill air at y=64..65), keep some round the wreck.
- `import land`: `land.relay(x1, z1, x2, z2)` puts a box of ground back as the landscape made it (ground blocks
  and plants) and removes bit models lying on it: use it when your script builds again from nothing.

## Direction

- This is the hero prop of the surface: it must read at once as a Soviet 6x6 army lorry of the 1970s. Real size at
  16 bits to the metre: about 112 long, 40 wide, cab roof at 40, wheels 16 across (r=8) and 5 wide, three axles
  (one front, two close together at the back). A long bonnet in front of the cab with rounded wings and round
  headlamps set in them, a grille of vertical bars, a flat two-pane windscreen, a cab with doors, running boards, a
  spare wheel behind the cab, a wooden drop-side body with hoops for a canvas tilt.
- Parked askew west of the road, nose pointing north-east towards the hangar door, 15 to 25 degrees off the grid
  (rotate the whole truck group), sunk a few bits into the mud.
- Wrecked: tyres flat (bottoms squashed, one rim bare, one rear wheel gone and the hub resting on a log), the
  bonnet raised on its stay with the engine in view (block, air filter drum, radiator, a missing head, hoses), the
  driver's door open, one windscreen pane smashed and the other crazed, a headlamp hanging by its wire, the
  tailgate dropped, half the tilt hoops bent and a rag of olive canvas left on two of them, a side board broken.
  Paint: faded army green with rust coming through in patches that follow edges, seams and the lower panels, not
  an even speckle. A faded white unit number on the door ("23-17 ВЛ" style).
- Behind the dropped tailgate, crates slid off into the mud: wooden boxes with rope handles and stencilled
  numbers, different sizes, one split open with straw and dull metal canisters, one upside down, lids lying about.
  A hand truck.
- Three or four oil drums near the rear: rust red and a faded blue one, one on its side with a dark stain running
  from the bung, one dented.
- Mud: the wheels stand in ruts, two ruts lead in from the road side; a puddle in the lowest rut (a thin dark
  glass or ice film over mud reads as water, or real water blocks in a one-deep hollow). Grass grows up through
  the body and round the wheels.
- Build the truck as one group so that it can be turned; check it with `lz.preview` from several sides before
  placing it, and check the rotation in the world from above and from eye level.
