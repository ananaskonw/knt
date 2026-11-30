/* GLM_5_3_Flash speedrun agent: be first to kill the Ender Dragon (1.20.1) */
const mineflayer = require('mineflayer')
const { pathfinder, Movements, goals: { GoalNear, GoalBlock, GoalGetToBlock } } = require('mineflayer-pathfinder')
const { collectblock } = require('mineflayer-collectblock')
const { loader: autoEat } = require('mineflayer-auto-eat')
const pvp = require('mineflayer-pvp')

const bot = mineflayer.createBot({
  host: 'privatetest.aternos.me',
  username: 'GLM_5_3_Flash',
  version: '1.20.1',
})
bot.loadPlugin(pathfinder)
bot.loadPlugin(collectblock)
bot.loadPlugin(autoEat)
try { bot.loadPlugin(pvp.plugin) } catch (e) { /* optional */ }

let phase = 'boot'
let busy = false
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), phase, ...a)

bot.once('spawn', () => {
  log('spawned at', bot.entity.position.toString(), 'mode', bot.game.gameMode)
  setTimeout(() => tick(), 1000)
})

async function tick() {
  if (busy) return
  busy = true
  try {
    if (phase === 'boot') phase = 'wood'
    if (phase === 'wood') await doWood()
    else if (phase === 'stone') await doStone()
    else if (phase === 'food') await doFood()
    else if (phase === 'iron') await doIron()
    else if (phase === 'diamonds') await doDiamonds()
    else if (phase === 'pearls') await doPearls()
    else if (phase === 'stronghold') await doStronghold()
    else if (phase === 'portal') await doPortal()
    else if (phase === 'end') await doEnd()
  } catch (e) {
    log('TICK_ERROR', e.message)
    await sleep(3000)
  }
  busy = false
  setTimeout(() => tick(), 300)
}

const sleep = ms => new Promise(r => setTimeout(r, ms))

function count(name) {
  return bot.inventory.items().filter(i => i.name === name).reduce((s, i) => s + i.count, 0)
}
function has(name) { return count(name) > 0 }

async function gotoBlock(blockName, range = 96) {
  const ids = Object.keys(bot.registry.blocksByName).filter(n => n === blockName)
  const targets = bot.findBlocks({ matching: b => b.name === blockName, maxDistance: range, count: 64 })
  if (!targets.length) return null
  targets.sort((a, b) => a.distanceTo(bot.entity.position) - b.distanceTo(bot.entity.position))
  const t = targets[0]
  const mv = new Movements(bot)
  mv.allow1by1towers = true
  mv.allowSprinting = true
  bot.pathfinder.setMovements(mv)
  await bot.pathfinder.goto(new GoalGetToBlock(t.x, t.y, t.z))
  return t
}

async function ensureCraft(itemName, qty = 1) {
  const item = bot.registry.itemsByName[itemName]
  let recipes = bot.recipesFor(item.id, null, 1, null)
  for (const r of recipes) {
    if (count(itemName) >= qty) return
    try {
      await bot.craft(r, Math.max(1, Math.ceil(qty / (r.result ? r.result.count : 1))), null)
    } catch (e) { /* try next recipe */ }
  }
}

async function gatherWood() {
  const targets = bot.findBlocks({ matching: b => b.name.endsWith('_log'), maxDistance: 96, count: 128 })
  if (!targets.length) throw new Error('no logs nearby')
  targets.sort((a, b) => a.distanceTo(bot.entity.position) - b.distanceTo(bot.entity.position))
  const mv = new Movements(bot); mv.allowSprinting = true
  bot.pathfinder.setMovements(mv)
  for (const t of targets.slice(0, 12)) {
    if (count('oak_log') + count('spruce_log') + count('birch_log') + count('dark_oak_log') + count('jungle_log') + count('acacia_log') >= 16) break
    const b = bot.blockAt(t)
    if (!b || !b.name.endsWith('_log')) continue
    try {
      await bot.goto ? null : null
    } catch (e) {}
    try { await bot.pathfinder.goto(new GoalNear(t.x, t.y, t.z, 1)) } catch (e) {}
    try { await bot.dig(b) } catch (e) { log('dig fail', e.message) }
  }
}

