import { useEffect, useRef, useState } from 'react'
import { type DemoBox, type Lot, get, post } from '../api.ts'
import { Staff, type Tab } from '../staff/Staff.tsx'
import { useAction } from '../staff/parts.tsx'
import { useData } from '../useData.ts'
import { BoxLabel } from './BoxLabel.tsx'
import { SealScreen } from './SealScreen.tsx'

const OTHERS = [
  ['D’un autre lot, à vérifier', 'L043-0001'],
  ['Jamais arrivée en pharmacie', 'L017-0001'],
  ['Périmée', 'L009-0001'],
  ['Inconnue du registre', 'L042-9999'],
]

/** Staff screen on the left, the boxes in the middle, the customer's phone on the right. */
export function Demo() {
  const [tab, setTab] = useState<Tab>('fabricant')
  const [sealOf, setSealOf] = useState<string>()
  const [scan, setScan] = useState<{ url: string; key: number; id?: string }>({ url: '/client', key: 0 })
  const [run, setRun] = useState(0) // a reset starts every screen again
  const revealed = useRef<Record<string, string>>({})
  const phone = useRef<HTMLIFrameElement>(null)
  // read again regularly: registering L-042 on screen prints its boxes with new codes
  const boxes = useData(() => get<DemoBox[]>('/api/demo/boxes'), [run])
  const lots = useData(() => get<Lot[]>('/api/lots'), [run])
  const action = useAction()

  const give = () => {
    const code = scan.id && revealed.current[scan.id]
    if (code) phone.current?.contentWindow?.postMessage({ type: 'scratched', code }, location.origin)
  }
  useEffect(() => {
    const ready = (e: MessageEvent) => { if (e.origin === location.origin && e.data?.type === 'customer-ready') give() }
    window.addEventListener('message', ready)
    return () => window.removeEventListener('message', ready)
  })

  const open = (id: string, serial: string, city?: string) =>
    setScan({ url: `/b/${serial}${city ? `?ville=${encodeURIComponent(city)}` : ''}`, key: scan.key + 1, id })
  const lotOf = (serial: string) => lots.data?.find((l) => serial.startsWith(l.lot.replace('-', '') + '-'))
  const [genuine, copy] = boxes.data ?? []

  const tamper = () => action.run(async () => { await post('/api/demo/tamper', {}); setSealOf('L-042') },
    'La base de données a été modifiée directement, sans passer par le registre.')
  const reset = () => action.run(async () => {
    await post('/api/demo/reset', { request_id: crypto.randomUUID() })
    revealed.current = {}
    setSealOf(undefined)
    setScan({ url: '/client', key: scan.key + 1 })
    setRun((n) => n + 1)
  }, 'Démonstration réinitialisée.')

  return (
    <div className="demo-view flex h-screen overflow-hidden">
      <div className="min-w-0 flex-1 overflow-auto px-5 pb-8">
        <div className="sticky top-0 z-10 flex flex-wrap items-center gap-2 border-b-2 border-ink bg-white py-2">
          <strong className="mr-auto">Mode démonstration</strong>
          <button className="btn" onClick={tamper} disabled={action.busy}>Altérer la base de données</button>
          <button className="btn btn-main" onClick={reset} disabled={action.busy}>
            {action.busy ? 'Un instant…' : 'Réinitialiser la démo'}
          </button>
        </div>
        {action.note}
        {sealOf ? <SealScreen lot={sealOf} onClose={() => setSealOf(undefined)} />
          : <Staff key={run} tab={tab} onTab={setTab} onSeal={setSealOf} />}
      </div>

      <aside className="boxes-column flex w-[318px] shrink-0 flex-col gap-3 overflow-auto border-l border-silver bg-paper p-3" aria-label="Boîtes à scanner">
        {genuine && [['Boîte authentique', genuine, 'g'], ['Boîte copiée', copy, 'c']].map(([title, box, id]) => {
          const b = box as DemoBox
          return (
            <BoxLabel key={`${id}-${run}-${b.code}`} title={title as string} lot={lotOf(b.serial)} serial={b.serial} code={b.code}
              selected={scan.id === id} onScan={() => open(id as string, b.serial, b.city)}
              onRevealed={(code) => { revealed.current[id as string] = code; if (scan.id === id) give() }} />
          )
        })}
        <details>
          <summary className="cursor-pointer font-bold">Autres boîtes à essayer</summary>
          <ul className="mt-2 flex flex-col gap-2">
            {OTHERS.map(([label, serial]) => (
              <li key={serial}>
                <button className="btn w-full text-left" onClick={() => {
                  const box = boxes.data?.find((b) => b.serial === serial)
                  if (box) revealed.current[serial] = box.code
                  open(serial, serial)
                }}>{label} <span className="font-normal">({serial})</span></button>
              </li>
            ))}
          </ul>
        </details>
      </aside>

      <div className="phone-column flex shrink-0 items-center justify-center bg-paper px-3">
        <div className="phone">
          <iframe key={scan.key} ref={phone} src={scan.url} title="Téléphone du client" />
        </div>
      </div>
    </div>
  )
}
