import { useState } from "react"

import { FieldFilter, type StatusFilter } from "@/features/review/field-filter"
import { FieldRow } from "@/features/review/field-row"
import { moveFocus } from "@/features/review/move-focus"
import type { ReviewAction } from "@/features/review/use-review"
import { FIELD_LABELS, type CheckResult, type Evidence, type ReviewedField } from "@/lib/api"

type FieldListProps = {
  fields: ReviewedField[]
  results: Map<string, CheckResult[]>
  selected: string | null
  onSelect: (name: string) => void
  evidence: Evidence[]
  activeEvidence: number
  onSelectEvidence: (index: number) => void
  busy: boolean
  error: { field: string; title: string; message: string } | null
  onReview: (field: ReviewedField, action: ReviewAction) => Promise<boolean>
}

export function FieldList({
  fields,
  results,
  selected,
  onSelect,
  error,
  ...detail
}: FieldListProps) {
  const [status, setStatus] = useState<StatusFilter>("all")
  const [query, setQuery] = useState("")
  const needle = query.trim().toLowerCase()
  // The selected field stays in view when a correction changes its result.
  const visible = fields.filter(
    (field) =>
      field.name === selected ||
      ((status === "all" || field.status === status) &&
        `${field.name} ${FIELD_LABELS[field.name] ?? ""} ${field.value}`.toLowerCase().includes(needle))
  )
  const tabStop = visible.some((field) => field.name === selected)
    ? selected
    : visible[0]?.name

  return (
    <div className="flex h-full min-h-0 flex-col">
      <FieldFilter
        fields={fields}
        status={status}
        query={query}
        onStatusChange={setStatus}
        onQueryChange={setQuery}
      />
      <ul
        aria-label="Fields"
        className="min-h-0 flex-1 divide-y overflow-y-auto"
        onKeyDown={moveFocus}
      >
        {visible.map((field) => (
          <FieldRow
            key={field.name}
            {...detail}
            field={field}
            results={results.get(field.name) ?? []}
            error={error?.field === field.name ? error : null}
            selected={field.name === selected}
            tabStop={field.name === tabStop}
            onSelect={() => onSelect(field.name)}
          />
        ))}
        {visible.length === 0 ? (
          <li className="p-4 text-muted-foreground">No fields match.</li>
        ) : null}
      </ul>
    </div>
  )
}
