import { StatusBadge } from "@/components/status-badge"
import type { CheckResult } from "@/lib/api"

export const CHECK_LABELS: Record<string, string> = {
  source: "Printed in the document",
  position: "Row and column",
  format: "Number and date format",
  identifier: "Identifier",
  script: "Alphabet",
  sum: "Sums",
  exclusive: "Rows that exclude each other",
  unit: "Unit",
  period: "Period",
  form: "Form",
  invoice: "Invoice",
  vat_rate: "VAT rate",
  vat_tax: "VAT amount",
  account: "Account number",
  iban_account: "IBAN and account",
  variable_symbol: "Variable symbol",
}

export const checkLabel = (check: string) => CHECK_LABELS[check] ?? check

type CheckResultRowProps = {
  result: CheckResult
  /** Hidden where a heading already names the check. */
  showLabel?: boolean
  children?: React.ReactNode
}

export function CheckResultRow({
  result,
  showLabel = false,
  children,
}: CheckResultRowProps) {
  return (
    <li className="flex items-start gap-3">
      <div className="min-w-0 flex-1">
        {showLabel ? (
          <p className="font-medium">{checkLabel(result.check)}</p>
        ) : null}
        <p className="break-words text-tertiary-foreground">{result.message}</p>
        <p className="font-mono text-xs text-muted-foreground">
          {result.reason}
        </p>
        {children}
      </div>
      <StatusBadge status={result.status} />
    </li>
  )
}
