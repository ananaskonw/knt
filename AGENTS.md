# MCP Bridge 1.2.0: guide for agents

MCP Bridge is a Minecraft 1.12.2 (Forge) mod that runs an MCP server inside the game. An AI agent connected to it can build, inspect, take screenshots, direct Blockbuster scenes and record video with Minema.

This file has three parts:

- **Part 1** is for an agent that operates the game through the MCP tools.
- **Part 2** is for an agent that works on the mod's source code.
- **Part 3** covers the separate Mineflayer MCP server in `mineflayer-mcp/`.

Part 1 was written from the mod's source and from the sources of Blockbuster, Aperture, Metamorph and Minema. The recipes that involve Aperture and the Blockbuster commands have not been run in a game.

---

## Part 1. Operating the game

### Connecting

| Item | Value |
|---|---|
| Endpoint | `http://<host>:<port>/mcp` (Streamable HTTP, JSON responses, no SSE) |
| Default address | `127.0.0.1:25580` |
| Config file | `config/mcpbridge.cfg` (`bindAddress`, `port`, `token`, limits) |
| Auth | `Authorization: Bearer <token>`, or `X-Api-Key: <token>`, or `?token=<token>` in the URL |
| Token | Generated on first start and written to the config file. `none` disables auth. |
| Health check | `GET /health` returns `{"ok":true,"tools":N}` without auth |

The server only runs while a world is open. It starts when the world has loaded and stops when the world closes, which also clears the undo history.

Limits from the config: 500,000 blocks per build call, 120 seconds per tool call, 48 million voxels per `detail_build` or `detail_read` call.

### Rules that apply to every tool

- Call `status` first. It lists players, positions, what each player looks at, dimensions, time, weather and which mods are installed.
- Coordinates are absolute world block coordinates, y is up, +x is east, +z is south.
- Yaw 0 looks south (+z), 90 west, 180 north, 270 east. Positive pitch looks down.
- 20 game ticks are 1 second.
- Block ids: `minecraft:stone`, `minecraft:wool:14` (legacy meta), `minecraft:planks[variant=spruce]` (properties).
- `dimension` is optional everywhere and defaults to the dimension of the first online player.
- Every building tool can be reverted with `undo` (last 50 operations). `remove_entities` and commands cannot.
- Look at your work. Use `screenshot` after building or staging something.
- Tools only exist when their mod is installed. A tool marked "client" needs the game client, so it is missing on a dedicated server.
- Wherever a tool takes a block position `[x,y,z]` (`from`, `to`, `origin`, `center`, `pos`, ...) it also accepts a string: `player` or `@Name` (where that player stands), `look` or `look@Name` (the block they look at, up to 128 blocks away), `spawn`, or `~ ~1 ~-3` relative to the first player. Tools that take separate `x` `y` `z` numbers do not.
- Use `batch` to send several calls in one request. A call with a misspelled argument still runs, and the result ends with a note naming the ignored argument and the accepted ones.
- Read-only tools carry `readOnlyHint` in `tools/list`, so a client can run them without asking.
- To talk with players, poll `get_events` (or wait on it) and answer with `message`.

### Tools

With every supported mod installed there are 70 tools. `find_tools` searches them from inside a session.

**World and building (always available)**

| Tool | Main arguments | Notes |
|---|---|---|
| `status` | none | Overview of the game. |
| `run_command` | `command`, `as_player`, `x` `y` `z` | Any server command with OP rights. Output is returned. With `as_player` the output goes to that player's chat instead. |
| `run_commands` | `commands[]`, `as_player`, `stop_on_error` | Several commands in order. |
| `get_blocks` | `from`, `to`, `format` layers or rle | Max 131,072 blocks. The layers form matches `build_voxels` input. |
| `set_blocks` | `blocks[{x,y,z,block,nbt}]`, `origin` | Individual blocks. |
| `fill` | `from`, `to`, `block`, `mode`, `only_replace` | Modes: replace, hollow, outline, walls, floor_ceiling, keep. |
| `build_voxels` | `origin`, `voxels{palette,layers}`, `rotate` | Main building tool. `layers[y][z]` is a string, character index is x. |
| `shape` | `type`, `center`, `radius`, `height`, `axis`, `hollow`, `block` | sphere, dome, ellipsoid, cylinder, cone, pyramid, torus, line. |
| `heightmap` | `from [x,z]`, `to [x,z]`, `with_blocks` | Surface height, max 256 x 256. |
| `get_block_nbt`, `set_block_nbt` | `x`, `y`, `z`, `snbt`, `merge` | Tile entity data. |
| `structure_save`, `structure_place`, `structure_list`, `copy_region` | `name`, `from`, `to`, `origin` or `dest`, `rotate`, `mirror` | Vanilla structure templates, tile entities included. |
| `get_entities`, `remove_entities` | `center`, `radius`, `type`, `limit` | `remove_entities` needs `type` (`*` for all non-players). |
| `wait` | `ticks` or `seconds` | Max 300 seconds. |
| `undo` | `steps` | `steps: 0` lists the history. |

