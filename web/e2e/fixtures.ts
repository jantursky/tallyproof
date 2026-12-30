import { readFileSync } from "node:fs"
import { test as base, expect, type Page } from "@playwright/test"

const example = (name: string) =>
  readFileSync(new URL(`../../examples/${name}`, import.meta.url))

type Extraction = { fields: { name: string; value: string }[] }

/** The sample extraction with some values replaced. */
function extraction(changes: Record<string, string>) {
  const data = JSON.parse(example("sk_micro.json").toString()) as Extraction
  for (const field of data.fields) {
    field.value = changes[field.name] ?? field.value
  }
  return Buffer.from(JSON.stringify(data))
}

/** A one page PDF that names a font without embedding it. */
export function pdfWithoutFonts({ x = 60, y = 700, rotate = 0 } = {}) {
  // The text is turned with the page, so it reads upright on screen.
  const turn = rotate === 90 ? "0 1 -1 0" : "1 0 0 1"
  const text = `BT /F1 12 Tf ${turn} ${x} ${y} Tm (Total 69 838) Tj ET`
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Rotate ${rotate} /Contents 4 0 R ` +
      "/Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${text.length} >>\nstream\n${text}\nendstream`,
    "<< /Type /Font /Subtype /TrueType /BaseFont /Arial /Encoding /WinAnsiEncoding >>",
  ]
  let body = "%PDF-1.4\n"
  const offsets = objects.map((object, index) => {
    const offset = body.length
    body += `${index + 1} 0 obj\n${object}\nendobj\n`
    return `${String(offset).padStart(10, "0")} 00000 n \n`
  })
  const size = objects.length + 1
  return Buffer.from(
    `${body}xref\n0 ${size}\n0000000000 65535 f \n${offsets.join("")}` +
      `trailer\n<< /Size ${size} /Root 1 0 R >>\nstartxref\n${body.length}\n%%EOF\n`
  )
}

export async function upload(
  page: Page,
  changes: Record<string, string> = {},
  pdf = example("sk_micro.pdf")
) {
  await page.goto("/")
  await page.getByLabel("PDF", { exact: true }).setInputFiles({
    name: "sk_micro.pdf",
    mimeType: "application/pdf",
    buffer: pdf,
  })
  await page.getByLabel("Extraction (JSON)").setInputFiles({
    name: "sk_micro.json",
    mimeType: "application/json",
    buffer: extraction(changes),
  })
  await page.getByRole("button", { name: "Upload" }).click()
  await expect(
    page.getByRole("heading", { name: "sk_micro.pdf" })
  ).toBeVisible()
}

export const showAll = (page: Page) =>
  page.getByRole("button", { name: "Show all" }).click()

export const fieldRow = (page: Page, name: string) =>
  page.locator(`[data-field="${name}"]`)

export const status = (page: Page, name: string) =>
  fieldRow(page, name).getByRole("button", { expanded: true }).locator("[data-status]")

/** Fails a test when the page asks another origin for anything or logs an error. */
export const test = base.extend<{ sameOrigin: void }>({
  sameOrigin: [
    async ({ context, baseURL }, use) => {
      const foreign: string[] = []
      const errors: string[] = []
      await context.route("**/*", (route) => {
        const url = new URL(route.request().url())
        if (url.origin === baseURL) return route.continue()
        foreign.push(url.href)
        return route.abort()
      })
      context.on("weberror", ({ error }) => errors.push(String(error())))
      context.on("console", (message) => {
        // The browser reports a CSP violation, also one inside a worker, here.
        if (/content security policy/i.test(message.text())) {
          errors.push(message.text())
        }
      })
      await use()
      expect(foreign).toEqual([])
      expect(errors).toEqual([])
    },
    { auto: true },
  ],
})

export { expect }
