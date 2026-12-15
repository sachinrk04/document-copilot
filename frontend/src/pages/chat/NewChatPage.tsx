export function NewChatPage() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-2 px-4 text-center">
      <h1 className="text-lg font-medium">New conversation</h1>
      <p className="max-w-md text-sm text-muted-foreground">
        Choose <span className="font-medium text-foreground">New chat</span> in the sidebar,
        or open a past thread to continue where you left off.
      </p>
    </div>
  )
}