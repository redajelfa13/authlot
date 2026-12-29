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
  const journey = useData(async () => result?.lot ? get<ChainEvent[]>(`/api/lots/${result.lot.lot}/events`) : [], [result?.lot?.lot])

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
      {result && (
        <div className="mt-3 border-y-2 border-ink py-3" data-testid="check-result">
          <p className="font-bold">{result.serial}{result.lot && ` : ${result.lot.product}, lot ${result.lot.lot}`}</p>
          <p className="flex flex-wrap gap-x-6">
            {result.status === 'inconnu' && <Badge tone="stop">Inconnue du registre</Badge>}
            {result.status === 'rappele' && <Badge tone="stop">Lot rappelé</Badge>}
            {result.status === 'perime' && <Badge tone="warn">Périmée</Badge>}
            {result.lot && (result.lot_received ? <Badge tone="ok">Lot reçu par votre pharmacie</Badge> : <Badge tone="stop">Lot jamais reçu par votre pharmacie</Badge>)}
            {result.lot && (result.activated ? <Badge tone="warn">Déjà vérifiée par un client</Badge> : <Badge tone="ok">Pas encore utilisée</Badge>)}
          </p>
          {result.lot && <><h2>Le parcours du lot</h2><Events events={journey.data ?? []} /></>}
        </div>
      )}
      <StockAndShip org={org} accounts={accounts} canShip={false} />
      <AlertList />
    </>
  )
}
