import assert from 'node:assert/strict'
import { test } from 'node:test'
import { DEFAULTS, arpu, breakEven, projection } from './economy.js'

// The expected numbers are the ones written in the brief, section 8.
test('average revenue per customer follows the mix of packs', () => {
  assert.equal(arpu(DEFAULTS.packs), 1351.5)
})

test('break-even is 20 customers, and 23 if the variable cost doubles', () => {
  assert.equal(breakEven(DEFAULTS), 20)
  assert.equal(breakEven({ ...DEFAULTS, variable: 300 }), 23)
})

test('there is no break-even when a customer costs more than they pay', () => {
  assert.equal(breakEven({ ...DEFAULTS, variable: 1400 }), null)
})

test('the funding need is the lowest point of the cumulated cash', () => {
  // 1000 MAD fixed, each customer leaves 100 MAD: -900, -800, then +1000
  const a = { packs: [{ price: 150, mix: 100 }], variable: 50, fixed: { all: 1000 }, ramp: [1, 2, 20], cash: 0 }
  const p = projection(a)
  assert.deepEqual(p.months.map((m) => m.balance), [-900, -1700, -700])
  assert.equal(p.lowest, -1700)
  assert.equal(p.lowestMonth, 2)
  assert.equal(p.need, 1700)
})

test('starting cash that covers the low point means no funding need', () => {
  const a = { packs: [{ price: 150, mix: 100 }], variable: 50, fixed: { all: 1000 }, ramp: [1], cash: 5000 }
  assert.equal(projection(a).need, 0)
})

test('the default projection covers 12 months', () => {
  assert.equal(projection(DEFAULTS).months.length, 12)
})
