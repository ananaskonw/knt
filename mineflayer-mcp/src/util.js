'use strict'

// Errors whose message is written for the calling model.
class ToolError extends Error {}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const r1 = (n) => Math.round(n * 10) / 10
const fmtPos = (p) => `${r1(p.x)}, ${r1(p.y)}, ${r1(p.z)}`
const fmtBlock = (p) => `${Math.floor(p.x)}, ${Math.floor(p.y)}, ${Math.floor(p.z)}`

const COMPASS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
const COMPASS_LONG = { N: 'north', NE: 'north-east', E: 'east', SE: 'south-east', S: 'south', SW: 'south-west', W: 'west', NW: 'north-west' }

// North is -z, east is +x.
function compass (dx, dz) {
  const angle = Math.atan2(dx, -dz)
  return COMPASS[((Math.round(angle / (Math.PI / 4)) % 8) + 8) % 8]
}

// "12.3m NE, 4 up" as seen from `from`.
function relDesc (from, to) {
  const dx = to.x - from.x
  const dy = to.y - from.y
  const dz = to.z - from.z
  const dist = Math.sqrt(dx * dx + dy * dy + dz * dz)
  if (dist < 0.7) return 'right here'
  let s = `${r1(dist)}m`
  if (Math.hypot(dx, dz) >= 0.7) s += ` ${compass(dx, dz)}`
  const ry = Math.round(dy)
  if (Math.abs(ry) >= 2) s += ry > 0 ? `, ${ry} up` : `, ${-ry} down`
  return s
}

// Mineflayer yaw is radians with 0 = north, counter-clockwise. The tools speak
// Minecraft F3 degrees instead: yaw 0 = south, 90 = west, 180 = north, -90 = east.
function toMcYaw (yaw) {
  const deg = 180 - (yaw * 180) / Math.PI
  return Math.round(((((deg + 180) % 360) + 360) % 360) - 180)
}
const fromMcYaw = (deg) => Math.PI - (deg * Math.PI) / 180
const toMcPitch = (pitch) => Math.round((-pitch * 180) / Math.PI)
const fromMcPitch = (deg) => (-deg * Math.PI) / 180
const facingName = (yaw) => COMPASS_LONG[compass(-Math.sin(yaw), -Math.cos(yaw))]

const norm = (name) => String(name).trim().toLowerCase().replace(/^minecraft:/, '').replace(/[\s-]+/g, '_')

function suggest (name, names, max = 8) {
  const n = norm(name)
  const parts = n.split('_').filter((p) => p.length > 2)
  const scored = []
  for (const cand of names) {
    let score = 0
    if (cand.includes(n)) score += 10
    else if (n.includes(cand)) score += 5
    for (const p of parts) if (cand.includes(p)) score += 2
    if (score) scored.push([score - cand.length / 100, cand])
  }
  return scored.sort((a, b) => b[0] - a[0]).slice(0, max).map((s) => s[1])
}

function globToRegExp (glob) {
  return new RegExp('^' + glob.split('*').map((s) => s.replace(/[.+?^${}()|[\]\\]/g, '\\$&')).join('.*') + '$')
}

// Resolves a name, a glob such as "*_ore", a comma list or an array to names in a registry map.
function matchNames (pattern, byName, kind) {
  const pats = Array.isArray(pattern) ? pattern : String(pattern).split(',')
  const all = Object.keys(byName)
  const out = new Set()
  for (const raw of pats) {
    const p = norm(raw)
    if (!p) continue
    if (p.includes('*')) {
      const re = globToRegExp(p)
      const hits = all.filter((n) => re.test(n))
      if (!hits.length) throw new ToolError(`No ${kind} matches "${p}".`)
      hits.forEach((n) => out.add(n))
    } else if (byName[p]) {
      out.add(p)
    } else {
      const s = suggest(p, all)
      throw new ToolError(`Unknown ${kind} "${p}".` + (s.length ? ` Did you mean: ${s.join(', ')}?` : ''))
    }
  }
  if (!out.size) throw new ToolError(`No ${kind} name given.`)
  return [...out]
}

// Flattens chat components (JSON strings, ChatMessage objects, NBT) to plain text.
function chatToText (x) {
  if (x === null || x === undefined) return ''
  if (typeof x === 'string') {
    const s = x.trim()
    if (s.startsWith('{') || s.startsWith('[') || s.startsWith('"')) {
      try { return chatToText(JSON.parse(s)) } catch {}
    }
    return x.replace(/§./g, '')
  }
  if (typeof x !== 'object') return String(x)
  if (Array.isArray(x)) return x.map(chatToText).join('')
  if (typeof x.toString === 'function' && x.toString !== Object.prototype.toString) {
    const s = x.toString()
    if (s && s !== '[object Object]') return s.replace(/§./g, '')
  }
  // NBT tags look like { type, value }
  if (typeof x.type === 'string' && 'value' in x && Object.keys(x).length <= 3) return chatToText(x.value)
  let s = ''
  if (x.text !== undefined) s += chatToText(x.text)
  if (x.translate !== undefined) {
    s += chatToText(x.translate)
    if (x.with !== undefined) s += ' ' + [].concat(x.with.value ?? x.with).map(chatToText).join(' ')
  }
  if (x.extra !== undefined) s += chatToText(x.extra)
  if (!s && x[''] !== undefined) s += chatToText(x[''])
  return s
}

function describeError (e) {
  if (!e) return 'unknown error'
  if (Array.isArray(e.errors) && e.errors.length) return describeError(e.errors[0])
  const msg = e.message || String(e)
  return e.code && !msg.includes(e.code) ? `${e.code} ${msg}` : msg
}

module.exports = {
  ToolError, sleep, r1, fmtPos, fmtBlock, compass, relDesc, toMcYaw, fromMcYaw, toMcPitch, fromMcPitch,
  facingName, norm, suggest, matchNames, chatToText, describeError
}
