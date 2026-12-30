import { useEffect, useRef } from "react"

import { StatusBadge } from "@/components/status-badge"
import { FieldDetail, type FieldDetailProps } from "@/features/review/field-detail"
import { FIELD_LABELS, type ReviewedField } from "@/lib/api"
import { cn } from "@/lib/utils"

const REVIEW_LABELS = { confirmed: "Confirmed", corrected: "Corrected" }

function ReviewPill({ review }: { review: ReviewedField["review"] }) {
  if (review === "open") return null
  return (
    <span className="shrink-0 text-xs text-tertiary-foreground">
      {REVIEW_LABELS[review]}
    </span>
  )
}

type FieldRowProps = FieldDetailProps & {
  selected: boolean
  tabStop: boolean
  onSelect: () => void
  /** In the queue the value shows only once the row is open. */
  compact?: boolean
}

export function FieldRow({
  selected,
  tabStop,
  onSelect,
  compact = false,
  ...detail
}: FieldRowProps) {
  const { field, results } = detail
  const row = useRef<HTMLLIElement>(null)
  const detailId = `detail-${field.name}`
  const lead = results[0]

  useEffect(() => {
    if (selected) row.current?.scrollIntoView({ block: "nearest" })
  }, [selected])

  return (
    <li ref={row} data-field={field.name} className={cn(selected && "bg-muted/50")}>
      <button
        type="button"
        data-field-button
        tabIndex={tabStop ? 0 : -1}
        aria-expanded={selected}
        aria-controls={selected ? detailId : undefined}
        onClick={onSelect}
        className={cn(
          "grid w-full gap-1 border-l-3 border-transparent py-3 pr-4 pl-3.25 text-left outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset",
          selected && "border-(--logo-bars)"
        )}
      >
        <span className="flex items-center gap-3">
          <span className="min-w-0 flex-1 truncate text-base font-medium">
            {FIELD_LABELS[field.name] ?? field.name}
          </span>
          <ReviewPill review={field.review} />
          <StatusBadge status={field.status} />
        </span>
        {compact ? null : (
          <span className="truncate tabular-nums">{field.value}</span>
        )}
        {!selected && lead ? (
          <span className="truncate text-xs text-muted-foreground">
            {lead.message}
          </span>
        ) : null}
      </button>
      {selected ? (
        <div id={detailId}>
          <FieldDetail {...detail} />
        </div>
      ) : null}
    </li>
  )
}
