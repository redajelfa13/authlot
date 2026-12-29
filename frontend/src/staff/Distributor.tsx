import { AlertList, Incoming, StockAndShip, nameOf, useAccounts } from './parts.tsx'

export function Distributor() {
  const accounts = useAccounts()
  return (
    <>
      <h1>Distributeur</h1>
      <p className="text-ink-soft">{nameOf(accounts, 'distributeur')}, Casablanca</p>
      <Incoming org="distributeur" accounts={accounts} />
      <StockAndShip org="distributeur" accounts={accounts} canShip />
      <AlertList />
    </>
  )
}
