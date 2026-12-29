import { type FormEvent, useState } from 'react'
import { type Lot, get } from '../api.ts'
import { Seal } from '../Seal.tsx'
import { useData } from '../useData.ts'

export function Home() {
  const [serial, setSerial] = useState('')
  const lot = useData(() => get<Lot>('/api/lots/L-042'), [], 0)
  const look = (e: FormEvent) => {
    e.preventDefault()
    if (serial.trim()) location.assign(`/b/${serial.trim().toUpperCase()}`)
  }
  return (
    <main className="home staff mx-auto grid min-h-screen max-w-5xl items-center gap-10 p-8 md:grid-cols-[1.4fr_1fr]">
      <div>
        <p className="text-lg font-extrabold">AuthLot</p>
        <h1 className="!text-5xl">Cette boîte est‑elle authentique ?</h1>
        <p className="mt-4 max-w-prose text-lg">
          Fabricants, distributeurs et pharmacies tiennent un registre commun, sur une chaîne de blocs qu’aucun d’eux ne contrôle seul.
          Chaque boîte porte un code QR visible et un code secret sous une zone à gratter.
        </p>
        <form onSubmit={look} className="mt-6 flex items-end gap-3">
          <label>Numéro de série de la boîte<input value={serial} onChange={(e) => setSerial(e.target.value)} placeholder="L042-0017" pattern="[A-Za-z0-9\-]{1,32}" required /></label>
          <button className="btn btn-main">Voir la boîte</button>
        </form>
        <p className="mt-6 flex flex-wrap gap-4">
          <a className="btn btn-main" href="/demo">Ouvrir la démonstration</a>
          <a className="btn" href="/fabricant">Espace professionnel</a>
          <a className="btn" href="/limites">Limites</a>
        </p>
        <p className="mt-6 text-sm text-ink-soft">Démonstration universitaire. Entreprises, marques et personnes inventées.</p>
      </div>
      {lot.data && <Seal hash={lot.data.seal} label="Sceau du lot L-042" className="seal-hero" />}
    </main>
  )
}
