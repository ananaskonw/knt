// Mineflayer core: connection lifecycle plus the tool implementations shared by
// the MCP server and the line-protocol driver.
const mineflayer = require('mineflayer')
const { Movements, goals } = require('mineflayer-pathfinder')
const mcData = require('minecraft-data')('1.20.1')
const { Vec3 } = require('vec3')

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

function withTimeout(promise, ms, label) {
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error('timeout after ' + ms + 'ms: ' + label)), ms)
  })
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer))
}

function itemId(name) {
  const item = mcData.itemsByName[name]
  if (!item) throw new Error('unknown item: ' + name)
  return item.id
}

function blockId(name) {
  const block = mcData.blocksByName[name]
  if (!block) throw new Error('unknown block: ' + name)
  return block.id
}

class Core {
  constructor(opts = {}) {
    this.opts = Object.assign(
      {
        host: 'privatetest.aternos.me',
        port: 25565,
        username: 'DeepSeek_V4_1_10',
        auth: 'offline',
        version: '1.20.1'
      },
      opts
    )
    this.bot = null
    this.lastError = null
    this.events = []
  }

  log(event) {
    this.events.push({ t: Date.now(), ...event })
    if (this.events.length > 500) this.events.shift()
  }

  async connect({ timeout = 90000 } = {}) {
    if (this.bot && this.bot.entity) return this.state()
    this.bot = mineflayer.createBot(this.opts)
    const bot = this.bot
    bot.loadPlugin(require('mineflayer-pathfinder').pathfinder)

    bot.on('error', (err) => {
      this.lastError = err.message
      this.log({ type: 'error', message: err.message })
    })
    bot.on('kicked', (reason) => this.log({ type: 'kicked', reason }))
    bot.on('end', (reason) => this.log({ type: 'end', reason }))
    bot.on('death', () => this.log({ type: 'death', position: bot.entity && bot.entity.position }))
    bot.on('chat', (username, message) => {
      if (username !== bot.username) this.log({ type: 'chat', username, message })
    })
    bot.on('message', (jsonMsg) => this.log({ type: 'message', text: jsonMsg.toString() }))
    bot.on('playerJoined', (p) => this.log({ type: 'join', username: p.username }))
    bot.on('playerLeft', (p) => this.log({ type: 'leave', username: p.username }))

    await withTimeout(
      new Promise((resolve, reject) => {
        bot.once('spawn', resolve)
        bot.once('kicked', (r) => reject(new Error('kicked: ' + JSON.stringify(r))))
        bot.once('error', (e) => reject(new Error('error: ' + e.message)))
        bot.once('end', (r) => reject(new Error('ended before spawn: ' + r)))
      }),
      timeout,
      'spawn'
    )

    const movements = new Movements(bot)
    movements.canDig = true
    movements.allow1by1towers = true
    movements.allowParkour = false
    movements.maxDropDown = 2
    movements.allowSprinting = true
    movements.scafoldingBlocks = [blockId('dirt'), blockId('cobblestone'), itemId('dirt')]
    bot.pathfinder.setMovements(movements)
    this.movements = movements
    await bot.waitForChunksToLoad().catch(() => {})
    return this.state()
  }

  requireBot() {
    if (!this.bot || !this.bot.entity) throw new Error('not connected; call connect first')
    return this.bot
  }

  // mineflayer 4 has no bot.tool plugin, so pick a harvest tool by hand.
  async equipBestTool(block) {
    const bot = this.bot
    const data = mcData.blocksByName[block.name]
    const harvest = data && data.harvestTools
    const tier = { netherite: 6, diamond: 5, iron: 4, stone: 3, golden: 2, wood: 1, wooden: 1 }
    const candidates = bot.inventory
      .items()
      .filter((item) => {
        if (!harvest) return /_pickaxe$|_axe$|_shovel$|_sword$|shears$/.test(item.name)
        return harvest[item.type]
      })
    if (!candidates.length) return null
    const score = (item) => {
      const prefix = item.name.split('_')[0]
      return tier[prefix] || 0
    }
    candidates.sort((a, b) => score(b) - score(a))
    if (!bot.heldItem || bot.heldItem.name !== candidates[0].name) {
      await bot.equip(candidates[0], 'hand').catch(() => {})
    }
    return candidates[0]
  }

  state() {
    const bot = this.bot
    if (!bot || !bot.entity) return { connected: false, lastError: this.lastError }
    const pos = bot.entity.position
    return {
      connected: true,
      username: bot.username,
      position: { x: Math.floor(pos.x), y: Math.floor(pos.y), z: Math.floor(pos.z) },
      exact: { x: +pos.x.toFixed(2), y: +pos.y.toFixed(2), z: +pos.z.toFixed(2) },
      health: bot.health,
      food: bot.food,
      oxygen: bot.oxygenLevel,
      xp: { level: bot.experience.level, points: bot.experience.points },
      dimension: bot.game.dimension,
      timeOfDay: bot.time.timeOfDay,
      isDay: bot.time.timeOfDay < 12000,
      grounded: bot.entity.onGround,
      held: bot.heldItem ? bot.heldItem.name : null,
      players: Object.keys(bot.players).filter((n) => n !== bot.username),
      inventory: bot.inventory.items().map((i) => ({ name: i.name, count: i.count })),
      entityCount: Object.keys(bot.entities).length
    }
  }

  async say({ message }) {
    this.requireBot().chat(message)
    return { sent: message }
  }

  async run({ command }) {
    const bot = this.requireBot()
    bot.chat(command)
    return { command }
  }

  async goto({ x, y, z, player, range = 1, timeout = 120000 }) {
    const bot = this.requireBot()
    let target
    if (player) {
      const p = bot.players[player]
      if (!p || !p.entity) throw new Error('player not visible: ' + player)
      target = p.entity.position
    } else {
      target = new Vec3(x, y, z)
    }
    const goal = range <= 1 ? new goals.GoalBlock(target.x, target.y, target.z) : new goals.GoalNear(target.x, target.y, target.z, range)
    await withTimeout(bot.pathfinder.goto(goal), timeout, 'goto')
    return this.state()
  }

