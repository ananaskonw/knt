'use strict'

const core = require('./core')
const world = require('./world')
const move = require('./move')
const blocks = require('./blocks')
const inventory = require('./inventory')
const combat = require('./combat')

module.exports = function buildTools (opts = {}) {
  return [...core(opts), ...world(), ...move(), ...blocks(), ...inventory(), ...combat()]
}
