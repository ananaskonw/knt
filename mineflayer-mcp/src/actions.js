'use strict'
// Helpers shared by the tools: name lookup, entities, inventory maths, walking and digging.

const { goals } = require('mineflayer-pathfinder')
const { Vec3 } = require('vec3')
const { ToolError, sleep, r1, fmtPos, fmtBlock, norm, matchNames, suggest } = require('./util')

const AIR = new Set(['air', 'cave_air', 'void_air'])
const REPLACEABLE = new Set([...AIR, 'water', 'lava', 'flowing_water', 'flowing_lava', 'short_grass', 'grass', 'tallgrass',
  'tall_grass', 'fern', 'large_fern', 'snow', 'snow_layer', 'seagrass', 'tall_seagrass', 'fire', 'dead_bush', 'deadbush',
  'vine', 'light', 'bubble_column', 'structure_void', 'leaf_litter', 'short_dry_grass', 'tall_dry_grass', 'bush',
  'crimson_roots', 'warped_roots', 'nether_sprouts', 'hanging_roots', 'glow_lichen', 'sculk_vein'])
const INTERACTIVE = /^(.*chest|barrel|.*shulker_box|crafting_table|furnace|lit_furnace|blast_furnace|smoker|anvil|chipped_anvil|damaged_anvil|enchanting_table|brewing_stand|hopper|dropper|dispenser|lever|.*_button|.*_door|.*trapdoor|.*fence_gate|.*_bed|bed|note_block|loom|grindstone|stonecutter|smithing_table|cartography_table|beacon|lectern|repeater|comparator|.*_sign)$/
const FACES = [[0, -1, 0], [0, 1, 0], [-1, 0, 0], [1, 0, 0], [0, 0, -1], [0, 0, 1]]
// Never eaten automatically: harmful, or too valuable to waste on hunger.
const BAD_FOOD = new Set(['rotten_flesh', 'spider_eye', 'poisonous_potato', 'pufferfish', 'suspicious_stew', 'chorus_fruit',
  'golden_apple', 'enchanted_golden_apple'])
const EYE = 1.62

const vec = (a) => new Vec3(Math.floor(a.x), Math.floor(a.y), Math.floor(a.z))

// ---- entities

function droppedItem (e) {
  try { return e.getDroppedItem ? e.getDroppedItem() : null } catch { return null }
}

function isItemEntity (e) {
  return e.name === 'item' || e.name === 'item_stack' || (e.kind === 'Drops' && e.name !== 'experience_orb' && e.name !== 'xp_orb')
}

function entityKind (e) {
  if (e.type === 'player') return 'player'
  if (isItemEntity(e)) return 'item'
  if (e.kind === 'Hostile mobs' || e.type === 'hostile') return 'hostile'
  if (e.kind === 'Passive mobs' || e.kind === 'NPCs' || ['animal', 'passive', 'water_creature', 'ambient', 'mob', 'living'].includes(e.type)) return 'passive'
  if (e.kind === 'Vehicles') return 'vehicle'
  if (e.kind === 'Projectiles' || e.type === 'projectile') return 'projectile'
  return 'other'
}

const entityName = (e) => (e.type === 'player' ? e.username : (e.name || e.displayName || e.type || 'unknown'))

function entityLabel (e) {
  if (e.type === 'player') return `player ${e.username}`
  if (isItemEntity(e)) {
    const it = droppedItem(e)
    return it ? `item ${it.name} x${it.count}` : 'item'
  }
  return entityName(e)
}

// Finds the entity named by { entity_id } | { player } | { type } (nearest of a mob name or kind).
function resolveEntity (bot, a, { maxDistance = 64 } = {}) {
  if (a.entity_id !== undefined) {
    const e = bot.entities[a.entity_id]
    if (!e || e === bot.entity) throw new ToolError(`No entity with id ${a.entity_id} is loaded (it may have died or left view). find_entities lists current ids.`)
    return e
  }
  if (a.player) {
    const want = String(a.player).toLowerCase()
    const key = Object.keys(bot.players).find((n) => n.toLowerCase() === want)
    if (!key) throw new ToolError(`Player "${a.player}" is not online. Online: ${Object.keys(bot.players).join(', ') || 'nobody'}.`)
    const e = bot.players[key].entity
    if (!e) throw new ToolError(`Player ${key} is online but outside view distance, so their position is unknown. Ask for coordinates in chat or ask them to come closer.`)
    if (e === bot.entity) throw new ToolError('That is you.')
    return e
  }
  if (a.type) {
    const t = norm(a.type)
    const me = bot.entity.position
    let best = null
    let bestDist = maxDistance
    for (const e of Object.values(bot.entities)) {
      if (e === bot.entity || !e.position) continue
      if (norm(entityName(e)) !== t && entityKind(e) !== t) continue
      const d = e.position.distanceTo(me)
      if (d < bestDist) { bestDist = d; best = e }
    }
    if (!best) throw new ToolError(`No "${t}" within ${maxDistance} blocks. find_entities shows what is around.`)
    return best
  }
  throw new ToolError('Say which entity: entity_id, player, or type (e.g. "zombie").')
}

