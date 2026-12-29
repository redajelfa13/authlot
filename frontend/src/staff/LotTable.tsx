import { type Integrity, type Lot, day, get } from '../api.ts'
import { Seal } from '../Seal.tsx'
import { useData } from '../useData.ts'
import { Badge, Loading, Recall, lotStatus } from './parts.tsx'

type Row = Lot & { integrity: Integrity }

export function LotTable({ org, canRecall, onSeal }: { org: string; canRecall: (lot: Lot) => boolean; onSeal: (lot: string) => void }) {
  const { data, error, reload } = useData(async () => {
    const lots = await get<Lot[]>('/api/lots')
    return Promise.all(lots.map(async (lot): Promise<Row> =>
      ({ ...lot, integrity: await get<Integrity>(`/api/lots/${lot.lot}/integrity`) })))
  }, [])
  const altered = data?.filter((l) => !l.integrity.ok)
  return (
    <section>
      <h2>Lots</h2>
      <Loading data={data} error={error} />
      {altered?.map((l) => (
        <p key={l.lot} className="error flex items-center justify-between gap-3" role="alert">
          La base de données du lot {l.lot} ne correspond plus au registre.
          <button className="btn" onClick={() => onSeal(l.lot)}>Voir ce qui a changé</button>
        </p>
      ))}
      {data?.length === 0 && <p className="empty">Aucun lot enregistré.</p>}
      {!!data?.length && (
        <div className="overflow-x-auto">
          <table>
            <thead><tr><th>Sceau</th><th>Lot</th><th>Produit</th><th>Boîtes</th><th>Péremption</th><th>Vérifiées</th><th>État</th><th>Base</th><th /></tr></thead>
            <tbody>
              {data.map((l) => (
                <tr key={l.lot}>
                  <td><Seal hash={l.seal} label={`Sceau du lot ${l.lot}`} className="seal-small" /></td>
                  <td className="font-bold whitespace-nowrap">{l.lot}</td>
                  <td>{l.product}<span className="block text-sm text-ink-soft">{l.maker}</span></td>
                  <td>{l.quantity}</td><td>{day(l.expiry)}</td><td>{l.activated}</td>
                  <td>{lotStatus(l)}</td>
                  <td>{l.integrity.ok ? <Badge tone="ok">Conforme</Badge> : <Badge tone="stop">Modifiée</Badge>}</td>
                  <td>{canRecall(l) ? <Recall org={org} lot={l} done={reload} /> : l.recall_reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
