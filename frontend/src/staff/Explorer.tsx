import { useState } from 'react'
import { type ChainEvent, type Lot, day, get } from '../api.ts'
import { useData } from '../useData.ts'
import { Loading } from './parts.tsx'

const NAMES: Record<string, string> = {
  LotRegistered: 'Lot enregistré', Shipped: 'Expédié', Accepted: 'Réceptionné', BoxActivated: 'Boîte vérifiée', LotRecalled: 'Lot rappelé',
}

function detail(e: ChainEvent) {
  const a = e.args
  switch (e.event) {
    case 'LotRegistered': return `${a.manufacturer}, ${a.quantity} boîtes, péremption ${day(new Date(Number(a.expiry) * 1000).toISOString().slice(0, 10))}`
    case 'Shipped': return `${a.from} vers ${a.to}, ${a.quantity} boîtes`
    case 'Accepted': return `${a.by}, ${a.quantity} boîtes`
    case 'BoxActivated': return String(a.serial)
    default: return `${a.by} : ${a.reason}`
  }
}

export function Events({ events }: { events: ChainEvent[] }) {
  return (
    <div className="overflow-x-auto">
      <table>
        <thead><tr><th>Date</th><th>Événement</th><th>Détail</th><th>Bloc</th><th>Transaction</th></tr></thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.tx + e.event}>
              <td className="whitespace-nowrap">{new Date(e.at * 1000).toLocaleString('fr-FR')}</td>
              <td className="font-bold whitespace-nowrap">{NAMES[e.event]}</td>
              <td>{detail(e)}</td><td>{e.block}</td>
              <td><code title={e.tx} className="text-sm">{e.tx.slice(0, 10)}…{e.tx.slice(-6)}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Explorer() {
  const lots = useData(() => get<Lot[]>('/api/lots'), [], 0)
  const [lot, setLot] = useState('L-042')
  const events = useData(() => get<ChainEvent[]>(`/api/lots/${lot}/events`), [lot])
  return (
    <>
      <h1>Explorateur</h1>
      <p className="text-ink-soft">Chaque action sur un lot est une transaction du registre.</p>
      <label className="mt-3 max-w-xs">Lot
        <select aria-label="Lot" value={lot} onChange={(e) => setLot(e.target.value)}>
          {lots.data?.map((l) => <option key={l.lot} value={l.lot}>{l.lot}, {l.product}</option>)}
        </select>
      </label>
      <h2>Événements du lot {lot}</h2>
      <Loading data={events.data} error={events.error} />
      {events.data?.length === 0 && <p className="empty">Aucun événement.</p>}
      {!!events.data?.length && <Events events={events.data} />}
    </>
  )
}
