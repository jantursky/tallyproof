import type { KeyboardEvent } from "react"

/** Arrow keys move through a list of fields and open the one they land on. */
export function moveFocus(event: KeyboardEvent<HTMLUListElement>) {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key]
  const target = event.target as HTMLElement
  if (!step || !target.matches("[data-field-button]")) return
  const buttons = [
    ...event.currentTarget.querySelectorAll<HTMLElement>("[data-field-button]"),
  ]
  const next = buttons[buttons.indexOf(target) + step]
  if (!next) return
  event.preventDefault()
  next.focus()
  next.click()
}
