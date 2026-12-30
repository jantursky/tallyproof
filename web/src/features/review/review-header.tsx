import { ArrowLeft } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { DocumentView } from "@/lib/api"

/** The open document, as it is named in the top bar. */
export function ReviewHeader({ document }: { document: DocumentView }) {
  return (
    <div className="flex min-w-0 items-center gap-2">
      <Button asChild variant="ghost" size="icon-sm">
        <a href="#/" aria-label="Back to documents">
          <ArrowLeft />
        </a>
      </Button>
      <h1 className="min-w-0 truncate text-base">{document.name}</h1>
      <span className="shrink-0 text-muted-foreground max-md:hidden">
        {document.country}
        {document.unit === null || document.unit === 1
          ? null
          : `, unit ${document.unit}`}
      </span>
    </div>
  )
}