  async follow({ player, distance = 3, seconds = 10 }) {
    const bot = this.requireBot()
    const p = bot.players[player]
    if (!p || !p.entity) throw new Error('player not visible: ' + player)
    bot.pathfinder.setGoal(new goals.GoalFollow(p.entity, distance), true)
    await sleep(seconds * 1000)
    bot.pathfinder.setGoal(null)
    return this.state()
  }

  async stopPathing() {
    const bot = this.requireBot()
    bot.pathfinder.setGoal(null)
    bot.clearControlStates()
    return { stopped: true }
  }

  async walk({ dir = 'north', seconds = 1, sprint = false } = {}) {
    const bot = this.requireBot()
    const d = { north: [0, -1], south: [0, 1], east: [1, 0], west: [-1, 0] }[dir]
    if (!d) throw new Error('dir must be north, south, east or west')
    await bot.lookAt(bot.entity.position.offset(d[0] * 3, 0, d[1] * 3), true)
    bot.setControlState('forward', true)
    if (sprint) bot.setControlState('sprint', true)
    await sleep(seconds * 1000)
    bot.clearControlStates()
    return this.state()
  }

  async stairUp({ steps = 8, dir = 'east' } = {}) {
    const bot = this.requireBot()
    const d = { north: [0, -1], south: [0, 1], east: [1, 0], west: [-1, 0] }[dir]
    if (!d) throw new Error('bad dir')
    let done = 0
    for (let i = 0; i < steps; i++) {
      const feet = bot.entity.position.floored()
      if (bot.blockAt(feet.offset(0, 3, 0)) && bot.blockAt(feet.offset(0, 3, 0)).name === 'air' && bot.blockAt(feet.offset(0, 4, 0)).name === 'air') break
      for (const dy of [1, 2]) {
        const b = bot.blockAt(feet.offset(d[0], dy, d[1]))
        if (b && b.name !== 'air' && !/water|lava/.test(b.name)) {
          try {
            await this.equipBestTool(b)
            await withTimeout(bot.dig(b), 40000, 'stair dig')
          } catch (err) {
            this.note('stairUp dig: ' + err.message)
          }
        }
      }
      await bot.lookAt(bot.entity.position.offset(d[0] * 2, 1, d[1] * 2), true).catch(() => {})
      bot.setControlState('forward', true)
      bot.setControlState('jump', true)
      await sleep(750)
      bot.clearControlStates()
      done++
      if (bot.blockAt(bot.entity.position.floored().offset(0, 6, 0)) && bot.blockAt(bot.entity.position.floored().offset(0, 6, 0)).name === 'air') break
    }
    bot.clearControlStates()
    return { steps: done, position: this.state().position }
  }

  async look({ x, y, z, yaw, pitch, entityId }) {
    const bot = this.requireBot()
    if (entityId != null) {
      const e = bot.entities[entityId]
      if (!e) throw new Error('no entity ' + entityId)
      await bot.lookAt(e.position.offset(0, e.height * 0.8, 0), true)
    } else if (x != null) {
      await bot.lookAt(new Vec3(x + 0.5, y + 0.5, z + 0.5), true)
    } else {
      await bot.look(yaw, pitch, true)
    }
    return { yaw: bot.entity.yaw, pitch: bot.entity.pitch }
  }

  async dig({ x, y, z, timeout = 60000 }) {
    const bot = this.requireBot()
    const block = bot.blockAt(new Vec3(x, y, z))
    if (!block) throw new Error('no block loaded at ' + [x, y, z].join(','))
    if (block.name === 'air' || block.name === 'cave_air') return { skipped: 'air' }
    await this.equipBestTool(block)
    if (!bot.canDigBlock(block)) throw new Error('cannot dig ' + block.name + ' (too far or unbreakable)')
    await withTimeout(bot.dig(block), timeout, 'dig')
    return { dug: block.name, at: { x, y, z } }
  }

  async digNear({ block: name, count = 1, radius = 32, timeout = 240000 }) {
    const bot = this.requireBot()
    const id = blockId(name)
    const found = bot.findBlocks({ matching: id, maxDistance: radius, count })
    if (!found.length) throw new Error('no ' + name + ' within ' + radius)
    const done = []
    for (const pos of found) {
      const block = bot.blockAt(pos)
      if (!block || block.name !== name) continue
      try {
        if (bot.entity.position.distanceTo(pos) > 4) {
          await withTimeout(bot.pathfinder.goto(new goals.GoalNear(pos.x, pos.y, pos.z, 2)), timeout, 'walk to ' + name)
        }
        await this.equipBestTool(block)
        await withTimeout(bot.dig(block), timeout, 'dig ' + name)
        done.push({ x: pos.x, y: pos.y, z: pos.z })
      } catch (err) {
        this.log({ type: 'digNear-fail', error: err.message })
      }
      if (done.length >= count) break
    }
    return { dug: done.length, positions: done, state: this.state() }
  }

  async place({ x, y, z, item, face }) {
    const bot = this.requireBot()
    const stack = item
      ? bot.inventory.items().find((i) => i.name === item)
      : bot.heldItem
    if (!stack) throw new Error('no ' + (item || 'held item') + ' to place')
    await bot.equip(stack, 'hand')
    const target = new Vec3(x, y, z)
    const ref = bot.blockAt(target.offset(0, -1, 0))
    if (!ref || ref.name === 'air') throw new Error('nothing to place on at ' + [x, y - 1, z].join(','))
    const faceVec = face ? new Vec3(face[0], face[1], face[2]) : new Vec3(0, 1, 0)
    await bot.placeBlock(ref, faceVec)
    return { placed: stack.name, at: { x, y, z } }
  }

