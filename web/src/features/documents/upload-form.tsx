import { useState, type FormEvent } from "react"

import { ErrorNotice } from "@/components/error-notice"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { documentHref } from "@/hooks/use-route"
import { uploadDocument } from "@/lib/api"

function FileField(props: { name: string; label: string; accept: string }) {
  return (
    <div className="grid min-w-0 flex-1 gap-1">
      <label htmlFor={`upload-${props.name}`} className="font-medium">
        {props.label}
      </label>
      <Input
        id={`upload-${props.name}`}
        name={props.name}
        type="file"
        accept={props.accept}
        required
      />
    </div>
  )
}

export function UploadForm() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true)
    setError(null)
    try {
      const created = await uploadDocument(
        data.get("pdf") as File,
        data.get("extraction") as File
      )
      location.hash = documentHref(created.id)
    } catch (failure) {
      setError((failure as Error).message)
      setBusy(false)
    }
  }

  return (
    <form
      onSubmit={(event) => void submit(event)}
      className="grid gap-4 rounded-xl border bg-card p-4 shadow-xs"
    >
      <h2 className="text-base">Upload a document</h2>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
        <FileField name="pdf" label="PDF" accept="application/pdf,.pdf" />
        <FileField
          name="extraction"
          label="Extraction (JSON)"
          accept="application/json,.json"
        />
        <Button type="submit" disabled={busy}>
          {busy ? "Checking" : "Upload"}
        </Button>
      </div>
      {error ? <ErrorNotice title="Upload failed" message={error} /> : null}
    </form>
  )
}
