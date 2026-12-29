import { type FormEvent, type ReactNode, useState } from 'react'
import { type Account, type Alert, type Lot, type Shipment, type Stock, day, get, post } from '../api.ts'
import { useData } from '../useData.ts'

const PATHS = {
  ok: <path d="M3 8.5l3 3 7-7" />,
  warn: <><path d="M8 2l6.5 12h-13z" /><path d="M8 6v4M8 11.5v1" /></>,
  stop: <><path d="M5 1.5h6L14.5 5v6L11 14.5H5L1.5 11V5z" /><path d="M8 4.5v4.5M8 10.5v1.5" /></>,
}

export function Badge({ tone, children }: { tone: 'ok' | 'warn' | 'stop'; children: ReactNode }) {
  return (
    <span className={`status status-${tone}`}>
      <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">{PATHS[tone]}</svg>
      {children}
    </span>
  )
}

export function lotStatus(lot: Lot) {
  if (lot.recalled) return <Badge tone="stop">Rappelé</Badge>
  if (lot.expiry < new Date().toISOString().slice(0, 10)) return <Badge tone="warn">Périmé</Badge>
  return <Badge tone="ok">En circulation</Badge>
}

export function Loading({ error, data }: { error?: string; data: unknown }) {
  if (error) return <p className="error" role="alert">{error}</p>
  return data === undefined ? <p className="empty">Chargement…</p> : null
}

/** Runs an action and says what happened, or why it was refused. */
export function useAction(done?: () => void) {
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ ok: boolean; text: string }>()
  const run = async (action: () => Promise<unknown>, success: string) => {
    setBusy(true)
    setMessage(undefined)
    try {
      await action()
      setMessage({ ok: true, text: success })
      done?.()
    } catch (e) {
      setMessage({ ok: false, text: (e as Error).message })
    }
    setBusy(false)
  }
  const note = message && <p className={message.ok ? 'notice' : 'error'} role="status">{message.text}</p>
  return { busy, run, note }
}

export const useAccounts = () => useData(() => get<Account[]>('/api/accounts'), [], 0).data ?? []
export const nameOf = (accounts: Account[], org: string) => accounts.find((a) => a.org === org)?.name ?? org

export function OrgPicker({ accounts, role, value, onChange }: {
  accounts: Account[]; role: string; value: string; onChange: (org: string) => void
}) {
  return (
    <label>
      Organisation (démo)
      <select aria-label="Organisation (démo)" value={value} onChange={(e) => onChange(e.target.value)}>
        {accounts.filter((a) => a.role === role).map((a) => <option key={a.org} value={a.org}>{a.name}, {a.city}</option>)}
      </select>
    </label>
  )
}