**Players, entities, world queries and agent helpers (always available, added in 1.2.0)**

| Tool | Main arguments | Notes |
|---|---|---|
| `batch` | `steps[{tool,args}]`, `stop_on_error` | Runs up to 100 tool calls in one request and returns every result, images included. |
| `find_tools` | `query` or `name` | Searches the tool list; `name` returns one tool's full description and schema. |
| `get_events` | `after`, `types[]`, `wait_seconds`, `limit` | Chat, join, leave, death, respawn, dimension change, blocks players placed or broke. Pass `last_id` back as `after`. `wait_seconds` (max 300) blocks until something happens. |
| `message` | `text`, `player`, `kind`, `color` | Chat line, title, subtitle or actionbar. Default: all players. |
| `get_player` | `player`, `inventory` | Health, food, xp, effects, held item, inventory, look target. |
| `set_player` | `player`, `gamemode`, `health`, `food`, `xp_level`, `fly`, `effects[]`, `clear_effects`, `selected_slot`, `spawn_point` | Only the given fields change. |
| `give_item` | `player`, `item` or `items[]`, `clear` | Item is an id string or `{id,count,meta,nbt,slot}`. Slot: 0-35, mainhand, offhand, head, chest, legs, feet. |
| `teleport` | `target`, `to`, `look_at`, `yaw`, `pitch`, `dimension` | Player name or entity uuid. Works across dimensions. |
| `spawn_entity` | `id`, `pos`, `nbt`, `name`, `no_ai`, `yaw`, `count` | Returns uuids. |
| `get_entity`, `set_entity_nbt` | `uuid`, `snbt` | Entity details with NBT; merge NBT like `/entitydata`. Not undoable. |
| `inspect_pos` | `pos` | Block, actual state, NBT, biome, light, sky, surface height. |
| `locate_blocks` | `blocks[]`, `from` `to` or `center` `radius`, `limit` | Positions of matching blocks, nearest to the box centre first. Max 4,000,000 scanned blocks. |
| `count_blocks` | `from` `to` or `center` `radius`, `states`, `include_air` | Block histogram of an area. |
| `replace_blocks` | `from`, `to`, `map{from:to}` | Several replacements in one pass. Undoable. |
| `raycast` | `from`, `to` or `yaw` `pitch`, `max_distance`, `liquids` | First block hit, face, distance and `place_pos`. Defaults to the first player's view. |
| `get_container`, `set_container` | `pos`, `items[]`, `clear` | Chests and any other inventory block, vanilla or modded. `set_container` is undoable. |
| `set_world` | `time`, `weather`, `gamerules{}`, `difficulty`, `spawn` | Returns the resulting settings. |
| `search_registry` | `kind`, `query`, `limit` | Ids of items, blocks, entities, biomes, potions, enchantments, sounds, particles, dimensions. |
| `list_commands`, `list_mods` | `query` | Commands with usage text; loaded mods with versions. |
| `list_files`, `read_file` | `path`, `grep`, `tail_lines`, `head_lines`, `offset` | Read only, limited to `config`, `logs`, `crash-reports`, `screenshots`, `mods`, `resourcepacks` and `world` (the open save). NBT files are decoded to SNBT. The bridge's own config is hidden. |

In block matchers (`locate_blocks`, `replace_blocks` keys) `minecraft:stone` matches every variant, `minecraft:stone:1` or `[variant=...]` one exact state, and `*ore*` is a glob on the block id.

**Detailed building (always available)**

