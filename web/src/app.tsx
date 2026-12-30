import { useRef, useState } from "react"

import { Header } from "@/components/header"
import { DocumentsPage } from "@/features/documents/documents-page"
import { ReviewPage } from "@/features/review/review-page"
import { useDocumentId } from "@/hooks/use-route"
import { useStored } from "@/hooks/use-stored"

export function App() {
  const documentId = useDocumentId()
  const [reviewer, setReviewer] = useStored("tallyproof.reviewer", "")
  const [reviewerMissing, setReviewerMissing] = useState(false)
  const reviewerInput = useRef<HTMLInputElement>(null)

  function requireReviewer(): string | null {
    const name = reviewer.trim()
    if (name) return name
    setReviewerMissing(true)
    reviewerInput.current?.focus()
    return null
  }

  return (
    <div className="flex h-dvh flex-col">
      <Header
        reviewer={reviewer}
        reviewerInput={reviewerInput}
        reviewerMissing={reviewerMissing}
        onReviewerChange={(name) => {
          setReviewer(name)
          setReviewerMissing(false)
        }}
      />
      {documentId === null ? (
        <DocumentsPage />
      ) : (
        <ReviewPage
          key={documentId}
          documentId={documentId}
          requireReviewer={requireReviewer}
        />
      )}
    </div>
  )
}
