import { ArrowLeft, Download } from "lucide-react"
import { useMemo, useState } from "react"
import { createPortal } from "react-dom"

import { Button } from "@/components/ui/button"
import { AuditLog } from "@/features/review/audit-log"
import { DocumentChecks } from "@/features/review/document-checks"
import { DocumentPane } from "@/features/review/document-pane"
import { FieldList } from "@/features/review/field-list"
import { ReviewHeader } from "@/features/review/review-header"
import { ReviewQueue } from "@/features/review/review-queue"
import { useReview } from "@/features/review/use-review"
import { DEMO_EVIDENCE, getExport, type DocumentView } from "@/lib/api"
import {
  documentChecks,
  fieldEvidence,
  resultsByField,
  reviewQueue,
} from "@/lib/checks"
import { downloadBlob } from "@/lib/download"

type ReviewWorkspaceProps = {
  document: DocumentView
  /** Where the document's name goes in the top bar. */
  titleSlot: HTMLElement | null
  requireReviewer: () => string | null
  onUpdated: (document: DocumentView) => void
  onConflict: () => Promise<boolean>
}

type View = "queue" | "all" | "checks" | "log"

const TITLES = {
  all: "All values",
  checks: "Document checks",
  log: "Audit log",
}

const LINK =
  "rounded-sm underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring aria-pressed:font-medium aria-pressed:underline"

export function ReviewWorkspace({
  document,
  titleSlot,
  requireReviewer,
  onUpdated,
  onConflict,
}: ReviewWorkspaceProps) {
  const results = useMemo(
    () => resultsByField(document.results),
    [document.results]
  )
  const [view, setView] = useState<View>("queue")
  const [selected, setSelected] = useState(
    () =>
      reviewQueue(document.fields, results).tasks[0]?.name ??
      document.fields[0]?.name ??
      null
  )
  const [activeEvidence, setActiveEvidence] = useState(0)
  const [request, setRequest] = useState(0)
  const [exportError, setExportError] = useState<string | null>(null)
  const { review, busy, error } = useReview({
    documentId: document.id,
    requireReviewer,
    onUpdated: (next) => {
      setActiveEvidence(0)
      onUpdated(next)
    },
    onConflict,
  })
  const evidence = useMemo(() => {
    if (!selected) return []
    const found = fieldEvidence(results.get(selected) ?? [])
    return found.length > 0 ? found : (DEMO_EVIDENCE[selected] ?? [])
  }, [results, selected])
  const others = useMemo(
    () =>
      [...documentChecks(document.results).values()]
        .flat()
        .filter((result) =>
          result.fields.every((name) => name.startsWith("period."))
        ),
    [document.results]
  )
  const field = document.fields.find((item) => item.name === selected)

  function showEvidence(index: number) {
    setActiveEvidence(index)
    setRequest((count) => count + 1)
  }

  function select(name: string) {
    setSelected(name)
    showEvidence(0)
  }

  async function exportJson() {
    setExportError(null)
    try {
      const name = document.name.replace(/\.pdf$/i, "")
      downloadBlob(await getExport(document.id), `${name}.json`)
    } catch (failure) {
      setExportError((failure as Error).message)
    }
  }

  const detail = {
    evidence,
    activeEvidence,
    onSelectEvidence: showEvidence,
    busy,
    error,
    onReview: review,
  }
  const toggle = (target: View) =>
    setView((current) => (current === target ? "queue" : target))

  return (
    <>
      {titleSlot
        ? createPortal(<ReviewHeader document={document} />, titleSlot)
        : null}
      <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] grid-rows-[minmax(0,2fr)_minmax(0,3fr)] lg:grid-cols-[minmax(0,1fr)_30rem] lg:grid-rows-[minmax(0,1fr)] xl:grid-cols-[minmax(0,1fr)_36rem]">
        <DocumentPane
          document={document}
          evidence={evidence}
          active={activeEvidence}
          fallbackPage={field?.page ?? null}
          request={request}
        />
        <div className="flex min-h-0 flex-col border-t lg:border-t-0 lg:border-l">
          {view === "queue" ? (
            <ReviewQueue
              {...detail}
              fields={document.fields}
              results={results}
              others={others}
              selected={selected}
              onSelect={select}
              onShowAll={() => setView("all")}
            />
          ) : (
            <>
              <div className="flex shrink-0 items-center gap-2 px-4 py-3">
                <Button
                  variant="ghost"
                  size="icon-sm"
                  aria-label="Back to the review queue"
                  onClick={() => setView("queue")}
                >
                  <ArrowLeft />
                </Button>
                <h2 className="text-base font-semibold">{TITLES[view]}</h2>
              </div>
              <div className="min-h-0 flex-1">
                {view === "all" ? (
                  <FieldList
                    {...detail}
                    fields={document.fields}
                    results={results}
                    selected={selected}
                    onSelect={select}
                  />
                ) : view === "checks" ? (
                  <DocumentChecks
                    results={document.results}
                    onSelectField={(name) => {
                      select(name)
                      setView("all")
                    }}
                  />
                ) : (
                  <AuditLog documentId={document.id} />
                )}
              </div>
            </>
          )}
          <div className="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-1 border-t px-4 py-3">
            <button
              type="button"
              aria-pressed={view === "log"}
              className={LINK}
              onClick={() => toggle("log")}
            >
              Audit log
            </button>
            <button
              type="button"
              aria-pressed={view === "checks"}
              className={LINK}
              onClick={() => toggle("checks")}
            >
              Document checks
            </button>
            <button
              type="button"
              className={`${LINK} inline-flex items-center gap-1.5`}
              onClick={() => void exportJson()}
            >
              <Download aria-hidden className="size-4" />
              Export JSON
            </button>
            <span className="ml-auto text-xs text-muted-foreground max-sm:hidden">
              <kbd className="rounded-sm border px-1.5 py-0.5 font-mono">↑↓</kbd>{" "}
              Move
            </span>
            {exportError ? (
              <p role="alert" className="w-full text-fail">
                Export failed. {exportError}
              </p>
            ) : null}
          </div>
        </div>
      </div>
    </>
  )
}
