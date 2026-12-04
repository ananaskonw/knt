'use strict'
// Movement: pathfinding, following, looking and raw key presses.

const { goals } = require('mineflayer-pathfinder')
const { Vec3 } = require('vec3')
const { ToolError, sleep, r1, fmtPos, fmtBlock, fromMcYaw, fromMcPitch, toMcYaw, toMcPitch, facingName } = require('../util')
const A = require('../actions')
const { obj, str, num, int, bool, WAIT, TARGET } = require('./schema')

const DIRECTIONS = { south: [0, 0], west: [90, 0], north: [180, 0], east: [-90, 0], up: [null, -90], down: [null, 90] }
const KEYS = ['forward', 'back', 'left', 'right', 'jump', 'sprint', 'sneak']

module.exports = () => [
  {
    name: 'goto',
    description: 'Walk somewhere with pathfinding: it jumps, swims, climbs and, when settings allow, digs through or bridges over obstacles. Give ONE target: x and z (y optional), player, block (the nearest of that type), or entity_id. Returns on arrival. Long walks continue in the background after wait_seconds and report through a "task" event; any new action or stop cancels the walk.',
    inputSchema: obj({
      x: num('Target X (east is +x).'),
      y: num('Target Y (height). Omit to reach the x,z column at whatever height the ground is.'),
      z: num('Target Z (south is +z).'),
      player: str('Walk to this player (must be within view distance).'),
      block: str('Walk next to the nearest block of this type, e.g. "crafting_table", "oak_log" or "*_ore".'),
      entity_id: int('Walk to this entity.'),
      range: num('Stop within this many blocks of the target (default 1 for coordinates, 2 for players and entities, 3 for blocks).', { minimum: 0, maximum: 64 }),
      wait_seconds: WAIT
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      let goal, label, targetPos
      if (a.player || a.entity_id !== undefined) {
        const e = A.resolveEntity(bot, a)
        goal = new goals.GoalFollow(e, a.range ?? 2)
        label = A.entityLabel(e)
        targetPos = () => e.position
      } else if (a.block) {
        const ids = A.blockIds(bot, a.block)
        const me = bot.entity.position
        const found = bot.findBlocks({ matching: ids, maxDistance: 64, count: 64 })
        if (!found.length) throw new ToolError(`No ${a.block} within 64 blocks. Explore (walk some distance) and try again, or use find_blocks with a larger radius.`)
        found.sort((p, q) => p.distanceTo(me) - q.distanceTo(me))
        const pos = found[0]
        goal = new goals.GoalLookAtBlock(pos, bot.world, { reach: Math.max(2, a.range ?? 3) })
        label = `${bot.blockAt(pos).name} at ${fmtBlock(pos)}`
        targetPos = () => pos.offset(0.5, 0.5, 0.5)
      } else if (a.x !== undefined && a.z !== undefined) {
        const range = a.range ?? 1
        const x = Math.floor(a.x)
        const z = Math.floor(a.z)
        if (a.y === undefined) {
          goal = range > 0 ? new goals.GoalNearXZ(x, z, range) : new goals.GoalXZ(x, z)
          label = `x=${x}, z=${z}`
          targetPos = () => new Vec3(x + 0.5, bot.entity.position.y, z + 0.5)
        } else {
          const y = Math.floor(a.y)
          goal = range > 0 ? new goals.GoalNear(x, y, z, range) : new goals.GoalBlock(x, y, z)
          label = `${x}, ${y}, ${z}`
          targetPos = () => new Vec3(x + 0.5, y, z + 0.5)
        }
      } else {
        throw new ToolError('Give a target: x and z (y optional), or player, or block, or entity_id.')
      }
      const start = bot.entity.position.clone()
      return s.runTask(`goto ${label}`, async (task) => {
        task.kind = 'move'
        const left = () => r1(bot.entity.position.distanceTo(targetPos()))
        const timer = setInterval(() => { try { task.note = `${left()}m to go` } catch {} }, 1000)
        try {
          await A.gotoGoal(s, task, goal)
        } catch (e) {
          if (task.aborted) throw e
          throw new ToolError(`Could not reach ${label}: ${e.message}. You are at ${fmtPos(bot.entity.position)}, ${left()}m from the target.`)
        } finally {
          clearInterval(timer)
        }
        return `Arrived at ${label} (moved ${r1(start.distanceTo(bot.entity.position))}m).`
      }, { waitSeconds: a.wait_seconds })
    }
  },
  {
    name: 'follow',
    description: 'Follow a player or entity continuously in the background, keeping a set distance. It runs until you call stop, start another action, or the target leaves view (reported as a "task" event). You can still chat, look around and check status while following.',
    inputSchema: obj({ ...TARGET, distance: num('Distance to keep in blocks (default 3).', { minimum: 1, maximum: 32 }) }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const e = A.resolveEntity(bot, a)
      const label = A.entityLabel(e)
      const dist = a.distance ?? 3
      return s.runTask(`follow ${label}`, async (task) => {
        task.kind = 'move'
        bot.pathfinder.setMovements(s.makeMovements())
        bot.pathfinder.setGoal(new goals.GoalFollow(e, dist), true)
        for (;;) {
          await sleep(500)
          task.check()
          if (e.isValid === false) throw new ToolError(`lost sight of ${label} (last seen at ${fmtBlock(e.position)})`)
        }
      }, { background: `Following ${label} at ${dist} blocks. This keeps running in the background until you call stop or start another action.` })
    }
  },
  {
    name: 'look',
    description: 'Turn your head. Give one of: x,y,z (a point or block), player / entity_id / type, direction (north, south, east, west, up, down), or yaw and pitch in Minecraft F3 degrees (yaw 0 south, 90 west, 180 north, -90 east; pitch 90 is straight down). Reports what is under the crosshair afterwards.',
    inputSchema: obj({
      x: num('X of the point to look at.'),
      y: num('Y of the point to look at.'),
      z: num('Z of the point to look at.'),
      ...TARGET,
      direction: str('Compass direction or up/down.', { enum: Object.keys(DIRECTIONS) }),
      yaw: num('Yaw in degrees.'),
      pitch: num('Pitch in degrees (positive looks down).')
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      if (a.x !== undefined && a.y !== undefined && a.z !== undefined) {
        const whole = [a.x, a.y, a.z].every(Number.isInteger)
        await bot.lookAt(whole ? new Vec3(a.x + 0.5, a.y + 0.5, a.z + 0.5) : new Vec3(a.x, a.y, a.z), true)
      } else if (a.entity_id !== undefined || a.player || a.type) {
        const e = A.resolveEntity(bot, a)
        await bot.lookAt(e.position.offset(0, (e.height || 1.6) * 0.85, 0), true)
      } else if (a.direction) {
        const [yaw, pitch] = DIRECTIONS[a.direction]
        await bot.look(yaw === null ? bot.entity.yaw : fromMcYaw(yaw), fromMcPitch(pitch), true)
      } else if (a.yaw !== undefined || a.pitch !== undefined) {
        await bot.look(a.yaw !== undefined ? fromMcYaw(a.yaw) : bot.entity.yaw, a.pitch !== undefined ? fromMcPitch(a.pitch) : bot.entity.pitch, true)
      } else {
        throw new ToolError('Give x,y,z, or player/entity_id/type, or direction, or yaw/pitch.')
      }
      await sleep(100)
      let target = 'nothing within 6 blocks'
      try {
        const ent = bot.entityAtCursor(6)
        const b = ent ? null : bot.blockAtCursor(6)
        if (ent) target = `${A.entityLabel(ent)} (entity ${ent.id})`
        else if (b) target = `${b.name} at ${fmtBlock(b.position)}`
      } catch {}
      return `Facing ${facingName(bot.entity.yaw)} (yaw ${toMcYaw(bot.entity.yaw)}, pitch ${toMcPitch(bot.entity.pitch)}). Under the crosshair: ${target}.`
    }
  },
  {
    name: 'move',
    description: 'Press movement keys directly for a short time, like holding WASD. Movement is relative to where you face (set yaw to turn first). Use it for fine positioning, jumping, swimming up (jump), or sneaking to an edge; use goto for real travel. Example: {"forward": true, "jump": true, "seconds": 1.5}.',
    inputSchema: obj({
      forward: bool('Walk forward.'),
      back: bool('Walk backward.'),
      left: bool('Strafe left.'),
      right: bool('Strafe right.'),
      jump: bool('Hold jump (also swims upward).'),
      sprint: bool('Sprint.'),
      sneak: bool('Sneak (will not fall off edges).'),
      seconds: num('How long to hold the keys (default 1).', { minimum: 0.05, maximum: 15 }),
      hold: bool('Keep the keys held in the background until stop or another action (ignores seconds).'),
      yaw: num('Turn to this yaw in degrees first (0 south, 90 west, 180 north, -90 east).')
    }),
    handler: async (a, s) => {
      const bot = s.requireBot()
      const keys = KEYS.filter((k) => a[k] === true)
      if (!keys.length) throw new ToolError(`Set at least one key to true: ${KEYS.join(', ')}.`)
      const seconds = a.seconds ?? 1
      const start = bot.entity.position.clone()
      const press = async (task) => {
        task.kind = 'move'
        if (a.yaw !== undefined) await bot.look(fromMcYaw(a.yaw), bot.entity.pitch, true)
        for (const k of keys) bot.setControlState(k, true)
      }
      if (a.hold) {
        return s.runTask(`hold ${keys.join('+')}`, async (task) => {
          await press(task)
          for (;;) { await sleep(200); task.check() }
        }, { background: `Holding ${keys.join(' + ')} until you call stop or start another action.` })
      }
      return s.runTask(`move ${keys.join('+')}`, async (task) => {
        await press(task)
        const end = Date.now() + seconds * 1000
        while (Date.now() < end) { await sleep(50); task.check() }
        bot.clearControlStates()
        await sleep(150)
        const p = bot.entity.position
        return `Held ${keys.join(' + ')} for ${seconds}s: moved ${r1(start.distanceTo(p))}m to ${fmtPos(p)}${bot.entity.onGround ? '' : ' (in the air or water)'}.`
      }, { waitSeconds: seconds + 5 })
    }
  },
  {
    name: 'stop',
    description: 'Stop whatever you are doing right now: walking, following, digging, fighting, held keys. Use it to interrupt a background task.',
    inputSchema: obj({}),
    handler: async (a, s) => {
      s.requireBot()
      const name = await s.cancelTask('stop was called')
      return name ? `Stopped: ${name}.` : 'Nothing was running. All movement keys are released.'
    }
  }
]
