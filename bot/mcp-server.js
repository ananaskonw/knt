/* Mineflayer MCP server: JSON-RPC over HTTP on :3000/mcp */
const http = require('http')
const mineflayer = require('mineflayer')
const { pathfinder, Movements, goals: { GoalNear, GoalBlock, GoalGetToBlock, GoalLookAtBlock } } = require('mineflayer-pathfinder')
const { plugin: collectblock } = require('mineflayer-collectblock')
const { loader: autoEat } = require('mineflayer-auto-eat')

const bot = mineflayer.createBot({
  host: 'privatetest.aternos.me',
  username: 'GLM_5_3_Flash',
  version: '1.20.1',
})
bot.loadPlugin(pathfinder)
bot.loadPlugin(collectblock)
bot.loadPlugin(autoEat)
bot.loadPlugin(require('mineflayer-tool').plugin)

const sleep = ms => new Promise(r => setTimeout(r, ms))
function count(name) {
  return bot.inventory.items().filter(i => i.name === name).reduce((s, i) => s + i.count, 0)
}
function invSummary() {
  return bot.inventory.items().map(i => ({ slot: i.slot, name: i.name, count: i.count }))
}
function entitySummary(e) {
  return {
    id: e.id, name: e.name, type: e.type, kind: e.kind,
    pos: [round(e.position.x), round(e.position.y), round(e.position.z)],
    health: e.health, height: e.height,
  }
}
const round = n => Math.round(n * 10) / 10
function nearbyEntities(radius = 64) {
  return Object.values(bot.entities)
    .filter(e => e !== bot.entity && e.position && e.position.distanceTo(bot.entity.position) < radius)
    .map(entitySummary)
}
function status() {
  return {
    phase: 'connected',
    pos: [round(bot.entity.position.x), round(bot.entity.position.y), round(bot.entity.position.z)],
    yaw: round(bot.entity.yaw), pitch: round(bot.entity.pitch),
    health: bot.health, food: bot.food, xp: bot.experience.points,
    gamemode: bot.game.gameMode, dimension: bot.game.dimension,
    timeOfDay: bot.time.timeOfDay, isRaining: bot.isRaining,
    heldItem: bot.heldItem ? bot.heldItem.name + 'x' + bot.heldItem.count : null,
    inventory: invSummary(),
    players: Object.values(bot.players).map(p => ({ name: p.username, pos: p.entity ? entitySummary(p.entity).pos : null })),
    nearby: nearbyEntities(48),
  }
}
function setMovements() {
  const mv = new Movements(bot)
  mv.allow1by1towers = true
  mv.allowSprinting = true
  mv.canDig = true
  mv.blocksToAvoid.delete(bot.registry.blocksByName.lava)
  bot.pathfinder.setMovements(mv)
}
async function goto(x, y, z, range = 0) {
  setMovements()
  const goal = range > 0 ? new GoalNear(x, y, z, range) : new GoalBlock(x, y, z)
  try {
    await Promise.race([
      bot.pathfinder.goto(goal),
      sleep(240000).then(() => { throw new Error('goto timeout 240s') })
    ])
  } catch (e) { bot.pathfinder.stop(); throw e }
  return { pos: entitySummary(bot.entity).pos }
}
const V = require('vec3')
async function digBlock(x, y, z) {
  const block = bot.blockAt(new V(x, y, z))
  if (!block) throw new Error('unloaded block')
  try {
    await bot.collectBlock.collect(block)
  } catch (e) {
    try { await bot.tool.equipForBlock(block) } catch (e2) {}
    await bot.dig(block)
  }
  await sleep(150)
  let drops = bot.nearestEntity(e => e.name === 'item' && e.position.distanceTo(block.position) < 3)
  if (drops) {
    try { await goto(Math.floor(drops.position.x), Math.floor(drops.position.y), Math.floor(drops.position.z), 0) } catch (e) {}
  }
  drops = bot.nearestEntity(e => e.name === 'item' && e.position.distanceTo(bot.entity.position) < 3)
  if (drops) {
    try { await bot.collectBlock.collect(drops) } catch (e) {}
  }
  return { dug: block.name }
}
async function mineBlocks(name, qty) {
  const positions = bot.findBlocks({ matching: b => b.name === name, maxDistance: 64, count: qty })
  if (!positions.length) throw new Error('no ' + name + ' within 64')
  const blocks = positions.map(p => bot.blockAt(p)).filter(Boolean)
  try {
    const items = await bot.collectBlock.collect(blocks)
    return { collected: (items || []).map(i => i.name + 'x' + i.count), got: count(name) }
  } catch (e) {
    return { partial: true, error: e.message, got: count(name) }
  }
}

