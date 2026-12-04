'use strict'
// One Minecraft connection: the bot, the event log the model reads, the running task and the survival reflexes.

const mineflayer = require('mineflayer')
const { pathfinder, Movements } = require('mineflayer-pathfinder')
const { ToolError, sleep, r1, fmtPos, fmtBlock, relDesc, chatToText, describeError } = require('./util')
const A = require('./actions')

const MAX_EVENTS = 500
const FOOTER_EVENTS = 12
// Hostile by category, but attacking them first only makes things worse.
const LEAVE_ALONE = new Set(['enderman', 'zombified_piglin', 'zombie_pigman', 'piglin', 'spider', 'cave_spider', 'warden',
  'wither', 'ender_dragon', 'elder_guardian', 'shulker', 'ghast', 'creeper'])
const SCAFFOLD = ['dirt', 'cobblestone', 'netherrack', 'cobbled_deepslate', 'stone', 'andesite', 'diorite', 'granite', 'deepslate', 'end_stone']

class TaskAborted extends Error {}

function loginHint (reason, o) {
  const r = reason.toLowerCase()
  if (r.includes('econnrefused')) return ` Nothing is listening on ${o.host}:${o.port}. Check that the server is running and the port is right (a singleplayer world must be opened with "Open to LAN", which prints its port in chat).`
  if (r.includes('enotfound') || r.includes('eai_again')) return ' The host name could not be resolved; check the address.'
  if (r.includes('etimedout') || r.includes('no response')) return ' The server did not answer; check the address, the port and the firewall.'
  if (r.includes('unverified_username') || r.includes('failed to verify') || r.includes('invalid session') || r.includes('not authenticated')) return ' This server is in online mode: connect with auth "microsoft" and the account email as username.'
  if (r.includes('whitelist') || r.includes('white-list')) return ` The server has a whitelist: an operator must run /whitelist add ${o.username}.`
  if (r.includes('duplicate_login') || r.includes('another location')) return ' Someone with this username is already on the server; choose another username.'
  if (r.includes('forge') || r.includes('fml') || r.includes('mods')) return ' This looks like a modded server that requires client mods. The bot is a vanilla client and cannot join it.'
  if (r.includes('outdated') || r.includes('unsupported') || r.includes('incompatible') || r.includes('version')) return ` Version mismatch: pass the server's exact version, e.g. version "1.20.4". Supported: ${mineflayer.testedVersions[0]} to ${mineflayer.latestSupportedVersion}.`
  if (r.includes('characters') || r.includes('invalid name')) return ' Use 3-16 letters, digits or underscores for the username.'
  return ''
}

class Session {
  constructor (defaults = {}) {
    this.defaults = defaults
    this.bot = null
    this.state = 'disconnected'
    this.conn = null
    this.lastArgs = null
    this.lastDisconnect = null
    this.events = []
    this.eventSeq = 0
    this.deliveredId = 0
    this.waiters = new Set()
    this.task = null
    this.settings = { auto_eat: true, auto_defend: true, allow_dig: true, allow_place: true, allow_sprint: true, allow_parkour: true }
    this.ownWindows = 0
    this._loginResolve = null
    this._reflexTimer = null
    this._alerted = new Map()
  }

  // ---- events

  pushEvent (type, text) {
    const ev = { id: ++this.eventSeq, time: Date.now(), type, text }
    this.events.push(ev)
    if (this.events.length > MAX_EVENTS) this.events.splice(0, this.events.length - MAX_EVENTS)
    for (const w of [...this.waiters]) w(ev)
    return ev
  }

  eventsAfter (id, types) {
    return this.events.filter((e) => e.id > id && (!types || types.includes(e.type)))
  }

