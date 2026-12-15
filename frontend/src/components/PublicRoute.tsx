import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'

import { AuthLoading } from "@/components/AuthLoading"
import { useAuth } from "@/hooks/use-auth"

export function PublicRoute({ children }: { children: ReactNode }) {
    const { session, isLoading } = useAuth()

    if (isLoading) {
        return <AuthLoading />
    }

    if (session) {
        return <Navigate to="/" replace />
    }

    return children
}