// Manual crafting: place ingredients via explicit clicks, then grab the result.
// bot.craft loses materials on this server, so every click is verified.
async function craftManual(name, qty = 1) {
  const item = bot.registry.itemsByName[name]
  if (!item) throw new Error('unknown item ' + name)
  await clearGrid(bot.inventory)
  for (let n = 0; n < qty; n++) {
    const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
    let recipes = bot.recipesAll(item.id, null, table)
    if (!recipes.length) throw new Error('no recipe known for ' + name)
    let recipe = recipes.find(r => !r.requiresTable && r.delta.every(d => bot.inventory.count(d.id, d.metadata) + d.count >= 0))
    let win
    if (recipe) {
      win = bot.inventory
    } else {
      recipe = recipes.find(r => r.delta.every(d => bot.inventory.count(d.id, d.metadata) + d.count >= 0))
      if (!recipe || !table) throw new Error('cannot craft ' + name + ': no table or missing materials')
      await goto(table.position.x, table.position.y, table.position.z, 3)
      win = await bot.openBlock(table)
    }
    const w = recipe.w || recipe.inShape && recipe.inShape[0].length
    const gridW = recipe.requiresTable ? 3 : 2
    // determine slot positions in the window grid
    const gridOffset = recipe.requiresTable ? 1 : 1
    const resultSlot = 0
    const ingredients = recipe.delta.filter(d => d.count < 0)
    // put one ingredient item into the correct grid cells
    if (recipe.inShape) {
      for (let row = 0; row < recipe.inShape.length; row++) {
        const line = recipe.inShape[row]
        for (let col = 0; col < line.length; col++) {
          const cell = line[col]
          if (!cell || cell.id === -1) continue
          await placeOne(win, cell.id, cell.metadata, gridOffset + row * gridW + col)
        }
      }
    } else {
      // shapeless: one item per delta entry
      let cell = 0
      for (const ing of ingredients) {
        await placeOne(win, ing.id, ing.metadata, gridOffset + cell)
        cell++
      }
    }
    // take the result
    const before = count(name)
    await bot.putAway(resultSlot)
    await bot._syncWindow(win).catch(() => {})
    await bot.closeWindow(win)
    await clearGrid(bot.inventory)
    await sleep(200)
    if (count(name) <= before) throw new Error('craft of ' + name + ' did not produce items')
  }
  return { crafted: name, count: count(name) }
}

