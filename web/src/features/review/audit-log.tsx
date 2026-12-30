import { Link2, Link2Off } from "lucide-react"
import { useCallback } from "react"

import { ErrorNotice } from "@/components/error-notice"
import { useResource } from "@/hooks/use-resource"
import { getLog, type LogEntry } from "@/lib/api"
import { formatDateTime } from "@/lib/format"

const ACTIONS: Record<string, string> = {
  upload: "Uploaded",
  confirm: "Confirmed",
  correct: "Corrected",
}

function ChainStatus({ intact }: { intact: boolean }) {
  return (
    <div
      role="status"
      className={`flex gap-3 rounded-lg px-3 py-2 ${
        intact ? "bg-pass-surface text-pass" : "bg-fail-surface text-fail"
      }`}
    >
      {intact ? (
        <Link2 aria-hidden className="mt-0.5 size-4 shrink-0" />
      ) : (
        <Link2Off aria-hidden className="mt-0.5 size-4 shrink-0" />
      )}
      <div>
        <p className="font-medium">{intact ? "Chain intact" : "Chain broken"}</p>
        <p className="text-tertiary-foreground">
          {intact
            ? "Every entry matches the hash of the one before it. Removing the newest entries or rebuilding the whole log would not show."
            : "An entry or the uploaded files were changed outside the review service."}
        </p>
      </div>
    </div>
  )
}

function Entry({ entry }: { entry: LogEntry }) {
  return (
    <li className="grid gap-0.5 py-3">
      <p className="flex flex-wrap justify-between gap-x-4">
        <span>
          <span className="font-medium">
            {ACTIONS[entry.action] ?? entry.action}
          </span>{" "}
          {entry.field}
        </span>
        <time dateTime={entry.at} className="text-muted-foreground">
          {formatDateTime(entry.at)}
        </time>
      </p>
      {entry.action === "correct" ? (
        <p className="break-words tabular-nums">
          From {entry.old} to {entry.new}
        </p>
      ) : null}
      {entry.action === "confirm" ? (
        <p className="break-words tabular-nums">{entry.new}</p>
      ) : null}
      <p className="flex flex-wrap justify-between gap-x-4 text-xs text-muted-foreground">
        <span>{entry.reviewer ? `By ${entry.reviewer}` : null}</span>
        <span className="font-mono" title={entry.hash}>
          {entry.hash.slice(0, 12)}
        </span>
      </p>
    </li>
  )
}

export function AuditLog({ documentId }: { documentId: number }) {
  const load = useCallback(
    (signal: AbortSignal) => getLog(documentId, signal),
    [documentId]
  )
  const { data, error, reload } = useResource(load)
  return (
    <div className="grid h-full content-start gap-2 overflow-y-auto px-4 pb-4">
      {error ? (
        <ErrorNotice
          title="The log could not be loaded"
          message={error}
          onRetry={() => void reload()}
        />
      ) : null}
      {data ? (
        <>
          <ChainStatus intact={data.intact} />
          <ol className="divide-y" aria-label="Log entries">
            {data.entries.toReversed().map((entry) => (
              <Entry key={entry.hash} entry={entry} />
            ))}
          </ol>
        </>
      ) : null}
    </div>
  )
}