  async equip({ item, destination = 'hand' }) {
    const bot = this.requireBot()
    const stack = bot.inventory.items().find((i) => i.name === item)
    if (!stack) throw new Error('no ' + item + ' in inventory')
    await bot.equip(stack, destination)
    return { equipped: item, destination, held: bot.heldItem && bot.heldItem.name }
  }

  async craft({ item, count = 1, timeout = 60000 }) {
    const bot = this.requireBot()
    const id = itemId(item)
    let table = null
    // 1.20.1 data has no requiresTable flag, so try the 2x2 grid first and
    // fall back to a crafting table only when nothing is craftable by hand.
    let recipes = bot.recipesFor(id, null, 1, null)
    if (!recipes.length) {
      table = await this.ensureCraftingTable()
      if (table) recipes = bot.recipesFor(id, null, 1, table)
    }
    if (!recipes.length) throw new Error('no recipe for ' + item + ' with current inventory')
    await withTimeout(bot.craft(recipes[0], count, table), timeout, 'craft ' + item)
    return { crafted: item, count, state: this.state() }
  }

  async ensureCraftingTable() {
    const bot = this.bot
    const nearby = bot.findBlock({ matching: blockId('crafting_table'), maxDistance: 4 })
    if (nearby) return nearby
    if (!bot.inventory.items().some((i) => i.name === 'crafting_table')) {
      const recipes = bot.recipesFor(itemId('crafting_table'), null, 1, null)
      if (recipes.length) {
        await bot.craft(recipes[0], 1, null).catch(() => {})
        await sleep(200)
      }
    }
    return this.placeItemNear('crafting_table')
  }

  async placeItemNear(name) {
    const bot = this.bot
    const existing = bot.findBlock({ matching: blockId(name), maxDistance: 4 })
    if (existing) return existing
    const stack = bot.inventory.items().find((i) => i.name === name)
    if (!stack) return null
    const spot = this.findPlaceSpot()
    if (!spot) {
      this.note('no flat spot to place ' + name)
      return null
    }
    if (bot.entity.position.distanceTo(spot.offset(0.5, 0.5, 0.5)) > 3) {
      await withTimeout(bot.pathfinder.goto(new goals.GoalNear(spot.x, spot.y, spot.z, 2)), 30000, 'walk to spot').catch(() => {})
    }
    const ok = await this.placeAt({ x: spot.x, y: spot.y, z: spot.z, item: name })
    return ok ? bot.blockAt(spot) : null
  }

  // A block position where a 1-block object can stand: solid floor, two air blocks above, outside the bot.
  findPlaceSpot() {
    const bot = this.bot
    const base = bot.entity.position.floored()
    const matcher = (b) => ['grass_block', 'dirt', 'stone', 'sand', 'gravel', 'cobblestone', 'oak_planks', 'acacia_planks', 'podzol', 'coarse_dirt'].includes(b.name)
    const refs = bot.findBlocks({ matching: matcher, maxDistance: 10, count: 60 })
    const botBox = bot.entity.position
    for (const ref of refs) {
      const spot = ref.offset(0, 1, 0)
      if (Math.abs(spot.y - base.y) > 2) continue
      if (botBox.distanceTo(spot) < 1.6) continue
      const a1 = bot.blockAt(spot)
      const a2 = bot.blockAt(spot.offset(0, 1, 0))
      if (!a1 || a1.name !== 'air' || !a2 || a2.name !== 'air') continue
      return spot
    }
    return null
  }

  async placeAt({ x, y, z, item }) {
    const bot = this.bot
    const stack = bot.inventory.items().find((i) => i.name === item)
    if (!stack) throw new Error('no ' + item + ' in inventory')
    if (bot.heldItem && bot.heldItem.name !== item) await bot.equip(stack, 'hand')
    else if (!bot.heldItem) await bot.equip(stack, 'hand')
    const target = new Vec3(x, y, z)
    const ref = bot.blockAt(target.offset(0, -1, 0))
    if (!ref || !ref.boundingBox) throw new Error('no floor under ' + [x, y, z].join(','))
    await bot.lookAt(ref.position.offset(0.5, 1, 0.5), true)
    await bot.placeBlock(ref, new Vec3(0, 1, 0))
    await sleep(200)
    const now = bot.blockAt(target)
    const placed = !!now && now.name === item
    if (!placed) this.note('placeAt ' + item + ' -> got ' + (now ? now.name : 'null'))
    return placed
  }

  async smelt({ item, count = 1, timeout = 120000 }) {
    const bot = this.requireBot()
    if (!this.count('furnace')) await this.tryCraft('furnace', 1)
    const furnaceBlock = await this.placeItemNear('furnace')
    if (!furnaceBlock) throw new Error('no furnace available')
    const input = bot.inventory.items().find((i) => i.name === item)
    if (!input) throw new Error('no ' + item + ' to smelt')
    const fuelNames = ['coal', 'charcoal', 'oak_planks', 'acacia_planks', 'birch_planks', 'spruce_planks', 'oak_log', 'acacia_log']
    const fuel = bot.inventory.items().find((i) => fuelNames.includes(i.name))
    if (!fuel) throw new Error('no fuel for the furnace')
    const furnace = await bot.openFurnace(furnaceBlock)
    const want = Math.min(count, input.count)
    await furnace.putFuel(fuel.type, null, 1)
    await furnace.putInput(input.type, null, want)
    const deadline = Date.now() + timeout
    while (Date.now() < deadline) {
      const out = furnace.outputItem()
      if (out && out.count >= want) break
      if (furnace.fuelRemaining <= 0 && (!furnace.outputItem() || furnace.outputItem().count < want)) {
        const more = bot.inventory.items().find((i) => fuelNames.includes(i.name))
        if (more) await furnace.putFuel(more.type, null, 1).catch(() => {})
      }
      await sleep(1000)
    }
    await furnace.takeOutput().catch(() => {})
    furnace.close()
    return { smelted: this.count(item === 'beef' ? 'cooked_beef' : item === 'porkchop' ? 'cooked_porkchop' : 'iron_ingot'), state: this.state() }
  }

