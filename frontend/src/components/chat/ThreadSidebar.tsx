import { Link, useMatch } from "react-router-dom"
import { MessageSquarePlusIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import type { ChatThread } from "@/lib/api"

type ThreadSidebarProps = {
  threads: ChatThread[]
  isLoading: boolean
  onNewChat: () => void
  isCreating: boolean
  onSignOut: () => void
}

function threadLabel(thread: ChatThread): string {
  if (thread.title?.trim()) {
    return thread.title.trim()
  }
  return "Untitled chat"
}

export function ThreadSidebar({
  threads,
  isLoading,
  onNewChat,
  isCreating,
  onSignOut,
}: ThreadSidebarProps) {
  const activeMatch = useMatch("/chats/:threadId")
  const activeThreadId = activeMatch?.params.threadId

  return (
    <Sidebar>
      <SidebarHeader className="border-b border-sidebar-border p-2">
        <Button
          type="button"
          variant="outline"
          className="w-full justify-start gap-2"
          onClick={onNewChat}
          disabled={isCreating}
        >
          <MessageSquarePlusIcon className="size-4" />
          New chat
        </Button>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Conversations</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {isLoading ? (
                <SidebarMenuItem>
                  <span className="px-2 text-xs text-muted-foreground">Loading…</span>
                </SidebarMenuItem>
              ) : threads.length === 0 ? (
                <SidebarMenuItem>
                  <span className="px-2 text-xs text-muted-foreground">
                    No conversations yet
                  </span>
                </SidebarMenuItem>
              ) : (
                threads.map((thread) => (
                  <SidebarMenuItem key={thread.id}>
                    <SidebarMenuButton
                      asChild
                      isActive={activeThreadId === thread.id}
                      tooltip={threadLabel(thread)}
                    >
                      <Link to={`/chats/${thread.id}`}>{threadLabel(thread)}</Link>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))
              )}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter className="border-t border-sidebar-border p-2">
        <Button type="button" variant="ghost" className="w-full" onClick={onSignOut}>
          Sign out
        </Button>
      </SidebarFooter>
    </Sidebar>
  )
}