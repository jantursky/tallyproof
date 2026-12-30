import { readFileSync } from "node:fs"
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

const file = (path: string) => fileURLToPath(new URL(path, import.meta.url))

const { version } = JSON.parse(readFileSync(file("./package.json"), "utf8")) as {
  version: string
}

const DEMO_JSON_LD = {
  "@context": "https://schema.org",
  "@type": "SoftwareSourceCode",
  name: "Tallyproof",
  description: DEMO_TEXT,
  version,
  programmingLanguage: "Python",
  license: "https://opensource.org/license/mit",
  codeRepository: "https://github.com/jantursky/tallyproof",
  url: DEMO_URL,
  author: { "@type": "Person", name: "Jan Tursky", url: "https://jantursky.com" },
}

/** Files that only the public demo serves. */
const DEMO_FILES: Record<string, () => string | Buffer> = {
  "llms.txt": () => readFileSync(file("./demo/llms.txt")),
  "apple-touch-icon.png": () =>
    readFileSync(file("../apps/docs/public/apple-touch-icon.png")),
  "robots.txt": () => `User-agent: *\nAllow: /\nSitemap: ${DEMO_URL}sitemap.xml\n`,
  "sitemap.xml": () =>
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${DEMO_URL}</loc></url></urlset>\n`,
}

// Crawlers that run no JavaScript still get the description and the command.
const DEMO_NOSCRIPT = `<noscript><h1>${DEMO_TITLE}</h1><p>${DEMO_TEXT}</p><pre>uv add git+https://github.com/jantursky/tallyproof</pre><p><a href="/llms.txt">llms.txt</a> · <a href="https://tallyproof-docs.vercel.app">Documentation</a> · <a href="https://github.com/jantursky/tallyproof">GitHub</a></p></noscript>`

const demoPage: Plugin = {
  name: "demo-page",
  generateBundle() {
    for (const [fileName, content] of Object.entries(DEMO_FILES)) {
      this.emitFile({ type: "asset", fileName, source: content() })
    }
  },
  transformIndexHtml: (html) => ({
    html: html
      .replace("<title>Tallyproof</title>", `<title>${DEMO_TITLE}</title>`)
      .replace('<div id="root"></div>', `<div id="root"></div>${DEMO_NOSCRIPT}`),
    tags: [
      { tag: "link", attrs: { rel: "apple-touch-icon", href: "/apple-touch-icon.png" } },
      {
        tag: "script",
        attrs: { type: "application/ld+json" },
        children: JSON.stringify(DEMO_JSON_LD),
      },
      { tag: "meta", attrs: { name: "description", content: DEMO_TEXT } },
      // Search console ownership. The tags must stay, or verification lapses.
      {
        tag: "meta",
        attrs: {
          name: "google-site-verification",
          content: "P34Boxaj5G7j78bWflx1tyoRBMkodNqIJ6tMtGDKHLE",
        },
      },
      {
        tag: "meta",
        attrs: { name: "msvalidate.01", content: "AF160BCB80265378A629E6DDC77BF40C" },
      },
      { tag: "link", attrs: { rel: "canonical", href: DEMO_URL } },
      { tag: "meta", attrs: { property: "og:title", content: DEMO_TITLE } },
      { tag: "meta", attrs: { property: "og:description", content: DEMO_TEXT } },
      { tag: "meta", attrs: { property: "og:url", content: DEMO_URL } },
      { tag: "meta", attrs: { property: "og:image", content: DEMO_IMAGE } },
      { tag: "meta", attrs: { name: "twitter:card", content: "summary_large_image" } },
    ],
  }),
}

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
