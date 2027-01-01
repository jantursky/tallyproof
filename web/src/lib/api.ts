export type Status = "pass" | "fail" | "unknown"

export type Box = { x0: number; top: number; x1: number; bottom: number }

export type Evidence = {
  page: number
  text: string
  box: Box | null
  role: "value" | "row" | "header" | null
}

export type CheckResult = {
  check: string
  status: Status
  reason: string
  message: string
  fields: string[]
  evidence: Evidence[]
}

export type FieldType =
  | "amount"
  | "date"
  | "text"
  | "company_id"
  | "tax_id"
  | "vat_id"
  | "iban"

export type ReviewedField = {
  name: string
  type: FieldType
  value: string
  model_value: string
  page: number | null
  status: Status
  review: "open" | "confirmed" | "corrected"
  reviewer: string | null
}

export type PageSize = { width: number; height: number }

export type DocumentSummary = {
  id: number
  name: string
  created_at: string
  country: string
  status: Status
}

export type DocumentView = DocumentSummary & {
  unit: number | null
  pages: PageSize[]
  fields: ReviewedField[]
  results: CheckResult[]
}

export type LogEntry = {
  at: string
  reviewer: string
  action: string
  field: string | null
  old: string | null
  new: string | null
  hash: string
}

export type Log = { intact: boolean; entries: LogEntry[] }

export type ReviewRequest = {
  action: "confirm" | "correct"
  reviewer: string
  value?: string
  seen: string
}

/** True in the static demo, where "@/lib/api" resolves to api.demo.ts. */
export const DEMO: boolean = false
export const DEMO_CORRECTIONS: Record<string, string> = {}
/** The demo knows where each right value is printed. */
export const DEMO_EVIDENCE: Record<string, Evidence[]> = {}
/** Readable names of the fields. A field without one is shown by its name. */
export const FIELD_LABELS: Record<string, string> = {}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string
  ) {
    super(message)
  }
}

/** The server sends a string, or a list of problems when a request is malformed. */
export function errorMessage(status: number, body: unknown): string {
  const detail =
    typeof body === "object" && body !== null && "detail" in body
      ? body.detail
      : null
  if (typeof detail === "string") return detail
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item: unknown) =>
      typeof item === "object" &&
      item !== null &&
      "msg" in item &&
      typeof item.msg === "string"
        ? [item.msg]
        : []
    )
    if (messages.length > 0) return messages.join(". ")
  }
  return `The server returned error ${status}.`
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch (error) {
    if (init?.signal?.aborted) throw error
    throw new ApiError(
      0,
      "Cannot reach the Tallyproof server. Check that it is still running."
    )
  }
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null)
    throw new ApiError(response.status, errorMessage(response.status, body))
  }
  return response
}

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  return (await request(path, { signal })).json() as Promise<T>
}

const MUTATION_HEADER = { "X-Tallyproof": "1" }

export const pdfUrl = (id: number) => `/api/documents/${id}/pdf`

export const listDocuments = (signal?: AbortSignal) =>
  getJson<DocumentSummary[]>("/api/documents", signal)

export const getDocument = (id: number, signal?: AbortSignal) =>
  getJson<DocumentView>(`/api/documents/${id}`, signal)

export const getLog = (id: number, signal?: AbortSignal) =>
  getJson<Log>(`/api/documents/${id}/log`, signal)

export async function getExport(id: number): Promise<Blob> {
  return (await request(`/api/documents/${id}/export`)).blob()
}

export async function uploadDocument(
  pdf: File,
  extraction: File
): Promise<DocumentView> {
  const body = new FormData()
  body.append("pdf", pdf)
  body.append("extraction", extraction)
  const response = await request("/api/documents", {
    method: "POST",
    headers: MUTATION_HEADER,
    body,
  })
  return response.json() as Promise<DocumentView>
}

export async function reviewField(
  id: number,
  name: string,
  review: ReviewRequest
): Promise<DocumentView> {
  const response = await request(
    `/api/documents/${id}/fields/${encodeURIComponent(name)}`,
    {
      method: "POST",
      headers: { ...MUTATION_HEADER, "Content-Type": "application/json" },
      body: JSON.stringify(review),
    }
  )
  return response.json() as Promise<DocumentView>
}
