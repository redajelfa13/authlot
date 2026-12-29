import { type CSSProperties, type FormEvent, type ReactNode, useEffect, useState } from 'react'
import { type Account, type Answer, CITIES, type ChainEvent, type Status, day, get, verify } from '../api.ts'
import strings from '../i18n.json'
import { Seal } from '../Seal.tsx'
import './customer.css'

type Lang = 'fr' | 'ar'
type View = Status | 'loading' | 'empty'
type T = (key: string) => string

const TONE: Record<View, 'ok' | 'warn' | 'stop' | 'ink'> = {
  authentique: 'ok', deja_utilise: 'warn', code_faux: 'warn', bloque: 'warn', perime: 'warn',
  rappele: 'stop', inconnu: 'stop', non_distribue: 'stop',
  code_connu: 'ink', indisponible: 'ink', loading: 'ink', empty: 'ink',
}
const ICONS = {
  ok: <><circle cx="24" cy="24" r="20" /><path d="M14 25l7 7 14-16" /></>,
  copy: <><path d="M5 14h25v29H5z" /><path d="M16 14V5h27v29H30" /><path d="M17.5 22v9M17.5 35v4" /></>,
  stop: <><path d="M16 4h16l12 12v16L32 44H16L4 32V16z" /><path d="M24 13v15M24 32v5" /></>,
  warn: <><path d="M24 5l21 37H3z" /><path d="M24 18v12M24 33v5" /></>,
  qr: <><path d="M6 6h14v14H6zM28 6h14v14H28zM6 28h14v14H6z" /><path d="M28 28h6v6h-6zM36 36h6v6h-6z" /></>,
  wait: <><circle cx="24" cy="24" r="20" /><path d="M24 12v13l8 6" /></>,
}
const ICON: Record<View, keyof typeof ICONS> = {
  authentique: 'ok', deja_utilise: 'copy', code_faux: 'warn', bloque: 'wait', perime: 'warn', rappele: 'stop',
  inconnu: 'stop', non_distribue: 'stop', code_connu: 'qr', indisponible: 'wait', loading: 'wait', empty: 'qr',
}

const today = () => new Date().toLocaleDateString('fr-FR', { timeZone: 'UTC' })

function savedLang(): Lang {
  const asked = new URLSearchParams(location.search).get('lang')
  return (asked ?? localStorage.getItem('authlot-lang')) === 'ar' ? 'ar' : 'fr'
}

