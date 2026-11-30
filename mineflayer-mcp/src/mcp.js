#!/usr/bin/env node
// Minimal MCP (Model Context Protocol) stdio server: newline-delimited JSON-RPC 2.0.
// Exposes the mineflayer tool set from core.js to any MCP client.
const readline = require('readline')
const { Core } = require('./core')

const core = new Core()
const PROTOCOL = '2024-11-05'

const tools = [
  ['connect', 'Connect the bot to the configured Minecraft server and wait for spawn.', {}],
  ['state', 'Current position, health, food, dimension, time, players and inventory.', {}],
  ['say', 'Send a chat message.', { message: { type: 'string' } }, ['message']],
  ['run', 'Run a server command such as /home or /spawn (include the slash).', { command: { type: 'string' } }, ['command']],
  ['goto', 'Walk to coordinates, or to a player. range > 1 stops nearby instead of on the block.', { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' }, player: { type: 'string' }, range: { type: 'number' } }, []],
  ['follow', 'Follow a player for a number of seconds.', { player: { type: 'string' }, distance: { type: 'number' }, seconds: { type: 'number' } }, ['player']],
  ['stopPathing', 'Cancel the current pathfinding goal and movement.', {}, []],
  ['look', 'Look at coordinates, an entity id, or a raw yaw/pitch.', { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' }, yaw: { type: 'number' }, pitch: { type: 'number' }, entityId: { type: 'number' } }, []],
  ['dig', 'Mine the block at coordinates.', { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' } }, ['x', 'y', 'z']],
  ['digNear', 'Find and mine up to count blocks of a type within radius.', { block: { type: 'string' }, count: { type: 'number' }, radius: { type: 'number' } }, ['block']],
  ['place', 'Place an item against the block below the target position.', { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' }, item: { type: 'string' }, face: { type: 'array', items: { type: 'number' } } }, ['x', 'y', 'z']],
  ['equip', 'Equip an item to hand, off-hand, head, torso, legs or feet.', { item: { type: 'string' }, destination: { type: 'string' } }, ['item']],
  ['craft', 'Craft an item, placing a crafting table automatically when the recipe needs one.', { item: { type: 'string' }, count: { type: 'number' } }, ['item']],
  ['eat', 'Eat the best food in the inventory.', {}, []],
  ['attack', 'Chase and attack the nearest entity of a type (or one entity id) until it dies.', { entityType: { type: 'string' }, entityId: { type: 'number' }, maxDistance: { type: 'number' }, timeout: { type: 'number' } }, []],
  ['entities', 'List nearby entities with id, name, distance and position.', { type: { type: 'string' }, radius: { type: 'number' } }, []],
  ['findBlocks', 'List the nearest blocks of a type.', { block: { type: 'string' }, radius: { type: 'number' }, limit: { type: 'number' } }, ['block']],
  ['collectItems', 'Walk over dropped items within radius to pick them up.', { radius: { type: 'number' } }, []],
  ['activateBlock', 'Right-click a block, for example a furnace or chest.', { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' } }, ['x', 'y', 'z']],
  ['sleep', 'Walk to the nearest bed and sleep.', {}, []],
  ['wait', 'Wait a number of milliseconds.', { ms: { type: 'number' } }, ['ms']]
].map(([name, description, properties, required]) => ({
  name,
  description,
  inputSchema: { type: 'object', properties, required }
}))

function reply(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n')
}

async function handle(request) {
  const { id, method, params } = request
  try {
    if (method === 'initialize') {
      return reply({
        jsonrpc: '2.0',
        id,
        result: {
          protocolVersion: PROTOCOL,
          capabilities: { tools: {} },
          serverInfo: { name: 'mineflayer-mcp', version: '1.0.0' }
        }
      })
    }
    if (method === 'tools/list') return reply({ jsonrpc: '2.0', id, result: { tools } })
    if (method === 'tools/call') {
      const name = params && params.name
      const args = (params && params.arguments) || {}
      if (typeof core[name] !== 'function') throw new Error('unknown tool: ' + name)
      const result = await core[name](args)
      return reply({
        jsonrpc: '2.0',
        id,
        result: { content: [{ type: 'text', text: JSON.stringify(result) }], isError: false }
      })
    }
    if (method === 'ping') return reply({ jsonrpc: '2.0', id, result: {} })
    if (method && method.startsWith('notifications/')) return
    return reply({ jsonrpc: '2.0', id, error: { code: -32601, message: 'unknown method: ' + method } })
  } catch (err) {
    if (id == null) return
    reply({
      jsonrpc: '2.0',
      id,
      result: { content: [{ type: 'text', text: 'error: ' + err.message }], isError: true }
    })
  }
}

const rl = readline.createInterface({ input: process.stdin, terminal: false })
rl.on('line', (line) => {
  const text = line.trim()
  if (!text) return
  let request
  try {
    request = JSON.parse(text)
  } catch (err) {
    return reply({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'parse error' } })
  }
  handle(request)
})
