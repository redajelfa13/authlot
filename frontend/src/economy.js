// The business page's calculations. Every default below is a team hypothesis (brief, section 8).
export const DEFAULTS = {
  packs: [
    { name: 'Pilote', price: 490, boxes: 5000, mix: 50 },
    { name: 'Croissance', price: 1490, boxes: 25000, mix: 35 },
    { name: 'Industriel', price: 3900, boxes: 100000, mix: 15 },
  ],
  variable: 150, // MAD per customer per month
  fixed: { Hébergement: 4000, 'Vente et support': 12000, Maintenance: 5000, 'Juridique et comptabilité': 3000 },
  ramp: [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24], // customers in each month
  cash: 0, // MAD at the start
}

export const total = (fixed) => Object.values(fixed).reduce((sum, v) => sum + v, 0)

/** Average revenue per customer per month. The mix is in percent. */
export const arpu = (packs) => packs.reduce((sum, p) => sum + p.price * p.mix, 0) / 100

/** Customers needed to pay the fixed costs, or null when a customer brings in no margin. */
export function breakEven({ packs, variable, fixed }) {
  const margin = arpu(packs) - variable
  return margin > 0 ? Math.ceil(total(fixed) / margin) : null
}

export function projection({ packs, variable, fixed, ramp, cash }) {
  let balance = cash
  const months = ramp.map((customers, i) => {
    const revenue = customers * arpu(packs)
    const costs = total(fixed) + customers * variable
    balance += revenue - costs
    return { month: i + 1, customers, revenue, costs, flow: revenue - costs, balance }
  })
  const lowest = Math.min(cash, ...months.map((m) => m.balance))
  return { months, lowest, lowestMonth: months.find((m) => m.balance === lowest)?.month ?? 0, need: Math.max(0, -lowest) }
}
