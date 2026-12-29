import { useCallback, useEffect, useState } from 'react'

/** Loads, then refreshes every few seconds so one screen shows what happened on another. */
export function useData<T>(load: () => Promise<T>, deps: unknown[], every = 3000) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState<string>()
  const [tick, setTick] = useState(0)
  const reload = useCallback(() => setTick((n) => n + 1), [])

  useEffect(() => setData(undefined), deps)
  useEffect(() => {
    let live = true
    let timer: number | undefined
    const run = async () => {
      try {
        const value = await load()
        if (live) { setData(value); setError(undefined) }
      } catch (e) {
        if (live) setError((e as Error).message)
      }
      if (live && every) timer = window.setTimeout(run, every)
    }
    run()
    return () => { live = false; window.clearTimeout(timer) }
  }, [...deps, tick])

  return { data, error, reload }
}
