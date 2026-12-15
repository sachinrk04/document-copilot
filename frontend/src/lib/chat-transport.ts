import { DefaultChatTransport, type UIMessage } from "ai"

import { env } from "@/lib/env"
import { getAccessToken } from "@/lib/supabase"

export function createChatTransport(): DefaultChatTransport<UIMessage> {
  return new DefaultChatTransport<UIMessage>({
    api: `${env.apiBaseUrl}/chat/stream`,
    headers: async (): Promise<Record<string, string>> => {
      const token = await getAccessToken()
      if (!token) {
        return {}
      }
      return { Authorization: `Bearer ${token}` }
    },
    prepareSendMessagesRequest: ({ id, messages, headers }) => ({
      body: { threadId: id, messages },
      headers,
    }),
  })
}