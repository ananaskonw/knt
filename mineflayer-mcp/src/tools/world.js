'use strict'
// Perception: everything a text-only model needs to "see" the world.

const { Vec3 } = require('vec3')
const { ToolError, r1, fmtPos, fmtBlock, relDesc, toMcYaw, toMcPitch, facingName, matchNames, norm } = require('../util')
const A = require('../actions')
const { obj, str, num, int, XYZ } = require('./schema')

const GAMEMODES = ['survival', 'creative', 'adventure', 'spectator']
const NOTABLE = /(_ore$|_log$|_stem$|^log2?$|_bed$|^bed$|_door$|shulker_box$|^(crafting_table|furnace|lit_furnace|blast_furnace|smoker|chest|trapped_chest|barrel|ender_chest|anvil|enchanting_table|brewing_stand|smithing_table|grindstone|stonecutter|loom|cartography_table|lectern|composter|bell|beacon|spawner|mob_spawner|obsidian|ancient_debris|water|lava|farmland|torch|wall_torch|ladder|nether_portal|portal|end_portal|end_portal_frame|bookshelf|hay_block|melon|pumpkin|sugar_cane|reeds|bamboo|cactus|wheat|carrots|potatoes|beetroots|nether_wart|sweet_berry_bush|bee_nest|beehive|cobweb|web|tnt|campfire|lantern|jukebox|hopper|dispenser|dropper|rail|powered_rail|diamond_block|emerald_block|gold_block|iron_block|coal_block|lapis_block|redstone_block|copper_block|netherite_block|raw_iron_block|raw_gold_block|raw_copper_block)$)/

function clock (bot) {
  const t = bot.time.timeOfDay
  const h = Math.floor((t / 1000 + 6) % 24)
  const m = Math.floor(((t % 1000) / 1000) * 60)
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
}

function itemText (it) {
  let s = `${it.name} x${it.count}`
  try {
    if (it.maxDurability) s += ` (durability ${it.maxDurability - (it.durabilityUsed || 0)}/${it.maxDurability})`
    const ench = it.enchants || []
    if (ench.length) s += ` [${ench.map((e) => `${e.name} ${e.lvl}`).join(', ')}]`
  } catch {}
  return s
}

function cursorText (bot) {
  try {
    const ent = bot.entityAtCursor(6)
    if (ent) return `${A.entityLabel(ent)} (entity ${ent.id}, ${r1(ent.position.distanceTo(bot.entity.position))}m away)`
    const b = bot.blockAtCursor(6)
    if (b) return `${b.name} at ${fmtBlock(b.position)}`
  } catch {}
  return 'nothing within 6 blocks'
}

function nearbyEntities (bot, radius) {
  const me = bot.entity.position
  return Object.values(bot.entities)
    .filter((e) => e !== bot.entity && e.position && e.isValid !== false && e.position.distanceTo(me) <= radius)
    .map((e) => ({ e, d: e.position.distanceTo(me), kind: A.entityKind(e) }))
    .sort((a, b) => a.d - b.d)
}

