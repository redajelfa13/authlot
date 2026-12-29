import { type Integrity, day, get } from '../api.ts'
import { Seal } from '../Seal.tsx'
import { Loading } from '../staff/parts.tsx'
import { useData } from '../useData.ts'
import './seal-screen.css'

const FIELDS: Record<string, string> = {
  expiry: 'la date de péremption', quantity: 'la quantité', product_ref: 'la référence du produit',
  docs_hash: 'les documents du lot', boxes: 'la liste des boîtes', product_name: 'le nom du produit', maker: 'le fabricant',
}

/** The seal of what the register recorded beside the seal of what the database now says. */
export function SealScreen({ lot, onClose }: { lot: string; onClose: () => void }) {
  const { data, error } = useData(() => get<Integrity>(`/api/lots/${lot}/integrity`), [lot])
  if (!data) return <Loading data={data} error={error} />
  const value = (field: string, v: string | number) =>
    field === 'expiry' ? day(String(v)) : field === 'boxes' || field === 'docs_hash' ? `${String(v).slice(0, 10)}…` : String(v)
  return (
    <section className={`sealscreen ${data.ok ? 'intact' : ''}`}>
      <h1>{data.ok ? 'Le sceau correspond au registre' : 'Le sceau ne correspond plus au registre'}</h1>
      <figure>
        <figcaption>Registre</figcaption>
        <Seal hash={data.chain_hash} label="Sceau enregistré" />
        {data.differences.map((d) => <p key={d.field}>{value(d.field, d.chain)}</p>)}
      </figure>
      <figure className="database">
        <figcaption>{data.ok ? 'Base de données' : 'Base modifiée'}</figcaption>
        <Seal hash={data.db_hash} label="Sceau de la base de données" />
        {data.differences.map((d) => <p key={d.field}><b>{value(d.field, d.db)}</b></p>)}
      </figure>
      <p className="verdict">
        {data.ok ? `Lot ${lot} : aucun champ modifié.`
          : data.differences.length === 1 ? `Un seul champ a été modifié : ${FIELDS[data.differences[0].field]}.`
          : `Champs modifiés : ${data.differences.map((d) => FIELDS[d.field]).join(', ')}.`}
      </p>
      <button className="close" onClick={onClose}>Revenir à l’écran</button>
    </section>
  )
}
