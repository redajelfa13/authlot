import { LotTable } from './LotTable.tsx'
import { AlertList } from './parts.tsx'

export function Regulator({ onSeal }: { onSeal: (lot: string) => void }) {
  return (
    <>
      <h1>Régulateur (simulé)</h1>
      <p className="text-ink-soft">Aucune autorité réelle ne participe. Cet écran lit le registre et peut déclencher un rappel.</p>
      <LotTable org="regulateur" onSeal={onSeal} canRecall={() => true} />
      <AlertList />
    </>
  )
}
