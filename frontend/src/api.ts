export type Lot = {
  lot: string; product: string; maker: string; quantity: number; expiry: string
  recalled: boolean; activated: number; seal: string; recall_reason: string | null
}
export type Status =
  | 'code_connu' | 'authentique' | 'deja_utilise' | 'code_faux' | 'bloque' | 'inconnu'
  | 'rappele' | 'perime' | 'non_distribue' | 'indisponible'
export type Answer = {
  status: Status; title: string; message: string; lot: Lot | null
  attempts_left?: number; first_activation?: { date: string; city: string | null }
  lot_received?: boolean; activated?: boolean
}
export type Account = { org: string; name: string; city: string; role: string }
export type ChainEvent = { event: string; block: number; at: number; tx: string; args: Record<string, string | number> }
export type Shipment = { id: number; lot: string; from: string; to: string; quantity: number; accepted: boolean }
export type Stock = { lot: string; product: string; quantity: number }
export type Alert = { rule: string; serial: string; at: number; explanation: string }
export type Integrity = {
  ok: boolean; db_hash: string; chain_hash: string
  differences: { field: string; db: string | number; chain: string | number }[]
}
export type DemoBox = { kind: 'authentique' | 'copie' | 'non_distribue' | 'autre'; serial: string; code: string; city: string }

// Browsers drop requests in flight when Docker adds or removes a node's network interface.
// Only requests that are safe to repeat are tried again.
const REPEATABLE = /^\/api\/(demo\/(reset|tamper)|network\/\w+\/(stop|start)|box\/[^/]+\/verify|pharmacy\/check)$/

async function request(path: string, body?: unknown): Promise<Response> {
  const tries = body === undefined || REPEATABLE.test(path) ? 4 : 1
  for (let attempt = 1; ; attempt++) {
    try {
      return await fetch(path, body === undefined ? undefined : {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      })
    } catch {
      if (attempt >= tries) throw new Error('Le serveur AuthLot ne répond pas.')
      await new Promise((done) => setTimeout(done, 1000))
    }
  }
}

async function fail(response: Response): Promise<never> {
  const detail = await response.json().then((b) => b.detail, () => null)
  throw new Error(typeof detail === 'string' ? detail : `Erreur ${response.status}.`)
}

export async function get<T>(path: string): Promise<T> {
  const response = await request(path)
  return response.ok ? response.json() : fail(response)
}

export async function post<T = object>(path: string, body: unknown): Promise<T> {
  const response = await request(path, body)
  return response.ok ? response.json() : fail(response)
}

/** A verification has a result to show even when it is refused (429) or cannot be recorded (503). */
export async function verify(serial: string, code: string, city: string | null): Promise<Answer> {
  const response = await request(`/api/box/${serial}/verify`, { code, city, request_id: crypto.randomUUID() })
  return [200, 429, 503].includes(response.status) ? response.json() : fail(response)
}

export async function labelsPdf(body: unknown): Promise<Blob> {
  const response = await request('/api/lots', body)
  return response.ok ? response.blob() : fail(response)
}

export const day = (iso: string) => iso.split('-').reverse().join('/')
export const CITIES = ['Casablanca', 'Rabat', 'Fès', 'Meknès', 'Marrakech', 'Agadir', 'Tanger', 'Oujda']
