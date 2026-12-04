'use strict'
// Inventory, crafting, furnaces, containers and server menus.

const { ToolError, sleep, fmtBlock, chatToText } = require('../util')
const A = require('../actions')
const { obj, str, num, int, bool, WAIT } = require('./schema')
const { itemText } = require('./world')

const SLOT_ALIASES = { hand: 'hand', mainhand: 'hand', main_hand: 'hand', offhand: 'off-hand', off_hand: 'off-hand', 'off-hand': 'off-hand', head: 'head', helmet: 'head', torso: 'torso', chest: 'torso', chestplate: 'torso', legs: 'legs', leggings: 'legs', feet: 'feet', boots: 'feet' }
const CONTAINERS = ['chest', 'trapped_chest', 'barrel', '*shulker_box', 'ender_chest', 'hopper', 'dispenser', 'dropper']
const FURNACES = ['furnace', 'lit_furnace', 'blast_furnace', 'smoker']
const OPT_XYZ = { x: num('Block X. Default: the nearest one.'), y: num('Block Y.'), z: num('Block Z.') }

function autoSlot (name) {
  if (/_helmet$|^turtle_helmet$|_skull$|_head$|^carved_pumpkin$/.test(name)) return 'head'
  if (/_chestplate$|^elytra$/.test(name)) return 'torso'
  if (/_leggings$/.test(name)) return 'legs'
  if (/_boots$/.test(name)) return 'feet'
  if (name === 'shield' || name === 'totem_of_undying') return 'off-hand'
  return 'hand'
}

const itemName = (bot, id) => (bot.registry.items[id] ? bot.registry.items[id].name : `item#${id}`)

function recipeLine (bot, r) {
  const ins = r.delta.filter((d) => d.count < 0).map((d) => `${-d.count} ${itemName(bot, d.id)}`).join(' + ')
  return `${ins} -> ${r.result.count} ${itemName(bot, r.result.id)} (${r.requiresTable ? 'needs a crafting table' : 'craftable in your inventory grid'})`
}

// Recipe variants ordered by how little is missing, so the one the bot can nearly make comes first.
function rankRecipes (bot, recipes) {
  return recipes.slice(0, 80).map((r) => {
    const miss = []
    let total = 0
    for (const d of r.delta) {
      if (d.count >= 0) continue
      const have = bot.inventory.count(d.id, d.metadata)
      if (have < -d.count) {
        miss.push(`${-d.count} ${itemName(bot, d.id)} (you have ${have})`)
        total += -d.count - have
      }
    }
    return { r, miss, total }
  }).sort((a, b) => a.total - b.total)
}

function missingText (bot, recipes) {
  const best = rankRecipes(bot, recipes)[0]
  return `Closest recipe: ${recipeLine(bot, best.r)}. Missing: ${best.miss.join(', ') || 'nothing, but a crafting table is required'}.`
}

