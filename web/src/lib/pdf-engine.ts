import { FontCharset, type PdfEngine } from "@embedpdf/models"
import wasmUrl from "@embedpdf/pdfium/pdfium.wasm?url"

import notoBold from "../../node_modules/@embedpdf/fonts-latin/fonts/NotoSans-Bold.ttf?url"
import notoBoldItalic from "../../node_modules/@embedpdf/fonts-latin/fonts/NotoSans-BoldItalic.ttf?url"
import notoItalic from "../../node_modules/@embedpdf/fonts-latin/fonts/NotoSans-Italic.ttf?url"
import notoRegular from "../../node_modules/@embedpdf/fonts-latin/fonts/NotoSans-Regular.ttf?url"

let sharedEngine: Promise<PdfEngine> | null = null

// The engine runs in a blob worker, where relative URLs do not resolve.
function absolute(url: string) {
  return new URL(url, window.location.href).href
}

// Used when a PDF does not embed its fonts. Without this setting the engine
// downloads fallback fonts from a public CDN.
function fallbackFonts() {
  const latin = [
    { url: absolute(notoRegular), weight: 400 },
    { url: absolute(notoItalic), weight: 400, italic: true },
    { url: absolute(notoBold), weight: 700 },
    { url: absolute(notoBoldItalic), weight: 700, italic: true },
  ]
  return { fonts: { [FontCharset.ANSI]: latin }, defaultFont: latin }
}

export function loadSharedPdfEngine() {
  sharedEngine ??= import("@embedpdf/engines/pdfium-worker-engine").then(
    ({ createPdfiumEngine }) =>
      createPdfiumEngine(absolute(wasmUrl), { fontFallback: fallbackFonts() })
  )
  return sharedEngine
}
