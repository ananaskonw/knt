# Zone: the gate, the checkpoint and the approach

Script: `lazurit/stages/gate.py`. A builder started it and was cut off: read it (60 lines at a time), keep what is
good, finish it.

## Must hold

A dilapidated brick checkpoint booth with a bent metal barrier gate, shattered glass windows, a dusty desk inside
with an old rotary phone, a fallen chair, and faded warning signs; concrete road blocks; a crooked street lamp
whose light flickers; the gate itself.

## Where

World blocks, +x east, +z south, ground top block y=63, feet level 64.

- Your box: x=250..272, z=276..300, ground block included, any height.
- The fence line is z=285. `fence.py` ends the fence with posts at x=254 and x=265; your gate posts stand at x=255
  and x=264, the opening is x=256..263.
- The road is asphalt (`chisel:basalt:7` blocks, a few gravel pot-holes) x=256..263, centre line x=260.0; south of
  z=297 it starts to bend west. Inside your box you own its surface too: cracks, weeds, a painted stop line.
- North of z=276 is the yard (`yard.py`), with the hangar door 20 blocks north of the gate on the same axis.
- `import land`: `land.relay(x1, z1, x2, z2)` puts a box of ground back as the landscape made it (ground blocks
  and plants) and removes bit models lying on it: use it when your script builds again from nothing.

## Direction

- Gate: two posts of welded steel, two leaves of tube frame with mesh, about 2.5 blocks high. The west leaf stands
  open inwards (swung north) and sags on its top hinge; the east leaf lies half fallen, held by one hinge. A rusted
  chain and padlock hang from one leaf. A red star, faded and rusted, in the middle of a leaf.
- Booth east of the road, roughly x=265..270, z=277..283, one room. Old red brick with real bond (the `brick`
  material with mortar), bricks missing at a corner, damp and moss at the foot, a concrete lintel over each
  opening, a flat roof slab with a rusted sheet and a stove pipe. Door on the road side, hanging open. Windows on
  the west, south and north sides: frames with shards left in the corners, glass on the sill and floor. Inside: a
  desk under the south window with a black rotary telephone (round dial, the handset off the hook hanging by its
  cord), an open log book, a tea glass in a holder; a chair fallen on its back; a key board with a few keys; a
  tear-off calendar ОКТЯБРЬ 1987; a coat hook with a cap; dust and blown-in leaves on the floor. Over the door a
  plate "КПП"; beside it "ПРЕДЪЯВИ ПРОПУСК".
- Barrier: a red and white striped boom pivoted on a post at the booth's north-west corner with a counterweight,
  reaching across the road at about z=281, bent upwards in the middle as if a lorry drove through it.
- Signs outside: a board on two posts "СТОЙ! ЗАПРЕТНАЯ ЗОНА", leaning; a round no-entry sign.
- Road blocks outside at z=288..297: concrete foundation blocks (about 38 x 10 x 10 bits, lifting loops of rebar,
  chipped corners) staggered as a chicane, one shoved aside with scrape marks; one or two anti-tank hedgehogs of
  rusted I-beam.
- Street lamp inside the gate west of the road, about x=254, z=280: a concrete pole leaning some 8 degrees, a
  curved arm with a cobra-head lantern; a wire sagging from it to the booth. The light itself is ONE real block
  `minecraft:sea_lantern` at the lantern head (keep the bit model out of that block); list it in `FLICKER`.
- The road in your box: a wide crack with grass in it, an oil stain, the worn white word "СТОП" and a stop line
  before the barrier, one shallow puddle.
