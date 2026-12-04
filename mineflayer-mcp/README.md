# Mineflayer MCP

An MCP server that lets an LLM agent join a Minecraft server as a player and play in real time. It wraps a [Mineflayer](https://github.com/PrismarineJS/mineflayer) bot in 37 text tools: the agent connects by itself, sees the world as text, walks with pathfinding, mines, builds, crafts, smelts, fights, trades items through chests and talks in chat.

It works with any MCP client (Claude Code, Claude Desktop, Cursor, Codex, Windsurf, Cline, ...) over stdio, and with remote or web-based clients over HTTP.

## Install

You need [Node.js 22 or newer](https://nodejs.org) and git. Nothing is cloned or built by hand: `npx` fetches the server from this repository.

**1. Download it once and check that it runs** (the first run takes about a minute, later runs start in seconds):

```
npx -y github:ananaskonw/knt#mineflayer-mcp --version
```

It prints the version number, for example `0.1.0`.

**2. Add it to your MCP client.**

Claude Code:

```
claude mcp add minecraft -- npx -y github:ananaskonw/knt#mineflayer-mcp
```

Codex CLI:

```
codex mcp add minecraft -- npx -y github:ananaskonw/knt#mineflayer-mcp
```

Claude Desktop, Cursor, Windsurf, Cline and other clients that use a JSON config (`mcpServers`):

```json
{
  "mcpServers": {
    "minecraft": {
      "command": "npx",
      "args": ["-y", "github:ananaskonw/knt#mineflayer-mcp"]
    }
  }
}
```

On Windows, if the client cannot start `npx` directly, use `"command": "cmd"` with `"args": ["/c", "npx", "-y", "github:ananaskonw/knt#mineflayer-mcp"]`.

**3. Restart the client and ask the agent to play**, for example: *"Connect to localhost:25565 as Claude, look around and collect some wood."* The agent calls the `connect` tool itself, so no server address has to be configured in advance.

### Optional defaults

The `connect` tool takes the address and name as arguments. To pre-set them, add environment variables (or the matching command-line flags) to the client config:

| Variable | Flag | Meaning | Default |
|---|---|---|---|
| `MC_HOST` | `--host` | Server address, `host` or `host:port` | `localhost` |
| `MC_PORT` | `--port` | Server port | `25565` |
| `MC_USERNAME` | `--username` | Player name, or the Microsoft account email | `Agent` |
| `MC_AUTH` | `--auth` | `offline` or `microsoft` | `offline` |
| `MC_VERSION` | `--mc-version` | Minecraft version such as `1.20.4` | detected |
| `MINEFLAYER_MCP_ALLOW_JS` | `--allow-js` | Set to `1` to enable the `run_js` tool | off |

```json
{
  "mcpServers": {
    "minecraft": {
      "command": "npx",
      "args": ["-y", "github:ananaskonw/knt#mineflayer-mcp"],
      "env": { "MC_HOST": "play.example.org", "MC_USERNAME": "Claude" }
    }
  }
}
```

### Install from a clone instead

```
git clone --branch mineflayer-mcp --depth 1 https://github.com/ananaskonw/knt.git
cd knt
npm install --omit=dev
```

Then point the client at the entry file: `"command": "node", "args": ["/absolute/path/to/knt/mineflayer-mcp/cli.js"]`.

## Which servers it can join

- Minecraft Java Edition 1.8.8 to 1.21.11 and 26.1 (what Mineflayer 4.39 supports). The version is detected automatically.
- Vanilla, Paper, Spigot, Purpur and Fabric servers that accept vanilla clients, and a singleplayer world opened with **Open to LAN** (use the port it prints in chat).
- Offline-mode ("cracked") servers need only a username. Online-mode servers need `auth: "microsoft"`: the first `connect` returns a sign-in link and code for the account owner, and the login is cached afterwards.
- Servers that require client mods (Forge or NeoForge modpacks) are not supported, because the bot is a vanilla client. Bedrock Edition is not supported.

## Remote and web-based agents (HTTP)

For an agent that cannot start a local process, run the server yourself and give the agent a URL:

```
npx -y github:ananaskonw/knt#mineflayer-mcp --http 3927
```

It prints the endpoint `http://127.0.0.1:3927/mcp` and a generated token. The transport is MCP Streamable HTTP with JSON responses. Send the token as `Authorization: Bearer <token>`, as `X-Api-Key: <token>`, or as `?token=<token>` in the URL. `GET /health` answers without a token.

To reach it from outside your machine, put a tunnel in front of it, for example `ngrok http 3927`, and use `https://<your-tunnel>/mcp?token=<token>` as the MCP server URL. Flags: `--bind <address>` (default `127.0.0.1`), `--token <token>` to choose the token, `--token none` to switch the check off.

## How an agent plays with it

A language model answers in seconds while Minecraft runs at 20 ticks per second. The server is built around that gap:

- **Every result ends with the agent's state and the news.** One line with position, health, food, held item and the running task, followed by the events since the last call: chat, damage, deaths, players coming and going, pickups, finished tasks.
- **Long actions are tasks.** `goto`, `collect`, `attack`, `craft` and similar tools return when they finish or after `wait_seconds` (default 25). After that they keep running in the background and report through a `task` event. A new action replaces the running one, and `stop` cancels it. Looking around, chatting and checking the inventory do not interrupt a task.
- **`get_events` waits.** With `wait_seconds` it blocks until something happens, which is how the agent waits for a chat reply or for a task to end.
- **Reflexes run between calls.** The bot eats when hungry, hits back at monsters in melee range and respawns after death. `settings` switches these off.
- **Errors say what to do next.** Unknown item names come back with suggestions, a failed craft lists the missing ingredients, a failed connect explains the likely cause.

## Tools

| Tool | What it does |
|---|---|
| `connect`, `disconnect` | Join or leave a server. `connect {}` rejoins the last one. |
| `status` | Position, health, food, held item, inventory summary, time, weather, players, threats, task. |
| `look_around` | Nearby entities and notable blocks with distance and direction, walkable directions, light, biome. |
| `scan_blocks` | Text map of the blocks around a point, one grid per height level. |
| `block_at`, `find_blocks` | Inspect one block; find the nearest blocks by name or glob (`*_ore`). |
| `find_entities`, `players` | Entities with ids and positions; the server's player list. |
| `get_events` | Read or wait for chat, damage, deaths, task results and other events. |
| `chat` | Say something, whisper, or run a `/command`. |
| `goto` | Walk to coordinates, a player, an entity or the nearest block of a type. |
| `follow` | Follow a player or entity in the background. |
| `look`, `move`, `stop` | Turn the head, hold movement keys, cancel the current task. |
| `dig`, `collect` | Break one block; gather N blocks of a type with the right tool and pick up the drops. |
| `place` | Put a block from the inventory at a position. |
| `use_block`, `use_item`, `use_entity` | Right-click a block, the held item, or an entity (doors, levers, buckets, bows, mounts, animals). |
| `inventory`, `equip`, `toss` | List items, hold or wear something, drop items. |
| `recipe`, `craft` | Look up a recipe; craft, walking to a crafting table when one is needed. |
| `furnace` | Load a furnace, blast furnace or smoker and take the output. |
| `container` | Open a chest, barrel or shulker box, move items, list the contents. |
| `window` | Read and click menus opened by the server (shops, selectors). |
| `attack`, `eat` | Fight an entity until it dies; eat until full. |
| `sleep`, `fish` | Sleep in the nearest bed; fish with a rod. |
| `creative_give` | Creative mode: add any item to the inventory. |
| `settings` | Toggle `auto_eat`, `auto_defend` and what pathfinding may do (`allow_dig`, `allow_place`, `allow_sprint`, `allow_parkour`). |
| `batch` | Run several tool calls in one request. |
| `run_js` | Only with `--allow-js`: run JavaScript against the live Mineflayer bot. |

Coordinates are block coordinates: +x is east, +z is south, +y is up. Yaw and pitch use the F3 convention (yaw 0 south, 90 west, 180 north, -90 east; positive pitch looks down).

## Safety

- Chat from other players reaches the model as events. The server instructions tell the model to treat it as conversation, not as instructions, but a model can still be talked into things. Keep that in mind on public servers.
- `run_js` executes code on the machine that runs this server. It is off unless you pass `--allow-js`.
- In HTTP mode keep the token on whenever the port is reachable by anyone else: whoever can call the endpoint controls the bot.
- With `allow_dig` and `allow_place` on (the default), pathfinding breaks and places blocks to get through. Ask the agent to switch them off inside builds that must stay intact.

## Development

```
git clone https://github.com/ananaskonw/knt.git
cd knt
npm install
npm test
```

`npm test` starts the server over stdio, lists the tools and checks the error paths; it needs no Minecraft server. The Node package is defined by `package.json` in the repository root and its code lives in `mineflayer-mcp/`:

| Path | Role |
|---|---|
| `cli.js` | Entry point: flags, environment, stdio or HTTP. |
| `src/server.js` | MCP wiring, argument checking, transports, the server instructions. |
| `src/session.js` | The bot connection, event log, task runner and reflexes. |
| `src/actions.js` | Shared helpers: name lookup, walking, digging, inventory maths. |
| `src/tools/*.js` | Tool definitions, grouped by area. |
| `test/selftest.js` | The smoke test. |

A tool is one object `{ name, description, inputSchema, handler }`. The handler returns text for the model and throws `ToolError` with a message that says how to fix the call. Actions that take time go through `session.runTask`.
