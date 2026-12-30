/** Above this many marks the strokes can no longer be counted. */
const LIMIT = 40

const STEP = 8
const GROUP = 46

type TallyProps = { passed: number; failed: number; unknown: number }

/** Tally marks as in the logo: passed values are struck through in groups of five. */
export function Tally({ passed, failed, unknown }: TallyProps) {
  const total = passed + failed + unknown
  if (total === 0 || total > LIMIT) return null
  const x = (index: number) =>
    2 + Math.floor(index / 5) * GROUP + (index % 5) * STEP
  const color = (index: number) => {
    if (index < passed) return "stroke-(--logo-bars)"
    return index < passed + failed ? "stroke-fail" : "stroke-unknown"
  }
  return (
    <svg
      aria-hidden
      width={x(total - 1) + 6}
      height={24}
      className="max-w-full overflow-visible"
      strokeWidth={2.5}
      strokeLinecap="round"
    >
      {Array.from({ length: total }, (_, index) =>
        // The fifth passed mark of a group is the stroke across the other four.
        index < passed && index % 5 === 4 ? (
          <path
            key={index}
            className="stroke-(--logo-check)"
            d={`M${x(index - 4) - 3} 17L${x(index - 1) + 4} 7`}
          />
        ) : (
          <path key={index} className={color(index)} d={`M${x(index)} 3V21`} />
        )
      )}
    </svg>
  )
}
