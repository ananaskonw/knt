'use strict'
// Session control: joining, events, chat, settings, batching and the optional scripting escape hatch.

const util = require('node:util')
const { ToolError, sleep } = require('../util')
const { Session } = require('../session')
const { obj, str, num, int, bool } = require('./schema')
const { statusText } = require('./world')

const SETTINGS = {
  auto_eat: 'Eat automatically when food drops to 14 or lower.',
  auto_defend: 'Hit back at hostile mobs that are in melee range.',
  allow_dig: 'Pathfinding may break blocks that are in the way.',
  allow_place: 'Pathfinding may place dirt/cobblestone to bridge gaps and pillar up.',
  allow_sprint: 'Pathfinding may sprint (faster, uses more food).',
  allow_parkour: 'Pathfinding may jump across gaps.'
}

module.exports = (opts = {}) => {
  const tools = [
    {
      name: 'connect',
      needsBot: false,
      description: 'Join a Minecraft server as a player. Call this first. All arguments are optional: missing ones come from the server configuration (MC_HOST, MC_PORT, MC_USERNAME ...) or from your previous connect, so connect {} rejoins after a disconnect. Works with vanilla-protocol servers from 1.8 to the newest supported release, including a singleplayer world opened with "Open to LAN".',
      inputSchema: obj({
        host: str('Server address, e.g. "localhost", "play.example.org" or "192.168.1.5:25570".'),
        port: int('Server port (default 25565; a LAN world prints its port in chat).', { minimum: 1, maximum: 65535 }),
        username: str('Player name for offline-mode servers (3-16 letters, digits, underscores), or the Microsoft account email when auth is "microsoft".'),
        auth: str('"offline" (default) for offline-mode, cracked and LAN servers; "microsoft" for online-mode servers with a paid account. The first microsoft login returns a sign-in code for the user.', { enum: ['offline', 'microsoft'] }),
        version: str('Minecraft version such as "1.20.4". Default: detected from the server.'),
        login_command: str('Chat line to send right after joining, e.g. "/login mypassword" on servers with a login plugin.')
      }),
      handler: async (a, s) => {
        const pending = await s.connect(a)
        if (pending) return `${pending} Tell the user. The bot finishes logging in by itself once they have signed in: then call status.`
        try { await Promise.race([s.bot.waitForChunksToLoad(), sleep(6000)]) } catch {}
        return `Joined the server.\n${statusText(s)}`
      }
    },
    {
      name: 'disconnect',
      needsBot: false,
      description: 'Leave the Minecraft server.',
      inputSchema: obj({}),
      handler: async (a, s) => ((await s.disconnect()) ? 'Disconnected.' : 'You were not connected.')
    },
    {
      name: 'get_events',
      needsBot: false,
      readOnly: true,
      description: 'Read what happened in the game: chat, damage, deaths, players coming and going, pickups, weather, finished background tasks, disconnects. With wait_seconds it blocks until something happens, which is how you wait for a player to answer or for a task to finish. New events are also appended to every other tool result, so call this mainly to wait.',
      inputSchema: obj({
        wait_seconds: num('Block up to this long for a new event (default 0: return at once).', { minimum: 0, maximum: 300 }),
        after: int('Return events with an id greater than this. Default: only events you have not been shown yet.'),
        types: { type: 'array', items: { type: 'string' }, description: 'Only these event types, e.g. ["chat"] or ["task", "death"].' },
        limit: int('Maximum events to return (default 50).', { minimum: 1, maximum: 200 })
      }),
      handler: async (a, s) => {
        const plain = a.after === undefined && !a.types
        const after = a.after ?? s.deliveredId
        const evs = (await s.waitForEvents(after, (a.wait_seconds || 0) * 1000, a.types)).slice(-(a.limit ?? 50))
        if (!evs.length) return a.wait_seconds ? `Nothing happened in ${a.wait_seconds}s.` : 'No new events.'
        if (plain) s.deliveredId = Math.max(s.deliveredId, evs[evs.length - 1].id)
        return `${evs.length} event(s):\n${evs.map((e) => '  ' + Session.fmtEvent(e)).join('\n')}`
      }
    },
    {
      name: 'chat',
      description: 'Say something in the game chat or run a server command (a message starting with "/", e.g. "/tp 0 80 0", "/home", "/msg Steve hi"). Replies and command output arrive as chat events at the end of this result.',
      inputSchema: obj({
        message: str('Text to send. Start with / for a command. Line breaks send several messages.'),
        to: str('Send as a private message (whisper) to this player.'),
        wait_seconds: num('How long to wait for replies before returning (default 1 for commands, 0.4 otherwise).', { minimum: 0, maximum: 60 })
      }, ['message']),
      handler: async (a, s) => {
        const bot = s.requireBot()
        // eslint-disable-next-line no-control-regex
        const lines = String(a.message).split(/\r?\n/).map((l) => l.replace(/[\u0000-\u001f\u007f§]/g, ' ').trim()).filter(Boolean)
        if (!lines.length) throw new ToolError('message is empty.')
        for (let i = 0; i < lines.length; i++) {
          if (i) await sleep(350)
          if (a.to) bot.whisper(a.to, lines[i])
          else bot.chat(lines[i])
        }
        const isCommand = lines[0].startsWith('/')
        await sleep((a.wait_seconds ?? (isCommand ? 1 : 0.4)) * 1000)
        return a.to ? `Whispered to ${a.to}.` : isCommand ? `Ran ${lines.join(' ; ')}` : `Said in chat: ${lines.join(' / ')}`
      }
    },
    {
      name: 'settings',
      description: 'Show or change the automatic behaviours and pathfinding permissions. Pass only what you want to change. Turn allow_dig and allow_place off when walking through a base or protected build that must not be damaged.',
      inputSchema: obj(Object.fromEntries(Object.entries(SETTINGS).map(([k, d]) => [k, bool(d)]))),
      handler: async (a, s) => {
        for (const k of Object.keys(SETTINGS)) if (a[k] !== undefined) s.settings[k] = !!a[k]
        s.applyMovements()
        return 'Settings:\n' + Object.entries(SETTINGS).map(([k, d]) => `  ${k} = ${s.settings[k]} — ${d}`).join('\n')
      }
    },
    {
      name: 'batch',
      needsBot: false,
      description: 'Run several tool calls in order in one request and get every result. Saves round trips when you already know the next few steps, e.g. craft planks, craft sticks, craft a pickaxe. Stops at the first error unless stop_on_error is false.',
      inputSchema: obj({
        steps: {
          type: 'array',
          description: 'Calls to run in order, e.g. [{"tool": "craft", "args": {"item": "oak_planks", "count": 8}}, {"tool": "craft", "args": {"item": "stick", "count": 4}}].',
          items: obj({ tool: str('Tool name.'), args: { type: 'object', description: 'Arguments for the tool.' } }, ['tool'])
        },
        stop_on_error: bool('Stop at the first failing step (default true).')
      }, ['steps']),
      handler: async (a, s, ctx) => {
        if (!Array.isArray(a.steps) || !a.steps.length) throw new ToolError('steps must be a non-empty array of {tool, args}.')
        if (a.steps.length > 25) throw new ToolError('At most 25 steps per batch.')
        const out = []
        for (let i = 0; i < a.steps.length; i++) {
          const step = a.steps[i] || {}
          if (step.tool === 'batch') throw new ToolError('batch cannot contain batch.')
          const res = await ctx.call(step.tool, step.args || step.arguments || {}, { footer: false })
          out.push(`--- step ${i + 1}: ${step.tool}${res.isError ? ' FAILED' : ''}\n${res.content[0].text}`)
          if (res.isError && a.stop_on_error !== false) {
            if (i < a.steps.length - 1) out.push(`Stopped here; ${a.steps.length - 1 - i} later step(s) were not run.`)
            break
          }
        }
        return out.join('\n')
      }
    }
  ]

  if (opts.allowJs) {
    tools.push({
      name: 'run_js',
      description: 'Run JavaScript against the live Mineflayer bot for anything the other tools do not cover. The code is the body of an async function with these variables: bot (the Mineflayer bot), goals and Movements (mineflayer-pathfinder), Vec3, mcData (bot.registry), session, sleep(ms) and log(...). Return a value to see it. Example: "return bot.players". This executes on the machine running the MCP server.',
      inputSchema: obj({ code: str('Body of an async function.'), timeout_seconds: num('Abort waiting after this long (default 30).', { minimum: 1, maximum: 300 }) }, ['code']),
      handler: async (a, s) => {
        const bot = s.requireBot()
        const { goals, Movements } = require('mineflayer-pathfinder')
        const { Vec3 } = require('vec3')
        const logs = []
        const log = (...args) => logs.push(args.map((x) => (typeof x === 'string' ? x : util.inspect(x, { depth: 2 }))).join(' '))
        const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
        let fn
        try {
          fn = new AsyncFunction('bot', 'goals', 'Movements', 'Vec3', 'mcData', 'session', 'sleep', 'log', a.code)
        } catch (e) {
          throw new ToolError(`Syntax error: ${e.message}`)
        }
        const timeout = (a.timeout_seconds ?? 30) * 1000
        const result = await Promise.race([
          fn(bot, goals, Movements, Vec3, bot.registry, s, sleep, log),
          sleep(timeout).then(() => { throw new ToolError(`No result after ${timeout / 1000}s (the code may still be running).`) })
        ])
        const text = result === undefined ? 'undefined' : typeof result === 'string' ? result : util.inspect(result, { depth: 2, maxArrayLength: 50 })
        return (logs.length ? logs.join('\n') + '\n' : '') + `Result: ${text.length > 6000 ? text.slice(0, 6000) + ' ...(truncated)' : text}`
      }
    })
  }
  return tools
}
