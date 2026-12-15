import { useEffect, useState } from "react"

import { useAuth } from "@/hooks/use-auth"
import { Button } from "@/components/ui/button"
import { api, ApiError, type CurrentUser } from "@/lib/api"

export function HomePage() {
  const { session, signOut } = useAuth()
  const [me, setMe] = useState<CurrentUser | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    void api
      .me()
      .then((user) => {
        if (!cancelled) {
          setMe(user)
          setError(null)
        }
      })
      .catch((cause: unknown) => {
        if (cancelled) {
          return
        }
        if (cause instanceof ApiError) {
          setError(cause.message)
          return
        }
        setError("Could not reach the API.")
      })

    return () => {
      cancelled = true
    }
  }, [])

  const email = session?.user.email ?? "unknown"

  return (
    <main className="mx-auto flex min-h-svh w-full max-w-lg flex-col justify-center gap-6 px-4">
      <div className="space-y-1">
        <h1 className="text-2xl font-medium tracking-tight text-foreground">
          Document Copilot
        </h1>
        <p className="text-sm text-muted-foreground">Signed in as {email}</p>
      </div>

      <section className="rounded-lg border border-border p-4 text-sm">
        <h2 className="mb-2 text-sm font-medium">Backend session</h2>
        {me ? (
          <p>
            Token accepted. User id <code>{me.id}</code>
          </p>
        ) : error ? (
          <p className="text-destructive">{error}</p>
        ) : (
          <p className="text-muted-foreground">Checking GET /me…</p>
        )}
      </section>

      <Button
        type="button"
        variant="outline"
        className="w-fit"
        onClick={() => {
          void signOut()
        }}
      >
        Sign out
      </Button>
    </main>
  )
}
