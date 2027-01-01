import type { Evidence } from "@/lib/api"
import { cn } from "@/lib/utils"

type EvidenceListProps = {
  evidence: Evidence[]
  /** Page the extraction gives for the value. */
  statedPage: number | null
  active: number
  onSelect: (index: number) => void
}

export function EvidenceList({
  evidence,
  statedPage,
  active,
  onSelect,
}: EvidenceListProps) {
  if (evidence.length === 0) {
    return (
      <p className="text-muted-foreground">
        Nothing to highlight in the document.
        {statedPage ? ` The extraction points to page ${statedPage}.` : null}
      </p>
    )
  }
  return (
    <ul className="flex flex-wrap gap-2" aria-label="Found in the document">
      {evidence.map((item, index) => (
        <li key={index}>
          <button
            type="button"
            aria-pressed={index === active}
            onClick={() => onSelect(index)}
            className={cn(
              "rounded-full border px-3 py-1 text-left text-xs tabular-nums outline-none hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring",
              index === active && "border-foreground"
            )}
          >
            Page {item.page}: {item.role ? `${item.role} ` : ""}
            {item.text}
          </button>
        </li>
      ))}
    </ul>
  )
}
