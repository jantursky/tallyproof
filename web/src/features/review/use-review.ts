import { useState } from "react"

import {
  ApiError,
  reviewField,
  type DocumentView,
  type ReviewedField,
} from "@/lib/api"

export type ReviewAction =
  | { action: "confirm" }
  | { action: "correct"; value: string }

type ReviewError = { field: string; title: string; message: string }

type UseReviewOptions = {
  documentId: number
  requireReviewer: () => string | null
  onUpdated: (document: DocumentView) => void
  /** Reloads the document. Resolves to false when that fails. */
  onConflict: () => Promise<boolean>
}

export function useReview({
  documentId,
  requireReviewer,
  onUpdated,
  onConflict,
}: UseReviewOptions) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<ReviewError | null>(null)

  /** Resolves to true when the server recorded the action. */
  async function review(field: ReviewedField, action: ReviewAction) {
    const reviewer = requireReviewer()
    if (reviewer === null) return false
    setBusy(true)
    setError(null)
    try {
      onUpdated(
        await reviewField(documentId, field.name, {
          ...action,
          reviewer,
          seen: field.value,
        })
      )
      return true
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        const reloaded = await onConflict()
        setError({
          field: field.name,
          title: "Someone else changed this value",
          message: reloaded
            ? "Nothing was saved. The latest value is loaded, check it and try again."
            : "Nothing was saved, and the latest value could not be loaded. Reload the page.",
        })
      } else {
        setError({
          field: field.name,
          title: "Not saved",
          message: (failure as Error).message,
        })
      }
      return false
    } finally {
      setBusy(false)
    }
  }

  return { review, busy, error }
}
