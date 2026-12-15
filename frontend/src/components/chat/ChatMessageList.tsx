import type { UIMessage } from "ai"

import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Message, MessageContent } from "@/components/ui/message"
import { textFromUiMessage } from "@/lib/chat-message-text"

type ChatMessageListProps = {
  messages: UIMessage[]
}

export function ChatMessageList({ messages }: ChatMessageListProps) {
  return (
    <div className="flex flex-col gap-6 px-4 py-6">
      {messages.map((message) => {
        const isUser = message.role === "user"
        const text = textFromUiMessage(message)
        if (!text.trim()) {
          return null
        }
        return (
          <Message key={message.id} align={isUser ? "end" : "start"}>
            <MessageContent>
              <Bubble variant={isUser ? "default" : "muted"} align={isUser ? "end" : "start"}>
                <BubbleContent>{text}</BubbleContent>
              </Bubble>
            </MessageContent>
          </Message>
        )
      })}
    </div>
  )
}