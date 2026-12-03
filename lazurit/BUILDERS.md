# For the builder of one zone

You build one zone of Object "Lazurit" by writing a Python script that drives a running, headless Minecraft 1.12.2
(Chisels and Bits, Chisel). Other builders work on other zones in the same game at the same time.

## Read first

Tool output over about 2000 tokens is replaced by a summary and you lose the text. Read in the ranges given.

1. `lazurit/CHECKPOINT.md` lines 27-59 (story, environment) and 138-221 (how to build, how to make it look built
   by hand, effects, textures), 30 lines at a time.
2. `/tmp/lz/detail_help.txt`, 121 lines, 30 at a time: the modelling language (shapes, materials, transforms).
3. `lazurit/stages/lz.py` lines 73-125 and 161-232 (game calls, `detail`, `preview`, `sheet`, `rng`, `bits`),
   233-365 (the materials `M`), 393-412 (`text`), 40 lines at a time.
4. `lazurit/stages/kitb.py`, 40 lines at a time (wall frame, `mount`, `cladding`, lights, doors, pipes, signs),
   and `lazurit/stages/corridor.py`, a small complete stage.

## Working

- `cd /tmp/hoplite/workspace/lazurit/stages && python3 yourzone.py`. Create files with the Write tool; heredocs,
  shell scripts and `python3 -` are blocked. `python3 -c "..."` works for one-off checks.
- Design each prop as a function returning ops; check it alone with `lz.preview(ops, "zone_prop")` and look at
  `/tmp/lz/pv_zone_prop_0.png` with the Read tool. Then build and photograph with
  `lz.sheet("zone_n", [((cam), (look_at), fov), ...], nv=True)` and look at `/tmp/lz/zone_n.jpg`. Cameras at eye
  height (1.6 above the floor) inside your zone, 3 to 6 views a sheet. Prefix every picture name with your zone.
- Look at what you built, judge it against the brief and the "built by hand" rules, repair, look again. Expect
  several rounds. Do not stop at the first version that runs: wrong orientation, things sunk in the floor, holes
  in walls, floating parts and unreadable shapes only show in pictures.
- Finish with one sheet in real light (`nv=False`) and adjust the lights.
- Keep a short status at the top of your script's docstring (parts done, parts open), so that someone else can go on.

## Hard rules

- Build only inside your box. Never rebuild a wall block shared with another zone; finish goes on your air side.
- Your script, run without arguments, rebuilds the whole zone from the bare shell: empty your air, lay back shell
  blocks you changed, build everything. No state outside the script.
- One `detail` call per room or object, or `edit=True` for additions: a model replaces every block it touches.
  Always pass `clip`.
- Do not run git. Do not stop, start or restart the game. Do not move the player (`stand()` without arguments is
  fine), change time, weather, game rules or client settings. Do not edit `lz.py`, `kitb.py` or other zones' scripts.
- If a call prints "game not reachable, waiting", wait: it resumes. When you are done, run your whole script once
  more and take a last sheet, so that the world holds exactly what the script builds.

## Report (your last message, under 250 words)

What stands, item by item against your "must hold" list; where the notable things are (coordinates); your
`FLICKER` and `SPARKS` lists; what is weak or unfinished. No narration of how you got there.