  async eatIfHungry({ threshold = 18 }) {
    const bot = this.requireBot()
    if (bot.food >= threshold) return { skipped: true, food: bot.food }
    const foods = bot.inventory.items().filter((i) => mcData.foodsByName[i.name])
    if (!foods.length) return { noFood: true, food: bot.food }
    foods.sort((a, b) => (mcData.foodsByName[b.name].foodPoints || 0) - (mcData.foodsByName[a.name].foodPoints || 0))
    await bot.equip(foods[0], 'hand').catch(() => {})
    await bot.consume().catch((e) => this.note('eat failed: ' + e.message))
    return { ate: foods[0].name, food: bot.food }
  }

  hostiles({ radius = 16 }) {
    const bot = this.bot
    const p = bot.entity.position
    return Object.values(bot.entities)
      .filter((e) => e.position && e.position.distanceTo(p) <= radius)
      .filter((e) => /zombie|skeleton|spider|creeper|witch|enderman|drowned|husk|stray|pillager|phantom|slime/.test(e.name || ''))
  }

  async survive({ seconds = 60 } = {}) {
    const bot = this.requireBot()
    const deadline = Date.now() + seconds * 1000
    while (Date.now() < deadline) {
      await this.eatIfHungry({})
      const foes = this.hostiles({ radius: 10 })
      if (foes.length && bot.health > 10) {
        await this.attack({ entityId: foes[0].id, timeout: 12000 }).catch(() => {})
      } else if (foes.length) {
        // too hurt to fight: escape upwards into a sealed hole
        await this.digUp({ max: 6 }).catch(() => {})
        break
      } else {
        await sleep(2000)
      }
    }
    return { health: bot.health, food: bot.food, hostiles: this.hostiles({ radius: 16 }).length }
  }

  async cookAll() {
    const raw = this.bot.inventory.items().filter((i) => ['beef', 'porkchop', 'chicken', 'mutton', 'cod', 'salmon'].includes(i.name))
    const out = []
    for (const r of raw) {
      try {
        out.push(await this.smelt({ item: r.name, count: r.count }))
      } catch (err) {
        this.note('cook ' + r.name + ' failed: ' + err.message)
        break
      }
    }
    return { cooked: out.length, inventory: this.state().inventory }
  }

  async shaftDown({ targetY = 58, max = 220 } = {}) {
    const bot = this.requireBot()
    let dug = 0
    while (bot.entity.position.y > targetY && dug < max) {
      if (this.task && this.task.cancelled) break
      const p = bot.entity.position.floored()
      const below = bot.blockAt(p.offset(0, -1, 0))
      const below2 = bot.blockAt(p.offset(0, -2, 0))
      if (!below) break
      if (/lava/.test(below.name)) {
        this.note('lava below at y=' + (p.y - 1) + ', stopping shaft')
        break
      }
      if (below2 && (below2.name === 'air' || /lava|water/.test(below2.name))) {
        this.note('cave below at y=' + (p.y - 1) + ', stopping shaft')
        break
      }
      if (below.name === 'air' || below.name === 'water') {
        await sleep(250)
        continue
      }
      try {
        await this.equipBestTool(below)
        await withTimeout(bot.dig(below), 20000, 'dig down')
        dug++
      } catch (err) {
        this.note('shaft: ' + err.message)
        await sleep(300)
      }
    }
    return { dug, y: Math.floor(bot.entity.position.y) }
  }

  async tunnel({ length = 8, dir = null } = {}) {
    const bot = this.requireBot()
    const dirs = { north: [0, 0, -1], south: [0, 0, 1], east: [1, 0, 0], west: [-1, 0, 0] }
    const d = dir ? dirs[dir] : Math.random() < 0.5 ? dirs.east : dirs.west
    let dug = 0
    for (let i = 0; i < length; i++) {
      if (this.task && this.task.cancelled) break
      const base = bot.entity.position.floored()
      for (const dy of [1, 0]) {
        const b = bot.blockAt(base.offset(d[0], dy, d[2]))
        if (b && b.name !== 'air' && !/water|lava/.test(b.name)) {
          try {
            await this.equipBestTool(b)
            await withTimeout(bot.dig(b), 20000, 'tunnel')
            dug++
          } catch (err) {
            this.note('tunnel: ' + err.message)
          }
        }
      }
      await bot.lookAt(bot.entity.position.offset(d[0] * 2, 1, d[2] * 2), true).catch(() => {})
      bot.setControlState('forward', true)
      await sleep(650)
      bot.setControlState('forward', false)
    }
    bot.clearControlStates()
    return { dug, dir: d }
  }

  async deepmine({ y = 58, iron = 8, minutes = 8 } = {}) {
    const bot = this.requireBot()
    const oreNames = ['iron_ore', 'deepslate_iron_ore', 'coal_ore', 'deepslate_coal_ore']
    const oreIds = oreNames.map((n) => mcData.blocksByName[n] && mcData.blocksByName[n].id).filter(Boolean)
    if (bot.entity.position.y > y + 4) {
      this.note('shafting down from y=' + Math.floor(bot.entity.position.y) + ' to ' + y)
      await this.shaftDown({ targetY: y })
    }
    const deadline = Date.now() + minutes * 60000
    let guard = 0
    while (this.count('raw_iron') < iron && Date.now() < deadline && guard++ < 60) {
      if (this.task && this.task.cancelled) break
      await this.eatIfHungry({})
      const found = bot.findBlocks({ matching: oreIds, maxDistance: 24, count: 10 })
      if (!found.length) {
        await this.tunnel({ length: 6 })
        continue
      }
      const pos = found[0]
      const block = bot.blockAt(pos)
      try {
        if (bot.entity.position.distanceTo(pos) > 4) {
          await withTimeout(bot.pathfinder.goto(new goals.GoalNear(pos.x, pos.y, pos.z, 2)), 40000, 'walk to ore')
        }
        await this.equipBestTool(block)
        await withTimeout(bot.dig(block), 30000, 'dig ore')
        this.note('mined ' + block.name + ' at ' + pos.x + ',' + pos.y + ',' + pos.z + ' raw=' + this.count('raw_iron'))
      } catch (err) {
        this.note('ore: ' + err.message)
        await this.tunnel({ length: 3 })
      }
      await this.collectItems({ radius: 6 }).catch(() => {})
    }
    return { raw_iron: this.count('raw_iron'), y: Math.floor(bot.entity.position.y), inventory: this.state().inventory }
  }