async function placeOne(win, itemId, meta, destSlot) {
  const src = win.slots.findIndex((s, i) => i >= win.inventoryStart && s && s.type === itemId && (meta == null || s.metadata === meta))
  if (src < 0) throw new Error('missing ingredient item id ' + itemId)
  const stack = win.slots[src]
  await bot.clickWindow(src, 0, 0) // pick up stack
  const need = 1 // recipe cell wants one item; right click places one per click
  let placed = 0
  while (placed < need) {
    await bot.clickWindow(destSlot, 1, 0) // right click places one
    placed++
  }
  await bot.clickWindow(src, 0, 0) // return remainder
  await bot._syncWindow(win).catch(() => {})
}
async function clearGrid(win) {
  // return anything stuck in the crafting grid (slots 1..inventoryStart-1) to the inventory
  for (let i = 1; i < win.inventoryStart; i++) {
    if (win.slots[i]) await bot.putAway(i).catch(() => {})
  }
  await bot._syncWindow(win).catch(() => {})
}
async function placeBlock(x, y, z) {
  const target = bot.blockAt(new (require('vec3'))(x, y, z))
  if (!target) throw new Error('unloaded target')
  // reference block: nearest solid neighbor below/side
  const dirs = [[0, -1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0]]
  for (const d of dirs) {
    const ref = bot.blockAt(new V(x + d[0], y + d[1], z + d[2]))
    if (ref && ref.boundingBox !== 'empty') {
      await bot.placeBlock(ref, new V(-d[0], -d[1], -d[2]))
      return { placed: true, ref: ref.name }
    }
  }
  throw new Error('no reference block adjacent to target')
}
async function attackEntity(nameOrId, range = 64) {
  let e
  if (typeof nameOrId === 'number') e = bot.entities[nameOrId]
  else {
    const cands = nearbyEntities(range).filter(x => x.name === nameOrId)
    if (!cands.length) throw new Error('no entity named ' + nameOrId + ' within ' + range)
    e = bot.entities[cands[0].id]
  }
  setMovements()
  // path to melee range then hit
  try { await bot.pathfinder.goto(new GoalNear(e.position.x, e.position.y, e.position.z, 2)) } catch (err) {}
  await bot.lookAt(e.position.offset(0, e.height * 0.6, 0), true)
  await bot.attack(e)
  return { attacked: e.name, entity: entitySummary(e) }
}
async function equip(name) {
  const item = bot.inventory.findInventoryItem(name, null)
  if (!item) throw new Error('no ' + name + ' in inventory')
  await bot.equip(item, 'hand')
  return { equipped: name }
}
async function craft(name, qty = 1) {
  const item = bot.registry.itemsByName[name]
  if (!item) throw new Error('unknown item ' + name)
  const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
  let recipes = bot.recipesFor(item.id, null, 1, null)
  let useTable = null
  if (!recipes.length && table) {
    recipes = bot.recipesFor(item.id, null, 1, table)
    useTable = table
  }
  if (!recipes.length) throw new Error('no recipe for ' + name + (table ? '' : ' (no crafting table nearby)'))
  await bot.craft(recipes[0], qty, useTable)
  return { crafted: name, count: count(name) }
}
async function smelt(inputName, fuelName) {
  const f = bot.findBlock({ matching: b => b.name === 'furnace', maxDistance: 32 })
  if (!f) throw new Error('no furnace within 32')
  const fu = await bot.openFurnace(f)
  const input = bot.inventory.findInventoryItem(inputName, null)
  const fuel = bot.inventory.findInventoryItem(fuelName, null)
  if (input) await fu.putInput(input)
  if (fuel) await fu.putFuel(fuel)
  // wait up to 30s for smelting to finish, then take the output
  for (let t = 0; t < 60 && !fu.outputItem; t++) await sleep(500)
  const res = { fuel: fu.fuelItem && fu.fuelItem.name, input: fu.inputItem && fu.inputItem.name, output: fu.outputItem && fu.outputItem.name }
  try { if (fu.outputItem) await fu.takeOutput() } catch (e) {}
  fu.close()
  return res
}
async function chat(text) { bot.chat(text); return { sent: text } }
async function eat() {
  const food = bot.inventory.items().filter(i => i.name.includes('cooked') || i.name.includes('bread') || i.name.includes('apple') || i.name.includes('carrot') || i.name.includes('potato'))[0]
  if (!food) throw new Error('no food')
  await bot.equip(food, 'hand')
  await bot.consume()
  return { ate: food.name, food: bot.food }
}
async function lookAt(x, y, z) {
  await bot.lookAt(new (require('vec3'))(x, y, z), true)
  return { yaw: round(bot.entity.yaw), pitch: round(bot.entity.pitch) }
}
async function inspect(x, y, z) {
  const b = bot.blockAt(new (require('vec3'))(x, y, z))
  if (!b) throw new Error('unloaded block')
  return { name: b.name, pos: [x, y, z], boundingBox: b.boundingBox, solid: b.solid, shapes: b.shapes ? true : false }
}
async function findBlocks(name, maxDistance = 64, count = 32) {
  const found = bot.findBlocks({ matching: b => b.name === name, maxDistance, count }).map(p => [p.x, p.y, p.z])
  return { blocks: found }
}
async function dropAll(name) {
  const items = name ? bot.inventory.items().filter(i => i.name === name) : bot.inventory.items()
  for (const it of items) await bot.tossStack(it)
  return { dropped: items.length }
}
async function pillar(times) {
  await equip('cobblestone')
  for (let i = 0; i < times; i++) {
    bot.setControlState('jump', true)
    await sleep(320)
    const feet = bot.entity.position
    const target = new V(Math.floor(feet.x), Math.floor(feet.y - 1), Math.floor(feet.z))
    let ref = bot.blockAt(target.offset(0, -1, 0))
    if (!ref || !ref.boundingBox || ref.boundingBox === 'empty') {
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const rb = bot.blockAt(target.offset(dx, 0, dz))
        if (rb && rb.boundingBox === 'block') { ref = rb; break }
      }
    }
    if (ref) { try { await bot.placeBlock(ref, target) } catch (e) {} }
    bot.setControlState('jump', false)
    await sleep(250)
  }
  return { pos: [round(bot.entity.position.x), round(bot.entity.position.y), round(bot.entity.position.z)] }
}

