import { expect, test } from "vitest"

import { errorMessage, type CheckResult } from "@/lib/api"
import { documentChecks, resultsByField, toPercentBox } from "@/lib/checks"

function result(
  check: string,
  status: CheckResult["status"],
  fields: string[] = []
): CheckResult {
  return { check, status, reason: "r", message: "m", fields, evidence: [] }
}

test("the worst result of a field comes first", () => {
  const byField = resultsByField([
    result("source", "pass", ["a", "b"]),
    result("format", "unknown", ["a"]),
    result("sum", "fail", ["a"]),
  ])
  expect(byField.get("a")?.map((r) => r.status)).toEqual([
    "fail",
    "unknown",
    "pass",
  ])
  expect(byField.get("b")).toHaveLength(1)
})

test("document checks leave out checks of a single field", () => {
  const groups = documentChecks([
    result("source", "pass", ["a"]),
    result("sum", "pass", ["a", "b"]),
    result("period", "pass"),
    result("source", "fail", ["period.end"]),
  ])
  expect([...groups.keys()]).toEqual(["sum", "period"])
  expect(groups.get("period")).toHaveLength(2)
})

test.each([
  [0, { left: 10, top: 5, width: 20, height: 5 }],
  [90, { left: 5, top: 70, width: 5, height: 20 }],
  [180, { left: 70, top: 90, width: 20, height: 5 }],
  [270, { left: 90, top: 10, width: 5, height: 20 }],
])("a box on a page rotated by %i degrees", (rotation, expected) => {
  const box = { x0: 10, x1: 30, top: 10, bottom: 20 }
  expect(toPercentBox(box, { width: 100, height: 200 }, rotation)).toEqual(
    expected
  )
})

test("error messages come from the response when it has one", () => {
  expect(errorMessage(400, { detail: "bad file" })).toBe("bad file")
  expect(errorMessage(422, { detail: [{ msg: "too long" }] })).toBe("too long")
  expect(errorMessage(500, null)).toBe("The server returned error 500.")
})
