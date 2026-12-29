import { type FormEvent, useState } from 'react'
import { labelsPdf } from '../api.ts'
import { LotTable } from './LotTable.tsx'
import { AlertList, OrgPicker, StockAndShip, nameOf, useAccounts, useAction } from './parts.tsx'

const EMPTY = { lot: '', product_name: '', product_ref: '', quantity: '', expiry: '' }

export function Maker({ onSeal }: { onSeal: (lot: string) => void }) {
  const accounts = useAccounts()
  const [org, setOrg] = useState('fabricant')
  const [form, setForm] = useState(EMPTY)
  const [pdf, setPdf] = useState<{ url: string; lot: string }>()
  const action = useAction()
  const field = (name: keyof typeof EMPTY) => ({
    name, required: true, value: form[name],
    onChange: (e: { target: { value: string } }) => setForm({ ...form, [name]: e.target.value }),
  })
  const create = (e: FormEvent) => {
    e.preventDefault()
    const lot = form.lot.toUpperCase()
    action.run(async () => {
      const blob = await labelsPdf({ as: org, ...form, lot, product_ref: form.product_ref.toUpperCase(), quantity: Number(form.quantity) })
      setPdf({ url: URL.createObjectURL(blob), lot })
      setForm(EMPTY)
    }, `Lot ${lot} enregistré sur le registre. Imprimez les étiquettes maintenant : les codes secrets ne seront plus redonnés.`)
  }
  return (
    <>
      <h1>Fabricant</h1>
      <OrgPicker accounts={accounts} role="fabricant" value={org} onChange={setOrg} />
      <LotTable org={org} onSeal={onSeal} canRecall={(l) => l.maker === nameOf(accounts, org)} />
      <h2>Créer un lot</h2>
      {action.note}
      {pdf && <p><a className="btn btn-main inline-block" href={pdf.url} download={`${pdf.lot}.pdf`}>Télécharger les étiquettes du lot {pdf.lot}</a></p>}
      <form onSubmit={create} className="mt-2 flex flex-wrap items-end gap-3">
        <label>Numéro de lot<input {...field('lot')} placeholder="L-100" pattern="[A-Za-z0-9\-]{1,20}" className="w-28" /></label>
        <label>Produit<input {...field('product_name')} placeholder="Solvéane Lait après-soleil" maxLength={60} className="w-64" /></label>
        <label>Référence<input {...field('product_ref')} placeholder="AFTERSUN" pattern="[A-Za-z0-9\-]{1,31}" className="w-32" /></label>
        <label>Boîtes<input {...field('quantity')} type="number" min="1" max="1000" className="w-24" /></label>
        <label>Péremption<input {...field('expiry')} type="date" /></label>
        <button className="btn btn-main" disabled={action.busy}>{action.busy ? 'Enregistrement…' : 'Enregistrer le lot'}</button>
      </form>
      <StockAndShip org={org} accounts={accounts} canShip />
      <AlertList />
    </>
  )
}
