import { createContext, useContext, useEffect, useState } from 'react'
import type { JSX, PropsWithChildren } from 'react'

export interface Toast {
  id: string
  title: string
  message: string
  tone?: 'info' | 'success' | 'warning'
}

interface ToastContextValue {
  toasts: Toast[]
  showToast: (toast: Omit<Toast, 'id'>) => void
  dismissToast: (id: string) => void
}

const ToastContext = createContext<ToastContextValue | undefined>(undefined)

export function ToastProvider({ children }: PropsWithChildren): JSX.Element {
  const [toasts, setToasts] = useState<Toast[]>([])

  function showToast(toast: Omit<Toast, 'id'>): void {
    const id = crypto.randomUUID()
    setToasts((current) => [...current, { ...toast, id }])
  }

  function dismissToast(id: string): void {
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }

  useEffect(() => {
    if (!toasts.length) {
      return undefined
    }
    const timers = toasts.map((toast) => window.setTimeout(() => dismissToast(toast.id), 4000))
    return () => {
      timers.forEach((timer) => window.clearTimeout(timer))
    }
  }, [toasts])

  return <ToastContext.Provider value={{ toasts, showToast, dismissToast }}>{children}</ToastContext.Provider>
}

export function useToast(): ToastContextValue {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast must be used inside ToastProvider')
  }
  return context
}