  async surfaceOre({ block = 'iron_ore', count = 6, radius = 64, deadlineMinutes = 12 } = {}) {
    const bot = this.requireBot()
    const names = block === 'iron_ore' ? ['iron_ore', 'deepslate_iron_ore'] : [block]
    const ids = names.map((n) => mcData.blocksByName[n] && mcData.blocksByName[n].id).filter(Boolean)
    const key = block === 'iron_ore' ? 'raw_iron' : block
    const before = this.count(key)
    const deadline = Date.now() + deadlineMinutes * 60000
    let guard = 0
    while (this.count(key) - before < count && Date.now() < deadline && guard++ < count * 3) {
      if (this.task && this.task.cancelled) break
      await this.eatIfHungry({})
      const found = bot.findBlocks({ matching: ids, maxDistance: radius, count: 6 })
      if (!found.length) {
        this.note('no ' + block + ' within ' + radius)
        break
      }
      const pos = found[0]
      const target = bot.blockAt(pos)
      if (!target || !ids.includes(target.type)) continue
      try {
        if (bot.entity.position.distanceTo(pos) > 3) {
          await withTimeout(bot.pathfinder.goto(new goals.GoalNear(pos.x, pos.y, pos.z, 2)), 60000, 'walk to ' + block)
        }
        await this.equipBestTool(target)
        await withTimeout(bot.dig(target), 30000, 'dig ' + block)
        this.note(block + ' at ' + pos.x + ',' + pos.y + ',' + pos.z + ' ' + key + '=' + this.count(key))
      } catch (err) {
        this.note('surfaceOre: ' + err.message)
      }
      await this.collectItems({ radius: 6 }).catch(() => {})
    }
    return { got: this.count(key) - before, [key]: this.count(key) }
  }

  async shelter() {
    const bot = this.requireBot()
    const p = bot.entity.position.floored()
    for (let i = 0; i < 4; i++) {
      const below = bot.blockAt(bot.entity.position.floored().offset(0, -1, 0))
      const below2 = bot.blockAt(bot.entity.position.floored().offset(0, -2, 0))
      if (!below || below.name === 'air') {
        await sleep(300)
        continue
      }
      if (/lava|water/.test(below.name) || (below2 && (below2.name === 'air' || /lava|water/.test(below2.name)))) break
      try {
        await this.equipBestTool(below)
        await withTimeout(bot.dig(below), 15000, 'shelter dig')
        await sleep(400)
      } catch (err) {
        break
      }
    }
    // cap the hole with any building block we carry
    const cap = bot.inventory.items().find((i) => ['dirt', 'cobblestone', 'acacia_planks', 'oak_planks', 'stone'].includes(i.name))
    if (cap) {
      const head = bot.entity.position.floored().offset(0, 2, 0)
      const headBlock = bot.blockAt(head)
      if (headBlock && headBlock.name === 'air') {
        await this.placeAt({ x: head.x, y: head.y, z: head.z, item: cap.name }).catch(() => {})
      }
    }
    return { y: Math.floor(bot.entity.position.y), capped: !!cap }
  }

  async waitDay({ maxMinutes = 8 } = {}) {
    const bot = this.requireBot()
    const deadline = Date.now() + maxMinutes * 60000
    while (Date.now() < deadline) {
      const t = bot.time.timeOfDay
      if (t < 12000 || t > 23000) return { day: true, timeOfDay: t }
      await this.eatIfHungry({})
      await this.survive({ seconds: 15 })
      await sleep(5000)
    }
    return { day: false, timeOfDay: bot.time.timeOfDay }
  }

  async recover({ iron = 6 } = {}) {
    await this.survive({ seconds: 3 })
    if (this.logCount() < 6) await this.chopLogs({ count: 6 })
    await this.bootstrap({})
    if (this.count('cobblestone') < 16) await this.mineStone({ count: 16, radius: 20 })
    if (this.count('stick') < 6) await this.tryCraft('stick', 3)
    await this.tryCraft('stone_pickaxe', 1)
    await this.tryCraft('stone_sword', 1)
    await this.tryCraft('stone_axe', 1)
    await this.tryCraft('furnace', 1)
    if (this.count('beef') + this.count('cooked_beef') + this.count('chicken') < 2) await this.huntFood({ count: 2 })
    await this.cookAll()
    await this.surfaceOre({ block: 'iron_ore', count: iron })
    if (this.count('raw_iron')) await this.smelt({ item: 'raw_iron', count: this.count('raw_iron') })
    if (this.count('iron_ingot') >= 3) {
      await this.tryCraft('iron_pickaxe', 1)
      if (this.count('iron_ingot') >= 2) await this.tryCraft('iron_sword', 1)
    }
    return { inventory: this.state().inventory }
  }

  async eat() {
    const bot = this.requireBot()
    const foods = bot.inventory.items().filter((i) => mcData.foodsByName[i.name])
    if (!foods.length) throw new Error('no food in inventory')
    foods.sort((a, b) => (mcData.foodsByName[b.name].foodPoints || 0) - (mcData.foodsByName[a.name].foodPoints || 0))
    await bot.equip(foods[0], 'hand')
    await bot.consume()
    return { ate: foods[0].name, food: bot.food, health: bot.health }
  }

