import { test } from 'node:test'
import assert from 'node:assert/strict'
import { rosette } from './rosette.js'

const hash = (byte) => '0x' + byte.toString(16).padStart(2, '0').repeat(32)
const paths = (h) => rosette(h).map((ring) => ring.d).join()

test('the same hash always draws the same rosette', () => {
  assert.equal(paths(hash(0x5a)), paths(hash(0x5a)))
})

test('changing a single byte of the hash changes the drawing', () => {
  const base = hash(0x5a)
  for (let i = 0; i < 32; i++) {
    const changed = base.slice(0, 2 + 2 * i) + 'a5' + base.slice(4 + 2 * i)
    assert.notEqual(paths(changed), paths(base), `byte ${i} has no visible effect`)
  }
})

test('every line stays inside the 200 x 200 seal', () => {
  for (let b = 0; b < 256; b++) {
    for (const { d } of rosette(hash(b))) {
      for (const n of d.match(/-?\d+(\.\d+)?/g)) assert.ok(Math.abs(Number(n)) <= 100, `${n} is outside`)
    }
  }
})

test('the outline, read from far away, has between 5 and 13 lobes', () => {
  for (let b = 0; b < 256; b++) {
    const { lobes } = rosette(hash(b))[0]
    assert.ok(lobes >= 5 && lobes <= 13)
  }
})

test('something that is not a 32-byte hash is refused', () => {
  assert.throws(() => rosette('0x1234'))
})
