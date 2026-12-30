import { useSyncExternalStore } from "react"

const PREFIX = "#/documents/"

function subscribe(onChange: () => void) {
  addEventListener("hashchange", onChange)
  return () => removeEventListener("hashchange", onChange)
}

export const documentHref = (id: number) => `${PREFIX}${id}`

/** The id of the open document, or null on the document list. */
export function useDocumentId(): number | null {
  const hash = useSyncExternalStore(subscribe, () => location.hash)
  const id = hash.startsWith(PREFIX) ? Number(hash.slice(PREFIX.length)) : NaN
  return Number.isInteger(id) ? id : null
}
