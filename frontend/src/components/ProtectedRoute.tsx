import { Navigate } from 'react-router-dom'
import type { PropsWithChildren } from 'react'

import { useAuth } from '../context/AuthContext'
import type { UserRole } from '../types/api'

interface ProtectedRouteProps extends PropsWithChildren {
  roles?: UserRole[]
}

export function ProtectedRoute({ roles, children }: ProtectedRouteProps) {
  const { isAuthenticated, user } = useAuth()

  if (!isAuthenticated || !user) {
    return <Navigate to="/auth" replace />
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />
  }

  return <>{children}</>
}
