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
    socket.end()
  }
})
socket.on('close', () => {
  process.stdout.write(data)
})
socket.on('error', (err) => {
  console.error('daemon error: ' + err.message)
  process.exit(1)
})
setTimeout(() => {
  if (data) process.stdout.write(data)
  process.exit(0)
}, 300000)
