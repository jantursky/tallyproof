import { expect, test } from "@playwright/test"

test("the demo works without a server and takes only the prepared corrections", async ({
  page,
}) => {
  const requests: string[] = []
  page.on("request", (request) => requests.push(request.url()))
  await page.goto("/")
  await expect(
    page.getByRole("heading", { name: "sk_micro.pdf" })
  ).toBeVisible()
  const search = page.getByRole("searchbox", { name: "Search fields" })
  await search.fill("bs.002.current")
  await page.locator('[data-field="bs.002.current"]').getByRole("button").first().click()
  await expect(page.locator('[data-testid="highlight"]').first()).toBeVisible({
    timeout: 15_000,
  })
  await search.fill("bs.003.current")
  const field = page.locator('[data-field="bs.003.current"]')
  await field.getByRole("button").first().click()
  await field.getByRole("button", { name: "Correct" }).click()
  await field.getByLabel("Correct value").fill("999")
  await field.getByRole("button", { name: "Save correction" }).click()
  await expect(field).toContainText("it can only correct")
  await field.getByLabel("Correct value").fill("511")
  await field.getByRole("button", { name: "Save correction" }).click()
  await expect(field).toContainText("Corrected by Visitor")

  await page.getByRole("tab", { name: "Audit log" }).click()
  await expect(page.getByText("From 512 to 511")).toBeVisible()
  expect(requests.filter((url) => url.includes("/api/"))).toEqual([])
  expect(
    requests.filter((url) => /^https?:/.test(url) && !url.startsWith("http://127.0.0.1:8732"))
  ).toEqual([])
})

test("the demo can be copied into a project and found", async ({
  page,
  context,
  request,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"])
  await page.goto("/")
  const clipboard = () => page.evaluate(() => navigator.clipboard.readText())
  await page.getByRole("button", { name: /uv add/ }).click()
  expect(await clipboard()).toBe(
    "uv add git+https://github.com/jantursky/tallyproof"
  )
  await page.getByRole("button", { name: "Copy prompt for AI" }).click()
  expect(await clipboard()).toContain("/llms.txt and add")
  await expect(page.getByRole("status").filter({ hasText: "Copied" })).not.toHaveCount(0)

  const html = await (await request.get("/")).text()
  for (const part of ['rel="canonical"', "og:image", "application/ld+json", "<noscript>"]) {
    expect(html).toContain(part)
  }
  for (const path of ["/llms.txt", "/robots.txt", "/sitemap.xml", "/apple-touch-icon.png"]) {
    expect((await request.get(path)).ok()).toBe(true)
  }
  expect(await (await request.get("/llms.txt")).text()).toContain("# Tallyproof")
})

test("the demo lists its document and offers no upload", async ({ page }) => {
  await page.goto("/")
  await page.getByRole("link", { name: "Back to documents" }).click()
  await expect(page.getByRole("link", { name: /sk_micro\.pdf/ })).toBeVisible()
  await expect(page.getByRole("button", { name: "Upload" })).toHaveCount(0)
})
