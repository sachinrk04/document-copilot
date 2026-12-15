import { useCallback, useEffect, useState } from "react"
import { Outlet, useNavigate } from "react-router-dom"

import { ThreadSidebar } from "@/components/chat/ThreadSidebar"
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from "@/components/ui/sidebar"
import { useAuth } from "@/hooks/use-auth"
import { api, ApiError, type ChatThread } from "@/lib/api"
import { Logo } from "@/components/Logo"

export function ChatLayoutPage() {
  const { signOut } = useAuth()
  const navigate = useNavigate()
  const [threads, setThreads] = useState<ChatThread[]>([])
  const [isLoadingThreads, setIsLoadingThreads] = useState(true)
  const [isCreating, setIsCreating] = useState(false)
  const [listError, setListError] = useState<string | null>(null)

  const refreshThreads = useCallback(() => {
    return api
      .listThreads()
      .then((items) => {
        setThreads(items)
        setListError(null)
      })
      .catch((cause: unknown) => {
        if (cause instanceof ApiError) {
          setListError(cause.message)
          return
        }
        setListError("Could not load conversations.")
      })
  }, [])

  useEffect(() => {
    let cancelled = false

    void refreshThreads().finally(() => {
      if (!cancelled) {
        setIsLoadingThreads(false)
      }
    })

    return () => {
      cancelled = true
    }
  }, [refreshThreads])

  const handleNewChat = () => {
    setIsCreating(true)
    void api
      .createThread()
      .then((thread) => {
        return refreshThreads().then(() => {
          navigate(`/chats/${thread.id}`)
        })
      })
      .catch((cause: unknown) => {
        if (cause instanceof ApiError) {
          setListError(cause.message)
          return
        }
        setListError("Could not start a new chat.")
      })
      .finally(() => {
        setIsCreating(false)
      })
  }

  return (
    <SidebarProvider>
      <ThreadSidebar
        threads={threads}
        isLoading={isLoadingThreads}
        onNewChat={() => {
          void handleNewChat()
        }}
        isCreating={isCreating}
        onSignOut={() => {
          void signOut()
        }}
      />
      <SidebarInset className="flex min-h-svh flex-col">
        <header className="flex h-12 shrink-0 items-center gap-2 border-b border-border px-4">
          <SidebarTrigger />
          <Logo />
        </header>
        {listError ? (
          <p className="border-b border-border px-4 py-2 text-xs text-destructive">
            {listError}
          </p>
        ) : null}
        <Outlet context={{ refreshThreads }} />
      </SidebarInset>
    </SidebarProvider>
  )
}

export type ChatOutletContext = {
  refreshThreads: () => Promise<void>
}