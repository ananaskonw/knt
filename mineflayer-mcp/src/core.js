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
    movements.allowParkour = true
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

  async say(message) {
    this.requireBot().chat(message)
    return { sent: message }
  }

  async run(command) {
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
    await bot.tool.equipForBlock(block, { requireHarvest: false, getFromChest: false })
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
        await bot.tool.equipForBlock(block, { requireHarvest: false })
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
    const needsTable = mcData.recipes[id] && mcData.recipes[id].some((r) => r.requiresTable)
    if (needsTable) {
      table = bot.findBlock({ matching: blockId('crafting_table'), maxDistance: 32 })
      if (!table) {
        const invTable = bot.inventory.items().find((i) => i.name === 'crafting_table')
        if (!invTable) throw new Error('need a crafting_table nearby or in inventory for ' + item)
        await bot.equip(invTable, 'hand')
        await bot.placeBlock(bot.blockAt(bot.entity.position.offset(1, -1, 1)), new Vec3(0, 1, 0))
        await sleep(300)
        table = bot.findBlock({ matching: blockId('crafting_table'), maxDistance: 8 })
      }
      if (!table) throw new Error('crafting table placement failed')
    }
    const recipes = bot.recipesFor(id, null, 1, table)
    if (!recipes.length) throw new Error('no recipe for ' + item + ' with current inventory')
    await withTimeout(bot.craft(recipes[0], count, table), timeout, 'craft ' + item)
    return { crafted: item, count, state: this.state() }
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
}

module.exports = { Core, sleep, withTimeout }
