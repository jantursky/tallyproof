import { fileURLToPath } from "node:url"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import type { Plugin } from "vite"
import { defineConfig } from "vitest/config"

// The built app may only talk to the server it came from. The PDF engine needs
// WebAssembly and starts its worker from a blob.
const CONTENT_SECURITY_POLICY = [
  "default-src 'self'",
  "script-src 'self' 'wasm-unsafe-eval' blob:",
  "worker-src 'self' blob:",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' blob: data:",
  "font-src 'self' data:",
  "connect-src 'self' blob: data:",
  "base-uri 'none'",
  "form-action 'self'",
].join("; ")

const contentSecurityPolicy: Plugin = {
  name: "content-security-policy",
  apply: "build",
  transformIndexHtml: () => [
    {
      tag: "meta",
      attrs: {
        "http-equiv": "Content-Security-Policy",
        content: CONTENT_SECURITY_POLICY,
      },
      injectTo: "head-prepend",
    },
  ],
}

const DEMO_URL = "https://tallyproof-delta.vercel.app/"
const DEMO_TITLE = "Tallyproof demo: review data extracted from a financial statement"
const DEMO_TEXT =
  "Try the Tallyproof review page in your browser: every check says pass, fail or unknown, with the evidence marked in the PDF."
const DEMO_IMAGE =
  "https://raw.githubusercontent.com/jantursky/tallyproof/main/.github/assets/social-preview-light.png"

const demoPage: Plugin = {
  name: "demo-page",
  transformIndexHtml: (html) => ({
    html: html.replace("<title>Tallyproof</title>", `<title>${DEMO_TITLE}</title>`),
    tags: [
      { tag: "meta", attrs: { name: "description", content: DEMO_TEXT } },
      { tag: "link", attrs: { rel: "canonical", href: DEMO_URL } },
      { tag: "meta", attrs: { property: "og:title", content: DEMO_TITLE } },
      { tag: "meta", attrs: { property: "og:description", content: DEMO_TEXT } },
      { tag: "meta", attrs: { property: "og:url", content: DEMO_URL } },
      { tag: "meta", attrs: { property: "og:image", content: DEMO_IMAGE } },
      { tag: "meta", attrs: { name: "twitter:card", content: "summary_large_image" } },
    ],
  }),
}

const file = (path: string) => fileURLToPath(new URL(path, import.meta.url))

export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    tailwindcss(),
    contentSecurityPolicy,
    ...(mode === "demo" ? [demoPage] : []),
  ],
  resolve: {
    alias: [
      // The demo has no server: the same pages talk to precomputed data.
      ...(mode === "demo"
        ? [{ find: /^@\/lib\/api$/, replacement: file("./src/lib/api.demo.ts") }]
        : []),
      { find: "@", replacement: file("./src") },
    ],
  },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: {
    outDir: mode === "demo" ? "dist-demo" : "dist",
    license: { fileName: "licenses.md" },
    chunkSizeWarningLimit: 1000,
  },
  test: { include: ["src/**/*.test.ts"] },
}))
