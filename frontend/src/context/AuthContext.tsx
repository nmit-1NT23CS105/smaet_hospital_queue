import { createContext, useContext, useEffect, useState } from 'react'
import type { JSX, PropsWithChildren } from 'react'

import { authRequest } from '../services/api'
import type { AuthResponse, User } from '../types/api'

interface RegisterPayload {
  full_name: string
  email: string
  password: string
  phone?: string
  primary_hospital_id?: string | null
}

interface AuthContextValue {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  login: (payload: { email: string; password: string }) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)
const tokenStorageKey = 'hospital_queue_token'
const userStorageKey = 'hospital_queue_user'

function persistSession(response: AuthResponse): void {
  window.localStorage.setItem(tokenStorageKey, response.access_token)
  window.localStorage.setItem(userStorageKey, JSON.stringify(response.user))
}

export function AuthProvider({ children }: PropsWithChildren): JSX.Element {
  const [token, setToken] = useState<string | null>(null)
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    const existingToken = window.localStorage.getItem(tokenStorageKey)
    const existingUser = window.localStorage.getItem(userStorageKey)
    if (existingToken) {
      setToken(existingToken)
    }
    if (existingUser) {
      setUser(JSON.parse(existingUser) as User)
    }
  }, [])

  async function login(payload: { email: string; password: string }): Promise<void> {
    const response = await authRequest('/auth/login', payload)
    persistSession(response)
    setToken(response.access_token)
    setUser(response.user)
  }

  async function register(payload: RegisterPayload): Promise<void> {
    const response = await authRequest('/auth/register', payload)
    persistSession(response)
    setToken(response.access_token)
    setUser(response.user)
  }

  function logout(): void {
    window.localStorage.removeItem(tokenStorageKey)
    window.localStorage.removeItem(userStorageKey)
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return context
}
