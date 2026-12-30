import type { ReactNode } from "react"

import { CheckResultRow } from "@/features/review/check-result"
import { FieldRow } from "@/features/review/field-row"
import { moveFocus } from "@/features/review/move-focus"
import { Tally } from "@/features/review/tally"
import type { FieldDetailProps } from "@/features/review/field-detail"
import type { CheckResult, ReviewedField } from "@/lib/api"
import { countByStatus, reviewQueue } from "@/lib/checks"

type ReviewQueueProps = Pick<
  FieldDetailProps,
  "evidence" | "activeEvidence" | "onSelectEvidence" | "busy" | "onReview"
> & {
  fields: ReviewedField[]
  results: Map<string, CheckResult[]>
  /** Checks of the whole document that no field row shows. */
  others: CheckResult[]
  selected: string | null
  error: { field: string; title: string; message: string } | null
  onSelect: (name: string) => void
  onShowAll: () => void
}

const plural = (count: number, one: string, many: string) =>
  `${count} ${count === 1 ? one : many}`

function headline(open: number, remaining: number) {
  if (open > 0) return `${plural(open, "thing needs", "things need")} you`
  // A reviewed value can still fail. That must not read as all clear.
  if (remaining > 0) return "Nothing left to review"
  return "Every check passed"
}

function Passed({ count, onShowAll }: { count: number; onShowAll: () => void }) {
  return (
    <p className="flex justify-between gap-4 px-4 py-3">
      <span className="text-pass tabular-nums">
        {plural(count, "value", "values")} passed
      </span>
      <button
        type="button"
        onClick={onShowAll}
        className="rounded-sm underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        Show all
      </button>
    </p>
  )
}

export function ReviewQueue({
  fields,
  results,
  others,
  selected,
  error,
  onSelect,
  onShowAll,
  ...detail
}: ReviewQueueProps): ReactNode {
  const { tasks, dependents } = reviewQueue(fields, results)
  // The selected field stays in view after a correction makes it pass.
  const chosen = fields.find((field) => field.name === selected)
  const shown =
    chosen && !tasks.includes(chosen) ? [chosen, ...tasks] : tasks
  const counts = countByStatus(fields)
  const open = tasks.filter((field) => field.review === "open")
  const openOthers = others.filter((result) => result.status !== "pass")
  const summary = [
    `${counts.pass} of ${plural(fields.length, "value", "values")} passed.`,
    dependents.length > 0
      ? `${plural(dependents.length, "more is", "more are")} part of a failing sum.`
      : "",
  ]

  return (
    <div className="min-h-0 flex-1 overflow-y-auto pb-4">
      <div className="grid gap-2 px-4 pt-6 pb-4">
        <h2 className="text-2xl font-semibold tracking-[-0.02em]">
          {headline(
            open.length + openOthers.length,
            tasks.length + openOthers.length
          )}
        </h2>
        <p className="text-muted-foreground">{summary.join(" ")}</p>
        <Tally
          passed={counts.pass}
          failed={tasks.filter((field) => field.status === "fail").length}
          unknown={tasks.filter((field) => field.status === "unknown").length}
        />
      </div>
      <ul aria-label="To review" className="divide-y border-y" onKeyDown={moveFocus}>
        {shown.map((field) => (
          <FieldRow
            key={field.name}
            {...detail}
            compact
            field={field}
            results={results.get(field.name) ?? []}
            error={error?.field === field.name ? error : null}
            selected={field.name === selected}
            tabStop={field.name === (selected ?? shown[0]?.name)}
            onSelect={() => onSelect(field.name)}
          />
        ))}
      </ul>
      {openOthers.length > 0 ? (
        <ul aria-label="Checks of the document" className="grid gap-4 border-b p-4">
          {openOthers.map((result, index) => (
            <CheckResultRow key={index} result={result} showLabel />
          ))}
        </ul>
      ) : null}
      <Passed count={counts.pass} onShowAll={onShowAll} />
    </div>
  )
}
