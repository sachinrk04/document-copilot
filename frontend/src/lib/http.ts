import { env } from "@/lib/env"
import { getAccessToken } from "@/lib/supabase"

const DEFAULT_TIMEOUT_MS = 15_000

export class ApiError extends Error {
  readonly status: number
  readonly isNetworkError: boolean

  constructor(
    message: string,
    options: { status: number; isNetworkError: boolean; cause?: unknown },
  ) {
    super(message, { cause: options.cause })
    this.name = "ApiError"
    this.status = options.status
    this.isNetworkError = options.isNetworkError
  }
}

export type RequestOptions = {
  body?: unknown
  timeoutMs?: number
  headers?: HeadersInit
}

export async function request<T>(
  method: string,
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set("Accept", "application/json")

  const accessToken = await getAccessToken()
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`)
  }

  let body: string | undefined
  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json")
    body = JSON.stringify(options.body)
  }

  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response: Response
  try {
    response = await fetch(apiUrl(path), {
      method,
      headers,
      body,
      signal: controller.signal,
    })
  } catch (cause) {
    if (isAbortError(cause)) {
      throw new ApiError("Request timed out", {
        status: 0,
        isNetworkError: true,
        cause,
      })
    }
    throw new ApiError("Network error", {
      status: 0,
      isNetworkError: true,
      cause,
    })
  } finally {
    clearTimeout(timer)
  }

  if (!response.ok) {
    const payload = await readBody(response)
    throw new ApiError(errorMessage(response.status, payload), {
      status: response.status,
      isNetworkError: false,
    })
  }

  return (await readBody(response)) as T
}

function apiUrl(path: string): string {
  const suffix = path.startsWith("/") ? path : `/${path}`
  return `${env.apiBaseUrl}${suffix}`
}

function isAbortError(cause: unknown): boolean {
  return cause instanceof DOMException && cause.name === "AbortError"
}

async function readBody(response: Response): Promise<unknown> {
  const text = await response.text()
  if (!text) {
    return undefined
  }
  try {
    return JSON.parse(text) as unknown
  } catch {
    return text
  }
}

function errorMessage(status: number, payload: unknown): string {
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = payload.detail
    if (typeof detail === "string" && detail.trim()) {
      return detail
    }
  }
  return `Request failed with ${status}`
}
