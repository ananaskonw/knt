'use strict'
// Changing the world: digging, gathering, placing and using things.

const { goals } = require('mineflayer-pathfinder')
const { Vec3 } = require('vec3')
const { ToolError, sleep, r1, fmtBlock } = require('../util')
const A = require('../actions')
const { obj, str, num, int, bool, WAIT, XYZ, TARGET } = require('./schema')

function stateText (b) {
  if (!b) return 'unloaded'
  let props = {}
  try { props = b.getProperties() || {} } catch {}
  const keys = Object.keys(props)
  return keys.length ? `${b.name} [${keys.map((k) => `${k}=${props[k]}`).join(', ')}]` : b.name
}

module.exports = () => [
  {
    name: 'dig',
    description: 'Break one block. Walks into reach if needed, equips the best tool you carry, digs and picks up the drop. Warns when the block needs a better tool to drop anything.',
    inputSchema: obj({ ...XYZ, wait_seconds: WAIT }, ['x', 'y', 'z']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = A.vec(a)
      return s.runTask(`dig ${fmtBlock(pos)}`, async (task) => {
        task.quiet = true
        const before = A.invCounts(bot)
        const res = await A.digBlock(s, task, pos)
        if (res.gone) return `The block at ${fmtBlock(pos)} is already gone.`
        let text = `Broke ${res.name} at ${fmtBlock(pos)}. Picked up: ${A.diffCounts(before, A.invCounts(bot))}.`
        if (!res.harvested) text += ` It dropped nothing because ${res.name} needs one of: ${res.tools.join(', ')}.`
        return text
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'collect',
    description: 'Gather blocks of a type: repeatedly finds the nearest one, walks to it, mines it with the best tool and picks up the drops, until count are mined. The main tool for getting wood, stone, ores, sand and crops. Example: {"block": "*_log", "count": 5}.',
    inputSchema: obj({
      block: str('Block name, glob or comma list, e.g. "oak_log", "*_log", "stone", "iron_ore,deepslate_iron_ore".'),
      count: int('How many blocks to mine (default 1).', { minimum: 1, maximum: 256 }),
      radius: int('How far to search from where you stand (default 48).', { minimum: 2, maximum: 128 }),
      wait_seconds: WAIT
    }, ['block']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const ids = A.blockIds(bot, a.block)
      const count = a.count ?? 1
      const radius = a.radius ?? 48
      return s.runTask(`collect ${count} ${a.block}`, async (task) => {
        task.quiet = true
        const before = A.invCounts(bot)
        const failed = new Set()
        let mined = 0
        let why = ''
        while (mined < count) {
          task.check()
          const me = bot.entity.position
          const found = bot.findBlocks({ matching: ids, maxDistance: radius, count: 128 }).filter((p) => !failed.has(p.toString()))
          if (!found.length) {
            why = mined || failed.size ? `no more reachable ${a.block} within ${radius} blocks` : `no ${a.block} within ${radius} blocks (explore further or raise radius)`
            break
          }
          found.sort((p, q) => p.distanceTo(me) - q.distanceTo(me))
          const pos = found[0]
          const block = bot.blockAt(pos)
          if (block && !A.canHarvestWithAny(bot, block)) {
            throw new ToolError(`${block.name} drops nothing without one of: ${A.harvestToolNames(bot, block).join(', ')}. Craft the tool first. Mined ${mined} so far.`)
          }
          try {
            const res = await A.digBlock(s, task, pos)
            if (!res.gone) mined++
            task.note = `${mined}/${count} mined`
          } catch (e) {
            if (task.aborted) throw e
            failed.add(pos.toString())
            why = e.message
            if (failed.size >= 6) { why = `several blocks could not be reached (last: ${e.message})`; break }
          }
          await s.maybeEat()
        }
        const gained = A.diffCounts(before, A.invCounts(bot))
        if (!mined) throw new ToolError(`Collected nothing: ${why}.`)
        return `Mined ${mined}/${count} ${a.block}${mined < count ? ` — stopped: ${why}` : ''}. Inventory change: ${gained}.`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'place',
    description: 'Place a block from your inventory so that it occupies x,y,z. The spot must be empty (air, water, grass) and touch an existing solid block. Walks into reach and steps out of the way if needed.',
    inputSchema: obj({ item: str('Item to place, e.g. "cobblestone", "crafting_table", "torch".'), ...XYZ, wait_seconds: WAIT }, ['item', 'x', 'y', 'z']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = A.vec(a)
      const itemName = A.resolveItemName(bot, a.item)
      return s.runTask(`place ${itemName}`, async (task) => {
        A.requireInvItem(bot, itemName)
        const target = bot.blockAt(pos)
        if (!target) throw new ToolError(`${fmtBlock(pos)} is not loaded; move closer.`)
        if (!A.REPLACEABLE.has(target.name)) throw new ToolError(`Cannot place at ${fmtBlock(pos)}: it already contains ${target.name}. Dig it first or choose another spot.`)
        const refs = []
        for (const [dx, dy, dz] of A.FACES) {
          const ref = bot.blockAt(pos.offset(dx, dy, dz))
          if (ref && ref.boundingBox === 'block' && !A.REPLACEABLE.has(ref.name)) {
            refs.push({ ref, face: new Vec3(-dx, -dy, -dz), interactive: A.INTERACTIVE.test(ref.name) ? 1 : 0 })
          }
        }
        if (!refs.length) throw new ToolError(`Cannot place at ${fmtBlock(pos)}: no solid block touches that spot, and blocks cannot float. Build out from an existing block.`)
        refs.sort((p, q) => p.interactive - q.interactive)
        const center = pos.offset(0.5, 0.5, 0.5)
        try {
          await A.gotoGoal(s, task, new goals.GoalPlaceBlock(pos, bot.world, { range: 4 }))
        } catch (e) {
          if (task.aborted) throw e
          if (bot.entity.position.offset(0, A.EYE, 0).distanceTo(center) > 4.5) throw new ToolError(`Could not get within reach of ${fmtBlock(pos)}: ${e.message}.`)
        }
        task.check()
        await bot.equip(A.requireInvItem(bot, itemName), 'hand')
        const { ref, face, interactive } = refs[0]
        // Sneaking keeps a right click on a chest or table from opening it.
        if (interactive) bot.setControlState('sneak', true)
        try {
          await bot.placeBlock(ref, face)
        } catch (e) {
          const now = bot.blockAt(pos)
          if (!now || A.REPLACEABLE.has(now.name)) {
            throw new ToolError(`The server did not accept placing ${itemName} at ${fmtBlock(pos)} (${e.message}). You may be standing in that spot, be too far away, or the area is protected.`)
          }
        } finally {
          if (interactive) bot.setControlState('sneak', false)
        }
        // The server confirms the used-up item a moment after the block appears.
        await sleep(250)
        const placed = bot.blockAt(pos)
        return `Placed ${placed ? placed.name : itemName} at ${fmtBlock(pos)}. ${itemName} left: ${A.invCounts(bot)[itemName] || 0}.`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'use_block',
    description: 'Right-click a block: open or close doors, trapdoors and gates, flip levers, press buttons, or use an item on it (hoe on dirt, bone_meal on crops, seeds on farmland, flint_and_steel). For chests use container, for furnaces use furnace, for beds use sleep.',
    inputSchema: obj({ ...XYZ, item: str('Item to hold while clicking. Default: whatever is in your hand.'), wait_seconds: WAIT }, ['x', 'y', 'z']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = A.vec(a)
      return s.runTask(`use_block ${fmtBlock(pos)}`, async (task) => {
        if (!bot.blockAt(pos)) throw new ToolError(`${fmtBlock(pos)} is not loaded; move closer.`)
        await A.approachBlock(s, task, pos, 3.5)
        if (a.item) await bot.equip(A.requireInvItem(bot, a.item), 'hand')
        const block = bot.blockAt(pos)
        const before = stateText(block)
        await bot.activateBlock(block)
        await sleep(300)
        const after = stateText(bot.blockAt(pos))
        const above = stateText(bot.blockAt(pos.offset(0, 1, 0)))
        return `Right-clicked ${before} at ${fmtBlock(pos)}${a.item ? ` with ${a.item}` : ''}. ` + (after !== before ? `It is now ${after}.` : `Block state unchanged (${after}); above it: ${above}.`)
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'use_item',
    description: 'Right-click with the item in your hand: throw an ender pearl, snowball or egg, drink a potion, raise a shield, draw a bow, use a bucket on the block you look at. hold_seconds keeps the button down and then releases (about 1.2 for a full bow draw). To eat use eat; to fish use fish. Aim first with look.',
    inputSchema: obj({
      item: str('Item to equip first. Default: the held item.'),
      hold_seconds: num('Hold the use button this long, then release (default: a single click).', { minimum: 0.05, maximum: 30 }),
      offhand: bool('Use the off-hand item instead.')
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (a.item) await bot.equip(A.requireInvItem(bot, a.item), a.offhand ? 'off-hand' : 'hand')
      const held = a.offhand ? bot.inventory.slots[bot.getEquipmentDestSlot('off-hand')] : bot.heldItem
      if (!held) throw new ToolError('Your hand is empty. Pass item or equip something first.')
      const before = A.invCounts(bot)
      bot.activateItem(!!a.offhand)
      if (a.hold_seconds) {
        await sleep(a.hold_seconds * 1000)
        bot.deactivateItem()
      }
      await sleep(250)
      return `Used ${held.name}${a.hold_seconds ? ` (held ${a.hold_seconds}s, then released)` : ''}. Inventory change: ${A.diffCounts(before, A.invCounts(bot))}.`
    }
  },
  {
    name: 'use_entity',
    description: 'Right-click an entity: mount a horse, boat or minecart (dismount: true to get off), shear a sheep, milk a cow, feed or breed an animal, open a villager. Walks up to it first. Pass item to hold something while clicking.',
    inputSchema: obj({ ...TARGET, item: str('Item to hold while clicking, e.g. "shears", "wheat", "bucket".'), dismount: bool('Get off whatever you are riding instead.'), wait_seconds: WAIT }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (a.dismount) {
        bot.dismount()
        return 'Dismounted.'
      }
      const e = A.resolveEntity(bot, a, { maxDistance: 48 })
      const label = A.entityLabel(e)
      return s.runTask(`use_entity ${label}`, async (task) => {
        if (bot.entity.position.distanceTo(e.position) > 3) await A.gotoGoal(s, task, new goals.GoalFollow(e, 2))
        if (a.item) await bot.equip(A.requireInvItem(bot, a.item), 'hand')
        const before = A.invCounts(bot)
        const kind = A.entityKind(e)
        if (kind === 'vehicle' || /horse|donkey|mule|pig|strider|camel|llama/.test(A.entityName(e))) {
          if (a.item) await bot.activateEntity(e)
          else bot.mount(e)
        } else {
          await bot.activateEntity(e)
        }
        await sleep(400)
        return `Right-clicked ${label} (entity ${e.id})${a.item ? ` with ${a.item}` : ''}. Inventory change: ${A.diffCounts(before, A.invCounts(bot))}.${bot.vehicle ? ' You are now riding it.' : ''}`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'sleep',
    description: 'Sleep in the nearest bed (walks to it) to skip the night and set your spawn point. Only works at night or during a thunderstorm with no monsters close. wake: true gets out of bed.',
    inputSchema: obj({ wake: bool('Leave the bed instead.'), wait_seconds: WAIT }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (a.wake) {
        if (!bot.isSleeping) return 'You are not in a bed.'
        await bot.wake()
        return 'You got out of bed.'
      }
      return s.runTask('sleep', async (task) => {
        const pos = A.nearestBlock(bot, ['*_bed', 'bed'], 48)
        if (!pos) throw new ToolError('No bed within 48 blocks. Craft one (3 wool + 3 planks) and place it, or find a village.')
        await A.approachBlock(s, task, pos, 2.5)
        try {
          await bot.sleep(bot.blockAt(pos))
        } catch (e) {
          throw new ToolError(`Could not sleep in the bed at ${fmtBlock(pos)}: ${e.message}.`)
        }
        return `Sleeping in the bed at ${fmtBlock(pos)}. A "sleep" event tells you when you wake up.`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'fish',
    description: 'Fish with a fishing rod: casts into the nearest water, waits for a bite and reels in. Needs a fishing_rod and water within 6 blocks.',
    inputSchema: obj({ count: int('Number of catches (default 1).', { minimum: 1, maximum: 20 }), wait_seconds: WAIT }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const count = a.count ?? 1
      return s.runTask('fish', async (task) => {
        task.quiet = true
        await bot.equip(A.requireInvItem(bot, 'fishing_rod'), 'hand')
        const water = A.nearestBlock(bot, ['water'], 6)
        if (!water) throw new ToolError('No water within 6 blocks. Stand at the edge of a pond, river or sea.')
        const before = A.invCounts(bot)
        let caught = 0
        for (; caught < count; caught++) {
          task.check()
          await bot.lookAt(water.offset(0.5, 1, 0.5), true)
          try {
            await bot.fish()
          } catch (e) {
            if (task.aborted) throw e
            if (!caught) throw new ToolError(`Fishing failed: ${e.message}.`)
            break
          }
          task.note = `${caught + 1}/${count} catches`
          await sleep(600)
        }
        return `Reeled in ${caught} time(s). Inventory change: ${A.diffCounts(before, A.invCounts(bot))}.`
      }, { waitSeconds: a.wait_seconds })
    }
  }
]
