import { useCallback, useEffect, useRef, useState } from "react"

type State<T> = { data: T | null; error: string | null }

/** Loads data on mount and whenever `load` changes. Late responses are dropped. */
export function useResource<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [state, setState] = useState<State<T>>({ data: null, error: null })
  const pending = useRef<AbortController | null>(null)

  const reload = useCallback(async () => {
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    try {
      const data = await load(controller.signal)
      if (controller.signal.aborted) return false
      setState({ data, error: null })
      return true
    } catch (error) {
      if (controller.signal.aborted) return false
      const message = error instanceof Error ? error.message : String(error)
      setState((previous) => ({ ...previous, error: message }))
      return false
    }
  }, [load])

  useEffect(() => {
    void reload()
    return () => pending.current?.abort()
  }, [reload])

  const setData = useCallback((data: T) => setState({ data, error: null }), [])

  return { ...state, reload, setData }
}
