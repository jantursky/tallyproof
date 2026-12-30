import { ErrorNotice } from "@/components/error-notice"
import { StatusBadge } from "@/components/status-badge"
import { UploadForm } from "@/features/documents/upload-form"
import { useResource } from "@/hooks/use-resource"
import { documentHref } from "@/hooks/use-route"
import { DEMO, listDocuments, type DocumentSummary } from "@/lib/api"
import { formatDateTime } from "@/lib/format"

function DocumentRow({ document }: { document: DocumentSummary }) {
  return (
    <li>
      <a
        href={documentHref(document.id)}
        className="flex items-center gap-4 px-4 py-3 outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset"
      >
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{document.name}</span>
          <span className="block text-muted-foreground">
            {document.country}, uploaded {formatDateTime(document.created_at)}
          </span>
        </span>
        <StatusBadge status={document.status} />
      </a>
    </li>
  )
}

function DocumentList({ documents }: { documents: DocumentSummary[] }) {
  if (documents.length === 0) {
    return (
      <p className="rounded-xl border p-8 text-center text-muted-foreground">
        No documents yet. Upload a PDF and the JSON extracted from it.
      </p>
    )
  }
  return (
    <ul className="divide-y overflow-hidden rounded-xl border bg-card shadow-xs">
      {documents.map((document) => (
        <DocumentRow key={document.id} document={document} />
      ))}
    </ul>
  )
}

export function DocumentsPage() {
  const { data, error, reload } = useResource(listDocuments)
  return (
    <main className="flex-1 overflow-y-auto">
      <div className="mx-auto grid max-w-3xl gap-6 px-4 py-8">
        <h1 className="text-2xl">Documents</h1>
        {DEMO ? null : <UploadForm />}
        {error ? (
          <ErrorNotice
            title="The documents could not be loaded"
            message={error}
            onRetry={() => void reload()}
          />
        ) : null}
        {data ? <DocumentList documents={data} /> : null}
        {!data && !error ? (
          <p role="status" className="text-muted-foreground">
            Loading documents
          </p>
        ) : null}
        <a
          href="/third-party-notices.txt"
          className="justify-self-start text-xs text-muted-foreground underline underline-offset-4"
        >
          Third-party notices
        </a>
      </div>
    </main>
  )
}
