import type { UIMessage } from "ai"

export function textFromUiMessage(message: Pick<UIMessage, "parts">): string {
  const chunks: string[] = []
  for (const part of message.parts) {
    if (part.type === "text" && "text" in part && typeof part.text === "string") {
      chunks.push(part.text)
    }
  }
  return chunks.join("")
}