import { Distributor } from './Distributor.tsx'
import { Economy } from './Economy.tsx'
import { Explorer } from './Explorer.tsx'
import { Limits } from './Limits.tsx'
import { Maker } from './Maker.tsx'
import { Network } from './Network.tsx'
import { Pharmacist } from './Pharmacist.tsx'
import { Regulator } from './Regulator.tsx'

export const TABS = {
  fabricant: 'Fabricant', distributeur: 'Distributeur', pharmacien: 'Pharmacien', regulateur: 'Régulateur',
  reseau: 'Réseau', explorateur: 'Explorateur', economie: 'Économie', limites: 'Limites',
}
export type Tab = keyof typeof TABS

export function Staff({ tab, onTab, onSeal }: { tab: Tab; onTab: (t: Tab) => void; onSeal: (lot: string) => void }) {
  return (
    <div className="staff">
      <nav className="flex flex-wrap gap-x-5 gap-y-1 py-3" aria-label="Écrans">
        {Object.entries(TABS).map(([key, name]) => (
          <button key={key} onClick={() => onTab(key as Tab)} aria-current={key === tab ? 'page' : undefined}
            className={`cursor-pointer border-b-4 pb-1 font-semibold ${key === tab ? 'border-ink' : 'border-transparent text-ink-soft'}`}>
            {name}
          </button>
        ))}
      </nav>
      <p className="mb-3 text-sm text-ink-soft">Comptes de démonstration, sans mot de passe.</p>
      {tab === 'fabricant' && <Maker onSeal={onSeal} />}
      {tab === 'distributeur' && <Distributor />}
      {tab === 'pharmacien' && <Pharmacist />}
      {tab === 'regulateur' && <Regulator onSeal={onSeal} />}
      {tab === 'reseau' && <Network />}
      {tab === 'explorateur' && <Explorer />}
      {tab === 'economie' && <Economy />}
      {tab === 'limites' && <Limits />}
    </div>
  )
}
