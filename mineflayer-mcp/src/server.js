// Detached daemon: keeps the bot alive and accepts one JSON command per TCP line.
// Usage: node src/server.js [port]
const net = require('net')
const { Core } = require('./core')

const port = Number(process.argv[2] || 27565)
const core = new Core()

const server = net.createServer((socket) => {
  socket.setEncoding('utf8')
  let buffer = ''
  socket.on('data', async (chunk) => {
    buffer += chunk
    let index
    while ((index = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, index).trim()
      buffer = buffer.slice(index + 1)
      if (!line) continue
      let req
      try {
        req = JSON.parse(line)
      } catch (err) {
        socket.write(JSON.stringify({ ok: false, error: 'bad json' }) + '\n')
        continue
      }
      const cmd = req.cmd
      try {
        const result =
          cmd === 'state' ? core.state() : typeof core[cmd] === 'function' ? await core[cmd](req.args || {}) : null
        if (result === null) throw new Error('unknown cmd: ' + cmd)
        socket.write(JSON.stringify({ ok: true, result }) + '\n')
      } catch (err) {
        socket.write(JSON.stringify({ ok: false, error: err.message }) + '\n')
      }
    }
  })
  socket.on('error', () => {})
})

server.listen(port, '127.0.0.1', () => {
  console.log('listening on', port)
  core.connect().then(
    (s) => console.log('connected', JSON.stringify(s)),
    (e) => console.log('connect failed:', e.message)
  )
})