  async waitForEvents (afterId, timeoutMs, types) {
    if (this.eventsAfter(afterId, types).length || timeoutMs <= 0) return this.eventsAfter(afterId, types)
    await new Promise((resolve) => {
      const done = () => { clearTimeout(timer); this.waiters.delete(onEvent); resolve() }
      const onEvent = (ev) => { if (!types || types.includes(ev.type)) done() }
      const timer = setTimeout(done, timeoutMs)
      this.waiters.add(onEvent)
    })
    await sleep(150) // lets lines that arrive together be returned together
    return this.eventsAfter(afterId, types)
  }

  static fmtEvent (e) {
    const age = Math.round((Date.now() - e.time) / 1000)
    return `#${e.id} [${e.type}${age >= 3 ? `, ${age}s ago` : ''}] ${e.text}`
  }

  // Appended to every tool result so the model always sees its state and what happened meanwhile.
  footer () {
    const lines = []
    const bot = this.bot
    if (this.state === 'connected' && bot && bot.entity) {
      lines.push(`[you: ${fmtPos(bot.entity.position)} | hp ${r1(bot.health ?? 0)}/20 food ${bot.food ?? 0}/20 | holding ${bot.heldItem ? bot.heldItem.name : 'nothing'} | task: ${this.taskLabel()}]`)
    } else {
      lines.push(`[${this.state}]`)
    }
    const fresh = this.eventsAfter(this.deliveredId)
    if (fresh.length) {
      const shown = fresh.slice(-FOOTER_EVENTS)
      const omitted = fresh.length - shown.length
      lines.push(omitted ? `New events (${omitted} older omitted; get_events {"after": ${fresh[0].id - 1}} lists all):` : 'New events:')
      for (const e of shown) lines.push('  ' + Session.fmtEvent(e))
      this.deliveredId = fresh[fresh.length - 1].id
    }
    return '\n\n' + lines.join('\n')
  }

  // ---- connection

  requireBot () {
    if (this.state === 'connected' && this.bot && this.bot.entity) return this.bot
    if (this.state === 'connecting') throw new ToolError('Still logging in. Wait with get_events {"wait_seconds": 20} or call status again shortly.')
    const last = this.lastDisconnect ? ` Last connection ended: ${this.lastDisconnect.reason}.` : ''
    throw new ToolError(`Not connected to a Minecraft server. Call connect first.${last}`)
  }

  connLabel () {
    return this.conn ? `${this.conn.host}:${this.conn.port} as ${this.conn.username}` : 'nowhere'
  }

  async connect (args = {}) {
    if (this.bot) throw new ToolError(`Already ${this.state} (${this.connLabel()}). Call disconnect first to join another server or change the username.`)
    // Missing arguments fall back to the last successful connection, then to the configured defaults.
    const base = { ...this.defaults, ...(this.lastArgs || {}) }
    const split = (h) => {
      const m = /^([^:]+):(\d+)$/.exec(String(h).trim())
      return m ? [m[1], Number(m[2])] : [String(h).trim(), undefined]
    }
    const [baseHost, baseHostPort] = split(base.host || 'localhost')
    const [argHost, argHostPort] = args.host ? split(args.host) : [undefined, undefined]
    const host = argHost || baseHost
    const o = {
      host,
      // A port remembered for one host must not leak onto another.
      port: args.port || argHostPort || (host === baseHost ? (base.port || baseHostPort) : undefined) || 25565,
      username: args.username || base.username || 'Agent',
      auth: args.auth || base.auth || 'offline',
      version: args.version || base.version || undefined,
      login_command: args.login_command ?? base.login_command
    }
    this.conn = o
    this.state = 'connecting'
    this.lastDisconnect = null
    this.kickReason = null
    this.msa = null

    let bot
    try {
      bot = mineflayer.createBot({
        host: o.host,
        port: o.port,
        username: o.username,
        auth: o.auth,
        version: o.version || false,
        hideErrors: true,
        checkTimeoutInterval: 60000,
        onMsaCode: (data) => {
          this.msa = data
          const text = `Microsoft sign-in needed: open ${data.verification_uri} and enter the code ${data.user_code} (valid about ${Math.round((data.expires_in || 900) / 60)} minutes).`
          if (this._loginResolve) this._loginResolve({ msa: text })
          else this.pushEvent('auth', text)
        }
      })
    } catch (e) {
      this.state = 'disconnected'
      this.conn = null
      throw new ToolError(`Could not start the bot: ${describeError(e)}.${loginHint(describeError(e), o)}`)
    }
    this.bot = bot
    bot.loadPlugin(pathfinder)
    this._wireConnection(bot)

    const timeoutSeconds = args.timeout_seconds || 45
    const outcome = await new Promise((resolve) => {
      const timer = setTimeout(() => resolve({ reason: `no response within ${timeoutSeconds}s` }), timeoutSeconds * 1000)
      this._loginResolve = (v) => { clearTimeout(timer); resolve(v) }
    })
    this._loginResolve = null

    if (outcome.spawned || outcome.msa) this.lastArgs = o
    if (outcome.spawned) return
    if (outcome.msa) return outcome.msa
    this._teardown(bot, outcome.reason)
    throw new ToolError(`Could not join ${o.host}:${o.port} as ${o.username}: ${outcome.reason}.${loginHint(outcome.reason, o)}`)
  }

