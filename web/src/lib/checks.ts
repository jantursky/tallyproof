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

const FIELD_CHECKS = new Set(["identifier", "format", "source", "script"])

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

export function fieldEvidence(results: CheckResult[]): Evidence[] {
  return results.flatMap((result) =>
    result.check === "source" ? result.evidence : []
  )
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
