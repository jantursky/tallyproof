import { useCallback } from "react"

import { ErrorNotice } from "@/components/error-notice"
import { ReviewWorkspace } from "@/features/review/review-workspace"
import { useResource } from "@/hooks/use-resource"
import { getDocument } from "@/lib/api"

type ReviewPageProps = {
  documentId: number
  requireReviewer: () => string | null
  titleSlot: HTMLElement | null
}

export function ReviewPage({
  documentId,
  requireReviewer,
  titleSlot,
}: ReviewPageProps) {
  const load = useCallback(
    (signal: AbortSignal) => getDocument(documentId, signal),
    [documentId]
  )
  const { data, error, reload, setData } = useResource(load)

  return (
    <main className="flex min-h-0 flex-1 flex-col">
      {error ? (
        <div className="p-4">
          <ErrorNotice
            title="The document could not be loaded"
            message={error}
            onRetry={() => void reload()}
          />
        </div>
      ) : null}
      {data ? (
        <ReviewWorkspace
          document={data}
          requireReviewer={requireReviewer}
          titleSlot={titleSlot}
          onUpdated={setData}
          onConflict={reload}
        />
      ) : null}
      {!data && !error ? (
        <p role="status" className="p-4 text-muted-foreground">
          Loading the document
        </p>
      ) : null}
    </main>
  )
}