export function Customer({ serial }: { serial?: string }) {
  const [lang, setLang] = useState<Lang>(savedLang)
  const [answer, setAnswer] = useState<Answer>()
  const [view, setView] = useState<View>(serial ? 'loading' : 'empty')
  const [city, setCity] = useState(() => new URLSearchParams(location.search).get('ville') ?? '')
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [pasted, setPasted] = useState<string>()
  const [journey, setJourney] = useState<{ events: ChainEvent[]; accounts: Account[] }>()
  const t: T = (key) => (strings as Record<string, Record<Lang, string>>)[key]?.[lang] ?? key

  const show = (a: Answer) => { setAnswer(a); setView(a.status); window.scrollTo(0, 0) } // the verdict is at the top
  const look = () => {
    if (!serial) return
    setView('loading')
    get<Answer>(`/api/box/${serial}`).then(show, () => setView('indisponible'))
  }
  useEffect(look, [serial])

  const lotNumber = answer?.lot?.lot
  useEffect(() => {
    if (!lotNumber) return setJourney(undefined)
    Promise.all([get<ChainEvent[]>(`/api/lots/${lotNumber}/events`), get<Account[]>('/api/accounts')])
      .then(([events, accounts]) => setJourney({ events, accounts }), () => setJourney(undefined))
  }, [lotNumber, view])

  // the demo view hands over the code once it has been scratched on the box
  useEffect(() => {
    const receive = (e: MessageEvent) => {
      if (e.origin === location.origin && e.data?.type === 'scratched') setPasted(e.data.code)
    }
    window.addEventListener('message', receive)
    window.parent?.postMessage({ type: 'customer-ready' }, location.origin)
    return () => window.removeEventListener('message', receive)
  }, [])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!serial || !code.trim()) return
    setBusy(true)
    try {
      show(await verify(serial, code, city || null))
    } catch {
      setView('indisponible')
    }
    setBusy(false)
  }

  const toggle = () => {
    const next = lang === 'fr' ? 'ar' : 'fr'
    localStorage.setItem('authlot-lang', next)
    setLang(next)
  }

  const lot = view === 'loading' ? null : answer?.lot
  const title = t(`status.${view}`)
  const cityName = (name: string | null | undefined) => (name ? t(`city.${name}`) : t('nocity'))
  const canType = view === 'code_connu' || view === 'code_faux'

  return (
    <main className="customer" dir={lang === 'ar' ? 'rtl' : 'ltr'} lang={lang === 'ar' ? 'ar-MA' : 'fr'}
      data-status={view} style={{ '--c': `var(--color-${TONE[view]})` } as CSSProperties}>
      <div className={`block ${lot ? 'with-seal' : ''} ${view}`}>
        {view === 'deja_utilise' && (
          <div className="void" aria-hidden="true" dir="ltr">{'DÉJÀ UTILISÉ   '.repeat(40)}</div>
        )}
        <header>
          <span className="brand">AuthLot</span>
          <button type="button" className="lang" onClick={toggle} lang={lang === 'fr' ? 'ar' : 'fr'}>{t('switch')}</button>
        </header>
        <div aria-live="assertive">
          <svg className="icon" width="50" height="50" viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth="4" aria-hidden="true">
            {ICONS[ICON[view]]}
          </svg>
          <h1 className={title.length > 14 ? 'long' : undefined}>{title}</h1>
          {view !== 'loading' && <p className="msg">{t(`msg.${view}`)}</p>}
        </div>
        {view === 'rappele' && <div className="stripes" />}
      </div>

      {lot && (
        <div className={`foil ${view === 'authentique' ? 'closing' : ''}`}>
          <Seal hash={lot.seal} label={`${t('seal')} ${lot.lot}`} />
          {view === 'authentique' && (
            <svg className="seal-ring" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="48" /></svg>
          )}
        </div>
      )}

      <div className="label">
        {lot && <p className="product"><bdi>{lot.product}</bdi></p>}
        {!lot && serial && view !== 'loading' && <p>{t('serial.label')} : <bdi>{serial}</bdi></p>}

        {view === 'deja_utilise' && answer?.first_activation && (
          <div className="why">
            <p>{t('first')} : <bdi>{answer.first_activation.date}</bdi>, {cityName(answer.first_activation.city)}</p>
            <p>{t('this')} : <bdi>{today()}</bdi>, {cityName(city)}</p>
            <p className="verdict">{t('copy')}</p>
          </div>
        )}
        {view === 'rappele' && lot?.recall_reason && (
          <div className="why"><p>{t('reason')} : <bdi>{lot.recall_reason}</bdi></p></div>
        )}
        {view === 'code_faux' && (
          <div className="why"><p>{t('attempts')} : {answer?.attempts_left}</p></div>
        )}

        {canType && (
          <form onSubmit={submit}>
            <label htmlFor="code">{t('code.label')}</label>
            <input id="code" value={code} onChange={(e) => setCode(e.target.value)} maxLength={20} autoComplete="off"
              autoCapitalize="characters" spellCheck={false} dir="ltr" aria-describedby="code-help" />
            <p id="code-help" className="help">{t('code.help')}</p>
            {pasted && <button type="button" className="secondary" onClick={() => setCode(pasted)}>{t('code.paste')}</button>}
            <label htmlFor="city">{t('city.label')}</label>
            <select id="city" value={city} onChange={(e) => setCity(e.target.value)}>
              <option value="">{t('city.none')}</option>
              {CITIES.map((c) => <option key={c} value={c}>{t(`city.${c}`)}</option>)}
            </select>
            <button type="submit" className="primary" disabled={busy || !code.trim()}>
              {busy ? t('status.loading') : t('code.submit')}
            </button>
            <p className="sr-only" role="status">{busy && t('status.loading')}</p>
          </form>
        )}
        {view === 'indisponible' && <button type="button" className="primary" onClick={look}>{t('code.retry')}</button>}
        {view === 'empty' && <SerialForm t={t} />}

        {lot && serial && (
          <>
            <dl>
              <Fact name={t('maker')}>{lot.maker}</Fact>
              <Fact name={t('lot')}>{lot.lot}</Fact>
              <Fact name={t('box')}>{serial}</Fact>
              <Fact name={t('expiry')}>{day(lot.expiry)}</Fact>
            </dl>
            <div className="tear" />
            {journey && <Journey {...journey} t={t} cityName={cityName} />}
            <p className="demo">{t('demo')}</p>
          </>
        )}
      </div>
    </main>
  )
}

function Fact({ name, children }: { name: string; children: ReactNode }) {
  return <div><dt>{name}</dt><dd><bdi>{children}</bdi></dd></div>
}

function SerialForm({ t }: { t: T }) {
  const [value, setValue] = useState('')
  return (
    <form onSubmit={(e) => { e.preventDefault(); if (value.trim()) location.assign(`/b/${value.trim().toUpperCase()}`) }}>
      <label htmlFor="serial">{t('serial.label')}</label>
      <input id="serial" value={value} onChange={(e) => setValue(e.target.value)} dir="ltr" placeholder="L042-0017" />
      <button type="submit" className="primary">{t('serial.submit')}</button>
    </form>
  )
}

function Journey({ events, accounts, t, cityName }: {
  events: ChainEvent[]; accounts: Account[]; t: T; cityName: (c: string | null | undefined) => string
}) {
  const comma = t('switch') === 'Français' ? '، ' : ', '
  const org = (name: string | number) => accounts.find((a) => a.name === name)
  const steps = events.flatMap((e) => {
    const who = String(e.args.manufacturer ?? e.args.by ?? '')
    const kind = e.event === 'LotRegistered' ? 'made' : e.event === 'Accepted' ? org(who)?.role
      : e.event === 'LotRecalled' ? 'recall' : null
    return kind ? [{ kind, who, quantity: e.args.quantity, key: `${e.tx}-${e.event}` }] : []
  })
  return (
    <>
      <h2>{t('journey')}</h2>
      <ol>
        {steps.map((s) => (
          <li key={s.key}>
            {t(`journey.${s.kind}`)}
            <small>
              <bdi>{s.who}</bdi>{org(s.who) && <>{comma}{cityName(org(s.who)!.city)}</>}
              {s.quantity !== undefined && <>{comma}<bdi>{s.quantity}</bdi> {t('boxes')}</>}
            </small>
          </li>
        ))}
      </ol>
    </>
  )
}
