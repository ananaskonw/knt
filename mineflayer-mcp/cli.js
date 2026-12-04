#!/usr/bin/env node
'use strict'

// In stdio mode stdout carries the MCP protocol, so anything a library prints must go to stderr.
console.log = console.info = console.debug = (...args) => console.error(...args)

const crypto = require('node:crypto')
const pkg = require('../package.json')

const HELP = `mineflayer-mcp ${pkg.version}
MCP server that lets an LLM agent join a Minecraft server as a Mineflayer bot.

Usage: mineflayer-mcp [options]

By default it speaks MCP over stdio (what Claude Desktop, Claude Code, Cursor,
Codex and most clients launch). The agent then calls the "connect" tool.

Minecraft defaults for the connect tool (all optional):
  --host <host>          Server address            (env MC_HOST, default localhost)
  --port <port>          Server port               (env MC_PORT, default 25565)
  --username <name>      Bot player name           (env MC_USERNAME, default Agent)
  --auth <mode>          offline | microsoft       (env MC_AUTH, default offline)
  --mc-version <ver>     e.g. 1.20.4               (env MC_VERSION, default auto)

HTTP transport, for remote or web-based clients:
  --http [port]          Serve Streamable HTTP at http://<bind>:<port>/mcp
                         (env MCP_HTTP_PORT, default port 3927)
  --bind <address>       Address to listen on      (env MCP_BIND, default 127.0.0.1)
  --token <token>        Bearer token to require   (env MCP_TOKEN). Generated and
                         printed when omitted; "none" disables the check.

Other:
  --allow-js             Enable the run_js tool    (env MINEFLAYER_MCP_ALLOW_JS=1)
  -v, --version          Print the version
  -h, --help             Print this help
`

function parseArgs (argv) {
  const env = process.env
  const o = {
    host: env.MC_HOST,
    port: env.MC_PORT ? Number(env.MC_PORT) : undefined,
    username: env.MC_USERNAME,
    auth: env.MC_AUTH,
    version: env.MC_VERSION,
    http: env.MCP_HTTP_PORT ? Number(env.MCP_HTTP_PORT) : undefined,
    bind: env.MCP_BIND || '127.0.0.1',
    token: env.MCP_TOKEN,
    allowJs: /^(1|true|yes)$/i.test(env.MINEFLAYER_MCP_ALLOW_JS || '')
  }
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    const value = () => {
      const v = argv[++i]
      if (v === undefined) throw new Error(`${arg} needs a value`)
      return v
    }
    switch (arg) {
      case '-h': case '--help': o.help = true; break
      case '-v': case '--version': o.showVersion = true; break
      case '--host': o.host = value(); break
      case '--port': o.port = Number(value()); break
      case '--username': o.username = value(); break
      case '--auth': o.auth = value(); break
      case '--mc-version': o.version = value(); break
      case '--bind': o.bind = value(); break
      case '--token': o.token = value(); break
      case '--allow-js': o.allowJs = true; break
      case '--http':
        if (argv[i + 1] !== undefined && /^\d+$/.test(argv[i + 1])) o.http = Number(argv[++i])
        else o.http = o.http || 3927
        break
      default: throw new Error(`Unknown option ${arg}. Run with --help.`)
    }
  }
  return o
}

async function main () {
  let o
  try {
    o = parseArgs(process.argv.slice(2))
  } catch (e) {
    process.stderr.write(`${e.message}\n`)
    process.exit(2)
  }
  if (o.help) { process.stdout.write(HELP); return }
  if (o.showVersion) { process.stdout.write(`${pkg.version}\n`); return }

  const major = Number(process.versions.node.split('.')[0])
  if (major < 22) {
    process.stderr.write(`mineflayer-mcp needs Node.js 22 or newer (this is ${process.versions.node}). Install a current Node.js from https://nodejs.org and try again.\n`)
    process.exit(1)
  }

  const { Session } = require('./src/session')
  const buildTools = require('./src/tools')
  const { runStdio, runHttp } = require('./src/server')

  const session = new Session({ host: o.host, port: o.port, username: o.username, auth: o.auth, version: o.version })
  const tools = buildTools({ allowJs: o.allowJs })

  // A protocol hiccup inside Mineflayer must not take the MCP server down with it.
  process.on('uncaughtException', (e) => console.error('[mineflayer-mcp] uncaught exception:', e))
  process.on('unhandledRejection', (e) => console.error('[mineflayer-mcp] unhandled rejection:', e))

  let closing = false
  const shutdown = async () => {
    if (closing) return
    closing = true
    try { await session.disconnect() } catch {}
    setTimeout(() => process.exit(0), 300)
  }
  process.on('SIGINT', shutdown)
  process.on('SIGTERM', shutdown)

  if (o.http) {
    let token = o.token
    if (token === 'none') token = null
    else if (!token) token = crypto.randomBytes(18).toString('base64url')
    await runHttp(session, tools, { port: o.http, bind: o.bind, token })
    console.error(`mineflayer-mcp ${pkg.version}: MCP endpoint http://${o.bind}:${o.http}/mcp (${tools.length} tools)`)
    console.error(token ? `Token: ${token}  (send as "Authorization: Bearer ${token}" or append ?token=${token} to the URL)` : 'Token check is OFF: anyone who can reach this port controls the bot.')
  } else {
    await runStdio(session, tools)
    process.stdin.on('close', shutdown)
    process.stdin.on('end', shutdown)
    console.error(`mineflayer-mcp ${pkg.version} ready on stdio (${tools.length} tools)`)
  }
}

main().catch((e) => {
  console.error('[mineflayer-mcp] fatal:', e)
  process.exit(1)
})
