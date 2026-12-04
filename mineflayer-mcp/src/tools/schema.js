'use strict'
// Small builders for JSON Schema fragments.

const obj = (properties, required = []) => ({ type: 'object', properties, required })
const str = (description, extra = {}) => ({ type: 'string', description, ...extra })
const num = (description, extra = {}) => ({ type: 'number', description, ...extra })
const int = (description, extra = {}) => ({ type: 'integer', description, ...extra })
const bool = (description) => ({ type: 'boolean', description })

const WAIT = num('Seconds this call may block. If the action needs longer it continues in the background and a "task" event reports the result (default 25).', { minimum: 0, maximum: 300 })
const XYZ = {
  x: num('Block X (east is +x).'),
  y: num('Block Y (height).'),
  z: num('Block Z (south is +z).')
}
const TARGET = {
  entity_id: int('Entity id from find_entities, look_around or an event.'),
  player: str('Player name.'),
  type: str('Nearest entity of this type, e.g. "zombie", "cow", "item", or a kind: "hostile", "passive", "player".')
}

module.exports = { obj, str, num, int, bool, WAIT, XYZ, TARGET }
