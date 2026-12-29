import { get, post } from '../api.ts'
import { useData } from '../useData.ts'
import { Badge, Loading, useAction } from './parts.tsx'

type Node = { node: string; name: string; up: boolean; height: number | null }
type Block = { number: number; at: number; transactions: number; proposer: string; signers: string[] }
type State = { nodes: Node[]; blocks: Block[]; controls: boolean }

export function Network() {
  const { data, error, reload } = useData(() => get<State>('/api/network'), [], 2000)
  const action = useAction(reload)
  const up = data?.nodes.filter((n) => n.up).length
  const last = data?.blocks[0]
  const age = last ? Math.max(0, Math.round(Date.now() / 1000 - last.at)) : 0
  return (
    <>
      <h1>Réseau</h1>
      <p className="text-ink-soft">4 nœuds sur ce PC. Un bloc est validé quand 3 sur 4 le signent.</p>
      <Loading data={data} error={error} />
      {data && (
        <>
          <p className="mt-3 text-xl font-bold [&_.status]:whitespace-normal" data-testid="network-summary" role="status">
            {up! >= 3 && age < 30
              ? <Badge tone="ok">{up} nœuds sur 4 : le service continue</Badge>
              : <Badge tone="stop">{up} nœuds sur 4 : plus de nouveaux blocs</Badge>}
            <span className="ml-3 text-base font-normal text-ink-soft">
              {last ? `Dernier bloc : n° ${last.number}, il y a ${age} s` : 'Aucun bloc'}
            </span>
          </p>
          {action.note}
          <table>
            <thead><tr><th>Nœud</th><th>État</th><th>Hauteur</th><th /></tr></thead>
            <tbody>
              {data.nodes.map((n) => (
                <tr key={n.node}>
                  <td className="font-bold">{n.name}</td>
                  <td>{n.up ? <Badge tone="ok">En marche</Badge> : <Badge tone="stop">Arrêté</Badge>}</td>
                  <td>{n.height ?? '—'}</td>
                  <td className="text-right">
                    {data.controls && (n.up
                      ? <button className="btn" disabled={action.busy} aria-label={`Arrêter le nœud ${n.name}`}
                          onClick={() => action.run(() => post(`/api/network/${n.node}/stop`, {}), `Nœud ${n.name} arrêté. Attendez quelques secondes avant de vérifier une boîte.`)}>Arrêter</button>
                      : <button className="btn btn-main" disabled={action.busy} aria-label={`Redémarrer le nœud ${n.name}`}
                          onClick={() => action.run(() => post(`/api/network/${n.node}/start`, {}), `Nœud ${n.name} redémarré. Il rattrape les blocs.`)}>Redémarrer</button>)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <h2>Derniers blocs</h2>
          <table>
            <thead><tr><th>Bloc</th><th>Heure</th><th>Transactions</th><th>Proposé par</th><th>Signé par</th></tr></thead>
            <tbody>
              {data.blocks.map((b) => (
                <tr key={b.number}>
                  <td className="font-bold">{b.number}</td>
                  <td>{new Date(b.at * 1000).toLocaleTimeString('fr-FR')}</td>
                  <td>{b.transactions}</td><td>{b.proposer}</td>
                  <td>{b.signers.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-4 text-sm text-ink-soft">
            Avec 2 nœuds arrêtés, plus aucun bloc n’est validé. Cet écran refuse d’en arrêter un deuxième ; le blocage a été mesuré à part (chain/prove.sh).
          </p>
        </>
      )}
    </>
  )
}
