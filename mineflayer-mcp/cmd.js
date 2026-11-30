#!/usr/bin/env node
// Send one command to the daemon and print its reply.
// node cmd.js '{"cmd":"state"}'
const net = require('net')

const payload = (process.argv[2] || '{"cmd":"state"}').trim() + '\n'
const socket = net.connect(Number(process.env.BOT_PORT || 27565), '127.0.0.1')
let data = ''
socket.setEncoding('utf8')
socket.on('connect', () => socket.write(payload))
socket.on('data', (chunk) => {
  data += chunk
  if (data.includes('\n')) {
    process.stdout.write(data)
    socket.destroy()
    process.exit(0)
  }
})
socket.on('close', () => {
  if (data) process.stdout.write(data)
  process.exit(0)
})
socket.on('error', (err) => {
  console.error('daemon error: ' + err.message)
  process.exit(1)
})
setTimeout(() => {
  if (data) process.stdout.write(data)
  else process.stdout.write('{"ok":false,"error":"client timeout"}\n')
  process.exit(0)
}, Number(process.env.BOT_TIMEOUT || 240000))
