import { Check, Pencil } from "lucide-react"
import { useState } from "react"

import { ErrorNotice } from "@/components/error-notice"
import { STATUS_LABELS } from "@/components/status-badge"
import { Button } from "@/components/ui/button"
import { CheckResultRow } from "@/features/review/check-result"
import { CorrectForm } from "@/features/review/correct-form"
import { EvidenceList } from "@/features/review/evidence-list"
import type { ReviewAction } from "@/features/review/use-review"
import type { CheckResult, Evidence, ReviewedField } from "@/lib/api"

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

  return (
    <div className="grid gap-4 px-4 pt-1 pb-4">
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
        <dt className="text-muted-foreground">Current value</dt>
        <dd className="font-medium break-words tabular-nums">{field.value}</dd>
        {field.value !== field.model_value ? (
          <>
            <dt className="text-muted-foreground">Model value</dt>
            <dd className="break-words text-tertiary-foreground tabular-nums line-through">
              {field.model_value}
            </dd>
          </>
        ) : null}
      </dl>
      <ReviewNote field={field} />
      {error ? <ErrorNotice {...error} /> : null}
      {correcting ? (
        <CorrectForm
          field={field}
          busy={busy}
          onSave={(value) => void save(value)}
          onCancel={() => setCorrecting(false)}
        />
      ) : (
        <div className="flex gap-2">
          <Button
            size="sm"
            disabled={busy}
            onClick={() => void onReview(field, { action: "confirm" })}
          >
            <Check />
            Confirm
          </Button>
          <Button
            size="sm"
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
      <ul className="grid gap-3 border-t pt-4" aria-label="Checks">
        {results.map((result, index) => (
          <CheckResultRow key={index} result={result} showLabel />
        ))}
      </ul>
    </div>
  )
}
