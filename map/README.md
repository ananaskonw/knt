# Deep Winter: map for the series

A Minecraft 1.12.2 (Forge) set: an abandoned gas station on a snowed-in road, a megamall parking lot across
the road, forest and hills around, and under the station a shaft into a cave that leads to a laboratory with
a portal. Fine detail is built with Chisels and Bits (16 bits per block), using vanilla and Chisel textures.

## Playing the map

1. Minecraft 1.12.2 with Forge 14.23.5.2860.
2. Mods the world needs (blocks disappear without them):
   - Chisels and Bits 14.33
   - Chisel MC1.12.2-1.0.2.45
   - CTM MC1.12.2-1.0.2.31
3. Copy `map/world` into `.minecraft/saves/` (rename the folder as you like) and open it in single player.

Cheats are on, the game mode is creative. The game rules are set for filming: no daylight or weather
cycle, no mob spawning, no fire spread, `randomTickSpeed 0` so snow and ice stay as built.
See `CHECKPOINT.md` for places, coordinates and useful commands.

## How it is built

Everything is placed through MCP Bridge by the scripts in `map/stages`. The scripts are deterministic and
can be re-run; each one clears its own volume first. `map/world` is the resulting save.

| Path | What |
|---|---|
| `map/tools/game.py` | Sets up and runs a headless game (Xvfb, software OpenGL) with MCP Bridge inside. |
| `map/tools/mcp.py` | Small MCP client, usable as a library and from the shell. |
| `map/tools/catalog.py` | Photographs every variant of given block families, to pick textures. |
| `map/stages/common.py` | Layout constants and helpers (`detail`, `Vox`, `shot`, noise). |
| `map/stages/*.py` | One script per stage, see `CHECKPOINT.md`. |
| `map/shots/` | Progress screenshots. |

To continue the work on a fresh machine:

```
python3 map/tools/game.py setup      # packages, launcher, Forge client, mods, MCP Bridge jar, save
python3 map/tools/game.py start --wait
python3 map/stages/<stage>.py
python3 map/tools/game.py pull       # copies the save back to map/world before a commit
```
