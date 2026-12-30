import { DEMO_CORRECTIONS } from "@/lib/api"

const LINK = "font-medium underline underline-offset-4"

/** Says what the demo is, and what to try in it. */
export function DemoNotice() {
  return (
    <aside
      aria-label="About this demo"
      className="shrink-0 border-b bg-muted px-4 py-2 text-tertiary-foreground"
    >
      Demo with invented data, running in your browser. Nothing is uploaded and a
      reload starts over. Two values are wrong on purpose: correct{" "}
      {Object.entries(DEMO_CORRECTIONS).map(([name, value], index) => (
        <span key={name}>
          {index > 0 ? " and " : ""}
          <code className="break-all">{name}</code> to{" "}
          <code className="break-all">{value}</code>
        </span>
      ))}
      .{" "}
      <a className={LINK} href="https://tallyproof-docs.vercel.app">
        Docs
      </a>
      {" · "}
      <a className={LINK} href="https://github.com/jantursky/tallyproof">
        GitHub
      </a>
    </aside>
  )
}
