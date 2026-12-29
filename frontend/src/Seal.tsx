import { useMemo } from 'react'
import { rosette } from './rosette.js'

export function Seal({ hash, label, className }: { hash: string; label: string; className?: string }) {
  const rings = useMemo(() => rosette(hash), [hash])
  return (
    <svg className={`seal ${className ?? ''}`} viewBox="-100 -100 200 200" role="img" aria-label={label}
      data-lobes={rings[0].lobes}>
      {rings.map((ring, i) => <path key={i} d={ring.d} strokeWidth={ring.width} />)}
    </svg>
  )
}