// ---- names and inventory

function resolveItemName (bot, name) {
  const n = norm(name)
  if (bot.registry.itemsByName[n]) return n
  const s = suggest(n, Object.keys(bot.registry.itemsByName))
  throw new ToolError(`Unknown item "${n}".` + (s.length ? ` Did you mean: ${s.join(', ')}?` : ''))
}

const blockIds = (bot, pattern) => matchNames(pattern, bot.registry.blocksByName, 'block').map((n) => bot.registry.blocksByName[n].id)

function invCounts (bot) {
  const m = {}
  for (const it of bot.inventory.items()) m[it.name] = (m[it.name] || 0) + it.count
  return m
}

function diffCounts (before, after) {
  const parts = []
  for (const k of new Set([...Object.keys(before), ...Object.keys(after)])) {
    const d = (after[k] || 0) - (before[k] || 0)
    if (d) parts.push(`${k} ${d > 0 ? '+' : ''}${d}`)
  }
  return parts.length ? parts.join(', ') : 'none'
}

function invSummary (bot, max = 15) {
  const entries = Object.entries(invCounts(bot)).sort((a, b) => b[1] - a[1])
  if (!entries.length) return 'empty'
  return entries.slice(0, max).map(([n, c]) => `${n} x${c}`).join(', ') + (entries.length > max ? `, +${entries.length - max} more kinds` : '')
}

function requireInvItem (bot, name) {
  const n = resolveItemName(bot, name)
  const it = bot.inventory.items().find((i) => i.name === n)
  if (!it) throw new ToolError(`You have no ${n}. Inventory: ${invSummary(bot)}.`)
  return it
}

function pickFood (bot) {
  const foods = bot.registry.foodsByName || {}
  const pool = bot.inventory.items().filter((it) => foods[it.name] && !BAD_FOOD.has(it.name))
  if (!pool.length) return null
  const deficit = 20 - bot.food
  pool.sort((a, b) => foods[b.name].foodPoints - foods[a.name].foodPoints)
  return pool.find((it) => foods[it.name].foodPoints <= deficit + 1) || pool[pool.length - 1]
}

const MATERIAL = ['wooden', 'golden', 'stone', 'iron', 'diamond', 'netherite']
function bestWeapon (bot) {
  let best = null
  let bestScore = 0
  for (const it of bot.inventory.items()) {
    const m = /^(\w+?)_(sword|axe)$/.exec(it.name)
    let score = 0
    if (m && MATERIAL.includes(m[1])) score = (m[2] === 'sword' ? 10 : 5) + MATERIAL.indexOf(m[1])
    else if (it.name === 'trident' || it.name === 'mace') score = 12
    if (score > bestScore) { bestScore = score; best = it }
  }
  return best
}

// ---- digging

function digTimeWith (bot, block, item) {
  return block.digTime(item ? item.type : null, bot.game.gameMode === 'creative', false, false, item ? item.enchants : [], bot.entity.effects)
}

// The fastest tool for a block, or null when nothing beats the bare hand.
function bestTool (bot, block) {
  let best = null
  let bestTime = digTimeWith(bot, block, null)
  for (const it of bot.inventory.items()) {
    let t
    try { t = digTimeWith(bot, block, it) } catch { continue }
    if (t < bestTime - 1) { bestTime = t; best = it }
  }
  return best
}

const harvestToolNames = (bot, block) => Object.keys(block.harvestTools || {}).map((id) => bot.registry.items[id] && bot.registry.items[id].name).filter(Boolean)

function canHarvestWith (bot, block, item) {
  if (bot.game.gameMode === 'creative' || !block.harvestTools) return true
  return !!(item && block.harvestTools[item.type])
}

const canHarvestWithAny = (bot, block) => bot.game.gameMode === 'creative' || !block.harvestTools || bot.inventory.items().some((it) => block.harvestTools[it.type])

function nearestBlock (bot, patterns, maxDistance = 48) {
  const ids = []
  for (const p of patterns) {
    try { ids.push(...blockIds(bot, p)) } catch {}
  }
  if (!ids.length) return null
  const me = bot.entity.position
  const found = bot.findBlocks({ matching: ids, maxDistance, count: 20 })
  found.sort((a, b) => a.distanceTo(me) - b.distanceTo(me))
  return found[0] || null
}

// ---- walking