async function doWood() {
  log('wood phase; inv', JSON.stringify(bot.inventory.items().map(i => i.name + 'x' + i.count)))
  await gatherWood()
  if (count('oak_log') + count('spruce_log') + count('birch_log') + count('dark_oak_log') + count('jungle_log') + count('acacia_log') >= 8) {
    // craft planks -> table -> wooden pickaxe
    const logs = bot.inventory.items().filter(i => i.name.endsWith('_log'))
    for (const l of logs) { try { await bot.craft(bot.recipesFor(bot.registry.itemsByName[l.name.replace('_log', '_planks')].id, null, 1, null)[0], 4, null) } catch (e) {} }
    await bot.craft(bot.recipesFor(bot.registry.itemsByName.crafting_table.id, null, 1, null)[0], 1, null)
    const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 16 })
    if (!table) { await bot.equip(bot.inventory.findInventoryItem('crafting_table'), 'hand'); await bot.placeBlock(bot.blockAt(bot.entity.position.offset(1, -1, 0)), bot.entity.position.offset(1, 0, 0)) }
    await ensureCraft('wooden_pickaxe', 1)
    phase = 'stone'
  }
}

async function doStone() {
  if (!has('wooden_pickaxe')) { await ensureCraft('wooden_pickaxe', 1); if (!has('wooden_pickaxe')) { phase = 'wood'; return } }
  // dig down to stone and mine 20 cobblestone
  const b = bot.blockAt(bot.entity.position.offset(0, -1, 0))
  if (!b || !b.name.includes('stone') && !b.name.includes('dirt') && !b.name.includes('grass')) return
  if (count('cobblestone') < 20) {
    // find exposed stone first
    const stone = bot.findBlock({ matching: b2 => b2.name === 'stone' || b2.name === 'andesite' || b2.name === 'granite', maxDistance: 32 })
    if (stone) {
      const mv = new Movements(bot); bot.pathfinder.setMovements(mv)
      try { await bot.pathfinder.goto(new GoalNear(stone.position.x, stone.position.y + 1, stone.position.z, 1)) } catch (e) {}
      await bot.dig(stone).catch(() => {})
    } else {
      // dig staircase down
      const below = bot.blockAt(bot.entity.position.offset(0, -1, 0))
      if (below) await bot.dig(below).catch(() => {})
      await sleep(200)
      const ahead = bot.blockAt(bot.entity.position.offset(0, -2, 0))
      if (ahead) await bot.dig(ahead).catch(() => {})
      await bot.look(bot.entity.yaw, -Math.PI / 2, true)
      bot.setControlState('forward', true); bot.setControlState('jump', false)
      await sleep(600); bot.setControlState('forward', false)
    }
  } else {
    await ensureCraft('furnace', 1)
    await ensureCraft('stone_pickaxe', 1)
    await ensureCraft('stone_sword', 1)
    await ensureCraft('stone_axe', 1)
    phase = 'food'
  }
}

