import type { AuthResponse } from '../types/api'

const browserOrigin = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8000'
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? '/api'
const wsBaseUrl = import.meta.env.VITE_WS_BASE_URL ?? browserOrigin

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = window.localStorage.getItem('hospital_queue_token')
  const headers = new Headers(init.headers ?? {})
  headers.set('Content-Type', 'application/json')
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${apiBaseUrl}${path}`, { ...init, headers })
  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(errorBody.detail ?? 'Request failed')
  }
  return response.json() as Promise<T>
}

export async function authRequest(path: string, body: unknown): Promise<AuthResponse> {
  return apiRequest<AuthResponse>(path, {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function swrFetcher<T>(path: string): Promise<T> {
  return apiRequest<T>(path)
}

export function createQueueSocketUrl(args: {
  hospitalId: string
  departmentId?: string | null
  doctorId?: string | null
}): string {
  const normalizedBase = wsBaseUrl.replace(/^http/, 'ws')
  const url = new URL(`${normalizedBase}/api/queue/ws/${args.hospitalId}`)
  if (args.departmentId) {
    url.searchParams.set('department_id', args.departmentId)
  }
  if (args.doctorId) {
    url.searchParams.set('doctor_id', args.doctorId)
  }
  return url.toString()
}