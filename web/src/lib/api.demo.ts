// Stands in for "@/lib/api" in the static demo (see vite.config.ts). Every check
// result comes from data precomputed by scripts/make_demo.py with the library.
import data from "../../demo/data.json"
import samplePdf from "../../demo/sample_statement.pdf?url&no-inline"
import {
  ApiError,
  type DocumentSummary,
  type DocumentView,
  type Evidence,
  type Log,
  type LogEntry,
  type ReviewRequest,
} from "./api"

export * from "./api"

export const DEMO = true
export const DEMO_CORRECTIONS: Record<string, string> = data.corrections
export const DEMO_EVIDENCE = data.evidence as Record<string, Evidence[]>
export const FIELD_LABELS: Record<string, string> = data.labels

const views = data.views as unknown as Record<string, DocumentView>
const names = Object.keys(DEMO_CORRECTIONS)
const corrected = new Set<string>()
const reviews = new Map<string, { reviewer: string; corrector?: string }>()
const entries: LogEntry[] = []

function current(): DocumentView {
  const view = views[names.filter((name) => corrected.has(name)).join(",")]!
  return {
    ...view,
    fields: view.fields.map((field) => {
      const review = reviews.get(field.name)
      if (!review) return field
      const changed = field.value !== field.model_value
      return {
        ...field,
        review: changed ? "corrected" : "confirmed",
        reviewer: (changed && review.corrector) || review.reviewer,
      }
    }),
  }
}

async function record(
  reviewer: string,
  action: string,
  field: string | null,
  old: string | null,
  value: string | null
) {
  const at = new Date().toISOString()
  const previous = entries.at(-1)?.hash ?? ""
  const payload = JSON.stringify([previous, at, reviewer, action, field, old, value])
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(payload)
  )
  const hash = Array.from(new Uint8Array(digest), (byte) =>
    byte.toString(16).padStart(2, "0")
  ).join("")
  entries.push({ at, reviewer, action, field, old, new: value, hash })
}

const uploaded = record("", "upload", null, null, null)

export const pdfUrl = (_id: number) => samplePdf

export async function listDocuments(): Promise<DocumentSummary[]> {
  const { id, name, created_at, country, status } = current()
  return [{ id, name, created_at, country, status }]
}

export async function getDocument(id: number): Promise<DocumentView> {
  if (id !== 1) throw new ApiError(404, "no such document")
  return current()
}

export async function getLog(): Promise<Log> {
  await uploaded
  return { intact: true, entries: [...entries] }
}

export async function getExport(): Promise<Blob> {
  const fields = data.extraction.fields.map((field) =>
    corrected.has(field.name)
      ? { ...field, value: DEMO_CORRECTIONS[field.name] }
      : field
  )
  const json = JSON.stringify({ ...data.extraction, fields }, null, 1)
  return new Blob([json], { type: "application/json" })
}

export async function uploadDocument(): Promise<DocumentView> {
  throw new ApiError(400, "The demo takes no uploads.")
}

export async function reviewField(
  _id: number,
  name: string,
  review: ReviewRequest
): Promise<DocumentView> {
  await uploaded
  const field = current().fields.find((item) => item.name === name)
  if (!field) throw new ApiError(404, "no such field")
  let value = field.value
  if (review.action === "correct") {
    value = (review.value ?? "").trim()
    if (value === field.value) {
      throw new ApiError(422, "the value is unchanged, confirm it instead")
    }
    const printed = DEMO_CORRECTIONS[name]
    if (value !== printed && !(printed && value === field.model_value)) {
      const possible = Object.entries(DEMO_CORRECTIONS)
        .map(([target, right]) => `${target} to ${right}`)
        .join(" and ")
      throw new ApiError(
        422,
        `The demo has no server, so it can only correct ${possible}.`
      )
    }
    if (value === printed) corrected.add(name)
    else corrected.delete(name)
  }
  reviews.set(name, {
    reviewer: review.reviewer,
    corrector:
      review.action === "correct" ? review.reviewer : reviews.get(name)?.corrector,
  })
  await record(review.reviewer, review.action, name, field.value, value)
  return current()
}
