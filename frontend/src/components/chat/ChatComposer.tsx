import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { Button } from "@/components/ui/button"

type ChatComposerProps = {
  value: string
  onChange: (value: string) => void
  onSubmit: () => void
  disabled: boolean
  isStreaming: boolean
  placeholder?: string
}

export function ChatComposer({
  value,
  onChange,
  onSubmit,
  disabled,
  isStreaming,
  placeholder = "Ask about SEC filings…",
}: ChatComposerProps) {
  const canSend = value.trim().length > 0 && !disabled

  return (
    <form
      className="border-t border-border bg-background p-4"
      onSubmit={(event) => {
        event.preventDefault()
        if (!canSend) {
          return
        }
        onSubmit()
      }}
    >
      <div className="mx-auto flex max-w-3xl gap-2">
        <Textarea
          value={value}
          onChange={(event) => {
            onChange(event.target.value)
          }}
          placeholder={placeholder}
          rows={2}
          disabled={disabled}
          className="min-h-[2.75rem] resize-none"
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault()
              if (canSend) {
                onSubmit()
              }
            }
          }}
        />
        <Button type="submit" disabled={!canSend}>
          {isStreaming ? <Spinner className="size-4" /> : "Send"}
        </Button>
      </div>
    </form>
  )
}