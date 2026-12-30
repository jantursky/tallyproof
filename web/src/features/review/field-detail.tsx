import { Check, Pencil } from "lucide-react"
import { useState } from "react"

import { ErrorNotice } from "@/components/error-notice"
import { STATUS_LABELS } from "@/components/status-badge"
import { Button } from "@/components/ui/button"
import { CheckResultRow } from "@/features/review/check-result"
import { CorrectForm } from "@/features/review/correct-form"
import { EvidenceList } from "@/features/review/evidence-list"
import type { ReviewAction } from "@/features/review/use-review"
import {
  DEMO_CORRECTIONS,
  type CheckResult,
  type Evidence,
  type ReviewedField,
} from "@/lib/api"
import { cn } from "@/lib/utils"

function ReviewNote({ field }: { field: ReviewedField }) {
  if (field.review === "open") return null
  return (
    <p className="rounded-lg bg-muted px-3 py-2 text-tertiary-foreground">
      {field.review === "corrected" ? "Corrected" : "Confirmed"} by {field.reviewer}.
      {field.status === "pass"
        ? null
        : ` The result is still ${STATUS_LABELS[field.status]}, because a review does not change what the checks found.`}
    </p>
  )
}

export type FieldDetailProps = {
  field: ReviewedField
  results: CheckResult[]
  evidence: Evidence[]
  activeEvidence: number
  onSelectEvidence: (index: number) => void
  busy: boolean
  error: { title: string; message: string } | null
  onReview: (field: ReviewedField, action: ReviewAction) => Promise<boolean>
}

export function FieldDetail({
  field,
  results,
  evidence,
  activeEvidence,
  onSelectEvidence,
  busy,
  error,
  onReview,
}: FieldDetailProps) {
  const [correcting, setCorrecting] = useState(false)

  async function save(value: string) {
    if (await onReview(field, { action: "correct", value })) {
      setCorrecting(false)
    }
  }

  const printed = DEMO_CORRECTIONS[field.name]
  const suggestion = printed === field.value ? undefined : printed
  // A long value such as an IBAN does not fit on a button.
  const short = (value: string) => (value.length <= 12 ? value : null)
  const open = results.filter((result) => result.status !== "pass")
  const passed = results.filter((result) => result.status === "pass")
  const checks = (items: CheckResult[], label: string) => (
    <ul className="grid gap-3" aria-label={label}>
      {items.map((result, index) => (
        <CheckResultRow key={index} result={result} showLabel />
      ))}
    </ul>
  )

  return (
    <div className="grid gap-4 px-4 pt-1 pb-4">
      <dl className="flex flex-wrap gap-x-8 gap-y-3 tabular-nums">
        <div>
          <dt className="text-muted-foreground">Current value</dt>
          <dd
            className={cn(
              "font-semibold break-all",
              short(field.value) ? "text-4xl" : "text-base",
              field.status === "fail" && "text-fail"
            )}
          >
            {field.value}
          </dd>
        </div>
        {suggestion ? (
          <div>
            <dt className="text-muted-foreground">Printed in the document</dt>
            <dd
              className={cn(
                "font-semibold break-all",
                short(suggestion) ? "text-4xl" : "text-base"
              )}
            >
              {suggestion}
            </dd>
          </div>
        ) : null}
        {field.value !== field.model_value ? (
          <div>
            <dt className="text-muted-foreground">Model value</dt>
            <dd className="break-all text-tertiary-foreground line-through">
              {field.model_value}
            </dd>
          </div>
        ) : null}
      </dl>
      <ReviewNote field={field} />
      {error ? <ErrorNotice {...error} /> : null}
      {open.length > 0 ? checks(open, "Checks") : null}
      {correcting ? (
        <CorrectForm
          field={field}
          busy={busy}
          onSave={(value) => void save(value)}
          onCancel={() => setCorrecting(false)}
        />
      ) : suggestion ? (
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={busy} onClick={() => void save(suggestion)}>
            Use {short(suggestion) ?? "printed value"}
          </Button>
          <Button
            variant="outline"
            disabled={busy}
            onClick={() => void onReview(field, { action: "confirm" })}
          >
            Keep {short(field.value) ?? "current value"}
          </Button>
          <Button variant="link" onClick={() => setCorrecting(true)}>
            Type a value
          </Button>
        </div>
      ) : (
        <div className="flex gap-3">
          <Button
            disabled={busy}
            onClick={() => void onReview(field, { action: "confirm" })}
          >
            <Check />
            Confirm
          </Button>
          <Button
            variant="outline"
            disabled={busy}
            onClick={() => setCorrecting(true)}
          >
            <Pencil />
            Correct
          </Button>
        </div>
      )}
      <EvidenceList
        evidence={evidence}
        statedPage={field.page}
        active={activeEvidence}
        onSelect={onSelectEvidence}
      />
      {passed.length > 0 ? (
        <details>
          <summary className="cursor-pointer rounded-sm text-muted-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring">
            {passed.length} passed {passed.length === 1 ? "check" : "checks"}
          </summary>
          <div className="mt-3">{checks(passed, "Passed checks")}</div>
        </details>
      ) : null}
    </div>
  )
}
