import { defineConfig, devices } from "@playwright/test"

const PORT = 8732

export default defineConfig({
  testDir: "e2e-demo",
  forbidOnly: Boolean(process.env.CI),
  reporter: "list",
  use: { ...devices["Desktop Chrome"], baseURL: `http://127.0.0.1:${PORT}` },
  webServer: {
    command: `npx vite preview --mode demo --host 127.0.0.1 --port ${PORT} --strictPort`,
    url: `http://127.0.0.1:${PORT}`,
  },
})
