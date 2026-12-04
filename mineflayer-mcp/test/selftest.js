'use strict'
// Smoke test that needs no Minecraft server: starts the MCP server over stdio the way a client would,
// lists the tools and checks that calls made before connecting fail with a readable message.

const assert = require('node:assert')
const path = require('node:path')
const { Client } = require('@modelcontextprotocol/sdk/client/index.js')
const { StdioClientTransport } = require('@modelcontextprotocol/sdk/client/stdio.js')

async function main () {
  const transport = new StdioClientTransport({ command: process.execPath, args: [path.join(__dirname, '..', 'cli.js')], stderr: 'pipe' })
  const client = new Client({ name: 'selftest', version: '1.0.0' })
  await client.connect(transport)

  const { tools } = await client.listTools()
  assert.ok(tools.length >= 30, `expected 30+ tools, got ${tools.length}`)
  for (const t of tools) {
    assert.ok(t.description && t.description.length > 20, `${t.name} needs a description`)
    assert.strictEqual(t.inputSchema.type, 'object', `${t.name} needs an object schema`)
  }
  for (const name of ['connect', 'status', 'look_around', 'goto', 'collect', 'craft', 'chat', 'get_events']) {
    assert.ok(tools.some((t) => t.name === name), `missing tool ${name}`)
  }
  assert.ok(!tools.some((t) => t.name === 'run_js'), 'run_js must be off by default')
  assert.ok((client.getInstructions() || '').includes('connect'), 'server instructions missing')

  const status = await client.callTool({ name: 'status', arguments: {} })
  assert.strictEqual(status.isError, true)
  assert.match(status.content[0].text, /Not connected/)

  // Port 1 is never a Minecraft server: the error must explain what to check.
  const refused = await client.callTool({ name: 'connect', arguments: { host: '127.0.0.1', port: 1, username: 'SelfTest' } })
  assert.strictEqual(refused.isError, true)
  assert.match(refused.content[0].text, /Could not join 127\.0\.0\.1:1/)

  const missing = await client.callTool({ name: 'chat', arguments: {} })
  assert.match(missing.content[0].text, /Missing required argument "message"/)

  await client.close()
  console.log(`selftest ok: ${tools.length} tools over stdio`)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
