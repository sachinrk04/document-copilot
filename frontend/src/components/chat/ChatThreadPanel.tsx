import { useEffect, useMemo, useState } from "react"
import { useChat } from "@ai-sdk/react"
import type { UIMessage } from "ai"

import { ChatComposer } from "@/components/chat/ChatComposer"
import { ChatMessageList } from "@/components/chat/ChatMessageList"
import { Spinner } from "@/components/ui/spinner"
import { api, ApiError, type ChatUiMessage } from "@/lib/api"
import { createChatTransport } from "@/lib/chat-transport"

type ChatThreadPanelProps = {
  threadId: string
  onThreadUpdated: () => void
}

function toUiMessages(messages: ChatUiMessage[]): UIMessage[] {
  return messages.map((message) => ({
    id: message.id,
    role: message.role,
    parts: message.parts as UIMessage["parts"],
  }))
}

export function ChatThreadPanel({ threadId, onThreadUpdated }: ChatThreadPanelProps) {
  const [initialMessages, setInitialMessages] = useState<UIMessage[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    void api
      .getMessages(threadId)
      .then((stored) => {
        if (!cancelled) {
          setInitialMessages(toUiMessages(stored))
          setLoadError(null)
        }
      })
      .catch((cause: unknown) => {
        if (cancelled) {
          return
        }
        if (cause instanceof ApiError) {
          setLoadError(cause.message)
          return
        }
        setLoadError("Could not load this conversation.")
      })

    return () => {
      cancelled = true
    }
  }, [threadId])

  if (loadError) {
    return (
      <div className="flex flex-1 items-center justify-center p-6 text-sm text-destructive">
        {loadError}
      </div>
    )
  }

  if (initialMessages === null) {
    return (
      <div className="flex flex-1 items-center justify-center gap-2 text-sm text-muted-foreground">
        <Spinner />
        Loading conversation…
      </div>
    )
  }

  return (
    <ChatThreadConversation
      key={threadId}
      threadId={threadId}
      initialMessages={initialMessages}
      onThreadUpdated={onThreadUpdated}
    />
  )
}

type ChatThreadConversationProps = {
  threadId: string
  initialMessages: UIMessage[]
  onThreadUpdated: () => void
}

function ChatThreadConversation({
  threadId,
  initialMessages,
  onThreadUpdated,
}: ChatThreadConversationProps) {
  const transport = useMemo(() => createChatTransport(), [])
  const [input, setInput] = useState("")

  const { messages, sendMessage, status, error } = useChat({
    id: threadId,
    messages: initialMessages,
    transport,
    onFinish: () => {
      onThreadUpdated()
    },
  })

  const isBusy = status === "submitted" || status === "streaming"
  const chatError = error?.message

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <p className="px-4 py-8 text-center text-sm text-muted-foreground">
            Ask a question about the filing corpus. Answers are stubbed until retrieval is wired.
          </p>
        ) : (
          <ChatMessageList messages={messages} />
        )}
        {isBusy ? (
          <div className="flex items-center gap-2 px-4 pb-4 text-xs text-muted-foreground">
            <Spinner className="size-3" />
            Assistant is responding…
          </div>
        ) : null}
        {chatError ? (
          <p className="px-4 pb-4 text-sm text-destructive">{chatError}</p>
        ) : null}
      </div>
      <ChatComposer
        value={input}
        onChange={setInput}
        disabled={isBusy}
        isStreaming={isBusy}
        onSubmit={() => {
          const text = input.trim()
          if (!text || isBusy) {
            return
          }
          setInput("")
          void sendMessage({ text })
        }}
      />
    </div>
  )
}