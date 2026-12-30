import { CopyPill } from "@/features/documents/copy-pill"
import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"

const INSTALL = "uv add git+https://github.com/jantursky/tallyproof"
const PROMPT =
  "Read https://tallyproof-delta.vercel.app/llms.txt and add checks for data extracted from financial statements to this Python project with Tallyproof."

const LINK =
  "rounded-sm underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring"

/** What only the public demo shows in the top bar. */
export function DemoLinks() {
  return (
    <>
      <a className={`${LINK} max-sm:hidden`} href="https://tallyproof-docs.vercel.app">
        Docs
      </a>
      <a className={`${LINK} max-sm:hidden`} href="https://github.com/jantursky/tallyproof">
        GitHub
      </a>
      <Popover>
        <PopoverTrigger asChild>
          <Button size="sm">Install</Button>
        </PopoverTrigger>
        <PopoverContent align="end" className="grid w-[min(28rem,90vw)] gap-3">
          <p>Run it on your own documents, with no model and no network.</p>
          <div className="flex flex-col items-start gap-2">
            <CopyPill label={INSTALL} prefix="$" text={INSTALL} />
            <CopyPill label="Copy prompt for AI" text={PROMPT} />
          </div>
          <p className="flex gap-4 sm:hidden">
            <a className={LINK} href="https://tallyproof-docs.vercel.app">
              Docs
            </a>
            <a className={LINK} href="https://github.com/jantursky/tallyproof">
              GitHub
            </a>
          </p>
        </PopoverContent>
      </Popover>
    </>
  )
}
