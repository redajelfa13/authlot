// The security seal of a lot: a guilloche rosette drawn from the lot's 32-byte fingerprint.
// Same data, same hash, same drawing. Coordinates fit a viewBox of -100 -100 200 200.

const STEPS = 720

function line(radius) {
  let d = ''
  for (let i = 0; i < STEPS; i++) {
    const t = (i / STEPS) * 2 * Math.PI
    const r = radius(t)
    d += `${i ? 'L' : 'M'}${(r * Math.cos(t)).toFixed(1)} ${(r * Math.sin(t)).toFixed(1)}`
  }
  return d + 'Z'
}

export function rosette(hash) {
  if (!/^0x[0-9a-f]{64}$/i.test(hash)) throw new Error('not a 32-byte hash')
  const h = hash.slice(2).match(/../g).map((pair) => parseInt(pair, 16))
  const unit = (i) => h[i] / 255

  // Bytes 0 to 7 set the shapes, so two lots differ at a glance.
  const lobes = 5 + (h[0] % 9)
  const depth = 7 + 5 * unit(1)
  const turn = unit(2) * ((2 * Math.PI) / lobes)
  const bands = [
    { radius: 66, depth: 7 + 5 * unit(3), waves: lobes * (2 + (h[4] % 3)), turn: unit(4) },
    { radius: 45, depth: 6 + 4 * unit(5), waves: 9 + (h[6] % 14), turn: unit(6) },
    { radius: 23, depth: 7 + 4 * unit(7), waves: 3 + (h[0] >> 4) % 6, turn: 0 },
  ]

  // The outline: one heavy line, readable from the back of a room.
  const outline = [0, 4].map((inset) => ({
    ring: 'outline',
    lobes,
    width: inset ? 0.8 : 3.2,
    d: line((t) => 86 - inset + depth * Math.sin(lobes * t + turn)),
  }))

  // Bytes 8 to 31 each move one fine line, so no part of the hash goes unseen.
  const fine = bands.flatMap((band, b) =>
    Array.from({ length: 8 }, (_, k) => {
      const byte = unit(8 + b * 8 + k)
      const phase = (k / 8 + byte / 8 + band.turn) * 2 * Math.PI
      return {
        ring: `band${b}`,
        lobes: band.waves,
        width: 0.45,
        d: line((t) => band.radius + band.depth * (0.75 + 0.25 * byte) * Math.sin(band.waves * t + phase)),
      }
    }),
  )
  return [...outline, ...fine]
}