  async attack({ entityType, entityId, maxDistance = 4, timeout = 30000 }) {
    const bot = this.requireBot()
    const filter = (e) =>
      e !== bot.entity &&
      e.isValid !== false &&
      (entityId != null ? e.id === entityId : e.name === entityType || e.type === entityType)
    const equipBest = async () => {
      const swords = bot.inventory.items().filter((i) => /sword|axe/.test(i.name))
      if (swords.length) {
        swords.sort((a, b) => (mcData.itemsByName[b.name].attackDamage || 0) - (mcData.itemsByName[a.name].attackDamage || 0))
        await bot.equip(swords[0], 'hand').catch(() => {})
      }
    }
    await equipBest()
    const deadline = Date.now() + timeout
    let hits = 0
    while (Date.now() < deadline) {
      const target = Object.values(bot.entities)
        .filter(filter)
        .filter((e) => e.position.distanceTo(bot.entity.position) < 20)
        .sort((a, b) => a.position.distanceTo(bot.entity.position) - b.position.distanceTo(bot.entity.position))[0]
      if (!target) break
      if (target.position.distanceTo(bot.entity.position) > maxDistance) {
        await withTimeout(bot.pathfinder.goto(new goals.GoalNear(target.position.x, target.position.y, target.position.z, 2)), 15000, 'chase').catch(() => {})
      }
      await bot.lookAt(target.position.offset(0, target.height * 0.7, 0), true).catch(() => {})
      bot.attack(target)
      hits++
      await sleep(600)
      if (bot.health < 6) {
        const foods = bot.inventory.items().filter((i) => mcData.foodsByName[i.name])
        if (foods.length) await this.eat().catch(() => {})
      }
    }
    return { hits, target: entityType || entityId, state: this.state() }
  }

  async entities({ type, radius = 32 }) {
    const bot = this.requireBot()
    const p = bot.entity.position
    const list = Object.values(bot.entities)
      .filter((e) => e !== bot.entity && e.position && e.position.distanceTo(p) <= radius)
      .filter((e) => !type || e.name === type || e.type === type)
      .map((e) => ({ id: e.id, name: e.name, type: e.type, distance: +e.position.distanceTo(p).toFixed(1), position: { x: Math.floor(e.position.x), y: Math.floor(e.position.y), z: Math.floor(e.position.z) } }))
      .sort((a, b) => a.distance - b.distance)
    return { count: list.length, entities: list.slice(0, 40) }
  }

  async findBlocks({ block: name, radius = 32, limit = 20 }) {
    const bot = this.requireBot()
    const id = blockId(name)
    const found = bot.findBlocks({ matching: id, maxDistance: radius, count: limit })
    const p = bot.entity.position
    return {
      count: found.length,
      blocks: found.map((pos) => ({ x: pos.x, y: pos.y, z: pos.z, distance: +p.distanceTo(pos).toFixed(1) }))
    }
  }

  async collectItems({ radius = 16, timeout = 15000 }) {
    const bot = this.requireBot()
    const items = Object.values(bot.entities)
      .filter((e) => e.name === 'item' && e.position.distanceTo(bot.entity.position) <= radius)
    let got = 0
    for (const it of items) {
      try {
        await withTimeout(bot.pathfinder.goto(new goals.GoalNear(it.position.x, it.position.y, it.position.z, 1)), timeout, 'pickup')
        got++
      } catch (e) {
        // item may despawn or be unreachable
      }
    }
    return { collected: got, inventory: this.state().inventory }
  }

  count(name) {
    return this.bot.inventory.items().filter((i) => i.name === name).reduce((n, i) => n + i.count, 0)
  }

  // ---- background task runner -------------------------------------------------
  taskState() {
    if (!this.task) return { idle: true }
    return {
      name: this.task.name,
      running: this.task.running,
      startedAt: this.task.startedAt,
      elapsed: Math.round((Date.now() - this.task.startedAt) / 1000),
      progress: this.task.progress.slice(-25),
      error: this.task.error || null
    }
  }

  note(msg) {
    if (this.task) this.task.progress.push(msg)
    this.log({ type: 'task', message: msg })
  }

  startTask({ name, fn }) {
    if (this.task && this.task.running) throw new Error('task already running: ' + this.task.name + ' (use cancelTask)')
    throw new Error('startTask takes a registered task name: ' + name)
  }

  runTask(name, fn, args) {
    if (this.task && this.task.running) throw new Error('task already running: ' + this.task.name)
    const task = { name, running: true, startedAt: Date.now(), progress: [], error: null }
    this.task = task
    ;(async () => {
      try {
        const result = await fn.call(this, args || {})
        this.note('done: ' + JSON.stringify(result).slice(0, 300))
      } catch (err) {
        task.error = err.message
        this.note('failed: ' + err.message)
      } finally {
        task.running = false
      }
    })()
    return this.taskState()
  }

  async cancelTask() {
    if (!this.task) return { idle: true }
    this.task.cancelled = true
    if (this.bot) {
      this.bot.pathfinder.setGoal(null)
      this.bot.clearControlStates()
    }
    return { cancelled: this.task.name }
  }

  // ---- composite actions ------------------------------------------------------
  logCount() {
    return this.bot.inventory.items().filter((i) => i.name.endsWith('_log')).reduce((n, i) => n + i.count, 0)
  }