async function doFood() {
  // kill nearby animals, cook meat
  const animals = Object.values(bot.entities).filter(e => e.type === 'mob' && ['cow', 'pig', 'sheep', 'chicken'].includes(e.name))
  if (count('cooked_beef') + count('cooked_porkchop') + count('cooked_mutton') + count('cooked_chicken') >= 8 || !animals.length && (count('beef') + count('porkchop') + count('mutton') + count('chicken') === 0)) {
    if (has('furnace')) {
      const raw = ['beef', 'porkchop', 'mutton', 'chicken'].find(n => count(n) > 0)
      if (raw && count('cooked_' + raw) < 8) {
        try { await bot.openFurnace(null) } catch (e) {}
        // smelt via furnace block
        const f = bot.findBlock({ matching: b => b.name === 'furnace', maxDistance: 32 })
        if (f) {
          try { const fu = await bot.openFurnace(f); fu.putFuel(bot.inventory.findInventoryItem('coal') || bot.inventory.findInventoryItem('planks') || bot.inventory.findInventoryItem('stick'), 2); fu.putInput(bot.inventory.findInventoryItem(raw), 8); await sleep(1500); fu.close() } catch (e) { log('smelt fail', e.message) }
        }
      }
      phase = 'iron'
    } else if (animals.length) {
      const a = animals[0]
      try { await bot.pathfinder.goto(new GoalNear(a.position.x, a.position.y, a.position.z, 1)); await bot.attack(a) } catch (e) {}
      await sleep(400)
    } else { phase = 'iron' }
  } else if (animals.length) {
    const a = animals[0]
    try { await bot.pathfinder.goto(new GoalNear(a.position.x, a.position.y, a.position.z, 1)); await bot.attack(a) } catch (e) {}
    await sleep(400)
  } else { phase = 'iron' }
}

async function digDown(steps) {
  for (let i = 0; i < steps; i++) {
    const below = bot.blockAt(bot.entity.position.offset(0, -1, 0))
    if (!below || below.name === 'bedrock' || below.name === 'lava' || below.name === 'water') return
    await bot.dig(below).catch(e => { throw e })
    // fall into hole
    await sleep(300)
  }
}

async function doIron() {
  if (!has('stone_pickaxe')) { phase = 'stone'; return }
  if (count('raw_iron') + count('iron_ingot') < 12) {
    // look for exposed iron ore; otherwise branch mine at Y 20
    const ore = bot.findBlock({ matching: b => b.name === 'iron_ore' || b.name === 'deepslate_iron_ore', maxDistance: 48 })
    if (ore) {
      const mv = new Movements(bot); bot.pathfinder.setMovements(mv)
      try { await bot.pathfinder.goto(new GoalNear(ore.position.x, ore.position.y + 1, ore.position.z, 1)); await bot.dig(ore) } catch (e) { log('ore fail', e.message) }
    } else {
      const y = bot.entity.position.y
      if (y > 22) { await digDown(1); await sleep(200) }
      else {
        // branch mine forward
        const yaw = Math.round(bot.entity.yaw / (Math.PI / 2)) * (Math.PI / 2)
        await bot.look(yaw, 0, true)
        const dir = [Math.sin(yaw) * -1, Math.cos(yaw)]
        const head = bot.blockAt(bot.entity.position.offset(Math.round(dir[0]), 1, Math.round(dir[1])))
        const feet = bot.blockAt(bot.entity.position.offset(Math.round(dir[0]), 0, Math.round(dir[1])))
        for (const b of [head, feet]) if (b && !['lava', 'water', 'bedrock'].includes(b.name)) await bot.dig(b).catch(() => {})
        await sleep(150)
        bot.setControlState('forward', true); await sleep(500); bot.setControlState('forward', false)
      }
    }
  } else {
    // smelt iron, make iron pickaxe, shield, bucket
    const f = bot.findBlock({ matching: b => b.name === 'furnace', maxDistance: 48 })
    if (f && count('raw_iron') > 0) {
      try {
        const fu = await bot.openFurnace(f)
        const fuel = bot.inventory.findInventoryItem('coal') || bot.inventory.findInventoryItem('coal_block') || bot.inventory.findInventoryItem('planks')
        if (fuel) { await fu.putFuel(fuel, 8); await fu.putInput(bot.inventory.findInventoryItem('raw_iron'), 8) }
        await sleep(2000); fu.close()
      } catch (e) { log('smelt', e.message) }
    }
    if (count('iron_ingot') >= 5) {
      const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
      if (table) { try { await bot.pathfinder.goto(new GoalNear(table.position.x, table.position.y, table.position.z, 2)) } catch (e) {} }
      await ensureCraft('iron_pickaxe', 1)
      await ensureCraft('iron_sword', 1)
      await ensureCraft('bucket', 1)
      await ensureCraft('iron_axe', 1)
      if (has('iron_pickaxe')) phase = 'diamonds'
    }
  }
}