| Tool | Notes |
|---|---|
| `detail_help` | Read once before the first `detail_build`. |
| `detail_build` | Parametric models from small blocks: shapes, cuts, arrays, parts, procedural materials. Targets LittleTiles, Chisels and Bits or normal blocks. `dry_run` with `preview` returns images without changing the world. |
| `detail_read` | Reads existing detail work as summary, boxes or layers. |
| `detail_part` | Saves and loads reusable parts. |
| `find_blocks` | Searches block ids by words. |
| `chisel_build`, `chisel_read` | Needs Chisels and Bits. Raw bit boxes and layers. |
| `littletiles_build` | Needs LittleTiles. Raw tile boxes and layers. |

**Seeing (client)**

| Tool | Main arguments | Notes |
|---|---|---|
| `screenshot` | `camera`, `look_at` or `yaw` `pitch`, `orbit{target,distance,height,count}`, `fov`, `max_width` | Returns images. No camera means the player's view. `orbit` gives up to 8 shots around a target. |
| `client_info` | none | Window size, FOV, render distance, FPS, open screen. |

**Blockbuster (needs Blockbuster)**

| Tool | Main arguments | Notes |
|---|---|---|
| `bb_record_create` | `name`, `waypoints[]`, `speed`, `pre_delay`, `post_delay`, `overwrite` | Generates an actor recording that walks through waypoints. |
| `bb_record_frames` | `name`, `file`, `pre_delay`, `post_delay` | Creates a recording from a JSON file of raw per-tick frames. |
| `bb_record_info` | `name`, `sample_every` | Length, delays, first and last position, optional sampled frames. |
| `bb_scene_build` | `name`, `actors[{record,name,morph_snbt,invisible}]`, `start_command`, `stop_command` | Creates or replaces a scene in one call. |
| `bb_scene_add_actor` | `scene`, `record`, `actor_name`, `morph_snbt`, `invincible`, `invisible` | Adds one actor, creating the scene if needed. |
| `bb_scene_control` | `name`, `action`, `tick`, `value` | play, stop, toggle, loop, goto, set_loops, set_title, set_start_command, set_stop_command. |
| `bb_scene_list`, `bb_scene_get`, `bb_scene_save` | `name`, `snbt` | List, read as SNBT, write from SNBT. |

**Video (client, needs Minema)**

| Tool | Main arguments | Notes |
|---|---|---|
| `minema_config` | `frame_rate`, `width`, `height`, `sync_engine`, `motion_blur`, `frame_limit`, and others | Returns all current settings. |
| `minema_start` | `name`, `seconds` or `frames`, `hide_gui`, `commands[]`, `as_player`, `camera_file`, `sync_record`, `sync_offset`, `end_padding` | Starts recording. `commands` run right after the recording started. |
| `minema_wait` | `timeout_seconds` | Waits until the recording ends, max 300 seconds per call. |
| `minema_stop`, `minema_status` | `files` | Stop and finish the file. Status lists the newest files in the capture folder. |

**Film helpers (client, needs Blockbuster and Minema)**

| Tool | Main arguments | Notes |
|---|---|---|
| `film_client_settings` | `gamma`, `render_distance`, `clouds`, `fancy`, `smooth_lighting`, `entity_shadows`, `particles`, `fov`, `time`, `fog_density`, `fog_color` | `time` forces the client's world time for rendering. A negative `time` or a `fog_density` of 0 clears it. |
| `film_cam_status` | `stop` | State of the camera path player. |
| `game_quit` | `shutdown`, `autoload_folder` | Saves and quits the world. The MCP connection drops. |

### Shooting a scene

1. **Check the stage.** `status`, then build the set and confirm it with `screenshot` using `orbit`.
2. **Fix light and weather.** For example `run_commands` with `gamerule doDaylightCycle false`, `time set 13000`, `weather clear`. Adjust the look with `film_client_settings`.
3. **Write the performances.** One `bb_record_create` per actor. A waypoint is `{x, y, z, yaw?, pitch?, wait?, ticks?, sneak?, sprint?}`. `speed` is blocks per tick: walk 0.216, sprint 0.28, sneak 0.065. `wait` holds the actor still for that many ticks. `ticks` sets the travel time from the previous waypoint.
4. **Add actions.** Use the Blockbuster commands below through `run_command`, for example `record add hero 40 swipe`.
5. **Cast the scene.** `bb_scene_build` with one entry per recording and a morph for each.
6. **Rehearse.** `bb_scene_control` play, `wait`, `screenshot`, then `bb_scene_control` stop.
7. **Move the camera.** Use a camera path file or an Aperture profile, described below.
8. **Record.** `minema_config` (set `sync_engine: true` so the video has no lag), `minema_start`, `minema_wait`, then `minema_status` for the file name.

