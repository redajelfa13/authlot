import { StrictMode, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Customer } from './customer/Customer.tsx'
import { Demo } from './pages/Demo.tsx'
import { Home } from './pages/Home.tsx'
import { SealScreen } from './pages/SealScreen.tsx'
import { Staff, TABS, type Tab } from './staff/Staff.tsx'
import './styles.css'
import './app.css'

// shortcut: a handful of screens read from the address bar; add a router if they start nesting
function App() {
  const [path, setPath] = useState(location.pathname)
  const [sealOf, setSealOf] = useState<string>()
  const [, first, second] = path.split('/')
  if (first === 'b') return <Customer serial={second?.toUpperCase()} />
  if (first === 'client') return <Customer />
  if (first === 'demo') return <Demo />
  if (first in TABS) {
    return (
      <main className="mx-auto max-w-6xl px-6 pb-10">
        <a href="/" className="mt-3 inline-block font-extrabold">AuthLot</a>
        {sealOf ? <SealScreen lot={sealOf} onClose={() => setSealOf(undefined)} />
          : <Staff tab={first as Tab} onSeal={setSealOf}
              onTab={(t) => { history.pushState(null, '', `/${t}`); setPath(`/${t}`) }} />}
      </main>
    )
  }
  return <Home />
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