  async chopLogs({ count = 8, radius = 48 } = {}) {
    const bot = this.requireBot()
    const logNames = ['oak_log', 'birch_log', 'spruce_log', 'jungle_log', 'acacia_log', 'dark_oak_log', 'mangrove_log', 'cherry_log']
    const ids = logNames.map((n) => mcData.blocksByName[n].id)
    let guard = 0
    const skipped = new Set()
    while (this.logCount() < count && guard++ < count * 4) {
      if (this.task && this.task.cancelled) break
      const found = bot.findBlocks({ matching: ids, maxDistance: radius, count: 12 })
        .filter((p) => !skipped.has(p.x + ',' + p.y + ',' + p.z))
      if (!found.length) {
        this.note('no logs within ' + radius)
        break
      }
      const pos = found[0]
      const block = bot.blockAt(pos)
      try {
        if (bot.entity.position.distanceTo(pos) > 4) {
          await withTimeout(bot.pathfinder.goto(new goals.GoalNear(pos.x, pos.y, pos.z, 2)), 60000, 'walk to tree')
        }
        await this.equipBestTool(block)
        await withTimeout(bot.dig(block), 60000, 'dig log')
        this.note('log at ' + pos.x + ',' + pos.y + ',' + pos.z + ' total=' + this.logCount())
      } catch (err) {
        this.note('chop error: ' + err.message)
        skipped.add(pos.x + ',' + pos.y + ',' + pos.z)
      }
      await this.collectItems({ radius: 8 }).catch(() => {})
    }
    return { logs: this.logCount(), inventory: this.state().inventory }
  }

  async craftMany({ item, count = 1 }) {
    const out = []
    for (let i = 0; i < count; i++) {
      try {
        out.push(await this.craft({ item, count: 1 }))
      } catch (err) {
        this.note('craft ' + item + ' failed: ' + err.message)
        break
      }
    }
    return { crafted: this.count(item), attempts: out.length }
  }

  async tryCraft(item, times = 1) {
    for (let i = 0; i < times; i++) {
      try {
        await this.craft({ item, count: 1 })
        this.note('crafted ' + item)
      } catch (err) {
        this.note('craft ' + item + ' failed: ' + err.message)
        return false
      }
    }
    return true
  }

  async bootstrap() {
    if (this.logCount() < 6) await this.chopLogs({ count: 6 })
    const logs = this.bot.inventory.items().filter((i) => i.name.endsWith('_log'))
    if (!logs.length) throw new Error('no logs to make planks from')
    logs.sort((a, b) => b.count - a.count)
    const log = logs[0]
    const planks = log.name.replace('_log', '_planks')
    this.note('using ' + log.name + ' x' + log.count + ' -> ' + planks)
    await this.tryCraft(planks, 8)
    await this.tryCraft('crafting_table', 1)
    await this.tryCraft('stick', 2)
    await this.tryCraft('wooden_pickaxe', 1)
    await this.tryCraft('wooden_sword', 1)
    await this.tryCraft('wooden_axe', 1)
    return { inventory: this.state().inventory }
  }

  async mineStone({ count = 20, radius = 24 } = {}) {
    const bot = this.requireBot()
    const target = mcData.blocksByName.stone.id
    let guard = 0
    while (this.count('cobblestone') < count && guard++ < count * 3) {
      if (this.task && this.task.cancelled) break
      const found = bot.findBlocks({ matching: target, maxDistance: radius, count: 6 })
      if (!found.length) {
        this.note('no stone within ' + radius)
        break
      }
      const pos = found[0]
      try {
        if (bot.entity.position.distanceTo(pos) > 4) {
          await withTimeout(bot.pathfinder.goto(new goals.GoalNear(pos.x, pos.y, pos.z, 2)), 45000, 'walk to stone')
        }
        const block = bot.blockAt(pos)
        await this.equipBestTool(block)
        await withTimeout(bot.dig(block), 45000, 'dig stone')
      } catch (err) {
        this.note('stone error: ' + err.message)
      }
      await this.collectItems({ radius: 6 }).catch(() => {})
    }
    return { cobblestone: this.count('cobblestone') }
  }

  async huntFood({ count = 2, radius = 48 } = {}) {
    const bot = this.requireBot()
    let killed = 0
    let guard = 0
    while (killed < count && guard++ < 8) {
      const animals = Object.values(bot.entities)
        .filter((e) => ['cow', 'pig', 'sheep', 'chicken'].includes(e.name))
        .filter((e) => e.position.distanceTo(bot.entity.position) <= radius)
        .sort((a, b) => a.position.distanceTo(bot.entity.position) - b.position.distanceTo(bot.entity.position))
      if (!animals.length) {
        this.note('no animals in range')
        break
      }
      const animal = animals[0]
      try {
        await withTimeout(bot.pathfinder.goto(new goals.GoalNear(animal.position.x, animal.position.y, animal.position.z, 2)), 45000, 'chase animal')
      } catch (err) {
        this.note('chase failed: ' + err.message)
      }
      await this.attack({ entityId: animal.id, timeout: 25000 }).catch((e) => this.note('attack: ' + e.message))
      await this.collectItems({ radius: 10 }).catch(() => {})
      killed++
      this.note('hunted ' + animal.name + ', food=' + (this.state().food))
    }
    return { killed, inventory: this.state().inventory }
  }