function statusText (s) {
  const bot = s.requireBot()
  const e = bot.entity
  const p = e.position
  const L = []
  L.push(`Connected to ${s.conn.host}:${s.conn.port} as ${bot.username}. Minecraft ${bot.version}, ${bot.game.gameMode} mode, ${bot.game.dimension}${bot.game.difficulty ? `, difficulty ${bot.game.difficulty}` : ''}${bot.game.hardcore ? ', HARDCORE' : ''}.`)
  L.push(`Position: ${fmtPos(p)} (block ${fmtBlock(p)}), facing ${facingName(e.yaw)} (yaw ${toMcYaw(e.yaw)}, pitch ${toMcPitch(e.pitch)})${e.onGround ? '' : ', not on the ground'}${e.isInWater ? ', in water' : ''}.`)
  let vitals = `Health ${r1(bot.health)}/20, food ${bot.food}/20, XP level ${bot.experience ? bot.experience.level : 0}`
  if (bot.oxygenLevel !== undefined && bot.oxygenLevel < 20) vitals += `, air ${bot.oxygenLevel}/20`
  L.push(vitals + '.')
  const armor = ['head', 'torso', 'legs', 'feet'].map((d) => bot.inventory.slots[bot.getEquipmentDestSlot(d)]).filter(Boolean).map((it) => it.name)
  const off = bot.inventory.slots[bot.getEquipmentDestSlot('off-hand')]
  L.push(`Holding: ${bot.heldItem ? itemText(bot.heldItem) : 'nothing'}${off ? `; off-hand: ${off.name}` : ''}; armor: ${armor.length ? armor.join(', ') : 'none'}.`)
  L.push(`Inventory: ${A.invSummary(bot, 12)}.`)
  if (bot.time && bot.time.timeOfDay !== undefined) {
    L.push(`Time: day ${bot.time.day}, ${clock(bot)} (${bot.time.isDay ? 'day' : 'NIGHT'}), weather ${bot.thunderState > 0 ? 'thunderstorm' : bot.isRaining ? 'rain' : 'clear'}.`)
  }
  const below = bot.blockAt(p.offset(0, -0.5, 0))
  L.push(`Standing on: ${below ? below.name : 'unknown'}. Looking at: ${cursorText(bot)}.`)
  const near = nearbyEntities(bot, 48)
  const players = near.filter((n) => n.kind === 'player')
  const hostile = near.filter((n) => n.kind === 'hostile' && n.d <= 24)
  const online = Object.keys(bot.players).filter((n) => n !== bot.username)
  L.push(`Players online: ${online.length ? online.join(', ') : 'only you'}.` + (players.length ? ` In view: ${players.map((n) => `${n.e.username} ${relDesc(p, n.e.position)}`).join('; ')}.` : ''))
  if (hostile.length) L.push(`Hostile mobs within 24 blocks: ${hostile.slice(0, 6).map((n) => `${A.entityName(n.e)} ${relDesc(p, n.e.position)} (entity ${n.e.id})`).join('; ')}${hostile.length > 6 ? `; +${hostile.length - 6} more` : ''}.`)
  L.push(`Task: ${s.taskLabel()}. Settings: ${Object.entries(s.settings).map(([k, v]) => `${k}=${v}`).join(', ')}.`)
  return L.join('\n')
}

// One line per compass direction: how far the bot could walk before something stops it.
function probeDirections (bot) {
  const me = bot.entity.position.floored()
  const solid = (b) => b && b.boundingBox === 'block'
  const out = []
  for (const [name, dx, dz] of [['north', 0, -1], ['east', 1, 0], ['south', 0, 1], ['west', -1, 0]]) {
    let desc = 'walkable for 8+ blocks'
    let y = me.y
    for (let i = 1; i <= 8; i++) {
      const x = me.x + dx * i
      const z = me.z + dz * i
      const feet = bot.blockAt(new Vec3(x, y, z))
      const head = bot.blockAt(new Vec3(x, y + 1, z))
      if (!feet || !head) { desc = `not loaded beyond ${i - 1} blocks`; break }
      if (solid(feet)) {
        if (!solid(head) && !solid(bot.blockAt(new Vec3(x, y + 2, z)))) { y += 1; continue }
        desc = `wall of ${feet.name} after ${i - 1} block(s)`
        break
      }
      if (solid(head)) { desc = `low ceiling (${head.name}) after ${i - 1} block(s)`; break }
      let drop = 0
      let ground = bot.blockAt(new Vec3(x, y - 1, z))
      while (ground && !solid(ground) && !/water|lava/.test(ground.name) && drop < 4) {
        drop++
        ground = bot.blockAt(new Vec3(x, y - 1 - drop, z))
      }
      if (ground && /lava/.test(ground.name)) { desc = `LAVA after ${i - 1} block(s)`; break }
      if (ground && /water/.test(ground.name)) { desc = `water after ${i - 1} block(s)`; break }
      if (drop >= 4) { desc = `drop of 4+ blocks after ${i - 1} block(s)`; break }
      y -= drop
    }
    out.push(`${name}: ${desc}`)
  }
  return out.join('; ')
}