**Morph SNBT.** Examples: `{Name:"blockbuster.fred"}`, `{Name:"blockbuster.alex",Skin:"blockbuster:textures/entity/alex.png"}`. Built-in Blockbuster models include `steve`, `alex` and `fred`. Special Blockbuster morphs are `blockbuster.image`, `blockbuster.sequencer`, `blockbuster.record`, `blockbuster.structure`, `blockbuster.particle`, `blockbuster.snowstorm`, `blockbuster.light`, `blockbuster.tracker`, and `label` from Metamorph. Their keys are listed in `docs/API_DIGEST.md` in the source archive.

**Raw frames file** for `bb_record_frames`:

```json
{
  "frames": [[x, y, z, yaw, headYaw, pitch, bodyYaw, flags], ...],
  "actions": [
    {"t": 20, "type": "swipe"},
    {"t": 40, "type": "morph", "morph": "{Name:\"blockbuster.fred\"}"},
    {"t": 60, "type": "interact", "pos": [10, 64, 5]},
    {"t": 80, "type": "command", "command": "say hi"},
    {"t": 90, "type": "equip", "slot": "mainhand", "item": "{id:\"minecraft:diamond_sword\",Count:1b}"}
  ]
}
```

One frame per tick. `flags`: bit 0 airborne, bit 1 sneaking, bit 2 sprinting. Values after `yaw` are optional.

**Camera path file** for `minema_start` with `camera_file`:

```json
{"samples": [[x, y, z, yaw, pitch, fov, roll, cut], ...]}
```

One sample per tick. `x y z` is the eye position. `fov` defaults to 70. A non-zero `cut` jumps to that sample without blending from the previous one. The player's own view is moved, so switch the player to spectator first (`gamemode 3`). Set `sync_record` to the record id of one actor in the scene and the camera follows that actor's playback tick, which keeps camera and acting in step. The recording stops by itself when the path ends.

```json
{"name": "take1", "camera_file": "film/shot1.json", "sync_record": "hero", "commands": ["scene play ep1"]}
```

Both files are read from the disk of the PC that runs Minecraft. Relative paths start at the game folder. MCP Bridge has no tool that writes them, so the agent needs file access to that PC.

**Aperture profile instead of a camera file.** Aperture has no MCP tools yet. A profile made in Aperture's editor and saved to the server can be played with a command:

```json
{"name": "take1", "seconds": 12, "commands": ["scene play ep1", "aperture play shot1 PlayerName"]}
```

`aperture play <profile> [player]` always starts at tick 0, and there is no server command to stop it. Give `seconds` or `frames`, because an Aperture camera does not stop the recording. The `/camera` commands are client commands: `run_command` cannot run them, the player has to type them.

### Blockbuster, Aperture and Metamorph commands for `run_command`

Commands marked "player" need `as_player`. The syntax is the mods' own. The one-line effects are a reading of that syntax, so check the result after an edit with `record info` or a screenshot.