  job({ name, args = {} }) {
    const jobs = {
      bootstrap: (a) => this.bootstrap(a),
      wood: (a) => this.chopLogs(a),
      stone: (a) => this.mineStone(a),
      food: (a) => this.huntFood(a),
      deepmine: (a) => this.deepmine(a),
      recover: (a) => this.recover(a),
      surfaceOre: (a) => this.surfaceOre(a),
      shelter: (a) => this.shelter(a),
      waitDay: (a) => this.waitDay(a),
      stonegear: async (a) => {
        if (this.count('cobblestone') < (a.count || 20)) await this.mineStone({ count: a.count || 20, radius: a.radius || 24 })
        if (this.count('stick') < 6) await this.tryCraft('stick', 3)
        await this.tryCraft('stone_pickaxe', 1)
        await this.tryCraft('stone_sword', 1)
        await this.tryCraft('stone_axe', 1)
        await this.tryCraft('furnace', 1)
        return { inventory: this.state().inventory }
      },
      prep: async (a) => {
        await this.bootstrap(a)
        if (this.count('cobblestone') < 24) await this.mineStone({ count: 24, radius: a.radius || 24 })
        if (this.count('stick') < 8) await this.tryCraft('stick', 4)
        await this.tryCraft('stone_pickaxe', 1)
        await this.tryCraft('stone_sword', 1)
        await this.tryCraft('stone_axe', 1)
        await this.tryCraft('furnace', 1)
        if (this.count('cooked_beef') + this.count('beef') < 3) await this.huntFood({ count: 3 })
        await this.cookAll()
        return { inventory: this.state().inventory }
      },
      iron: async (a) => {
        const want = a.count || 6
        if (this.count('raw_iron') + this.count('iron_ingot') < want) await this.deepmine({ y: a.y || 58, iron: want, minutes: a.minutes || 8 })
        if (this.count('cobblestone') < 10) await this.mineStone({ count: 12, radius: 16 })
        if (this.count('raw_iron')) await this.smelt({ item: 'raw_iron', count: this.count('raw_iron') })
        if (this.count('stick') < 4) await this.tryCraft('stick', 2)
        if (this.count('iron_ingot') >= 3) {
          await this.tryCraft('iron_pickaxe', 1)
          if (this.count('iron_ingot') >= 2) await this.tryCraft('iron_sword', 1)
        }
        return { inventory: this.state().inventory }
      }
    }
    if (!jobs[name]) throw new Error('unknown job: ' + name + ' (have ' + Object.keys(jobs).join(',') + ')')
    return this.runTask(name, jobs[name], args)
  }

  async activateBlock({ x, y, z }) {
    const bot = this.requireBot()
    const block = bot.blockAt(new Vec3(x, y, z))
    if (!block) throw new Error('no block at ' + [x, y, z].join(','))
    await bot.activateBlock(block)
    return { activated: block.name }
  }

  async sleep() {
    const bot = this.requireBot()
    const bed = bot.findBlock({ matching: (b) => b.name.endsWith('_bed'), maxDistance: 32 })
    if (!bed) throw new Error('no bed nearby')
    await withTimeout(bot.pathfinder.goto(new goals.GoalNear(bed.position.x, bed.position.y, bed.position.z, 2)), 60000, 'walk to bed')
    await bot.sleep(bed)
    return { sleeping: true }
  }

  async wait({ ms }) {
    await sleep(ms)
    return this.state()
  }

  async getLog() {
    return { events: this.events.slice(-40) }
  }

  async debugRecipe({ item }) {
    const bot = this.requireBot()
    const id = itemId(item)
    const table = bot.findBlock({ matching: (b) => b.name === 'crafting_table', maxDistance: 8 })
    return {
      item,
      id,
      table: table ? { x: table.position.x, y: table.position.y, z: table.position.z } : null,
      dataRecipes: (mcData.recipes[id] || []).length,
      recipesAll: bot.recipesAll(id, null, true).length,
      recipesFor2x2: bot.recipesFor(id, null, 1, null).length,
      recipesForTable: table ? bot.recipesFor(id, null, 1, table).length : 'no table',
      craftable: ['wooden_pickaxe', 'stone_pickaxe', 'crafting_table', 'furnace', 'wooden_sword', 'wooden_axe', 'stick']
        .map((n) => n + ':' + bot.recipesFor(itemId(n), null, 1, table).length)
        .join(' ')
    }
  }

  async probe() {
    const bot = this.requireBot()
    const p = bot.entity.position.floored()
    const grid = []
    for (let dy = -1; dy <= 2; dy++) {
      const row = []
      for (let dz = -1; dz <= 1; dz++) {
        const col = []
        for (let dx = -1; dx <= 1; dx++) {
          const b = bot.blockAt(p.offset(dx, dy, dz))
          col.push(b ? b.name.replace('minecraft:', '') : '?')
        }
        row.push(col.join(','))
      }
      grid.push('dy' + dy + ': ' + row.join(' | '))
    }
    const table = bot.findBlock({ matching: (b) => b.name === 'crafting_table', maxDistance: 24 })
    const feet = bot.blockAt(p)
    return {
      pos: { x: p.x, y: p.y, z: p.z },
      grid,
      inWater: bot.entity.isInWater,
      feet: feet && feet.name,
      aboveSky: bot.blockAt(p.offset(0, 40, 0)),
      table: table
        ? { pos: table.position, distance: +bot.entity.position.distanceTo(table.position).toFixed(1), canSee: bot.canSeeBlock(table) }
        : null
    }
  }

  async digUp({ max = 40, timeout = 90000 }) {
    const bot = this.requireBot()
    let dug = 0
    const startY = bot.entity.position.y
    for (let i = 0; i < max; i++) {
      if (this.task && this.task.cancelled) break
      const head = bot.blockAt(bot.entity.position.floored().offset(0, 2, 0))
      const feet = bot.blockAt(bot.entity.position.floored().offset(0, 1, 0))
      if (!head) break
      if (head.name === 'air' && feet.name === 'air') {
        // clear sky above: climb out
        bot.setControlState('jump', true)
        await sleep(600)
        bot.setControlState('jump', false)
        if (bot.entity.position.y > startY + 1) break
        continue
      }
      for (const b of [head, feet]) {
        if (!b || b.name === 'air') continue
        try {
          await this.equipBestTool(b)
          await withTimeout(bot.dig(b), timeout, 'dig up')
          dug++
        } catch (err) {
          this.note('digUp: ' + err.message)
          return { dug, stuck: true }
        }
      }
      bot.setControlState('jump', true)
      await sleep(150)
      bot.setControlState('jump', false)
    }
    bot.clearControlStates()
    return { dug, position: this.state().position, blockAbove: (bot.blockAt(bot.entity.position.floored().offset(0, 2, 0)) || {}).name }
  }
}

module.exports = { Core, sleep, withTimeout }
