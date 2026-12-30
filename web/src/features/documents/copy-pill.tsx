import { Check, Copy } from "lucide-react"
import { useState } from "react"

type CopyPillProps = {
  label: string
  /** Shown before the text and not copied, such as a shell prompt. */
  prefix?: string
  text: string
}

export function CopyPill({ label, prefix, text }: CopyPillProps) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const Icon = copied ? Check : Copy
  return (
    <>
      <button
        type="button"
        onClick={() => void copy()}
        title={text}
        className="flex min-w-0 items-center gap-2 rounded-full border bg-card px-3 py-1 font-mono text-xs outline-none hover:bg-background focus-visible:ring-2 focus-visible:ring-ring"
      >
        <span className="truncate">
          {prefix ? <span aria-hidden>{prefix} </span> : null}
          {label}
        </span>
        <Icon aria-hidden className="size-3.5 shrink-0" />
      </button>
      <span role="status" className="sr-only">
        {copied ? "Copied" : ""}
      </span>
    </>
  )
}
