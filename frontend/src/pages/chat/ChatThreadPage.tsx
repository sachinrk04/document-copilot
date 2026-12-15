import { useOutletContext, useParams } from "react-router-dom"

import { ChatThreadPanel } from "@/components/chat/ChatThreadPanel"
import type { ChatOutletContext } from "@/pages/chat/ChatLayoutPage"

export function ChatThreadPage() {
  const { threadId } = useParams<{ threadId: string }>()
  const { refreshThreads } = useOutletContext<ChatOutletContext>()

  if (!threadId) {
    return null
  }

  return (
    <ChatThreadPanel
      key={threadId}
      threadId={threadId}
      onThreadUpdated={() => {
        void refreshThreads()
      }}
    />
  )
}