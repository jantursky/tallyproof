import { ArrowLeft, Download } from "lucide-react"
import { useState } from "react"

import { StatusBadge } from "@/components/status-badge"
import { Button } from "@/components/ui/button"
import { getExport, type DocumentView } from "@/lib/api"
import { downloadBlob } from "@/lib/download"

export function ReviewHeader({ document }: { document: DocumentView }) {
  const [error, setError] = useState<string | null>(null)

  async function exportJson() {
    setError(null)
    try {
      const name = document.name.replace(/\.pdf$/i, "")
      downloadBlob(await getExport(document.id), `${name}.json`)
    } catch (failure) {
      setError((failure as Error).message)
    }
  }

  return (
    <div className="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1 border-b px-4 py-2">
      <Button asChild variant="ghost" size="icon-sm" className="-ml-2">
        <a href="#/" aria-label="Back to documents">
          <ArrowLeft />
        </a>
      </Button>
      <h1 className="min-w-0 truncate text-base">{document.name}</h1>
      <StatusBadge status={document.status} />
      <span className="text-muted-foreground max-sm:hidden">
        {document.country}
        {document.unit === null ? null : `, unit ${document.unit}`}
      </span>
      <Button
        variant="outline"
        size="sm"
        className="ml-auto"
        onClick={() => void exportJson()}
      >
        <Download />
        Export<span className="max-sm:sr-only"> JSON</span>
      </Button>
      {error ? (
        <p role="alert" className="w-full text-fail">
          Export failed. {error}
        </p>
      ) : null}
    </div>
  )
}