const tools = {
  debug_table: { desc: 'Debug: open nearest crafting table, dump its slots, close it.', args: {}, fn: async () => {
    const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
    if (!table) return { table: false }
    await goto(table.position.x, table.position.y, table.position.z, 3)
    const win = await bot.openBlock(table)
    await sleep(300)
    const out = { table: true, pos: [table.position.x, table.position.y, table.position.z], inventoryStart: win.inventoryStart, slots: win.slots.map((s, i) => s ? [i, s.name, s.count] : null).filter(Boolean) }
    await bot.closeWindow(win)
    return out
  } },
  debug_window: { desc: 'Debug: dump inventory window slots and recipe deltas for item name.', args: { name: 'string?' }, fn: a => {
    const out = { inventoryStart: bot.inventory.inventoryStart, inventoryEnd: bot.inventory.inventoryEnd, slots: bot.inventory.slots.map((s, i) => s ? [i, s.name, s.count, s.type, s.metadata] : null).filter(Boolean) }
    if (a.name) {
      const item = bot.registry.itemsByName[a.name]
      out.recipes = bot.recipesAll(item.id, null, null).slice(0, 5).map(r => ({ requiresTable: r.requiresTable, inShape: r.inShape, delta: r.delta.map(d => [d.id, bot.registry.itemsArray[d.id] ? bot.registry.itemsArray[d.id].name : d.id, d.count]) }))
    }
    return out
  } },
  debug_recipes: { desc: 'Debug: count and describe recipes for item name.', args: { name: 'string' }, fn: a => {
    const item = bot.registry.itemsByName[a.name]
    const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
    const rs = bot.recipesFor(item.id, null, 1, table)
    return { table: !!table, count: rs.length, sample: rs.slice(0, 3).map(r => ({ requiresTable: r.requiresTable, inShape: r.inShape, ingredients: r.ingredients && r.ingredients.map(i => i.name) })) }
  } },
  debug_items: { desc: 'Debug: list all entities within 8 blocks of the bot.', args: {}, fn: () => {
    const items = Object.values(bot.entities).filter(e => e.position.distanceTo(bot.entity.position) < 8)
    return { count: items.length, items: items.map(e => [e.id, e.name, e.displayName, Math.round(e.position.x * 10) / 10, Math.round(e.position.y * 10) / 10, Math.round(e.position.z * 10) / 10]) }
  } },
  status: { desc: 'Full game state: position, health, food, inventory, nearby entities, players, time.', args: {}, fn: () => status() },
  goto: { desc: 'Walk to block coordinates x,y,z with optional range (GoalNear). Returns new position.', args: { x: 'int', y: 'int', z: 'int', range: 'int?' }, fn: a => goto(a.x, a.y, a.z, a.range || 0) },
  inspect: { desc: 'Read the block at x,y,z: name, solid.', args: { x: 'int', y: 'int', z: 'int' }, fn: a => inspect(a.x, a.y, a.z) },
  find_blocks: { desc: 'Find up to count positions of block name within maxDistance.', args: { name: 'string', maxDistance: 'int?', count: 'int?' }, fn: a => findBlocks(a.name, a.maxDistance || 64, a.count || 32) },
  dig_block: { desc: 'Dig single block at x,y,z.', args: { x: 'int', y: 'int', z: 'int' }, fn: a => digBlock(a.x, a.y, a.z) },
  mine_blocks: { desc: 'Pathfind to and collect qty of block name (collectblock).', args: { name: 'string', qty: 'int' }, fn: a => mineBlocks(a.name, a.qty) },
  place_block: { desc: 'Place held item at x,y,z (needs adjacent solid block).', args: { x: 'int', y: 'int', z: 'int' }, fn: a => placeBlock(a.x, a.y, a.z) },
  equip: { desc: 'Equip item name to main hand.', args: { name: 'string' }, fn: a => equip(a.name) },
  craft: { desc: 'Craft qty of item name (verified manual clicking; opens nearby crafting table if needed).', args: { name: 'string', qty: 'int?' }, fn: a => craftManual(a.name, a.qty || 1) },
  craft_builtin: { desc: 'Craft via mineflayer built-in bot.craft (may lose items on this server).', args: { name: 'string', qty: 'int?' }, fn: a => craft(a.name, a.qty || 1) },
  smelt: { desc: 'Open nearest furnace, put input/fuel item names, wait, take output.', args: { input: 'string', fuel: 'string?' }, fn: a => smelt(a.input, a.fuel || 'coal') },
  attack: { desc: 'Path to and attack nearest entity by name or numeric id.', args: { entity: 'string|number', range: 'int?' }, fn: a => attackEntity(a.entity, a.range || 64) },
  chat: { desc: 'Send a chat line or command (prefix with /).', args: { text: 'string' }, fn: a => chat(a.text) },
  eat: { desc: 'Eat first available food item.', args: {}, fn: () => eat() },
  look_at: { desc: 'Look at x,y,z.', args: { x: 'num', y: 'num', z: 'num' }, fn: a => lookAt(a.x, a.y, a.z) },
  drop_all: { desc: 'Toss items by name (or all if omitted).', args: { name: 'string?' }, fn: a => dropAll(a.name) },
  pillar: { desc: 'Jump and place cobblestone below the bot times times, climbing straight up.', args: { times: 'int' }, fn: a => pillar(a.times || 1) },
}

