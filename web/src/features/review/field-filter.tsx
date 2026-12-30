import { Search } from "lucide-react"

import { STATUS_LABELS } from "@/components/status-badge"
import { Input } from "@/components/ui/input"
import type { ReviewedField, Status } from "@/lib/api"
import { countByStatus, STATUSES } from "@/lib/checks"
import { cn } from "@/lib/utils"

export type StatusFilter = Status | "all"

type FieldFilterProps = {
  fields: ReviewedField[]
  status: StatusFilter
  query: string
  onStatusChange: (status: StatusFilter) => void
  onQueryChange: (query: string) => void
}

export function FieldFilter({
  fields,
  status,
  query,
  onStatusChange,
  onQueryChange,
}: FieldFilterProps) {
  const counts = countByStatus(fields)
  const options = [
    { value: "all" as const, label: "All", count: fields.length },
    ...STATUSES.map((value) => ({
      value,
      label: STATUS_LABELS[value],
      count: counts[value],
    })),
  ]
  return (
    <div className="grid gap-2 border-b px-4 pb-3">
      <div role="group" aria-label="Filter by result" className="flex flex-wrap gap-1.5">
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={status === option.value}
            onClick={() => onStatusChange(option.value)}
            className={cn(
              "rounded-full border px-2.5 py-1 text-xs outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring",
              status === option.value && "border-foreground font-medium"
            )}
          >
            {option.label}{" "}
            <span className="text-muted-foreground tabular-nums">
              {option.count}
            </span>
          </button>
        ))}
      </div>
      <div className="relative">
        <Search
          aria-hidden
          className="absolute top-2 left-2.5 size-4 text-muted-foreground"
        />
        <Input
          type="search"
          aria-label="Search fields"
          placeholder="Search by name or value"
          className="h-8 pl-8"
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
        />
      </div>
    </div>
  )
}
