import { type FormEvent, useState } from 'react'
import { type Answer, type ChainEvent, type Lot, type Stock, get, post } from '../api.ts'
import { useData } from '../useData.ts'
import { Events } from './Explorer.tsx'
import { AlertList, Badge, Incoming, OrgPicker, StockAndShip, useAccounts, useAction } from './parts.tsx'

export function Pharmacist() {
  const accounts = useAccounts()
  const [org, setOrg] = useState('pharmacie')
  const [serial, setSerial] = useState('')
  const [result, setResult] = useState<Answer & { serial: string }>()
  const action = useAction()
  const recalled = useData(async () => {
    const [stock, lots] = await Promise.all([get<Stock[]>(`/api/stock/${org}`), get<Lot[]>('/api/lots')])
    return stock.flatMap((s) => lots.filter((l) => l.lot === s.lot && l.recalled).map((l) => ({ ...s, reason: l.recall_reason })))
  }, [org])
  // a customer may verify the box, or the maker recall the lot, while it is on this screen
  const look = useData(async () => result ? get<Answer>(`/api/pharmacy/box/${org}/${encodeURIComponent(result.serial)}`) : undefined, [org, result?.serial])
  const shown = result && { ...result, ...look.data }
  const journey = useData(async () => shown?.lot ? get<ChainEvent[]>(`/api/lots/${shown.lot.lot}/events`) : [], [shown?.lot?.lot])

  const check = (e: FormEvent) => {
    e.preventDefault()
    const wanted = serial.trim().toUpperCase()
    setResult(undefined)
    action.run(async () => setResult({ ...await post<Answer>('/api/pharmacy/check', { as: org, serial: wanted }), serial: wanted }),
      'Boîte consultée. Cette consultation ne l’utilise pas.')
  }
  return (
    <>
      <h1>Pharmacien</h1>
      <OrgPicker accounts={accounts} role="pharmacie" value={org} onChange={(o) => { setOrg(o); setResult(undefined) }} />
      {recalled.data?.map((r) => (
        <p key={r.lot} className="error" role="alert">
          Rappel : retirez de la vente vos {r.quantity} boîtes du lot {r.lot} ({r.product}). Motif : {r.reason}
        </p>
      ))}
      <Incoming org={org} accounts={accounts} />
      <h2>Contrôler une boîte</h2>
      {action.note}
      <form onSubmit={check} className="flex items-end gap-3">
        <label>Numéro de série<input value={serial} onChange={(e) => setSerial(e.target.value)} placeholder="L042-0017" required pattern="[A-Za-z0-9\-]{1,32}" /></label>
        <button className="btn btn-main" disabled={action.busy}>Contrôler</button>
      </form>
      {shown && (
        <div className="mt-3 border-y-2 border-ink py-3" data-testid="check-result">
          <p className="font-bold">{shown.serial}{shown.lot && ` : ${shown.lot.product}, lot ${shown.lot.lot}`}</p>
          <p className="flex flex-wrap gap-x-6">
            {shown.status === 'inconnu' && <Badge tone="stop">Inconnue du registre</Badge>}
            {shown.status === 'rappele' && <Badge tone="stop">Lot rappelé</Badge>}
            {shown.status === 'perime' && <Badge tone="warn">Périmée</Badge>}
            {shown.lot && (shown.lot_received ? <Badge tone="ok">Lot reçu par votre pharmacie</Badge> : <Badge tone="stop">Lot jamais reçu par votre pharmacie</Badge>)}
            {shown.lot && (shown.activated ? <Badge tone="warn">Déjà vérifiée par un client</Badge> : <Badge tone="ok">Pas encore utilisée</Badge>)}
          </p>
          {shown.lot && <><h2>Le parcours du lot</h2><Events events={journey.data ?? []} /></>}
        </div>
      )}
      <StockAndShip org={org} accounts={accounts} canShip={false} />
      <AlertList />
    </>
  )
}