  async disconnect () {
    const bot = this.bot
    if (!bot) return false
    await this.cancelTask('disconnecting')
    this._teardown(bot, 'disconnect was called')
    return true
  }

  _teardown (bot, reason) {
    if (this.bot === bot) {
      this.bot = null
      this.state = 'disconnected'
      this.lastDisconnect = { reason, at: Date.now() }
      if (this._reflexTimer) clearInterval(this._reflexTimer)
      this._reflexTimer = null
      if (this.task) this.task.aborted = 'disconnected'
    }
    try { bot.pathfinder.setGoal(null) } catch {}
    try { bot.quit() } catch {}
  }

  _wireConnection (bot) {
    const mine = () => this.bot === bot
    bot.on('error', (err) => {
      if (!mine()) return
      const text = describeError(err)
      if (this._loginResolve) this._loginResolve({ reason: text })
      else if (text !== this._lastError) { this._lastError = text; this.pushEvent('error', text) }
    })
    bot.on('kicked', (reason) => {
      if (!mine()) return
      this.kickReason = chatToText(reason) || String(reason)
      if (this._loginResolve) this._loginResolve({ reason: `kicked: ${this.kickReason}` })
    })
    bot.on('end', (reason) => {
      if (!mine()) return
      const why = this.kickReason ? `kicked: ${this.kickReason}` : `connection closed (${reason})`
      if (this._loginResolve) return this._loginResolve({ reason: why })
      const label = this.connLabel()
      this._teardown(bot, why)
      this.pushEvent('disconnected', `Left ${label}: ${why}. Call connect to rejoin.`)
    })
    bot.once('spawn', () => {
      if (!mine()) return
      this.state = 'connected'
      this.spawnedAt = Date.now()
      this.lastHealth = bot.health
      this.lastDimension = bot.game.dimension
      this.wasDay = bot.time ? bot.time.isDay : undefined
      this.applyMovements()
      this._wireGameplay(bot)
      this._reflexTimer = setInterval(() => { this._reflex(bot).catch(() => {}) }, 500)
      const cmd = this.conn.login_command
      if (cmd) setTimeout(() => { try { bot.chat(cmd) } catch {} }, 1000)
      if (this._loginResolve) this._loginResolve({ spawned: true })
      else this.pushEvent('connected', `Joined ${this.connLabel()} (Minecraft ${bot.version}).`)
    })
  }

