import { CheckResultRow, checkLabel } from "@/features/review/check-result"
import type { CheckResult } from "@/lib/api"
import { countByStatus, documentChecks, worstFirst } from "@/lib/checks"

type DocumentChecksProps = {
  results: CheckResult[]
  onSelectField: (name: string) => void
}

function Result({
  result,
  onSelectField,
}: {
  result: CheckResult
  onSelectField: (name: string) => void
}) {
  return (
    <CheckResultRow result={result}>
      <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1">
        {result.fields.map((name) => (
          <button
            key={name}
            type="button"
            className="rounded-sm text-xs underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-ring"
            onClick={() => onSelectField(name)}
          >
            {name}
          </button>
        ))}
        {result.evidence.map((item, index) => (
          <span key={index} className="text-xs text-muted-foreground">
            Page {item.page}: {item.text}
          </span>
        ))}
      </div>
    </CheckResultRow>
  )
}

function CheckGroup({
  check,
  results,
  onSelectField,
}: DocumentChecksProps & { check: string }) {
  const passed = countByStatus(results).pass
  const sorted = worstFirst(results)
  const open = sorted.filter((result) => result.status !== "pass")
  const closed = sorted.filter((result) => result.status === "pass")
  const list = (items: CheckResult[]) => (
    <ul className="grid gap-4">
      {items.map((result, index) => (
        <Result key={index} result={result} onSelectField={onSelectField} />
      ))}
    </ul>
  )
  return (
    <section className="grid gap-4 rounded-xl border bg-card p-4 shadow-xs">
      <div className="flex items-baseline justify-between gap-4">
        <h3>{checkLabel(check)}</h3>
        <span className="text-xs text-muted-foreground tabular-nums">
          {passed} of {results.length} passed
        </span>
      </div>
      {open.length > 0 ? list(open) : null}
      {closed.length > 3 ? (
        <details className="group">
          <summary className="cursor-pointer rounded-sm text-muted-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring">
            Passed checks
          </summary>
          <div className="mt-4">{list(closed)}</div>
        </details>
      ) : closed.length > 0 ? (
        list(closed)
      ) : null}
    </section>
  )
}

export function DocumentChecks({ results, onSelectField }: DocumentChecksProps) {
  const groups = [...documentChecks(results)]
  if (groups.length === 0) {
    return (
      <p className="p-4 text-muted-foreground">
        No check of the whole document was run.
      </p>
    )
  }
  return (
    <div className="grid h-full content-start gap-4 overflow-y-auto px-4 pb-4">
      {groups.map(([check, own]) => (
        <CheckGroup
          key={check}
          check={check}
          results={own}
          onSelectField={onSelectField}
        />
      ))}
    </div>
  )
}
