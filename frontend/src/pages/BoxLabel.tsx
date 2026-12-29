import { type PointerEvent, useEffect, useRef, useState } from 'react'
import { type Lot } from '../api.ts'
import { Seal } from '../Seal.tsx'

const WIDTH = 264
const HEIGHT = 44

/** A silver coating over the secret, rubbed off with the mouse or a finger. */
function Scratch({ code, onRevealed }: { code: string; onRevealed: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [revealed, setRevealed] = useState(false)
  const rubbing = useRef(false)

  useEffect(() => {
    const g = canvas.current!.getContext('2d', { willReadFrequently: true })!
    const foil = g.createLinearGradient(0, 0, WIDTH, HEIGHT)
    ;['#aab4c6', '#e8ecf3', '#98a4b9', '#dfe4ee', '#a2adc1'].forEach((c, i) => foil.addColorStop(i / 4, c))
    g.globalCompositeOperation = 'source-over'
    g.fillStyle = foil
    g.fillRect(0, 0, WIDTH, HEIGHT)
    g.fillStyle = '#12235a'
    g.font = '700 14px "Archivo Variable", sans-serif'
    g.textAlign = 'center'
    g.fillText('Grattez ici', WIDTH / 2, HEIGHT / 2 + 5)
  }, [])

  const reveal = () => { setRevealed(true); onRevealed() }
  const rub = (e: PointerEvent<HTMLCanvasElement>) => {
    if (!rubbing.current) return
    const box = e.currentTarget.getBoundingClientRect()
    const g = e.currentTarget.getContext('2d', { willReadFrequently: true })!
    g.globalCompositeOperation = 'destination-out'
    g.beginPath()
    g.arc((e.clientX - box.left) * WIDTH / box.width, (e.clientY - box.top) * HEIGHT / box.height, 13, 0, 2 * Math.PI)
    g.fill()
    const pixels = g.getImageData(0, 0, WIDTH, HEIGHT).data
    let clear = 0
    for (let i = 3; i < pixels.length; i += 16) if (pixels[i] === 0) clear++
    if (clear > (pixels.length / 16) * 0.55) reveal()
  }

  return (
    <div>
      <div className="relative" style={{ width: WIDTH, height: HEIGHT }}>
        <span className="absolute inset-0 grid place-items-center text-xl font-bold tracking-widest" aria-hidden={!revealed} data-testid="secret">
          {code.match(/.{4}/g)!.join(' ')}
        </span>
        <canvas ref={canvas} width={WIDTH} height={HEIGHT} data-testid="scratch" aria-label="Zone à gratter"
          className={`absolute inset-0 touch-none cursor-crosshair ${revealed ? 'hidden' : ''}`}
          onPointerDown={(e) => { rubbing.current = true; e.currentTarget.setPointerCapture(e.pointerId); rub(e) }}
          onPointerMove={rub} onPointerUp={() => { rubbing.current = false }} />
      </div>
      {!revealed && <button className="mt-1 cursor-pointer text-sm underline" onClick={reveal}>Découvrir le code sans gratter</button>}
    </div>
  )
}

/** Stands for the printed box: a public QR, and the secret under its coating. */
export function BoxLabel({ title, lot, serial, code, selected, onScan, onRevealed }: {
  title: string; lot?: Lot; serial: string; code?: string; selected: boolean
  onScan: () => void; onRevealed?: (code: string) => void
}) {
  return (
    <article className={`w-[290px] border-2 bg-white p-3 ${selected ? 'border-ink' : 'border-silver'}`} aria-label={title}>
      <h3 className="text-lg font-extrabold">{title}</h3>
      <div className="flex items-center gap-3">
        <button className="cursor-pointer" onClick={onScan} aria-label={`Scanner le code QR : ${title}`}>
          <img src={`/api/box/${serial}/qr.svg`} alt="" width="92" height="92" />
        </button>
        <div className="text-sm leading-snug">
          <p className="font-bold">{lot?.product ?? 'Lot pas encore enregistré'}</p>
          <p>{serial}</p>
          <button className="btn mt-1" onClick={onScan}>Scanner</button>
        </div>
        {lot && <Seal hash={lot.seal} label={`Sceau du lot ${lot.lot}`} className="seal-label" />}
      </div>
      {code && <div className="mt-2"><Scratch code={code} onRevealed={() => onRevealed?.(code)} /></div>}
    </article>
  )
}
