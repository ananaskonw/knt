# Zone: the holding cells

Script: `lazurit/stages/cells.py` (create it).

## Must hold

12 x 16 blocks:

- A row of 3 heavy security cells with thick iron bars, reinforced blast doors, and feeding slots.
- One cell door is ripped off its hinges and bent outward. Inside that cell: scratched concrete walls, broken
  chains, a shattered feeding trough, and dark stains on the floor.
- Outside the cells: heavy tripod-mounted emitter devices (cylindrical metal machines with copper coils and
  dishes) aimed at the cell doors.

## Where

World blocks, +x east, +z south; `lz.ROOMS["cells"]`: air x=244..255, y=39..42, z=256..271; floor block y=38
(`minecraft:concrete:7`), ceiling slab y=43, concrete walls one thick.

- Door: in the east wall, x=256, y=39..41, z=262..263 (`lz.DOORS["cells"]`), from the corridor. The hole is yours
  (a heavy door, frame and leaf: it stands forced open, bent); nothing of yours may stick out into the corridor.

## Direction

- The three cells stand along the west wall, each about 5 deep (x=244..248) and 5 long, divided by thick walls
  (concrete bits or real blocks inside your room), fronts on the line x=249: a grille of thick round bars (r about
  1.5, set in a heavy frame, with cross flats), and in each front an armoured door (steel plate with stiffeners,
  three hinges, two bolts, a spy flap, a feeding slot at knee height with a sliding shutter), numbered 1, 2, 3 in
  stencil with a plate "ОБЪЕКТ". The aisle x=250..255 is the guards' side.
- Cell 2 (the middle one, opposite the room's door) is the one that was broken: its door torn from the hinges,
  folded outwards and lying in the aisle with the hinge straps twisted, two bars of its grille bent apart, the
  frame pulled out of the concrete with cracks running from the anchors. Inside: walls scored by claws (sets of
  parallel gouges, deep, at shoulder height and higher than a man reaches), tally marks, wall rings with snapped
  chain (links on the floor), a steel feeding trough crushed and split, dark dried stains on the floor running to
  the drain, a torn mattress.
- Cells 1 and 3 are shut and differ: one empty and clean with the door dented outwards from inside; one with its
  bars smeared and something heaped in the dark at the back (rags, the bones of an animal carcass: keep it
  restrained), its feeding slot open.
- Emitters: two or three heavy machines on tripods in the aisle, each aimed at a cell door: a cylinder body with
  cooling fins, a copper coil wound round the barrel, a dish at the muzzle, a sight, a control box, a thick cable
  to a power distribution box on the east wall. The one facing cell 2 is knocked over, its dish crumpled and the
  tripod splayed; another still shows a pilot lamp (a led bit).
- Also in the aisle: a guard's desk with a log book and a lamp, a rack with catch poles and a cattle prod, a hose
  reel and a floor drain channel (the floor was washed down), a warning plate "НЕ ПОДХОДИТЬ К РЕШЕТКЕ", a red
  alarm button under a broken cover. Claw marks cross the aisle from cell 2 to the room's door and score the door
  frame.
- Walls: raw here: board-marked concrete (`conc_b`) with a painted band, not the white panels of the corridor;
  cable conduits; the ceiling lamps in wire cages.
- Light: one caged lamp alive at the north end, the rest dead; a red emergency torch (a real
  `minecraft:redstone_torch`) by the door. The cells themselves are dark.