export function AlertList() {
  const { data, error } = useData(() => get<Alert[]>('/api/alerts'), [])
  return (
    <section>
      <h2>Alertes</h2>
      <Loading data={data} error={error} />
      {data?.length === 0 && <p className="empty">Aucune alerte pour le moment.</p>}
      <ul>
        {data?.map((a) => (
          <li key={a.rule + a.serial} className="border-b border-silver py-2">
            <Badge tone="warn">{a.serial}</Badge> <span>{a.explanation}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

export function Incoming({ org, accounts }: { org: string; accounts: Account[] }) {
  const { data, error, reload } = useData(() => get<Shipment[]>('/api/shipments'), [org])
  const action = useAction(reload)
  const waiting = data?.filter((s) => s.to === org && !s.accepted)
  return (
    <section>
      <h2>Livraisons à réceptionner</h2>
      <Loading data={data} error={error} />
      {action.note}
      {waiting?.length === 0 && <p className="empty">Aucune livraison en attente.</p>}
      {!!waiting?.length && (
        <table>
          <thead><tr><th>Lot</th><th>Envoyé par</th><th>Quantité annoncée</th><th /></tr></thead>
          <tbody>
            {waiting.map((s) => (
              <tr key={s.id}>
                <td>{s.lot}</td><td>{nameOf(accounts, s.from)}</td><td>{s.quantity} boîtes</td>
                <td>
                  <button className="btn btn-main" disabled={action.busy}
                    onClick={() => action.run(() => post(`/api/shipments/${s.id}/accept`, { as: org }), `${s.quantity} boîtes du lot ${s.lot} réceptionnées.`)}>
                    Réceptionner {s.quantity} boîtes
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export function StockAndShip({ org, accounts, canShip }: { org: string; accounts: Account[]; canShip: boolean }) {
  const { data, error, reload } = useData(() => get<Stock[]>(`/api/stock/${org}`), [org])
  const action = useAction(reload)
  const [form, setForm] = useState({ lot: '', to: '', quantity: '' })
  const lot = form.lot || data?.[0]?.lot || ''
  const receivers = accounts.filter((a) => (a.role === 'distributeur' || a.role === 'pharmacie') && a.org !== org)
  const to = form.to || receivers[0]?.org || ''
  const send = (e: FormEvent) => {
    e.preventDefault()
    action.run(() => post('/api/shipments', { as: org, lot, to, quantity: Number(form.quantity) }),
      `${form.quantity} boîtes du lot ${lot} envoyées à ${nameOf(accounts, to)}. À réceptionner par le destinataire.`)
  }
  return (
    <section>
      <h2>Stock</h2>
      <Loading data={data} error={error} />
      {data?.length === 0 && <p className="empty">Aucune boîte en stock.</p>}
      {!!data?.length && (
        <table>
          <thead><tr><th>Lot</th><th>Produit</th><th>Quantité détenue</th></tr></thead>
          <tbody>{data.map((s) => <tr key={s.lot}><td>{s.lot}</td><td>{s.product}</td><td>{s.quantity} boîtes</td></tr>)}</tbody>
        </table>
      )}
      {canShip && !!data?.length && (
        <>
          <h2>Expédier</h2>
          {action.note}
          <form onSubmit={send} className="flex flex-wrap items-end gap-3">
            <label>Lot
              <select aria-label="Lot" value={lot} onChange={(e) => setForm({ ...form, lot: e.target.value })}>
                {data.map((s) => <option key={s.lot}>{s.lot}</option>)}
              </select>
            </label>
            <label>Destinataire
              <select aria-label="Destinataire" value={to} onChange={(e) => setForm({ ...form, to: e.target.value })}>
                {receivers.map((a) => <option key={a.org} value={a.org}>{a.name}, {a.city}</option>)}
              </select>
            </label>
            <label>Quantité
              <input type="number" min="1" required className="w-28" value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })} />
            </label>
            <button className="btn btn-main" disabled={action.busy}>Expédier</button>
          </form>
        </>
      )}
    </section>
  )
}

/** A recall is permanent on the register, so it takes a reason and a second click. */
export function Recall({ org, lot, done }: { org: string; lot: Lot; done: () => void }) {
  const [open, setOpen] = useState(false)
  const [reason, setReason] = useState('')
  const action = useAction(done)
  if (lot.recalled) return <span className="text-sm text-ink-soft">{lot.recall_reason}</span>
  if (!open) return <button className="btn" onClick={() => setOpen(true)}>Rappeler</button>
  return (
    <form className="flex flex-col gap-1" onSubmit={(e) => {
      e.preventDefault()
      action.run(() => post(`/api/lots/${lot.lot}/recall`, { as: org, reason }), `Lot ${lot.lot} rappelé.`)
    }}>
      <input aria-label={`Motif du rappel du lot ${lot.lot}`} placeholder="Motif du rappel" required maxLength={200}
        value={reason} onChange={(e) => setReason(e.target.value)} />
      <span className="flex gap-2">
        <button className="btn btn-main" disabled={action.busy}>Confirmer le rappel (définitif)</button>
        <button type="button" className="btn" onClick={() => setOpen(false)}>Annuler</button>
      </span>
      {action.note}
    </form>
  )
}

export const expiryCell = (lot: Lot) => day(lot.expiry)
