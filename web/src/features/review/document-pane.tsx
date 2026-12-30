import { useCallback, useEffect, useRef, useState } from "react"

import {
  PDFViewer,
  type PDFViewerHandle,
  type PDFViewerPageOverlayProps,
} from "@/components/extend/pdf-viewer"
import { pdfUrl, type DocumentView, type Evidence } from "@/lib/api"
import { toPercentBox } from "@/lib/checks"
import { cn } from "@/lib/utils"

type DocumentPaneProps = {
  document: DocumentView
  evidence: Evidence[]
  active: number
  /** Page to show when there is no evidence to point at. */
  fallbackPage: number | null
  /** Changes every time the reviewer asks to see the evidence. */
  request: number
}

export function DocumentPane({
  document: { id, name, pages },
  evidence,
  active,
  fallbackPage,
  request,
}: DocumentPaneProps) {
  const viewer = useRef<PDFViewerHandle>(null)
  const [ready, setReady] = useState(false)
  const markReady = useCallback(() => setReady(true), [])
  const target = evidence[active]
  const page = target?.page ?? fallbackPage
  const box = target?.box ?? null

  useEffect(() => {
    if (!ready || page === null) return
    const size = pages[page - 1]
    if (box && size) {
      const rotation = viewer.current?.getStoredRotation(page)
      viewer.current?.scrollToPageArea(page, toPercentBox(box, size, rotation))
    } else {
      viewer.current?.scrollToPage(page)
    }
  }, [ready, page, box, pages, request])

  const renderOverlay = useCallback(
    ({ pageNumber, storedRotation }: PDFViewerPageOverlayProps) => {
      const size = pages[pageNumber - 1]
      if (!size) return null
      return evidence.map((item, index) => {
        if (item.page !== pageNumber || !item.box) return null
        const area = toPercentBox(item.box, size, storedRotation)
        return (
          <div
            key={index}
            data-testid="highlight"
            data-active={index === active}
            className={cn(
              "pointer-events-none absolute z-10 -m-0.5 box-content rounded-[2px] p-0.5",
              // The page is white in both themes, so these colours are fixed.
              index === active
                ? "bg-[#f5c400]/30 outline-2 outline-[#262626]"
                : "bg-[#f5c400]/15 outline-1 outline-[#686868] outline-dashed"
            )}
            style={{
              left: `${area.left}%`,
              top: `${area.top}%`,
              width: `${area.width}%`,
              height: `${area.height}%`,
            }}
          />
        )
      })
    },
    [pages, evidence, active]
  )

  return (
    <section aria-label="Document" className="min-h-0 min-w-0">
      <PDFViewer
        ref={viewer}
        src={pdfUrl(id)}
        fileName={name}
        defaultZoom="fit-width"
        showUpload={false}
        renderPageOverlay={renderOverlay}
        onLayoutReady={markReady}
      />
    </section>
  )
}
