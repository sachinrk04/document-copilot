import { request, type RequestOptions } from "@/lib/http"

export { ApiError } from "@/lib/http"

export type CurrentUser = {
  id: string
  email: string
}

export type ChatThread = {
  id: string
  title: string | null
  created_at: string
  updated_at: string
}

export type ChatUiMessage = {
  id: string
  role: "user" | "assistant" | "system"
  parts: Array<{ type: string; text?: string }>
}

export const api = {
  get<T>(path: string, options?: Omit<RequestOptions, "body">): Promise<T> {
    return request<T>("GET", path, options)
  },

  post<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T> {
    return request<T>("POST", path, { ...options, body })
  },

  put<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T> {
    return request<T>("PUT", path, { ...options, body })
  },

  patch<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T> {
    return request<T>("PATCH", path, { ...options, body })
  },

  delete<T>(path: string, options?: Omit<RequestOptions, "body">): Promise<T> {
    return request<T>("DELETE", path, options)
  },

  me(): Promise<CurrentUser> {
    return request<CurrentUser>("GET", "/me")
  },

  listThreads(): Promise<ChatThread[]> {
    return request<ChatThread[]>("GET", "/chat/threads")
  },

  createThread(body?: { title?: string | null }): Promise<ChatThread> {
    return request<ChatThread>("POST", "/chat/threads", { body: body ?? {} })
  },

  getMessages(threadId: string): Promise<ChatUiMessage[]> {
    return request<ChatUiMessage[]>("GET", `/chat/threads/${threadId}/messages`)
  },
}