  _wireGameplay (bot) {
    const mine = () => this.bot === bot && bot.entity
    bot.on('messagestr', (msg, position, jsonMsg, sender) => {
      if (!mine() || position === 'game_info' || !msg || !msg.trim()) return
      // The bot's own lines are confirmed by the chat tool; echoing them back is noise.
      if (sender && bot.player && sender === bot.player.uuid) return
      if (msg.startsWith(`<${bot.username}> `)) return
      this.pushEvent('chat', msg.trim())
    })
    bot.on('health', () => {
      if (!mine()) return
      const prev = this.lastHealth
      const hp = bot.health
      this.lastHealth = hp
      if (prev !== undefined && hp < prev - 0.01 && hp > 0) {
        this.hurtAt = Date.now()
        const foe = this._nearestHostile(bot, 8)
        this.pushEvent('damage', `You took ${r1(prev - hp)} damage: health ${r1(hp)}/20` + (foe ? ` (${A.entityName(foe)} ${relDesc(bot.entity.position, foe.position)}, entity ${foe.id})` : '') + (hp <= 6 ? ' — LOW HEALTH, retreat or eat' : ''))
      }
    })
    bot.on('death', () => {
      if (!mine()) return
      this.died = true
      this.pushEvent('death', `You died at ${fmtBlock(bot.entity.position)} in ${bot.game.dimension}. Your items dropped there. Respawning.`)
    })
    bot.on('spawn', () => {
      if (!mine()) return
      if (this.died) {
        this.died = false
        this.pushEvent('respawn', `You respawned at ${fmtBlock(bot.entity.position)}.`)
      } else if (this.lastDimension !== bot.game.dimension) {
        this.pushEvent('dimension', `You are now in ${bot.game.dimension} at ${fmtBlock(bot.entity.position)}.`)
      }
      this.lastDimension = bot.game.dimension
      this.lastHealth = bot.health
    })
    bot.on('entitySpawn', (e) => {
      if (!mine() || e.type !== 'player' || e === bot.entity || Date.now() - this.spawnedAt < 3000) return
      this.pushEvent('nearby', `Player ${e.username} came into view, ${relDesc(bot.entity.position, e.position)} at ${fmtBlock(e.position)}.`)
    })
    bot.on('entityGone', (e) => {
      if (!mine() || e.type !== 'player' || e === bot.entity) return
      this.pushEvent('nearby', `Player ${e.username} went out of view (last seen at ${fmtBlock(e.position)}).`)
    })
    bot.on('playerCollect', (collector, collected) => {
      if (!mine() || collector !== bot.entity || (this.task && this.task.quiet)) return
      const it = A.droppedItem(collected)
      if (!it) return
      this._pickups = this._pickups || {}
      this._pickups[it.name] = (this._pickups[it.name] || 0) + it.count
      clearTimeout(this._pickupTimer)
      this._pickupTimer = setTimeout(() => {
        const text = Object.entries(this._pickups).map(([n, c]) => `${n} x${c}`).join(', ')
        this._pickups = {}
        if (this.bot === bot) this.pushEvent('pickup', `Picked up ${text}.`)
      }, 1500)
    })
    bot.on('rain', () => { if (mine()) this.pushEvent('weather', bot.isRaining ? 'It started raining.' : 'The rain stopped.') })
    bot.on('time', () => {
      if (!mine() || !bot.time) return
      const isDay = bot.time.isDay
      if (this.wasDay !== undefined && isDay !== this.wasDay) {
        this.pushEvent('time', isDay ? 'The sun is rising: it is day.' : 'Night is falling: hostile mobs will spawn. Find shelter or a bed.')
      }
      this.wasDay = isDay
    })
    bot.on('sleep', () => { if (mine()) this.pushEvent('sleep', 'You are in bed.') })
    bot.on('wake', () => { if (mine()) this.pushEvent('sleep', 'You woke up.') })
    bot.on('windowOpen', (window) => {
      if (!mine() || this.ownWindows > 0) return
      this.pushEvent('window', `A window opened: "${chatToText(window.title)}" (${window.type}). Use the window tool to read and click it.`)
    })
  }