const VERSION = '2.0'
async function handleRpc(msg) {
  const { id, method, params } = msg
  const reply = (result, error) => ({ jsonrpc: '2.0', id, ...(error ? { error } : { result }) })
  try {
    if (method === 'initialize')
      return reply({ protocolVersion: params && params.protocolVersion || VERSION, capabilities: { tools: {} }, serverInfo: { name: 'mineflayer-mcp', version: VERSION } })
    if (method === 'notifications/initialized' || method.startsWith('notifications/')) return null
    if (method === 'ping') return reply({})
    if (method === 'tools/list')
      return reply({ tools: Object.entries(tools).map(([name, t]) => ({ name, description: t.desc, inputSchema: { type: 'object', properties: Object.fromEntries(Object.entries(t.args).map(([k, v]) => [k.replace('?$', ''), { type: 'string' }])) } })) })
    if (method === 'tools/call') {
      const { name, arguments: args } = params
      const t = tools[name]
      if (!t) return reply(null, { code: -32602, message: 'unknown tool ' + name })
      const result = await t.fn(args || {})
      return reply({ content: [{ type: 'text', text: JSON.stringify(result) }] })
    }
    return reply(null, { code: -32601, message: 'unknown method ' + method })
  } catch (e) {
    return reply({ content: [{ type: 'text', text: 'ERROR: ' + e.message }], isError: true })
  }
}

http.createServer((req, res) => {
  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' })
    res.end(JSON.stringify({ ok: !!bot.entity.position, tools: Object.keys(tools).length, spawned: bot.entity ? true : false }))
    return
  }
  let body = ''
  req.on('data', c => body += c)
  req.on('end', async () => {
    try {
      const msgs = JSON.parse(body)
      const list = Array.isArray(msgs) ? msgs : [msgs]
      const replies = (await Promise.all(list.map(handleRpc))).filter(Boolean)
      res.writeHead(200, { 'Content-Type': 'application/json' })
      res.end(JSON.stringify(Array.isArray(msgs) ? replies : replies[0] || {}))
    } catch (e) {
      res.writeHead(400); res.end(JSON.stringify({ error: e.message }))
    }
  })
}).listen(3000, () => console.log('MCP server on :3000'))

bot.on('messagestr', m => console.log('CHAT>', m))
bot.on('death', () => console.log('DIED at', bot.entity && bot.entity.position.toString()))
bot.on('kicked', r => { console.log('KICKED', r); process.exit(1) })
bot.on('error', e => console.log('ERR', e.message))
