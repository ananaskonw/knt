# Zone: the yard and the road

Script: `lazurit/stages/yard.py`. A builder started it and was cut off: read it, keep what is good, finish it.

## Must hold

A cracked, weed-infested asphalt road with puddles; overgrown grass, moss, fallen logs; rusted oil barrels, dead
trees, rubble and scrap, as the scattered props of an abandoned depot yard.

## Where

World blocks, +x east, +z south, ground top block y=63, feet level 64.

- Inside the fence (x=227..284, z=227..284) everything EXCEPT: the hangar (x=250..269, z=226..255), the truck box
  (x=234..249, z=257..273), the watchtower box (x=228..236, z=275..283), the gate box (x=250..272, z=276..300), and
  the fence line itself (x=226, x=285, z=226, z=285 and one block either side).
- That leaves you: the concrete apron in front of the hangar door (x=250..269, z=256..262, slabs of concrete
  blocks with earth joints); the road inside (asphalt `chisel:basalt:7`, x=256..263, z=263..275); the west yard
  north of the truck (x=228..249, z=228..256) and the strip x=228..233, z=257..273; the east strip (x=270..283,
  z=228..275).
- And the road outside the compound from z=301 to z=340: it winds south-west. `import land`:
  `land.road_dist(x, z) <= 4.0` is asphalt, `land.height(x, z)` is the ground's top block there.
- Ground blocks are yours in those areas. Normal plants (tall grass, ferns, mushrooms) already grow on the earth;
  keep most, remove where you build. `land.relay(x1, z1, x2, z2)` puts a box of ground back as the landscape made
  it (ground blocks and plants) and removes bit models lying on it: use it when your script builds again from
  nothing.

## Direction

- Asphalt: the block surface is deliberately plain. Draw the age on it in bits with `edit=True` on the road
  blocks: long cracks that wander and branch (cut 1 bit deep and 1 wide, earth or grass in them), a net of fine
  cracks in two or three places, patches of darker newer asphalt with straight edges, edges breaking away into
  gravel, weeds standing in the cracks (thin dark green bits in the block above), two faded white lane dashes.
  Puddles: shallow hollows with ragged outlines, a film of dark glass or ice over mud, or real water blocks in a
  one-deep hollow, where the road dips. Do not cover the whole road evenly: long calm stretches, then a bad place.
- Apron: slab joints full of weeds, one slab broken with rusted rebar showing, one tilted by a root, an oil stain,
  tyre marks towards the hangar door.
- West yard: a fuel point of rusted oil barrels against the hangar's west wall at about x=247..249, z=236..244
  (standing, stacked on a pallet, fallen, one burst), a hand pump; two or three dead trees built in bits or log
  blocks with bit branches, bark peeling; a fallen trunk with moss and bracket fungus; a heap of broken concrete
  with rebar; a coil of rusted wire; an overgrown concrete ring; a toppled sign "НЕ КУРИТЬ".
- East strip: narrow and wild: scrap (bent pipes, an old boiler or cistern lying on its side, a stack of rotting
  pallets), brambles, a drain cover.
- Outside road: one fallen spruce across half the carriageway at about z=318 (trunk blocks `minecraft:log:1` or
  bits), branches and needles round it, a large puddle in a dip, grass taking the verges.
- Keep clear of the hangar's walls themselves (`hangar.py`), but things may lean against them from your side.
- Work in pieces: one `detail` call per feature or per stretch of road, with `edit=True` where you draw on ground
  blocks that hold bits already.