  // Runs fn while marking windows it opens as expected, so they do not raise "window" events.
  async own (fn) {
    this.ownWindows++
    try { return await fn() } finally { setTimeout(() => { this.ownWindows-- }, 300) }
  }

  // ---- movement settings

  makeMovements (over = {}) {
    const s = { ...this.settings, ...over }
    const bot = this.bot
    const m = new Movements(bot)
    m.canDig = !!s.allow_dig
    m.allowSprinting = !!s.allow_sprint
    m.allowParkour = !!s.allow_parkour
    m.allow1by1towers = !!s.allow_place
    m.scafoldingBlocks = s.allow_place ? SCAFFOLD.map((n) => bot.registry.itemsByName[n]).filter(Boolean).map((i) => i.id) : []
    // Walking somewhere must never wreck chests, beds, doors or workstations that happen to be in the way.
    for (const b of Object.values(bot.registry.blocksByName)) if (A.INTERACTIVE.test(b.name)) m.blocksCantBreak.add(b.id)
    return m
  }

  applyMovements () {
    if (this.bot && this.bot.pathfinder) this.bot.pathfinder.setMovements(this.makeMovements())
  }

  // ---- tasks: one long action at a time, the newest one wins

  taskLabel () {
    const t = this.task
    if (!t) return 'none'
    return `${t.name} (${Math.round((Date.now() - t.startedAt) / 1000)}s${t.note ? ', ' + t.note : ''})`
  }

  stopActions () {
    const bot = this.bot
    if (!bot) return
    try { bot.pathfinder.setGoal(null) } catch {}
    try { if (bot.targetDigBlock) bot.stopDigging() } catch {}
    try { bot.clearControlStates() } catch {}
  }

  async cancelTask (reason) {
    const t = this.task
    this.stopActions()
    if (!t) return null
    t.aborted = reason
    await Promise.race([t.done, sleep(2000)])
    if (this.task === t) this.task = null
    this.stopActions()
    return t.name
  }

  /**
   * Runs a long action. Returns its result text when it finishes within waitSeconds; otherwise the action
   * keeps running and its outcome arrives as a "task" event. `background` is the text to return at once for
   * actions that never finish by themselves (follow).
   */
  async runTask (name, fn, { waitSeconds, background } = {}) {
    const bot = this.requireBot()
    const prev = await this.cancelTask(`replaced by ${name}`)
    const prefix = prev ? `(Stopped the previous task: ${prev}.) ` : ''
    const task = {
      name,
      startedAt: Date.now(),
      aborted: null,
      note: '',
      detached: false,
      check () { if (this.aborted) throw new TaskAborted(this.aborted) }
    }
    this.task = task
    task.done = (async () => {
      try {
        return { ok: true, text: await fn(task, bot) }
      } catch (e) {
        if (task.aborted) return { ok: false, text: `stopped (${task.aborted})` }
        if (!(e instanceof ToolError)) console.error(`[mineflayer-mcp] ${name} failed:`, e)
        return { ok: false, text: describeError(e) }
      } finally {
        if (this.task === task) {
          this.task = null
          this.stopActions()
        }
      }
    })()
    task.done.then((res) => {
      if (task.detached && !task.aborted) this.pushEvent('task', `${name} ${res.ok ? 'finished' : 'failed'}: ${res.text}`)
    })

    const wait = background ? 0.4 : (waitSeconds ?? 25)
    const res = await Promise.race([task.done, sleep(wait * 1000).then(() => null)])
    if (res) {
      if (res.ok) return prefix + res.text
      throw new ToolError(prefix + res.text)
    }
    task.detached = true
    if (background) return prefix + background
    return `${prefix}${name} is still running after ${wait}s${task.note ? ` (${task.note})` : ''}. It continues in the background and a "task" event reports the outcome: wait with get_events {"wait_seconds": 30}, check status, or call stop to cancel it.`
  }