function lookAround (s, radius) {
  const bot = s.requireBot()
  const me = bot.entity.position
  const L = []
  const feet = bot.blockAt(me)
  const below = bot.blockAt(me.offset(0, -0.5, 0))
  let where = `You are at ${fmtBlock(me)} standing on ${below ? below.name : 'unknown'}, facing ${facingName(bot.entity.yaw)}`
  if (feet) {
    where += `; light ${Math.max(feet.light || 0, feet.skyLight || 0)}${feet.skyLight === 15 ? ' (open sky)' : feet.skyLight === 0 ? ' (no sky: underground or indoors)' : ''}`
    if (feet.biome && feet.biome.name) where += `; biome ${feet.biome.name}`
  }
  L.push(where + '.')
  L.push(`Looking at: ${cursorText(bot)}.`)
  L.push(`Paths: ${probeDirections(bot)}.`)

  const near = nearbyEntities(bot, radius)
  const listed = near.filter((n) => n.kind === 'player' || n.kind === 'hostile')
  L.push('')
  L.push(`Entities within ${radius} blocks:`)
  if (!near.length) L.push('  none')
  for (const n of listed.slice(0, 15)) {
    L.push(`  ${n.kind === 'hostile' ? 'HOSTILE ' : ''}${A.entityLabel(n.e)} — ${relDesc(me, n.e.position)} at ${fmtBlock(n.e.position)} (entity ${n.e.id})`)
  }
  const groups = new Map()
  for (const n of near) {
    if (n.kind === 'player' || n.kind === 'hostile') continue
    const key = n.kind === 'item' ? A.entityLabel(n.e).replace(/ x\d+$/, '') : A.entityName(n.e)
    const g = groups.get(key) || { count: 0, first: n }
    g.count++
    groups.set(key, g)
  }
  for (const [name, g] of [...groups.entries()].sort((a, b) => a[1].first.d - b[1].first.d).slice(0, 20)) {
    L.push(`  ${name}${g.count > 1 ? ` x${g.count}` : ''} — nearest ${relDesc(me, g.first.e.position)} at ${fmtBlock(g.first.e.position)} (entity ${g.first.e.id})`)
  }

  const ids = Object.values(bot.registry.blocksByName).filter((b) => NOTABLE.test(b.name)).map((b) => b.id)
  const cap = 4000
  const found = bot.findBlocks({ matching: ids, maxDistance: radius, count: cap })
  const byName = new Map()
  for (const pos of found) {
    const b = bot.blockAt(pos)
    if (!b) continue
    const d = pos.distanceTo(me)
    const g = byName.get(b.name) || { count: 0, pos, d }
    g.count++
    if (d < g.d) { g.d = d; g.pos = pos }
    byName.set(b.name, g)
  }
  L.push('')
  L.push(`Notable blocks within ${radius} blocks${found.length >= cap ? ' (counts capped)' : ''}:`)
  if (!byName.size) L.push('  none (plain terrain; use find_blocks for a specific block or scan_blocks for a map)')
  for (const [name, g] of [...byName.entries()].sort((a, b) => a[1].d - b[1].d).slice(0, 30)) {
    L.push(`  ${name} x${g.count} — nearest at ${fmtBlock(g.pos)} (${relDesc(me, g.pos.offset(0.5, 0.5, 0.5))})`)
  }
  return L.join('\n')
}

