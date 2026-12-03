# Zone: the perimeter fence and the watchtower

Script: `lazurit/stages/fence.py`. A builder started it and was cut off: read it (60 lines at a time), keep what is
good, finish it. Its status line says what was done.

## Must hold

A rusted chain-link fence with angled barbed wire on top encircling the compound, with several broken sections and
fallen metal posts; faded warning signs on it; an old wooden watchtower in the south-west corner with a rusted
searchlight, a broken ladder and sandbags.

## Where

World blocks, +x east, +z south, ground top block y=63, feet level 64.

- Fence line: west side x=226 for z=226..285; east side x=285 for z=226..285; north side z=226 for x=226..243 and
  for x=276..285 (between x=244 and x=275 stand concrete wing walls and the hangar's back wall: meet them, never
  touch them); south side z=285 for x=226..254 and for x=265..285 (the gate between belongs to `gate.py`: end with
  a plain post at x=254 and one at x=265).
- You own the line and one block either side of it (x=225..227, x=284..286, z=225..227, z=284..286 along those
  runs), full height, ground block included.
- On the north side the ground climbs the mound near the wing walls. `import land`: `land.height(x, z)` is the top
  ground block of a column. Step the fence with the ground.
- Forest stands outside: trunks at least 3 blocks out, crowns overhang. You may remove leaf blocks inside your
  strip. Two fallen spruce trunks of the forest lie across the line (about x=237 on the north side, z=263 on the
  west side): use them as the cause of a break.
- Watchtower box: x=228..236, z=275..283, up to y=80.
- `land.relay(x1, z1, x2, z2)` puts a box of ground back as the landscape made it (ground blocks and plants) and
  removes bit models lying on it: use it when your script builds again from nothing.

## Direction

- Fence about 2.5 blocks of mesh on steel or concrete posts every 3 blocks, then arms angled outward at 45 degrees
  carrying three strands of barbed wire (thin lines through cell centres, with barbs). Mesh is a lattice one sees
  through: the `brick` material with `"none"` as the brick and a rusty metal as the mortar, small size. Rust varies
  along the run, not one uniform mix. A fence of 230 blocks must not be 77 identical bays: vary sag, a leaning
  post, a bay patched with different wire, a bay overgrown with climbing weeds (dark green bits), a bay with a
  rusted sign.
- At least five different breaks, each with a readable cause: on the west side around z=246..252 two posts fallen
  inwards and the mesh lying on the ground, curled; a trunk fallen across the north-west part crushing a bay; on
  the east side around z=262..266 mesh cut and rolled back like a door; on the south side west of the gate posts
  leaning out and wire trailing; one bay simply missing with the stumps of its posts.
- Signs: yellow or white enamel plates, rust at the edges, hung on the mesh facing outwards: "ЗАПРЕТНАЯ ЗОНА",
  "СТОЙ", "ПРОХОД ЗАПРЕЩЕН". One hanging by a corner, one on the ground.
- Watchtower: about 8 blocks to the platform, four log legs that lean in slightly, cross braces (one snapped), a
  plank platform with a plank parapet (boards missing), a low pitched roof of boards and rusted sheet with a hole,
  the searchlight (a drum with a glass front on a yoke, rusted, aimed at the gate at about x=260, z=285), sandbags
  on the platform and a ring of them at the foot, slumped and split. The ladder: the upper half still fixed, the
  lower half broken off and lying in the grass. Weathered grey wood in several tones, not fresh planks.
- Model in sections (for example 12 blocks of fence per `detail` call) so each call stays fast.