  // ---- reflexes: things a turn-based model is too slow to do itself

  _nearestHostile (bot, maxDist) {
    const me = bot.entity.position
    let best = null
    let bestDist = maxDist
    for (const e of Object.values(bot.entities)) {
      if (e === bot.entity || !e.position || e.isValid === false || A.entityKind(e) !== 'hostile') continue
      const d = e.position.distanceTo(me)
      if (d < bestDist) { bestDist = d; best = e }
    }
    return best
  }

  async maybeEat () {
    const bot = this.bot
    if (!bot || this.eating || !this.settings.auto_eat) return false
    if (bot.game.gameMode !== 'survival' && bot.game.gameMode !== 'adventure') return false
    const hungry = bot.food <= 14 || (bot.health < 12 && bot.food < 20)
    if (!hungry || bot.targetDigBlock || bot.currentWindow) return false
    const food = A.pickFood(bot)
    if (!food) {
      if (bot.food <= 6 && Date.now() - (this._hungerWarned || 0) > 120000) {
        this._hungerWarned = Date.now()
        this.pushEvent('hunger', `You are starving (food ${bot.food}/20) and have nothing to eat. Get food: kill animals, harvest crops or ask a player.`)
      }
      return false
    }
    this.eating = true
    const prev = bot.heldItem ? bot.heldItem.type : null
    try {
      await bot.equip(food, 'hand')
      await bot.consume()
      this.pushEvent('auto', `Ate ${food.name} automatically (auto_eat).`)
      if (prev !== null && prev !== food.type) {
        const back = bot.inventory.items().find((i) => i.type === prev)
        if (back) await bot.equip(back, 'hand')
      }
      return true
    } catch {
      return false
    } finally {
      this.eating = false
    }
  }

  async _reflex (bot) {
    if (this.bot !== bot || this.state !== 'connected' || !bot.entity || !(bot.health > 0)) return
    if (bot.game.gameMode !== 'survival' && bot.game.gameMode !== 'adventure') return
    const now = Date.now()
    const me = bot.entity.position

    // Announce hostile mobs that come close, at most one event every 5 seconds.
    if (now - (this._lastAlert || 0) > 5000) {
      const fresh = []
      for (const e of Object.values(bot.entities)) {
        if (e === bot.entity || !e.position || e.isValid === false || A.entityKind(e) !== 'hostile') continue
        const d = e.position.distanceTo(me)
        if (d > 10 || Math.abs(e.position.y - me.y) > 5) continue
        if (now - (this._alerted.get(e.id) || 0) < 45000) continue
        this._alerted.set(e.id, now)
        fresh.push([d, `${A.entityName(e)} ${relDesc(me, e.position)} (entity ${e.id})`])
      }
      if (fresh.length) {
        this._lastAlert = now
        fresh.sort((a, b) => a[0] - b[0])
        this.pushEvent('danger', `Hostile nearby: ${fresh.slice(0, 5).map((f) => f[1]).join('; ')}.`)
        if (this._alerted.size > 200) this._alerted.clear()
      }
    }

    // Hit back at whatever is in melee range.
    const combatTask = this.task && this.task.combat
    if (this.settings.auto_defend && !combatTask && !this.eating) {
      const foe = this._nearestHostile(bot, 3.6)
      const provoked = now - (this.hurtAt || 0) < 5000
      if (foe && (provoked || !LEAVE_ALONE.has(A.entityName(foe))) && now - (this._lastSwing || 0) >= 650) {
        this._lastSwing = now
        if (!this.task) await bot.lookAt(foe.position.offset(0, (foe.height || 1.6) * 0.8, 0), true).catch(() => {})
        try { bot.attack(foe) } catch {}
      }
    }

    if (!this.task || this.task.kind === 'move') await this.maybeEat()
  }
}

module.exports = { Session, TaskAborted }