async function gotoGoal (s, task, goal, { movements, stuckMs = 12000 } = {}) {
  const bot = s.bot
  bot.pathfinder.setMovements(movements || s.makeMovements())
  let last = bot.entity.position.clone()
  let lastMove = Date.now()
  let stuck = false
  const timer = setInterval(() => {
    if (s.bot !== bot || !bot.entity) return
    const p = bot.entity.position
    if (p.distanceTo(last) > 0.3 || bot.pathfinder.isMining() || bot.pathfinder.isBuilding()) {
      last = p.clone()
      lastMove = Date.now()
    } else if (Date.now() - lastMove > stuckMs) {
      stuck = true
      bot.pathfinder.setGoal(null)
    }
  }, 1000)
  try {
    await bot.pathfinder.goto(goal)
  } catch (e) {
    if (task && task.aborted) throw e
    const m = String((e && e.message) || e)
    if (stuck) throw new ToolError(`got stuck at ${fmtPos(bot.entity.position)} (no progress for ${stuckMs / 1000}s)`)
    if (/NoPath/i.test(m)) throw new ToolError('no path found (unreachable, in unloaded chunks, or blocked while digging/placing is switched off in settings)')
    if (/Timeout/i.test(m)) throw new ToolError('the path search timed out (too far or too complex); aim for a closer intermediate point')
    throw new ToolError(`movement was interrupted (${m})`)
  } finally {
    clearInterval(timer)
    try { bot.clearControlStates() } catch {}
  }
}

// Walks until the block is within reach. Does nothing when it already is.
async function approachBlock (s, task, pos, reach = 4) {
  const bot = s.bot
  const center = pos.offset(0.5, 0.5, 0.5)
  const eye = () => bot.entity.position.offset(0, EYE, 0)
  if (eye().distanceTo(center) <= reach) return
  // The pathfinder may dig its way there, but it must not break the block we are walking to.
  const movements = s.makeMovements()
  movements.exclusionAreasBreak.push((b) => (b && b.position && b.position.equals(pos) ? 100 : 0))
  try {
    await gotoGoal(s, task, new goals.GoalLookAtBlock(pos, bot.world, { reach }), { movements })
  } catch (e) {
    if (task && task.aborted) throw e
    try {
      await gotoGoal(s, task, new goals.GoalNear(pos.x, pos.y, pos.z, 2), { movements })
    } catch (e2) {
      if (task && task.aborted) throw e2
      if (eye().distanceTo(center) > reach + 1) throw new ToolError(`Could not get within reach of ${fmtBlock(pos)}: ${e2.message}. You are ${r1(eye().distanceTo(center))}m away.`)
    }
  }
}

// Walks over item drops lying near a position so they are picked up.
async function pickupNear (s, task, pos, { radius = 5, maxMs = 6000 } = {}) {
  const bot = s.bot
  const center = pos.offset(0.5, 0.5, 0.5)
  const skip = new Set()
  await sleep(350)
  const end = Date.now() + maxMs
  while (Date.now() < end) {
    if (task) task.check()
    const me = bot.entity.position
    const items = Object.values(bot.entities)
      .filter((e) => isItemEntity(e) && e.isValid !== false && !skip.has(e.id) && e.position.distanceTo(center) <= radius)
      .sort((a, b) => a.position.distanceTo(me) - b.position.distanceTo(me))
    if (!items.length) return
    const it = items[0]
    if (it.position.distanceTo(me) < 1.2) {
      await sleep(300)
      if (it.isValid !== false && it.position.distanceTo(bot.entity.position) < 1.2) skip.add(it.id)
      continue
    }
    const p = it.position.floored()
    try {
      await gotoGoal(s, task, new goals.GoalNear(p.x, p.y, p.z, 1), { stuckMs: 3000 })
      if (it.isValid !== false && it.position.distanceTo(bot.entity.position) >= 1.2) {
        await gotoGoal(s, task, new goals.GoalBlock(p.x, p.y, p.z), { stuckMs: 3000 })
      }
    } catch (e) {
      if (task && task.aborted) throw e
      skip.add(it.id)
    }
    await sleep(200)
  }
}

// Walks to a block, equips the best tool and breaks it. Returns what was broken.
async function digBlock (s, task, pos, { pickup = true } = {}) {
  const bot = s.bot
  let block = bot.blockAt(pos)
  if (!block) throw new ToolError(`The block at ${fmtBlock(pos)} is not loaded (too far away). Move closer first.`)
  if (AIR.has(block.name)) throw new ToolError(`Nothing to dig at ${fmtBlock(pos)}: it is ${block.name}.`)
  if (block.diggable === false) throw new ToolError(`${block.name} at ${fmtBlock(pos)} cannot be broken.`)
  await approachBlock(s, task, pos)
  if (task) task.check()
  block = bot.blockAt(pos)
  if (!block || AIR.has(block.name)) return { name: 'air', harvested: false, gone: true }
  const tool = bestTool(bot, block)
  if (tool) await bot.equip(tool, 'hand')
  const harvested = canHarvestWith(bot, block, bot.heldItem)
  const name = block.name
  await bot.dig(block, true)
  if (pickup && harvested) await pickupNear(s, task, pos)
  return { name, harvested, tools: harvested ? [] : harvestToolNames(bot, block) }
}

module.exports = {
  AIR, REPLACEABLE, INTERACTIVE, FACES, EYE, vec,
  droppedItem, isItemEntity, entityKind, entityName, entityLabel, resolveEntity,
  resolveItemName, blockIds, invCounts, diffCounts, invSummary, requireInvItem, pickFood, bestWeapon,
  bestTool, harvestToolNames, canHarvestWith, canHarvestWithAny, nearestBlock,
  gotoGoal, approachBlock, pickupNear, digBlock
}