module.exports = () => [
  {
    name: 'status',
    readOnly: true,
    description: 'Overview of yourself and the game: position, facing, health, food, held item, inventory summary, time, weather, players, nearby threats and the running task. Call it after connecting and whenever you are unsure of your state.',
    inputSchema: obj({}),
    handler: async (a, s) => statusText(s)
  },
  {
    name: 'look_around',
    readOnly: true,
    description: 'Your eyes: lists nearby entities (players, mobs, dropped items) with distance and compass direction, notable blocks (ores, logs, chests, crafting tables, beds, water, lava, doors, crops ...) with the nearest position of each, how far you can walk in each direction, light and biome. Use it before deciding what to do.',
    inputSchema: obj({ radius: int('Search radius in blocks (default 24).', { minimum: 4, maximum: 64 }) }),
    handler: async (a, s) => lookAround(s, a.radius ?? 24)
  },
  {
    name: 'scan_blocks',
    readOnly: true,
    description: 'Text map of the blocks around you (or around x,y,z): one character grid per height level with a legend. Columns run west to east, rows north to south. Use it to understand terrain, buildings and where to place or dig.',
    inputSchema: obj({
      radius: int('Horizontal radius in blocks (default 5, so an 11x11 grid).', { minimum: 1, maximum: 12 }),
      y_from: int('Lowest level relative to the centre height (default -1: the ground under you).', { minimum: -16, maximum: 16 }),
      y_to: int('Highest level relative to the centre height (default 2).', { minimum: -16, maximum: 16 }),
      x: num('Centre X. Default: your position.'),
      y: num('Centre Y.'),
      z: num('Centre Z.')
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const me = bot.entity.position.floored()
      const c = a.x !== undefined && a.y !== undefined && a.z !== undefined ? A.vec(a) : me
      const r = a.radius ?? 5
      let y0 = c.y + (a.y_from ?? -1)
      let y1 = c.y + (a.y_to ?? 2)
      if (y1 < y0) [y0, y1] = [y1, y0]
      const counts = new Map()
      const layers = []
      for (let y = y1; y >= y0; y--) {
        const rows = []
        for (let z = c.z - r; z <= c.z + r; z++) {
          const row = []
          for (let x = c.x - r; x <= c.x + r; x++) {
            const b = bot.blockAt(new Vec3(x, y, z))
            const name = b ? b.name : '?'
            row.push(name)
            counts.set(name, (counts.get(name) || 0) + 1)
          }
          rows.push(row)
        }
        layers.push({ y, rows })
      }
      const fixed = { air: '.', cave_air: '.', void_air: '.', water: '~', flowing_water: '~', lava: '!', flowing_lava: '!', '?': '?' }
      const pool = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789#%&*+=<>/'
      const names = [...counts.entries()].filter(([n]) => !(n in fixed)).sort((p, q) => q[1] - p[1]).map(([n]) => n)
      const sym = new Map(names.map((n, i) => [n, pool[i] || '$']))
      const out = [`Blocks around ${fmtBlock(c)}. Columns: x ${c.x - r} to ${c.x + r} (west to east). Rows: z ${c.z - r} to ${c.z + r} (north to south). Highest level first.`]
      for (const layer of layers) {
        const rel = layer.y - me.y
        out.push(`y=${layer.y}${rel === 0 ? ' (your feet)' : rel === 1 ? ' (your head)' : rel === -1 ? ' (the ground under you)' : ''}`)
        layer.rows.forEach((row, zi) => {
          out.push(row.map((n, xi) => ((rel === 0 || rel === 1) && c.x - r + xi === me.x && c.z - r + zi === me.z ? '@' : (fixed[n] || sym.get(n)))).join(' '))
        })
      }
      out.push('Legend: @ you, . air, ~ water, ! lava, ? not loaded' + names.map((n) => `, ${sym.get(n)} ${n}`).join(''))
      return out.join('\n')
    }
  },
  {
    name: 'block_at',
    readOnly: true,
    description: 'Details of one block: type, state properties, whether it is solid, the best tool you carry for it and whether breaking it would drop anything.',
    inputSchema: obj(XYZ, ['x', 'y', 'z']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = A.vec(a)
      const b = bot.blockAt(pos)
      if (!b) throw new ToolError(`${fmtBlock(pos)} is not loaded (too far away).`)
      let props = {}
      try { props = b.getProperties() || {} } catch {}
      const propText = Object.keys(props).length ? ` [${Object.entries(props).map(([k, v]) => `${k}=${v}`).join(', ')}]` : ''
      const L = [`${b.name}${propText} at ${fmtBlock(pos)}, ${relDesc(bot.entity.position, pos.offset(0.5, 0.5, 0.5))}.`]
      const up = bot.blockAt(pos.offset(0, 1, 0))
      const down = bot.blockAt(pos.offset(0, -1, 0))
      L.push(`${b.boundingBox === 'block' ? 'Solid' : 'Not solid (can be walked through)'}; above it: ${up ? up.name : '?'}; below it: ${down ? down.name : '?'}; light ${b.light ?? '?'}${b.biome && b.biome.name ? `; biome ${b.biome.name}` : ''}.`)
      if (!A.AIR.has(b.name)) {
        if (b.diggable === false) L.push('Cannot be broken.')
        else {
          const tool = A.bestTool(bot, b)
          L.push(`Best tool you carry: ${tool ? tool.name : 'bare hand'}. ` + (A.canHarvestWithAny(bot, b) ? 'Breaking it drops items.' : `Breaking it drops NOTHING without one of: ${A.harvestToolNames(bot, b).join(', ')}.`))
        }
      }
      return L.join('\n')
    }
  },
  {
    name: 'find_blocks',
    readOnly: true,
    description: 'Find the nearest blocks of a type, e.g. "diamond_ore", "*_log", "chest" or "crafting_table,furnace". Returns positions sorted by distance. Only loaded chunks are searched (roughly the server view distance).',
    inputSchema: obj({
      block: str('Block name, glob with * or comma-separated list.'),
      radius: int('Search radius in blocks (default 48).', { minimum: 1, maximum: 256 }),
      limit: int('How many positions to list (default 10).', { minimum: 1, maximum: 100 })
    }, ['block']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const ids = A.blockIds(bot, a.block)
      const radius = a.radius ?? 48
      const limit = a.limit ?? 10
      const cap = Math.max(limit * 4, 256)
      const me = bot.entity.position
      const found = bot.findBlocks({ matching: ids, maxDistance: radius, count: cap })
      if (!found.length) return `No ${a.block} within ${radius} blocks of you (in loaded chunks). Try a larger radius or explore: walk a few hundred blocks and search again.`
      found.sort((p, q) => p.distanceTo(me) - q.distanceTo(me))
      const L = [`${found.length}${found.length >= cap ? '+' : ''} matching block(s) within ${radius}; nearest ${Math.min(limit, found.length)}:`]
      for (const pos of found.slice(0, limit)) {
        const b = bot.blockAt(pos)
        L.push(`  ${b ? b.name : '?'} at ${fmtBlock(pos)} — ${relDesc(me, pos.offset(0.5, 0.5, 0.5))}`)
      }
      return L.join('\n')
    }
  },
  {
    name: 'find_entities',
    readOnly: true,
    description: 'List entities around you with their id, position, distance and direction. Filter by type ("zombie", "cow", "villager") or kind ("player", "hostile", "passive", "item", "vehicle"). The ids are used by goto, follow, attack, look and use_entity.',
    inputSchema: obj({
      type: str('Entity type or kind to keep. Default: everything.'),
      radius: int('Radius in blocks (default 32).', { minimum: 1, maximum: 128 }),
      limit: int('Maximum entries (default 25).', { minimum: 1, maximum: 100 })
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const me = bot.entity.position
      const want = a.type ? norm(a.type) : null
      const near = nearbyEntities(bot, a.radius ?? 32).filter((n) => !want || n.kind === want || norm(A.entityName(n.e)) === want)
      if (!near.length) return `No ${want || 'entities'} within ${a.radius ?? 32} blocks.`
      const limit = a.limit ?? 25
      const L = [`${near.length} entit${near.length === 1 ? 'y' : 'ies'}${near.length > limit ? `, nearest ${limit}` : ''}:`]
      for (const n of near.slice(0, limit)) {
        let extra = ''
        if (n.e.type === 'player' && n.e.heldItem) extra = `, holding ${n.e.heldItem.name}`
        L.push(`  entity ${n.e.id}: ${A.entityLabel(n.e)} (${n.kind}) at ${fmtPos(n.e.position)} — ${relDesc(me, n.e.position)}${extra}`)
      }
      return L.join('\n')
    }
  },
  {
    name: 'players',
    readOnly: true,
    description: 'Players currently on the server (the tab list) with ping and game mode, plus position for those within view distance.',
    inputSchema: obj({}),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const me = bot.entity.position
      const L = []
      for (const p of Object.values(bot.players)) {
        let line = `  ${p.username}${p.username === bot.username ? ' (you)' : ''}: ping ${p.ping ?? '?'}ms, ${GAMEMODES[p.gamemode] || 'unknown mode'}`
        if (p.entity && p.username !== bot.username) line += `, at ${fmtBlock(p.entity.position)} — ${relDesc(me, p.entity.position)}`
        else if (p.username !== bot.username) line += ', out of view'
        L.push(line)
      }
      return `${L.length} player(s) online:\n${L.join('\n')}`
    }
  }
]

module.exports.statusText = statusText
module.exports.itemText = itemText