function inventoryText (bot) {
  const L = []
  const items = bot.inventory.items()
  const groups = new Map()
  for (const it of items) {
    const g = groups.get(it.name) || { count: 0, slots: [], sample: it }
    g.count += it.count
    g.slots.push(it.slot)
    groups.set(it.name, g)
  }
  L.push(`Inventory: ${items.length}/36 slots used.`)
  for (const [name, g] of [...groups.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
    let line = `  ${name} x${g.count}`
    if (g.sample.maxDurability) line += ` (${itemText(g.sample).replace(/^\S+ x\d+ ?/, '').replace(/^\(|\)$/g, '')})`
    L.push(line)
  }
  if (!items.length) L.push('  (empty)')
  const held = bot.heldItem
  L.push(`Hand (hotbar slot ${bot.quickBarSlot}): ${held ? itemText(held) : 'empty'}`)
  const off = bot.inventory.slots[bot.getEquipmentDestSlot('off-hand')]
  if (off) L.push(`Off-hand: ${itemText(off)}`)
  const armor = ['head', 'torso', 'legs', 'feet'].map((d) => [d, bot.inventory.slots[bot.getEquipmentDestSlot(d)]])
  L.push('Armor: ' + armor.map(([d, it]) => `${d} ${it ? it.name : '-'}`).join(', '))
  return L.join('\n')
}

function windowText (bot, w) {
  if (!w) return 'No window is open.'
  const L = [`Open window: "${chatToText(w.title)}" (${w.type}), ${w.inventoryStart} slots before your own inventory.`]
  for (let i = 0; i < w.inventoryStart; i++) {
    const it = w.slots[i]
    if (!it) continue
    let label = ''
    try { if (it.customName) label = ` "${chatToText(it.customName)}"` } catch {}
    L.push(`  slot ${i}: ${it.name} x${it.count}${label}`)
  }
  if (L.length === 1) L.push('  (all slots empty)')
  return L.join('\n')
}

function listContents (items) {
  const m = {}
  for (const it of items) m[it.name] = (m[it.name] || 0) + it.count
  const e = Object.entries(m).sort((a, b) => a[0].localeCompare(b[0]))
  return e.length ? e.map(([n, c]) => `${n} x${c}`).join(', ') : 'empty'
}

const TRANSFER = { type: 'array', items: obj({ item: str('Item name.'), count: int('How many. Default: all of them.') }, ['item']) }

module.exports = () => [
  {
    name: 'inventory',
    readOnly: true,
    description: 'List everything you carry: item counts, tool durability, the held item, off-hand and armor.',
    inputSchema: obj({}),
    handler: async (a, s) => inventoryText(s.requireBot())
  },
  {
    name: 'equip',
    description: 'Hold an item or wear armor. slot defaults to the natural place: armor pieces go on the body, a shield goes to the off-hand, everything else goes in the hand. item "none" empties the slot.',
    inputSchema: obj({
      item: str('Item name, or "none" to take off / empty the slot.'),
      slot: str('hand, off-hand, head, torso, legs or feet.', { enum: Object.keys(SLOT_ALIASES) })
    }, ['item']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (/^(none|nothing|empty)$/i.test(a.item)) {
        const dest = SLOT_ALIASES[a.slot || 'hand']
        await bot.unequip(dest)
        return `Emptied ${dest}.`
      }
      const it = A.requireInvItem(bot, a.item)
      const dest = a.slot ? SLOT_ALIASES[a.slot] : autoSlot(it.name)
      await bot.equip(it, dest)
      return `Equipped ${it.name} in ${dest}.`
    }
  },
  {
    name: 'toss',
    description: 'Drop items on the ground in front of you, e.g. to give them to a player (pass player to turn toward them first).',
    inputSchema: obj({ item: str('Item name.'), count: int('How many (default: all you have).', { minimum: 1 }), player: str('Face this player before dropping.') }, ['item']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const it = A.requireInvItem(bot, a.item)
      const have = A.invCounts(bot)[it.name]
      const n = Math.min(a.count ?? have, have)
      if (a.player) {
        const e = A.resolveEntity(bot, { player: a.player })
        await bot.lookAt(e.position.offset(0, 1.2, 0), true)
      }
      await bot.toss(it.type, null, n)
      return `Dropped ${n} ${it.name}${a.player ? ` toward ${a.player}` : ''}. Left: ${have - n}.`
    }
  },
  {
    name: 'recipe',
    readOnly: true,
    description: 'Look up how to craft an item: ingredients, whether a crafting table is needed and whether you can craft it right now. Smelting is not listed (use the furnace tool).',
    inputSchema: obj({ item: str('Item name.') }, ['item']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const name = A.resolveItemName(bot, a.item)
      const id = bot.registry.itemsByName[name].id
      const all = bot.recipesAll(id, null, true)
      if (!all.length) return `${name} has no crafting recipe in Minecraft ${bot.version}. It may be smelted, traded, looted or mined instead.`
      const lines = [...new Set(rankRecipes(bot, all).map((x) => recipeLine(bot, x.r)))]
      const can = bot.recipesFor(id, null, 1, true).length > 0
      return `Recipes for ${name}:\n` + lines.slice(0, 5).map((l) => `  ${l}`).join('\n') + (lines.length > 5 ? `\n  (+${lines.length - 5} more variants with other materials)` : '') +
        `\n${can ? 'You have the ingredients for at least one variant.' : missingText(bot, all)}`
    }
  },
  {
    name: 'craft',
    description: 'Craft an item. Picks a recipe you have the ingredients for and, when the recipe needs a crafting table, walks to the nearest one (within 48 blocks). If ingredients are missing it says exactly what is needed.',
    inputSchema: obj({ item: str('Item to craft, e.g. "oak_planks", "stick", "crafting_table", "wooden_pickaxe".'), count: int('How many items you want (default 1; rounds up to whole recipe batches).', { minimum: 1, maximum: 512 }), wait_seconds: WAIT }, ['item']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const name = A.resolveItemName(bot, a.item)
      const id = bot.registry.itemsByName[name].id
      const count = a.count ?? 1
      return s.runTask(`craft ${name}`, async (task) => {
        const all = bot.recipesAll(id, null, true)
        if (!all.length) throw new ToolError(`${name} has no crafting recipe in Minecraft ${bot.version}. It may be smelted (furnace tool), traded, looted or mined instead.`)
        let table = null
        if (!bot.recipesFor(id, null, 1, null).length) {
          if (!bot.recipesFor(id, null, 1, true).length) throw new ToolError(`Cannot craft ${name} yet. ${missingText(bot, all)}`)
          const tpos = A.nearestBlock(bot, ['crafting_table'], 48)
          if (!tpos) throw new ToolError(`${name} needs a crafting table and none is within 48 blocks. Craft one (4 planks), put it down with place, then craft again.`)
          await A.approachBlock(s, task, tpos, 3.5)
          table = bot.blockAt(tpos)
        }
        const before = A.invCounts(bot)
        let made = 0
        let why = ''
        while (made < count) {
          task.check()
          const r = bot.recipesFor(id, null, 1, table)[0]
          if (!r) { why = 'ran out of ingredients'; break }
          try {
            await s.own(() => bot.craft(r, 1, table))
          } catch (e) {
            why = e.message
            break
          }
          made += r.result.count
        }
        if (!made) throw new ToolError(`Crafting ${name} failed: ${why}.`)
        const after = A.invCounts(bot)
        return `Crafted ${made} ${name}${made < count ? ` (wanted ${count}: ${why})` : ''}${table ? ` at the crafting table at ${fmtBlock(table.position)}` : ''}. Inventory change: ${A.diffCounts(before, after)}.`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'furnace',
    description: 'Smelt or cook with a furnace, blast furnace or smoker (the nearest, or the one at x,y,z). In one call you can put in input and fuel and/or take the output; it always reports what the furnace holds. Each item takes about 10 seconds: load it, do something else or wait with get_events {"wait_seconds": N}, then call again with take_output. Example: {"input": "raw_iron", "input_count": 3, "fuel": "coal", "fuel_count": 1}.',
    inputSchema: obj({
      ...OPT_XYZ,
      input: str('Item to smelt, e.g. "raw_iron", "beef", "sand", "oak_log".'),
      input_count: int('How many input items (default: all you have).', { minimum: 1 }),
      fuel: str('Fuel item, e.g. "coal", "charcoal", "oak_planks". One coal smelts 8 items.'),
      fuel_count: int('How many fuel items (default 1).', { minimum: 1 }),
      take_output: bool('Take the finished items out.'),
      wait_seconds: WAIT
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = a.x !== undefined ? A.vec(a) : A.nearestBlock(bot, FURNACES, 48)
      if (!pos) throw new ToolError('No furnace within 48 blocks. Craft one (8 cobblestone, at a crafting table) and place it.')
      return s.runTask('furnace', async (task) => {
        await A.approachBlock(s, task, pos, 3.5)
        const f = await s.own(() => bot.openFurnace(bot.blockAt(pos)))
        const notes = []
        try {
          if (a.take_output) {
            const out = f.outputItem()
            if (out) {
              await f.takeOutput()
              notes.push(`took ${out.count} ${out.name}`)
            } else notes.push('nothing to take yet')
          }
          if (a.input) {
            const it = A.requireInvItem(bot, a.input)
            const have = A.invCounts(bot)[it.name]
            const n = Math.min(a.input_count ?? have, have)
            await f.putInput(it.type, null, n)
            notes.push(`put in ${n} ${it.name}`)
          }
          if (a.fuel) {
            const it = A.requireInvItem(bot, a.fuel)
            const n = Math.min(a.fuel_count ?? 1, A.invCounts(bot)[it.name])
            await f.putFuel(it.type, null, n)
            notes.push(`added ${n} ${it.name} as fuel`)
          }
          await sleep(400)
          const show = (it) => (it ? `${it.name} x${it.count}` : 'empty')
          const input = f.inputItem()
          const burning = f.fuel > 0
          let state = `input ${show(input)}, fuel ${show(f.fuelItem())}${burning ? ' (burning)' : ''}, output ${show(f.outputItem())}`
          if (input && !f.fuelItem() && !burning) state += '. It is NOT burning: add fuel'
          else if (input) state += `. About ${input.count * 10}s until everything is smelted`
          return `Furnace at ${fmtBlock(pos)}: ${notes.length ? notes.join('; ') + '. Now: ' : ''}${state}.`
        } finally {
          try { f.close() } catch {}
        }
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'container',
    description: 'Open a chest, barrel, shulker box, hopper or dispenser (the nearest, or the one at x,y,z), optionally move items, and list what it holds. withdraw takes items out, deposit puts items in, deposit_all empties your inventory into it. Example: {"withdraw": [{"item": "iron_ingot", "count": 3}]}.',
    inputSchema: obj({ ...OPT_XYZ, withdraw: TRANSFER, deposit: TRANSFER, deposit_all: bool('Put everything you carry into the container.'), wait_seconds: WAIT }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const pos = a.x !== undefined ? A.vec(a) : A.nearestBlock(bot, CONTAINERS, 48)
      if (!pos) throw new ToolError('No chest or other container within 48 blocks.')
      return s.runTask('container', async (task) => {
        await A.approachBlock(s, task, pos, 3.5)
        const block = bot.blockAt(pos)
        let win
        try {
          win = await s.own(() => bot.openContainer(block))
        } catch (e) {
          throw new ToolError(`Could not open ${block ? block.name : 'the block'} at ${fmtBlock(pos)}: ${e.message}. It may be blocked from above, locked, or not a container.`)
        }
        const notes = []
        try {
          for (const w of a.withdraw || []) {
            const n = A.resolveItemName(bot, w.item)
            const type = bot.registry.itemsByName[n].id
            const have = win.containerItems().filter((i) => i.type === type).reduce((sum, i) => sum + i.count, 0)
            if (!have) { notes.push(`no ${n} in the container`); continue }
            const cnt = Math.min(w.count ?? have, have)
            try { await win.withdraw(type, null, cnt); notes.push(`took ${cnt} ${n}`) } catch (e) { notes.push(`could not take ${n}: ${e.message}`) }
          }
          const deposits = a.deposit_all ? Object.entries(A.invCounts(bot)).map(([item, count]) => ({ item, count })) : (a.deposit || [])
          for (const d of deposits) {
            const n = A.resolveItemName(bot, d.item)
            const type = bot.registry.itemsByName[n].id
            const have = A.invCounts(bot)[n] || 0
            if (!have) { notes.push(`you have no ${n}`); continue }
            const cnt = Math.min(d.count ?? have, have)
            try { await win.deposit(type, null, cnt); notes.push(`stored ${cnt} ${n}`) } catch (e) { notes.push(`could not store ${n}: ${e.message}`) }
          }
          await sleep(150)
          return `${block.name} at ${fmtBlock(pos)}${notes.length ? ': ' + notes.join('; ') : ''}. Contents: ${listContents(win.containerItems())}.`
        } finally {
          try { win.close() } catch {}
        }
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'window',
    description: 'Work with a menu the server or an entity opened (shop GUIs, lobby selectors, villagers; announced by a "window" event). action "info" lists the slots, "click" clicks a slot, "close" closes it. Normal chests, furnaces and crafting use their own tools.',
    inputSchema: obj({
      action: str('What to do.', { enum: ['info', 'click', 'close'] }),
      slot: int('Slot number to click (from info).', { minimum: 0 }),
      button: str('Mouse button (default left).', { enum: ['left', 'right'] }),
      shift: bool('Shift-click (moves the stack).')
    }, ['action']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const w = bot.currentWindow
      if (!w) return 'No window is open. Windows open when you right-click a block or entity (use_block, use_entity) or when the server shows a menu.'
      if (a.action === 'close') {
        bot.closeWindow(w)
        return 'Closed the window.'
      }
      if (a.action === 'click') {
        if (a.slot === undefined) throw new ToolError('click needs slot.')
        await bot.clickWindow(a.slot, a.button === 'right' ? 1 : 0, a.shift ? 1 : 0)
        await sleep(350)
        return `Clicked slot ${a.slot}.\n${windowText(bot, bot.currentWindow)}`
      }
      return windowText(bot, w)
    }
  },
  {
    name: 'creative_give',
    description: 'Creative mode only: put any item straight into your inventory. In survival ask an operator for /give instead.',
    inputSchema: obj({ item: str('Item name.'), count: int('Stack size (default 1).', { minimum: 1, maximum: 64 }) }, ['item']),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (bot.game.gameMode !== 'creative') throw new ToolError(`You are in ${bot.game.gameMode} mode; creative_give needs creative mode.`)
      const name = A.resolveItemName(bot, a.item)
      const Item = require('prismarine-item')(bot.registry)
      const slot = bot.inventory.firstEmptyInventorySlot()
      if (slot === null) throw new ToolError('Your inventory is full; toss something first.')
      await bot.creative.setInventorySlot(slot, new Item(bot.registry.itemsByName[name].id, a.count ?? 1))
      return `Added ${a.count ?? 1} ${name} to your inventory.`
    }
  }
]
