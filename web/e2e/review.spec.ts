import { readFileSync } from "node:fs"

import {
  expect,
  fieldRow,
  pdfWithoutFonts,
  showAll,
  status,
  test,
  upload,
} from "./fixtures"

const WRONG = { "bs.003.current": "512" }

test("a reviewer corrects a wrong value, confirms another and reads the log", async ({
  page,
}) => {
  await upload(page, WRONG)
  await page.getByLabel("Reviewer").fill("Jana")

  // The wrong value leads the queue; the rows that only share its sum wait.
  await expect(status(page, "bs.003.current")).toHaveText("Fail")
  await expect(fieldRow(page, "bs.002.current")).toHaveCount(0)
  await showAll(page)
  const wrong = fieldRow(page, "bs.002.current")
  await wrong.getByRole("button").first().click()
  await expect(wrong).toContainText("6376 computed")
  await expect(status(page, "bs.002.current")).toHaveText("Fail")
  const highlight = page.locator('[data-testid="highlight"][data-active="true"]')
  await expect(highlight).toBeInViewport()

  const field = fieldRow(page, "bs.003.current")
  await field.getByRole("button").first().click()
  await expect(status(page, "bs.003.current")).toHaveText("Fail")
  await expect(field).toContainText("not_found")
  await expect(highlight).toHaveCount(0)
  await field.getByRole("button", { name: "Correct" }).click()
  await field.getByLabel("Correct value").fill("511")
  await field.getByRole("button", { name: "Save correction" }).click()
  await expect(status(page, "bs.003.current")).toHaveText("Pass")
  await expect(field).toContainText("Model value512")
  await expect(field).toContainText("Corrected")
  await expect(highlight).toBeInViewport()

  await page.getByRole("button", { name: /^Unknown/ }).click()
  const unknown = fieldRow(page, "ico")
  await unknown.getByRole("button").first().click()
  await unknown.getByRole("button", { name: "Confirm" }).click()
  await expect(unknown).toContainText("Confirmed by Jana")
  await expect(unknown).toContainText("The result is still Unknown")
  await expect(status(page, "ico")).toHaveText("Unknown")

  await page.getByRole("button", { name: "Audit log" }).click()
  await expect(page.getByText("Chain intact")).toBeVisible()
  const entries = page.getByRole("list", { name: "Log entries" }).locator("li")
  await expect(entries).toHaveCount(3)
  await expect(entries.nth(0)).toContainText("Confirmed ico")
  await expect(entries.nth(1)).toContainText("From 512 to 511")
  await expect(entries.nth(1)).toContainText("By Jana")
  await expect(entries.nth(2)).toContainText("Uploaded")

  const download = page.waitForEvent("download")
  await page.getByRole("button", { name: "Export JSON" }).click()
  const exported = await download
  expect(exported.suggestedFilename()).toBe("sk_micro.json")
  const data = JSON.parse(readFileSync(await exported.path(), "utf8")) as {
    fields: { name: string; value: string }[]
  }
  expect(data.fields.find((f) => f.name === "bs.003.current")?.value).toBe("511")
})

test("a confirmed fail stays a fail", async ({ page }) => {
  await upload(page, WRONG)
  await page.getByLabel("Reviewer").fill("Jana")
  const field = fieldRow(page, "bs.003.current")
  await field.getByRole("button").first().click()
  await field.getByRole("button", { name: "Confirm" }).click()
  await expect(field).toContainText("The result is still Fail")
  await expect(status(page, "bs.003.current")).toHaveText("Fail")
})

test("a change made by someone else is not overwritten", async ({ page }) => {
  await upload(page, WRONG)
  await page.getByLabel("Reviewer").fill("Jana")
  const field = fieldRow(page, "bs.003.current")
  await field.getByRole("button").first().click()

  const id = page.url().split("/").at(-1)
  const other = await page.request.post(
    `/api/documents/${id}/fields/bs.003.current`,
    {
      headers: { "X-Tallyproof": "1" },
      data: { action: "correct", reviewer: "Peter", value: "511", seen: "512" },
    }
  )
  expect(other.ok()).toBe(true)

  await field.getByRole("button", { name: "Confirm" }).click()
  await expect(field.getByRole("alert")).toContainText(
    "Someone else changed this value"
  )
  await expect(field).toContainText("Current value511")
  await expect(field).toContainText("Corrected by Peter")
})

test("errors are shown and a review needs a name", async ({ page }) => {
  await page.goto("/")
  await page.getByLabel("PDF", { exact: true }).setInputFiles({
    name: "broken.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("not a pdf"),
  })
  await page.getByLabel("Extraction (JSON)").setInputFiles({
    name: "broken.json",
    mimeType: "application/json",
    buffer: Buffer.from("{}"),
  })
  await page.getByRole("button", { name: "Upload" }).click()
  await expect(page.getByRole("alert")).toContainText("Upload failed")

  await upload(page)
  await page.getByRole("button", { name: "Confirm" }).click()
  await expect(page.getByLabel("Reviewer")).toBeFocused()
  await expect(page.getByRole("alert")).toContainText("Enter your name first")

  await page.getByLabel("Reviewer").fill("Jana")
  await page.reload()
  await expect(page.getByLabel("Reviewer")).toHaveValue("Jana")

  await page.goto("/#/documents/999999")
  await expect(page.getByRole("alert")).toContainText("no such document")
})

test("works with a keyboard, on a narrow screen and in the dark theme", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 740 })
  await upload(page)
  await showAll(page)
  await fieldRow(page, "ico").getByRole("button").first().focus()
  await page.keyboard.press("ArrowDown")
  await expect(status(page, "iban")).toHaveText("Pass")
  await expect(
    fieldRow(page, "iban").getByRole("button").first()
  ).toBeFocused()

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - innerWidth
  )
  expect(overflow).toBeLessThanOrEqual(0)

  await page.getByRole("button", { name: "Theme: System" }).press("Enter")
  await page.getByRole("menuitemradio", { name: "Dark" }).press("Enter")
  await expect(page.locator("html")).toHaveClass("dark")
})

test("a PDF without embedded fonts is drawn with the bundled ones", async ({
  page,
}) => {
  const font = page.waitForResponse(/NotoSans/)
  await upload(page, {}, pdfWithoutFonts())
  expect((await font).ok()).toBe(true)
  await expect(page.getByText("of 1", { exact: true })).toBeVisible()
})

test("the viewer scrolls to a value on a rotated page", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 500 })
  // Turned by 90 degrees, a large x is near the bottom of the page shown.
  await upload(page, {}, pdfWithoutFonts({ x: 560, y: 40, rotate: 90 }))
  const field = fieldRow(page, "bs.001.current")
  await showAll(page)
  await page.getByRole("searchbox", { name: "Search fields" }).fill("bs.001.current")
  await field.getByRole("button").first().click()
  const highlight = page.locator('[data-testid="highlight"][data-active="true"]')
  const chip = field.getByRole("button", { name: /^Page 1/ })
  // The PDF engine can take a while to draw the first page on a busy machine.
  await expect(highlight).toBeAttached({ timeout: 15_000 })
  await chip.click()
  // The scroll happens after the click; checking at once would see the old position.
  await page.waitForTimeout(1000)
  await expect(highlight).toBeInViewport({ ratio: 1 })
})