| Command | Effect |
|---|---|
| `scene play\|toggle\|stop <name>` | Scene playback. |
| `scene loop <name> <true\|false>` | Sets looping and saves the scene. |
| `action play <record> [invincibility] [morph_nbt]` | Spawns a one-off actor that plays the recording and disappears at the end. |
| `action record <record> [scene]` | Starts recording the player (player). |
| `action stop`, `action cancel` | Ends or discards the player's recording (player). |
| `action append <record> <offset> [scene]` | Continues a recording from a tick (player). |
| `record add <record> <tick> <action_type> [data_tag]` | Adds an action. Kept in memory and saved by Blockbuster later. |
| `record search <record> <action_type> [limit] [output_tags]` | Lists actions. |
| `record remove <record> <tick> [index] [force]` | Removes actions (player). |
| `record origin <record> [rotation] [x] [y] [z]` | Moves and rotates the whole performance. |
| `record cut <record> <before> <after>` | Keeps a tick range. |
| `record erase <record> <count> <from>` | Removes ticks. |
| `record fill <record> <count> [tick]` | Inserts ticks. |
| `record prolong <record> [post_delay] [pre_delay]` | Sets delays. |
| `record reverse <record>` | Plays backwards. |
| `record flip <record> <X\|Z> <coordinate> [center]` | Mirrors. |
| `record fade <record> <fade_out>` | Blockbuster's fade edit over `fade_out` ticks. |
| `record merge <source> <destination> [morph_only]` | Merges recordings. |
| `record dupe <record> <new> [overwrite]`, `record rename <record> <new>` | Copy, rename. |
| `record delete <record> [force]` | Deletes (player). |
| `record tp <record> [tick]` | Teleports the player to a frame (player). |
| `record camera <record> <camera_profile> [x] [y] [z]` | Turns a server Aperture profile into a recording. |
| `record info <record>`, `record get <record> <tick>` | Inspect. |
| `modelblock morph <x> <y> <z> [morph_nbt]` | Sets the morph of a model block. No NBT removes it. |
| `modelblock property <x> <y> <z> enabled <value>` | Shows or hides a model block. |
| `model reload [force]` | Reloads Blockbuster models. |
| `morph <player> [morph_name] [nbt]` | Morphs a player. No name demorphs. |
| `aperture play <profile> [player]` | Plays a server camera profile from tick 0. `client:<name>` plays the player's own profile. |

Action types for `record add`: `chat` (`Message`), `swipe`, `drop` (`Data`), `equip` (`Slot`: 0 main hand, 1 feet, 2 legs, 3 chest, 4 head, 5 off hand; `Data`: item NBT, absent empties the slot), `shoot_arrow` (`Charge`), `place_block` (`X` `Y` `Z` `Meta` `Block`), `interact_block` (`X` `Y` `Z`), `break_block` (`X` `Y` `Z` `Drop`), `break_animation` (`X` `Y` `Z` `Progress`), `morph` (`Morph`), `morph_action`, `attack` (`Damage`), `damage` (`Damage`), `command` (`Command`), `use_item` (`Hand`), `use_item_block`, `use_gun` (`Stack`), `hotbar_change` (`Slot` `ItemStack`), `interact_entity` (`Hand`), `mounting`, `close_container`.

To place a model block, set the block `blockbuster:model` with `set_blocks`, then use `modelblock morph`.

### Where things are stored

| Thing | Path |
|---|---|
| Recordings | `<world>/blockbuster/records/<name>.dat` |
| Scenes | `<world>/blockbuster/scenes/<name>.dat` |
| Camera profiles, server | `<world>/aperture/cameras/<name>.json` |
| Camera profiles, client | `config/aperture/cameras/<world name>/<name>.json` |
| Blockbuster models and skins | `config/blockbuster/models/` |
| Structures | `<world>/structures/<name>.nbt` |
| Screenshots and previews | `screenshots/mcpbridge/` |
| Detail parts | `mcpbridge/parts/` |

### Known problems

These three were found by reading Blockbuster's source and are not confirmed in a game.

- **Editing a scene that already exists can leave it "playing".** After `bb_scene_add_actor`, `bb_scene_build`, `bb_scene_save` or a `set_*` action on an existing scene, the actors may stand frozen and `play` may answer "already playing". Call `bb_scene_control` stop first, then play.
- **Overwriting a recording can show the old movement.** The game client may keep its cached copy. Use a new recording name, or reopen the world.
- **`goto` does nothing unless the scene is playing.**

Other limits:

- With `as_player` the command output is not returned.
- Scene audio is played by the client and is not part of the Minema video.
- File and structure name arguments are not restricted to a folder. Keep `bindAddress` at `127.0.0.1` and keep the token on.

---

## Part 2. Working on the code

### Build

```
./gradlew build
```

The result is `build/libs/mcpbridge-1.2.0.jar`, which goes into the `mods` folder. `-dev.jar` is the deobfuscated build and `-sources.jar` holds the sources.

