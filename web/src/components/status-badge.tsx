import { CircleCheck, CircleHelp, CircleX } from "lucide-react"

import type { Status } from "@/lib/api"
import { cn } from "@/lib/utils"

export const STATUS_LABELS: Record<Status, string> = {
  pass: "Pass",
  fail: "Fail",
  unknown: "Unknown",
}

const ICONS = { pass: CircleCheck, fail: CircleX, unknown: CircleHelp }

const TEXT: Record<Status, string> = {
  pass: "text-pass",
  fail: "text-fail",
  unknown: "text-unknown",
}

const SURFACE: Record<Status, string> = {
  pass: "bg-pass-surface",
  fail: "bg-fail-surface",
  unknown: "bg-unknown-surface",
}

export function StatusIcon({ status }: { status: Status }) {
  const Icon = ICONS[status]
  return (
    <Icon aria-hidden className={cn("size-4 shrink-0", TEXT[status])} />
  )
}

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span
      data-status={status}
      className={cn(
        "inline-flex shrink-0 items-center gap-1 rounded-full py-0.5 pr-2 pl-1 text-xs font-medium",
        SURFACE[status],
        TEXT[status]
      )}
    >
      <StatusIcon status={status} />
      {STATUS_LABELS[status]}
    </span>
  )
}
