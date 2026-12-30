import { useCallback, useState } from "react"

function read(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null // storage can be blocked by the browser
  }
}

/** A string kept in this browser. */
export function useStored(key: string, initial: string) {
  const [value, setValue] = useState(() => read(key) ?? initial)
  const store = useCallback(
    (next: string) => {
      setValue(next)
      try {
        localStorage.setItem(key, next)
      } catch {
        // The value then lasts until the page is closed.
      }
    },
    [key]
  )
  return [value, store] as const
}