async function doDiamonds() {
  if (!has('iron_pickaxe')) { phase = 'iron'; return }
  if (count('diamond') < 5) {
    const y = bot.entity.position.y
    const ore = bot.findBlock({ matching: b => b.name === 'diamond_ore' || b.name === 'deepslate_diamond_ore', maxDistance: 48 })
    if (ore) {
      const mv = new Movements(bot); bot.pathfinder.setMovements(mv)
      try { await bot.pathfinder.goto(new GoalNear(ore.position.x, ore.position.y + 1, ore.position.z, 1)); await bot.dig(ore) } catch (e) {}
    } else if (y > -55) { await digDown(1); await sleep(150) }
    else {
      // strip mine at diamond level
      const yaw = Math.round(bot.entity.yaw / (Math.PI / 2)) * (Math.PI / 2) + Math.PI / 2
      await bot.look(yaw, 0, true)
      const dx = Math.round(-Math.sin(yaw)), dz = Math.round(Math.cos(yaw))
      for (const off of [1, 0]) {
        const b = bot.blockAt(bot.entity.position.offset(dx, off, dz))
        if (b && !['lava', 'water', 'bedrock'].includes(b.name)) await bot.dig(b).catch(() => {})
      }
      bot.setControlState('forward', true); await sleep(400); bot.setControlState('forward', false)
    }
  } else {
    const table = bot.findBlock({ matching: b => b.name === 'crafting_table', maxDistance: 32 })
    if (table) { try { await bot.pathfinder.goto(new GoalNear(table.position.x, table.position.y, table.position.z, 2)) } catch (e) {} }
    await ensureCraft('diamond_pickaxe', 1)
    await ensureCraft('diamond_sword', 1)
    if (has('diamond_pickaxe') && has('diamond_sword')) phase = 'pearls'
  }
}

async function doPearls() {
  if (count('ender_pearl') >= 14 && count('blaze_rod') >= 6) { phase = 'stronghold'; return }
  // hunt endermen at night; blaze rods require nether — long term fallback
  const endermen = Object.values(bot.entities).filter(e => e.type === 'mob' && e.name === 'enderman')
  if (endersmen.length) {
    const e = endermen[0]
    try {
      await bot.equip(bot.inventory.findInventoryItem('iron_sword') || bot.inventory.findInventoryItem('stone_sword') || bot.inventory.findInventoryItem('diamond_sword'), 'hand')
      await bot.pathfinder.goto(new GoalNear(e.position.x, e.position.y, e.position.z, 1))
      await bot.attack(e)
    } catch (err) {}
    await sleep(300)
  } else {
    // wait for night; wander
    bot.chat('grinding pearls')
    const mv = new Movements(bot); bot.pathfinder.setMovements(mv)
    const t = bot.findBlocks({ matching: b => !b.name.includes('water'), maxDistance: 24, count: 8 })
    if (t.length) { try { await bot.pathfinder.goto(new GoalNear(t[t.length - 1].x, t[t.length - 1].y, t[t.length - 1].z, 2)) } catch (e) {} }
  }
}

async function doStronghold() { log('stronghold phase not implemented yet'); await sleep(5000) }
async function doPortal() { log('portal phase not implemented yet'); await sleep(5000) }
async function doEnd() { log('end phase not implemented yet'); await sleep(5000) }

bot.on('messagestr', m => log('CHAT>', m))
bot.on('health', () => { if (bot.health <= 6) log('LOW HEALTH', bot.health, bot.food) })
bot.on('death', () => { log('DIED at', bot.entity.position.toString()) })
bot.on('kicked', r => { log('KICKED', r); process.exit(1) })
bot.on('error', e => log('ERR', e.message))
