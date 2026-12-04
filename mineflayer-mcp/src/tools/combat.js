'use strict'
// Fighting and eating.

const { goals } = require('mineflayer-pathfinder')
const { ToolError, sleep, r1 } = require('../util')
const A = require('../actions')
const { obj, str, num, bool, WAIT, TARGET } = require('./schema')

function cooldownMs (bot) {
  // Before 1.9 there is no attack cooldown.
  if (bot.registry.isOlderThan && bot.registry.isOlderThan('1.9')) return 150
  const held = bot.heldItem ? bot.heldItem.name : ''
  if (/_axe$/.test(held)) return 1100
  return 650
}

module.exports = () => [
  {
    name: 'attack',
    description: 'Fight an entity: equips your best weapon, chases it and keeps hitting on the attack cooldown until it dies or max_seconds pass, then picks up the drops. Target by entity_id, player, or type for the nearest of a kind ("zombie", "cow", "hostile"). once: true gives a single hit.',
    inputSchema: obj({
      ...TARGET,
      once: bool('Hit one time only.'),
      max_seconds: num('Give up after this long (default 45).', { minimum: 1, maximum: 300 }),
      wait_seconds: WAIT
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const e = A.resolveEntity(bot, a, { maxDistance: 48 })
      const label = A.entityLabel(e)
      const maxMs = (a.max_seconds ?? (a.once ? 10 : 45)) * 1000
      return s.runTask(`attack ${label}`, async (task) => {
        task.combat = true
        task.quiet = true
        const weapon = A.bestWeapon(bot)
        if (weapon) await bot.equip(weapon, 'hand')
        const cd = cooldownMs(bot)
        const before = A.invCounts(bot)
        const deadline = Date.now() + maxMs
        let hits = 0
        let lastHit = 0
        let lastPos = e.position.clone()
        bot.pathfinder.setMovements(s.makeMovements())
        bot.pathfinder.setGoal(new goals.GoalFollow(e, 2), true)
        while (e.isValid !== false && Date.now() < deadline) {
          task.check()
          lastPos = e.position.clone()
          const d = bot.entity.position.distanceTo(e.position)
          task.note = `${hits} hits, target ${r1(d)}m away`
          if (d <= 3.4 && Date.now() - lastHit >= cd) {
            await bot.lookAt(e.position.offset(0, (e.height || 1.6) * 0.8, 0), true)
            bot.attack(e)
            hits++
            lastHit = Date.now()
            if (a.once) break
          }
          await sleep(50)
        }
        bot.pathfinder.setGoal(null)
        if (a.once) {
          if (!hits) throw new ToolError(`Could not get close enough to hit ${label}; it is ${r1(bot.entity.position.distanceTo(e.position))}m away.`)
          return `Hit ${label} once with ${bot.heldItem ? bot.heldItem.name : 'your fist'}.`
        }
        if (e.isValid !== false) throw new ToolError(`${label} is still alive after ${hits} hit(s) and ${Math.round(maxMs / 1000)}s; it is ${r1(bot.entity.position.distanceTo(e.position))}m away. Your health: ${r1(bot.health)}/20.`)
        await A.pickupNear(s, task, lastPos.floored(), { radius: 4, maxMs: 4000 })
        return `${label} is dead after ${hits} hit(s). Your health: ${r1(bot.health)}/20. Picked up: ${A.diffCounts(before, A.invCounts(bot))}.`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'eat',
    description: 'Eat until you are no longer hungry. Chooses sensible food from your inventory (never rotten flesh or golden apples unless you name them). Food also restores health over time. With auto_eat on (the default) this happens by itself when food drops to 14.',
    inputSchema: obj({ item: str('Eat this specific item once. Default: the best food you carry, until full.') }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      return s.runTask('eat', async (task) => {
        const eaten = []
        const startFood = bot.food
        for (let i = 0; i < 8; i++) {
          task.check()
          if (!a.item && bot.food >= 20) break
          const food = a.item ? A.requireInvItem(bot, a.item) : A.pickFood(bot)
          if (!food) break
          await bot.equip(food, 'hand')
          try {
            await bot.consume()
          } catch (e) {
            if (/full/i.test(e.message)) return `You are not hungry (food ${bot.food}/20), so ${food.name} cannot be eaten now.`
            if (!eaten.length) throw new ToolError(`Could not eat ${food.name}: ${e.message}.`)
            break
          }
          eaten.push(food.name)
          if (a.item || bot.food >= 18) break
        }
        if (!eaten.length) {
          if (bot.food >= 20) return 'You are not hungry (food 20/20).'
          throw new ToolError('You have nothing edible. Get food: kill animals (attack type "cow"), harvest crops, fish, or ask a player.')
        }
        return `Ate ${eaten.join(', ')}. Food ${startFood} -> ${bot.food}/20.`
      }, { waitSeconds: 40 })
    }
  }
]
