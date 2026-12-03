# Zone: the barracks and the security armoury

Script: `lazurit/stages/barracks.py` (create it).

## Must hold

12 x 14 blocks:

- Bunk beds with messy blankets, metal lockers (some pried open with clothes spilling out), a small table with
  playing cards and empty tin cans.
- Armoury cage: weapon racks (mostly empty, a few futuristic plasma rifles and shotguns left), open ammo crates,
  tactical vests on stands, and a gun-cleaning workbench.

## Where

World blocks, +x east, +z south; `lz.ROOMS["barracks"]`: air x=244..255, y=39..42, z=228..241; floor block y=38
(polished andesite), ceiling slab y=43, concrete walls one thick.

- Door: in the east wall, x=256, y=39..41, z=235..236 (`lz.DOORS["barracks"]`), from the corridor. The hole is
  yours (a steel door with a spy hole, standing open); nothing of yours may stick out into the corridor.

## Direction

- Two parts. The north part (about z=228..235) is the guards' sleeping and day room; the south part (z=237..241)
  is the armoury behind a floor-to-ceiling partition of steel mesh in a frame (a lattice one sees through) with a
  framed mesh gate, which stands open with its padlock hanging unlocked.
- Sleeping room: four or five two-tier bunks of steel tube along the west and north walls, each different: grey
  and olive blankets thrown back or dragged to the floor, a striped mattress bare on one, pillows, a kit bag, a
  book face down, boots under a bed, a greatcoat over a rail. A row of six steel lockers on the south side of
  this part: two shut, one ajar, two forced (the door bent at the lock, a crowbar scar) with clothes spilling out
  (a tunic, a striped vest, a towel), photographs and a mirror inside a door, a helmet and a mess tin on top; one
  locker fallen on its face. A small table with stools, one overturned: playing cards (a hand laid down, a deck,
  a few on the floor), three or four empty tins with jagged lids bent up, enamel mugs, an ashtray, a kettle on a
  hot plate, a transistor radio. On the wall a duty roster board "ГРАФИК", a slogan board, a row of coat hooks
  with gas-mask bags, a rifle rack by the door, empty, with its chain cut.
- Armoury: racks along the south wall for long arms, mostly empty slots with their numbered tags; left in them
  two or three plasma rifles (bulky experimental weapons: a boxy receiver, a barrel shrouded in cooling fins or
  copper coils, a glowing blue cell (`led_b`, lapis) in the stock or under the barrel, cables) and two pump
  shotguns with wooden furniture; one plasma rifle lies on the bench stripped. Ammunition crates on the floor,
  lids off or prised: one with rows of brass-based shotgun shells, one with blue energy cells in a foam tray,
  some gone; empty magazines; a spilled box. Two or three tactical vests on T-stands (olive and black, pouches,
  one with a scorched tear), helmets on a shelf. The gun-cleaning bench: a steel-topped bench with a vice,
  cleaning rods, brushes, oil cans, rags, a parts tray, an angle lamp, a spent cell. A plate "ОРУЖЕЙНАЯ", a
  weapons ledger on a lectern, open.
- The state tells what happened: they armed in a hurry and ran to the corridor: the cage open, slots empty, a
  crate dragged to the gate, cards left mid-game, a chair on its back.
- Walls: `kitb.cladding` in the sleeping room (with another band colour if you like, army green or blue), plain
  concrete in the armoury.
- Light: one ceiling strip alive in the sleeping room (`kitb.ceiling_light`), a red emergency torch (a real
  `minecraft:redstone_torch`) in the armoury, the rest dead.
