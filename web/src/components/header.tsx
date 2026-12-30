import type { RefObject } from "react"

import { ThemeMenu } from "@/components/theme-menu"
import { Input } from "@/components/ui/input"
import { DemoLinks } from "@/features/documents/demo-links"
import { DEMO } from "@/lib/api"

type HeaderProps = {
  reviewer: string
  reviewerInput: RefObject<HTMLInputElement | null>
  reviewerMissing: boolean
  onReviewerChange: (name: string) => void
  /** The open document names itself here. */
  titleSlot: (element: HTMLDivElement | null) => void
}

export function Header({
  reviewer,
  reviewerInput,
  reviewerMissing,
  onReviewerChange,
  titleSlot,
}: HeaderProps) {
  return (
    <header className="flex h-16 shrink-0 items-center gap-3 border-b px-4">
      <a
        href="#/"
        className="flex items-center gap-2 rounded-sm text-base font-semibold tracking-[-0.025em] outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <svg viewBox="31.5 53 142 142" className="size-6" aria-hidden="true">
          <path className="fill-(--logo-bars)" d="M57 78L73 69V136L62 143L57 140ZM82 78L98 69V120L82 130ZM82 167L98 154V170L82 179ZM107 78L123 69V104L107 113ZM107 146L123 133V170L107 179ZM132 78L148 69V87L132 97ZM132 127L148 113V170L132 179Z" />
          <path className="fill-(--logo-check)" d="M34 132L62 149L170 80L171 87L60 178Z" />
        </svg>
        <span className="max-sm:sr-only">Tallyproof</span>
      </a>
      <div ref={titleSlot} className="min-w-0 border-l pl-2 empty:hidden" />
      {DEMO ? (
        <>
          <p className="truncate text-muted-foreground max-lg:hidden">
            Demo with invented data, nothing is uploaded
          </p>
          <div className="ml-auto flex items-center gap-4">
            <DemoLinks />
          </div>
        </>
      ) : (
        <div className="relative ml-auto flex items-center gap-2">
        <label htmlFor="reviewer" className="text-muted-foreground max-sm:sr-only">
          Reviewer
        </label>
        <Input
          ref={reviewerInput}
          id="reviewer"
          className="h-8 w-36 sm:w-48"
          placeholder="Your name"
          autoComplete="name"
          maxLength={100}
          value={reviewer}
          aria-invalid={reviewerMissing}
          aria-describedby={reviewerMissing ? "reviewer-error" : undefined}
          onChange={(event) => onReviewerChange(event.target.value)}
        />
        {reviewerMissing ? (
          <p
            id="reviewer-error"
            role="alert"
            className="absolute top-full right-0 z-40 mt-1 rounded-sm border bg-card px-2 py-1 text-xs whitespace-nowrap text-fail shadow-md"
          >
            Enter your name first. It goes into the audit log.
          </p>
        ) : null}
      </div>
      )}
      <ThemeMenu />
    </header>
  )
}
