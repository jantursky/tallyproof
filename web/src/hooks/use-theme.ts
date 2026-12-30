import { useEffect } from "react"

import { useStored } from "@/hooks/use-stored"

export const THEMES = ["system", "light", "dark"] as const
export type Theme = (typeof THEMES)[number]

const isTheme = (value: string): value is Theme =>
  (THEMES as readonly string[]).includes(value)

export function useTheme() {
  const [stored, setTheme] = useStored("tallyproof.theme", "system")
  const theme = isTheme(stored) ? stored : "system"

  useEffect(() => {
    const prefersDark = matchMedia("(prefers-color-scheme: dark)")
    const apply = () => {
      const dark = theme === "dark" || (theme === "system" && prefersDark.matches)
      document.documentElement.classList.toggle("dark", dark)
    }
    apply()
    prefersDark.addEventListener("change", apply)
    return () => prefersDark.removeEventListener("change", apply)
  }, [theme])

  return [theme, setTheme] as const
}
