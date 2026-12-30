import { fileURLToPath } from "node:url"
import { defineConfig, devices } from "@playwright/test"

const PORT = 8731

export default defineConfig({
  testDir: "e2e",
  forbidOnly: Boolean(process.env.CI),
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
  },
  webServer: {
    command: `uv run tallyproof serve --db "$(mktemp -d)/review.db" --web web/dist --port ${PORT}`,
    cwd: fileURLToPath(new URL("..", import.meta.url)),
    url: `http://127.0.0.1:${PORT}/api/documents`,
  },
})
