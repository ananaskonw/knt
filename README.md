# knt

Two ways to let an AI agent work inside Minecraft through MCP.

## Mineflayer MCP: the agent plays as a player

An MCP server that joins any vanilla-protocol Minecraft server (1.8.8 to 1.21.11 and 26.1) as a bot the agent controls in real time: it looks around, walks, mines, builds, crafts, fights and chats. Needs Node.js 22+ and git.

```
npx -y github:ananaskonw/knt#mineflayer-mcp --version
claude mcp add minecraft -- npx -y github:ananaskonw/knt#mineflayer-mcp
```

For other clients add this to the MCP config:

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

Then ask the agent: *"Connect to localhost:25565 as Claude and look around."* Full instructions, HTTP mode and the tool list are in [mineflayer-mcp/README.md](mineflayer-mcp/README.md).

## MCP Bridge: the agent edits the world from inside the game

A Minecraft 1.12.2 Forge mod that runs an MCP server in the game for building, screenshots, Blockbuster scenes and Minema video. See [AGENTS.md](AGENTS.md).
