import { useMemo, useState } from "react"

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { AuditLog } from "@/features/review/audit-log"
import { DocumentChecks } from "@/features/review/document-checks"
import { DocumentPane } from "@/features/review/document-pane"
import { FieldList } from "@/features/review/field-list"
import { ReviewHeader } from "@/features/review/review-header"
import { useReview } from "@/features/review/use-review"
import type { DocumentView } from "@/lib/api"
import { fieldEvidence, firstToReview, resultsByField } from "@/lib/checks"

type ReviewWorkspaceProps = {
  document: DocumentView
  requireReviewer: () => string | null
  onUpdated: (document: DocumentView) => void
  onConflict: () => Promise<boolean>
}

export function ReviewWorkspace({
  document,
  requireReviewer,
  onUpdated,
  onConflict,
}: ReviewWorkspaceProps) {
  const [tab, setTab] = useState("fields")
  const [selected, setSelected] = useState(
    () => firstToReview(document)?.name ?? null
  )
  const [activeEvidence, setActiveEvidence] = useState(0)
  const [request, setRequest] = useState(0)
  const { review, busy, error } = useReview({
    documentId: document.id,
    requireReviewer,
    onUpdated: (next) => {
      setActiveEvidence(0)
      onUpdated(next)
    },
    onConflict,
  })
  const results = useMemo(
    () => resultsByField(document.results),
    [document.results]
  )
  const evidence = useMemo(
    () => fieldEvidence((selected && results.get(selected)) || []),
    [results, selected]
  )
  const field = document.fields.find((item) => item.name === selected)

  function showEvidence(index: number) {
    setActiveEvidence(index)
    setRequest((count) => count + 1)
  }

  function select(name: string) {
    setSelected(name)
    showEvidence(0)
    setTab("fields")
  }

  return (
    <>
      <ReviewHeader document={document} />
      <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] grid-rows-[minmax(0,2fr)_minmax(0,3fr)] lg:grid-cols-[minmax(0,1fr)_26rem] lg:grid-rows-[minmax(0,1fr)]">
        <DocumentPane
          document={document}
          evidence={evidence}
          active={activeEvidence}
          fallbackPage={field?.page ?? null}
          request={request}
        />
        <Tabs
          value={tab}
          onValueChange={setTab}
          className="min-h-0 gap-3 border-t pt-3 lg:border-t-0 lg:border-l"
        >
          <TabsList className="mx-4 w-auto shrink-0">
            <TabsTrigger value="fields">Fields</TabsTrigger>
            <TabsTrigger value="checks">Document checks</TabsTrigger>
            <TabsTrigger value="log">Audit log</TabsTrigger>
          </TabsList>
          <TabsContent value="fields" className="min-h-0">
            <FieldList
              fields={document.fields}
              results={results}
              selected={selected}
              onSelect={select}
              evidence={evidence}
              activeEvidence={activeEvidence}
              onSelectEvidence={showEvidence}
              busy={busy}
              error={error}
              onReview={review}
            />
          </TabsContent>
          <TabsContent value="checks" className="min-h-0">
            <DocumentChecks
              results={document.results}
              onSelectField={select}
            />
          </TabsContent>
          <TabsContent value="log" className="min-h-0">
            <AuditLog documentId={document.id} />
          </TabsContent>
        </Tabs>
      </div>
    </>
  )
}