- The build is the CleanroomMC ForgeDevEnv template (RetroFuturaGradle 2.0.3, Gradle 9.7.0 wrapper).
- Gradle needs a current JDK to run. It was built here on JDK 25.
- Compilation uses a Java 8 toolchain. `settings.gradle` has the foojay resolver to download one when missing. That download was not exercised here, because a Zulu 8 was already installed.
- `com.serial.mcpbridge.Tags` (`MOD_ID`, `MOD_NAME`, `VERSION`) is generated from `gradle.properties`. Do not add it by hand.
- Mod metadata lives in `gradle.properties`. `mcmod.info` and `pack.mcmeta` are filled from it.

Dependencies are `compileOnly`, deobfuscated, and never shaded (`gradle/scripts/dependencies.gradle`):

| Mod | Version | CurseForge project | File |
|---|---|---|---|
| Blockbuster | 2.7.1 | 254152 | 5492194 |
| Aperture | 1.8.2 | 271561 | 5440944 |
| Metamorph | 1.4 | 256932 | 5440927 |
| McLib | 2.4.3 | 304750 | 5440933 |
| LittleTiles | 1.5.87 | 257818 | 5180387 |
| CreativeCore | 1.10.71 | 257814 | 4722163 |
| Chisels and Bits | 14.33 | 231095 | 2720655 |

Minema is used through reflection only and is not a dependency. Aperture is on the classpath but no code uses it yet.

### Layout

`src/main/java/com/serial/mcpbridge/`:

| File | Role |
|---|---|
| `McpBridge` | Mod entry. Loads config, registers tool classes when a world starts. |
| `McpServer`, `ToolRegistry` | HTTP and JSON-RPC, tool table, dispatch to the server thread. |
| `Ctx`, `J`, `BlockSpec`, `Voxels`, `UndoLog`, `CapturingSender` | Shared helpers. |
| `CoreTools`, `ShapeTools`, `StructureTools`, `WorldTools` | World and building tools. |
| `PlayerTools`, `EntityTools`, `QueryTools` | Players and inventories, single entities, world queries, containers, world settings. |
| `AgentTools`, `EventLog` | `batch`, `find_tools`, game events, registry/command/mod lookups, read-only file access. |
| `Pos`, `Util` | Position words (`player`, `look`, `~ ~1 ~`), item and block-matcher parsing. |
| `DetailTools`, `DetailLT`, `DetailCB`, `DetailHelp`, `detail/` | Parametric detail building engine. |
| `ChiselTools`, `CBAddon`, `LittleTilesTools` | Raw Chisels and Bits and LittleTiles tools. |
| `BbSceneTools`, `BbRecordTools` | Blockbuster scenes and recordings. |
| `ScreenshotTools`, `MinemaTools`, `FilmTools` | Screenshots, video, film helpers. |
| `client/` | Client-only code: capture, camera entity, camera path player, autoload. |

### Conventions

- A tool is one `r.add(name, description, schema, handler)` call in a class's `register(ToolRegistry)`. The handler runs on the server thread. Pass `false` before the handler to run on the HTTP thread, then use `Ctx.main(...)` for server work and `MinemaTools.clientCall(...)` for client work.
- The schema is JSON written with single quotes. Text inside it must not contain apostrophes or double quotes.
- The description is the only documentation the calling agent sees. State units, defaults and what to call next.
- Throw `IllegalArgumentException` or `IllegalStateException` with a message that says how to fix the call. They are returned as tool errors.
- Block changes go through `UndoLog` (`begin`, `capture` before each change, `commit` in `finally`).
- A class that references an optional mod is only registered behind `Loader.isModLoaded(...)` in `McpBridge`. Never reference such a class from an always-loaded class.
- Client-only code belongs in `client/` and is only touched when `FMLCommonHandler.instance().getSide().isClient()`. The mod must load on a dedicated server.
- Java 8 only.
- Tools that never change the game are listed with `r.readOnly(...)`; they are advertised with `readOnlyHint` so clients can auto-approve them.
- Positions go through `J.vec3` (block) or `Util.dvec` (decimal), which also accept the position words. Do not read `[x,y,z]` by hand.
- `ToolRegistry.call` appends a note when a call passes arguments that are not in the schema, so keep every accepted argument in the schema.

### State of the Blockbuster and Aperture work

This work (originally planned as 1.2.0) aimed at full Blockbuster and Aperture access. It was stopped early; the Blockbuster tools are unchanged since 1.1.0. Version 1.2.0 instead added the agent convenience tools listed in Part 1.

Done:

