import { Navigate, Outlet } from "react-router-dom"

import { AuthLoading } from "@/components/auth-loading"
import { useAuth } from "@/hooks/use-auth"

export function ProtectedRoute() {
  const { session, isLoading } = useAuth()

  if (isLoading) {
    return <AuthLoading />
  }

  if (!session) {
    return <Navigate to="/sign-in" replace />
  }

  return <Outlet />
}
