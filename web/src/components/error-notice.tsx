import { CircleAlert } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"

type ErrorNoticeProps = {
  title: string
  message: string
  onRetry?: () => void
}

export function ErrorNotice({ title, message, onRetry }: ErrorNoticeProps) {
  return (
    <Alert>
      <CircleAlert className="text-fail" />
      <AlertTitle>{title}</AlertTitle>
      <AlertDescription className="min-w-0">
        <p className="max-w-full break-words whitespace-pre-wrap">{message}</p>
        {onRetry ? (
          <Button className="mt-2" variant="outline" size="sm" onClick={onRetry}>
            Try again
          </Button>
        ) : null}
      </AlertDescription>
    </Alert>
  )
}
