import type {
  Box,
  CheckResult,
  DocumentView,
  Evidence,
  PageSize,
  ReviewedField,
  Status,
} from "@/lib/api"

export const STATUSES: Status[] = ["fail", "unknown", "pass"]

const FIELD_CHECKS = new Set([
  "identifier",
  "format",
  "source",
  "script",
  "position",
])

export function worstFirst(results: CheckResult[]): CheckResult[] {
  return results.toSorted(
    (a, b) => STATUSES.indexOf(a.status) - STATUSES.indexOf(b.status)
  )
}

export function resultsByField(
  results: CheckResult[]
): Map<string, CheckResult[]> {
  const byField = new Map<string, CheckResult[]>()
  for (const result of results) {
    for (const name of result.fields) {
      const known = byField.get(name)
      if (known) known.push(result)
      else byField.set(name, [result])
    }
  }
  for (const [name, own] of byField) byField.set(name, worstFirst(own))
  return byField
}

/** Checks about the document as a whole, grouped by kind. */
export function documentChecks(
  results: CheckResult[]
): Map<string, CheckResult[]> {
  const own = results.filter(
    (result) =>
      !FIELD_CHECKS.has(result.check) ||
      // Period dates are not extracted fields, so no field row would show them.
      result.fields.every((name) => name.startsWith("period."))
  )
  // The dates of a period are searched for with the "source" check.
  return Map.groupBy(own, (result) =>
    result.check === "source" ? "period" : result.check
  )
}

export function countByStatus(items: { status: Status }[]) {
  const counts: Record<Status, number> = { pass: 0, fail: 0, unknown: 0 }
  for (const item of items) counts[item.status] += 1
  return counts
}

export function firstToReview(
  document: DocumentView
): ReviewedField | undefined {
  return (
    document.fields.find((field) => field.status === "fail") ??
    document.fields.find((field) => field.status === "unknown") ??
    document.fields[0]
  )
}

/**
 * Where the value is printed. When it is not clearly in its cell, also the row
 * and the column header it was compared with.
 */
export function fieldEvidence(results: CheckResult[]): Evidence[] {
  const found = results.flatMap((result) =>
    result.check === "source" ? result.evidence : []
  )
  const cell = results.flatMap((result) =>
    result.check === "position" && result.status !== "pass"
      ? result.evidence.filter((item) => item.role !== "value")
      : []
  )
  return [...found, ...cell]
}

export type PercentBox = {
  left: number
  top: number
  width: number
  height: number
}

/**
 * Boxes are measured on the page as displayed. The viewer draws overlays before
 * it applies the rotation stored in the PDF page, so that rotation is undone.
 */
export function toPercentBox(
  box: Box,
  page: PageSize,
  storedRotation = 0
): PercentBox {
  const x0 = (box.x0 / page.width) * 100
  const x1 = (box.x1 / page.width) * 100
  const y0 = (box.top / page.height) * 100
  const y1 = (box.bottom / page.height) * 100
  const width = x1 - x0
  const height = y1 - y0
  switch (storedRotation) {
    case 90:
      return { left: y0, top: 100 - x1, width: height, height: width }
    case 180:
      return { left: 100 - x1, top: 100 - y1, width, height }
    case 270:
      return { left: 100 - y1, top: x0, width: height, height: width }
    default:
      return { left: x0, top: y0, width, height }
  }
}

const SUM_CHECKS = new Set(["sum", "exclusive"])

export type ReviewQueue = {
  /** Fields that do not pass and need a look of their own: fails first. */
  tasks: ReviewedField[]
  /** Fields that fail only through a sum shared with a task. */
  dependents: ReviewedField[]
}

/**
 * A wrong value makes every row of its sum fail. When another field of the same
 * sum fails on its own, the rows that only share the sum wait for that one.
 */
export function reviewQueue(
  fields: ReviewedField[],
  results: Map<string, CheckResult[]>
): ReviewQueue {
  const failing = (name: string) =>
    (results.get(name) ?? []).filter((result) => result.status === "fail")
  const ownFail = new Set(
    fields
      .filter(
        (field) =>
          // Once reviewed and still wrong, it no longer speaks for the others.
          field.review === "open" &&
          failing(field.name).some((result) => !SUM_CHECKS.has(result.check))
      )
      .map((field) => field.name)
  )
  const waits = (field: ReviewedField) =>
    field.status === "fail" &&
    field.review === "open" &&
    !ownFail.has(field.name) &&
    failing(field.name).every((result) =>
      result.fields.some((name) => ownFail.has(name))
    )
  const open = fields.filter((field) => field.status !== "pass")
  // A field that holds up other rows is the one to look at first.
  const blocking = (field: ReviewedField) =>
    failing(field.name).some((result) => SUM_CHECKS.has(result.check))
  return {
    tasks: open
      .filter((field) => !waits(field))
      .toSorted(
        (a, b) =>
          STATUSES.indexOf(a.status) - STATUSES.indexOf(b.status) ||
          Number(blocking(b)) - Number(blocking(a))
      ),
    dependents: open.filter(waits),
  }
}
