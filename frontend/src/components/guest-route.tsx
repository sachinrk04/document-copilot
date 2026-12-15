import { Navigate, Outlet } from "react-router-dom"

import { AuthLoading } from "@/components/auth-loading"
import { useAuth } from "@/hooks/use-auth"

export function GuestRoute() {
  const { session, isLoading } = useAuth()

  if (isLoading) {
    return <AuthLoading />
  }

  if (session) {
    return <Navigate to="/" replace />
  }

  return <Outlet />
}