- Gradle build.
- `BlockbusterTools` was split into `BbSceneTools` and `BbRecordTools`. `bb_record_frames` and `bb_scene_build` moved there from `FilmTools`, so they no longer need Minema.

Not done: every new tool below, and the three fixes.

`wip/1.2.0/` holds three unfinished helper classes. They are outside the source set and do not compile as they are, because they call classes that were never written (`BbRecordEdit`, a `BbRecordTools.store(Record, JsonObject)` helper and others).

| File | Intended role |
|---|---|
| `BbRecordFrames.java` | Frame to JSON codec and frame math. |
| `BbActionUtil.java` | Actions by registry name and NBT, listing, spatial transforms. |
| `ApertureBuild.java` | Shot list to native Aperture profile JSON. |

`docs/API_DIGEST.md` is an API reference for Blockbuster 2.7.2, Aperture 1.8.3, Metamorph 1.4, McLib 2.4.3 and Minema 3.7.1, written from their sources with file references and recipes. It was not compiled. The jars on the classpath are one patch version older for Blockbuster and Aperture, so trust the compiler over the digest.

Fixes still to make (causes are in section 0 of the digest):

| Problem | Fix |
|---|---|
| Saving an existing scene respawns its actors and marks it playing | Load with `scenes.load(name)` or save with `save(name, scene, false)` |
| Overwritten recordings stay cached on clients | `manager.records.put(name, record)` then `RecordUtils.saveRecord(record)` |
| `goto` does nothing on a stopped scene | Spawn the scene at the tick first |

Planned tools:

| Area | Tools |
|---|---|
| Recordings | `bb_record_list`, `bb_record_get`, `bb_record_edit`, `bb_record_actions`, `bb_action_types`, `bb_record_manage`, `bb_record_player`, and `look_at`, `jump`, ground snapping and actions in `bb_record_create` |
| Scenes | `bb_scene_edit`, `bb_scene_manage`, `bb_scene_status`, and pause, resume, reload in `bb_scene_control` |
| Actors and props | `bb_actor_spawn`, `bb_actor_list`, `bb_actor_edit`, `bb_model_block` |
| Morphs and assets | `morph_list`, `morph_check`, `morph_player`, `bb_assets` |
| Aperture | `aperture_list`, `aperture_get`, `aperture_save`, `aperture_manage`, `aperture_build`, `aperture_sample`, `aperture_control`, `aperture_preview` |
| Filming | `film_shoot` (Minema, Aperture profile and scene in sync, one call), `film_help` |

Facts that shape those tools:

- Server code can only start an Aperture profile at tick 0. Starting at another tick and stopping are client-side (`ClientProxy.runner`).
- Aperture's look, follow and orbit modifiers resolve entities on the client only.
- A stopped scene is dropped from Blockbuster's manager every tick. Never keep a `Scene` object between calls.
- Actions run on the server only. Clients receive frames.
- Blockbuster 2.7 has two serialization bugs of its own: `Frame.toNBT` writes `motionX` into all three motion keys, and `ItemUseBlockAction.toNBT` writes `hitX` into all three hit keys.

---

## Part 3. Mineflayer MCP (`mineflayer-mcp/`)

A separate Node.js MCP server in the same repository. It does not use the mod: it joins any vanilla-protocol server as a Mineflayer bot that an agent plays through text tools. User documentation, install commands and the tool list are in `mineflayer-mcp/README.md`.

- The npm package is defined by `package.json` in the repository root (so `npx github:ananaskonw/knt` works); the code is in `mineflayer-mcp/`. Node.js 22+, CommonJS, no build step.
- `npm install`, then `npm test` (stdio smoke test, no Minecraft server needed). Run it with `node mineflayer-mcp/cli.js`, or `--http 3927` for the HTTP transport.
- `src/session.js` owns the bot, the event log, the single running task and the reflexes. `src/actions.js` holds shared helpers. `src/tools/*.js` define the tools. `src/server.js` does the MCP wiring and argument checking.
- A tool is `{ name, description, inputSchema, handler }`. The handler returns text and throws `ToolError` with a message that tells the model how to fix the call. Anything that walks or takes time goes through `session.runTask`, which also makes it cancellable.
- In stdio mode stdout belongs to the protocol: log with `console.error` only.
- Do not create directories named `bin`, `build`, `out`, `run` or `logs`: `.gitignore` excludes them for the mod.
