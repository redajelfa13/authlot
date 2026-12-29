import { useState } from 'react'
import { type Assumptions, DEFAULTS, arpu, breakEven, projection, total } from '../economy.js'

const mad = (n: number) => `${n.toLocaleString('fr-FR', { maximumFractionDigits: 2 })} MAD`

function Value({ label, value, onChange }: { label: string; value: number; onChange: (n: number) => void }) {
  return <input type="number" min="0" className="w-28" aria-label={label} value={value} onChange={(e) => onChange(Number(e.target.value))} />
}

export function Economy() {
  const [a, setA] = useState<Assumptions>(DEFAULTS)
  const [label, setLabel] = useState('')
  const set = (change: Partial<Assumptions>) => setA({ ...a, ...change })
  const pack = (i: number, change: object) => set({ packs: a.packs.map((p, j) => (j === i ? { ...p, ...change } : p)) })
  const mix = a.packs.reduce((sum, p) => sum + p.mix, 0)
  const needed = breakEven(a)
  const p = projection(a)
  const scale = Math.max(1, ...p.months.map((m) => Math.abs(m.balance)))
  return (
    <>
      <h1>Économie</h1>
      <p className="notice">Toutes les valeurs de cette page sont une hypothèse de l’équipe. Aucune n’a été vérifiée sur le marché.</p>

      <dl className="my-4 grid grid-cols-[repeat(auto-fit,minmax(200px,1fr))] border-y-2 border-ink">
        {[
          ['Seuil de rentabilité', needed === null ? 'Jamais : un client coûte plus qu’il ne paie' : `${needed} clients`, 'break-even'],
          ['Revenu moyen par client', `${mad(arpu(a.packs))} / mois`, 'arpu'],
          ['Besoin de financement', mad(p.need), 'need'],
        ].map(([term, value, id]) => (
          <div key={id} className="py-3 pr-4">
            <dt className="text-sm font-semibold text-ink-soft">{term}</dt>
            <dd className="text-2xl font-extrabold" data-testid={id}>{value}</dd>
          </div>
        ))}
      </dl>

      <h2>Offres aux fabricants (hypothèse de l’équipe)</h2>
      <table>
        <thead><tr><th>Offre</th><th>Prix par mois (MAD)</th><th>Boîtes par mois</th><th>Part des clients (%)</th><th>Étiquettes, à la charge du fabricant</th></tr></thead>
        <tbody>
          {a.packs.map((x, i) => (
            <tr key={x.name}>
              <td className="font-bold">{x.name}</td>
              <td><Value label={`Prix ${x.name}`} value={x.price} onChange={(price) => pack(i, { price })} /></td>
              <td><Value label={`Boîtes ${x.name}`} value={x.boxes} onChange={(boxes) => pack(i, { boxes })} /></td>
              <td><Value label={`Part ${x.name}`} value={x.mix} onChange={(m) => pack(i, { mix: m })} /></td>
              <td>{label === '' ? 'Prix unitaire à renseigner' : `${mad(Number(label) * x.boxes)} / mois`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {mix !== 100 && <p className="error" role="alert">Les parts totalisent {mix} % au lieu de 100 %. Les résultats sont faux tant que ce n’est pas corrigé.</p>}

      <h2>Coûts (hypothèse de l’équipe)</h2>
      <div className="flex flex-wrap gap-3">
        <label>Coût variable par client (MAD)<Value label="Coût variable par client" value={a.variable} onChange={(variable) => set({ variable })} /></label>
        {Object.entries(a.fixed).map(([name, v]) => (
          <label key={name}>{name} (MAD)<Value label={name} value={v} onChange={(n) => set({ fixed: { ...a.fixed, [name]: n } })} /></label>
        ))}
        <label>Prix d’une étiquette imprimée (MAD)
          <input type="number" min="0" step="0.01" className="w-28" aria-label="Prix d’une étiquette" value={label} onChange={(e) => setLabel(e.target.value)} />
        </label>
        <label>Trésorerie au départ (MAD)<Value label="Trésorerie au départ" value={a.cash} onChange={(cash) => set({ cash })} /></label>
      </div>
      <p className="mt-2">Coûts fixes : <b>{mad(total(a.fixed))}</b> par mois.</p>

      <h2>Trésorerie sur 12 mois (hypothèse de l’équipe)</h2>
      <p className="text-ink-soft">
        {p.need > 0 ? `Point le plus bas : ${mad(p.lowest)}, au mois ${p.lowestMonth}.` : 'La trésorerie ne passe jamais sous zéro.'}
      </p>
      <table>
        <thead><tr><th>Mois</th><th>Clients</th><th>Revenus</th><th>Coûts</th><th>Solde du mois</th><th>Trésorerie cumulée</th><th className="w-1/4" aria-hidden="true" /></tr></thead>
        <tbody>
          {p.months.map((m, i) => (
            <tr key={m.month} className={m.month === p.lowestMonth ? 'font-bold' : undefined}>
              <td>{m.month}</td>
              <td><Value label={`Clients au mois ${m.month}`} value={m.customers} onChange={(n) => set({ ramp: a.ramp.map((r, j) => (j === i ? n : r)) })} /></td>
              <td>{mad(m.revenue)}</td><td>{mad(m.costs)}</td><td>{mad(m.flow)}</td><td>{mad(m.balance)}</td>
              <td aria-hidden="true">
                <div className={`h-3 ${m.balance < 0 ? 'bg-stop' : 'bg-ink'}`} style={{ width: `${(Math.abs(m.balance) / scale) * 100}%` }} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
