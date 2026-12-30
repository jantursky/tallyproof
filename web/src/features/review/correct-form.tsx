import { useId, useState } from "react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import type { FieldType, ReviewedField } from "@/lib/api"

const HINTS: Partial<Record<FieldType, string>> = {
  amount: "Digits, a dot for decimals and a leading minus, for example -1234.56",
  date: "Year, month and day, for example 2025-12-31",
}

type CorrectFormProps = {
  field: ReviewedField
  busy: boolean
  onSave: (value: string) => void
  onCancel: () => void
}

export function CorrectForm({ field, busy, onSave, onCancel }: CorrectFormProps) {
  const id = useId()
  const [value, setValue] = useState(field.value)
  const hint = HINTS[field.type]
  return (
    <form
      className="grid gap-2"
      onSubmit={(event) => {
        event.preventDefault()
        onSave(value)
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") onCancel()
      }}
    >
      <label htmlFor={id} className="font-medium">
        Correct value
      </label>
      <Input
        id={id}
        autoFocus
        required
        maxLength={1000}
        autoComplete="off"
        value={value}
        aria-describedby={hint ? `${id}-hint` : undefined}
        onFocus={(event) => event.target.select()}
        onChange={(event) => setValue(event.target.value)}
      />
      {hint ? (
        <p id={`${id}-hint`} className="text-xs text-muted-foreground">
          {hint}
        </p>
      ) : null}
      <div className="flex gap-2">
        <Button
          type="submit"
          size="sm"
          disabled={busy || value.trim() === field.value}
        >
          Save correction
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
