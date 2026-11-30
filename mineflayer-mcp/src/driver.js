// Line protocol driver: one JSON object per stdin line, one JSON result per stdout line.
// {"cmd":"digNear","args":{"block":"oak_log","count":4}}
const readline = require('readline')
const { Core } = require('./core')

const core = new Core()

function emit(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n')
}

const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: false })

rl.on('line', async (line) => {
  const text = line.trim()
  if (!text) return
  let req
  try {
    req = JSON.parse(text)
  } catch (err) {
    emit({ ok: false, error: 'bad json: ' + err.message })
    return
  }
  const cmd = req.cmd
  const args = req.args || {}
  try {
    if (cmd === 'connect') emit({ ok: true, id: req.id, result: await core.connect(args) })
    else if (cmd === 'quit') {
      if (core.bot) core.bot.quit()
      emit({ ok: true, id: req.id, result: 'bye' })
      setTimeout(() => process.exit(0), 300)
    } else if (typeof core[cmd] === 'function') {
      emit({ ok: true, id: req.id, result: await core[cmd](args) })
    } else if (cmd === 'state') {
      emit({ ok: true, id: req.id, result: core.state() })
    } else {
      emit({ ok: false, id: req.id, error: 'unknown cmd: ' + cmd })
    }
  } catch (err) {
    emit({ ok: false, id: req.id, error: err.message, stack: (err.stack || '').split('\n').slice(0, 3) })
  }
})

rl.on('close', () => {
  if (core.bot) core.bot.quit()
  setTimeout(() => process.exit(0), 500)
})

emit({ ok: true, ready: true, hint: 'send {"cmd":"connect"}' })
