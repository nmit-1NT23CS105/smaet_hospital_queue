import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import useSWR from 'swr'

import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { swrFetcher } from '../services/api'
import type { Hospital } from '../types/api'

const roleHome = {
  patient: '/patient',
  doctor: '/doctor',
  admin: '/admin',
} as const

export function AuthPage() {
  const navigate = useNavigate()
  const { user, login, register } = useAuth()
  const { showToast } = useToast()
  const { data: hospitals } = useSWR<Hospital[]>('/patients/hospitals', swrFetcher)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [submitting, setSubmitting] = useState(false)
  const [loginForm, setLoginForm] = useState({ email: '', password: '' })
  const [registerForm, setRegisterForm] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    primary_hospital_id: '',
  })

  useEffect(() => {
    if (user) {
      navigate(roleHome[user.role], { replace: true })
    }
  }, [navigate, user])

  useEffect(() => {
    if (!registerForm.primary_hospital_id && hospitals?.length) {
      setRegisterForm((current) => ({ ...current, primary_hospital_id: hospitals[0].id }))
    }
  }, [hospitals, registerForm.primary_hospital_id])

  async function handleLogin(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    try {
      setSubmitting(true)
      await login(loginForm)
      showToast({ title: 'Welcome back', message: 'You are now signed in.', tone: 'success' })
    } catch (error) {
      showToast({ title: 'Login failed', message: (error as Error).message, tone: 'warning' })
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRegister(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    try {
      setSubmitting(true)
      await register({
        full_name: registerForm.full_name,
        email: registerForm.email,
        password: registerForm.password,
        phone: registerForm.phone,
        primary_hospital_id: registerForm.primary_hospital_id || null,
      })
      showToast({ title: 'Account created', message: 'Your patient dashboard is ready.', tone: 'success' })
    } catch (error) {
      showToast({ title: 'Registration failed', message: (error as Error).message, tone: 'warning' })
    } finally {
      setSubmitting(false)
    }
  }

  const hospitalNames = (hospitals ?? []).map((hospital) => hospital.name).join(', ')

  return (
    <div className="page auth-page">
      <section className="auth-shell">
        <article className="auth-card panel">
          <div className="auth-card-header">
            <p className="eyebrow">Secure Access</p>
            <h1>Sign in to your hospital workspace</h1>
            <p>
              {hospitalNames
                ? `Hospital data available in the demo database: ${hospitalNames}.`
                : 'Loading hospital data from the demo database...'}
            </p>
          </div>

          <div className="segment-control">
            <button className={mode === 'login' ? 'segment-active' : ''} onClick={() => setMode('login')} type="button">
              Login
            </button>
            <button className={mode === 'register' ? 'segment-active' : ''} onClick={() => setMode('register')} type="button">
              Register
            </button>
          </div>

          {mode === 'login' && (
            <form className="form-grid" onSubmit={handleLogin}>
              <label>
                Email
                <input
                  onChange={(event) => setLoginForm((current) => ({ ...current, email: event.target.value }))}
                  placeholder="doctor@hospital.com"
                  required
                  type="email"
                  value={loginForm.email}
                />
              </label>
              <label>
                Password
                <input
                  onChange={(event) => setLoginForm((current) => ({ ...current, password: event.target.value }))}
                  placeholder="Enter password"
                  required
                  type="password"
                  value={loginForm.password}
                />
              </label>
              <button className="button button-primary" disabled={submitting} type="submit">
                {submitting ? 'Signing in...' : 'Sign In'}
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form className="form-grid" onSubmit={handleRegister}>
              <label>
                Full Name
                <input
                  onChange={(event) => setRegisterForm((current) => ({ ...current, full_name: event.target.value }))}
                  placeholder="Patient full name"
                  required
                  type="text"
                  value={registerForm.full_name}
                />
              </label>
              <label>
                Email
                <input
                  onChange={(event) => setRegisterForm((current) => ({ ...current, email: event.target.value }))}
                  placeholder="patient@email.com"
                  required
                  type="email"
                  value={registerForm.email}
                />
              </label>
              <label>
                Phone
                <input
                  onChange={(event) => setRegisterForm((current) => ({ ...current, phone: event.target.value }))}
                  placeholder="+91 98765 43210"
                  type="tel"
                  value={registerForm.phone}
                />
              </label>
              <label>
                Preferred Hospital
                <select
                  onChange={(event) => setRegisterForm((current) => ({ ...current, primary_hospital_id: event.target.value }))}
                  value={registerForm.primary_hospital_id}
                >
                  {(hospitals ?? []).map((hospital) => (
                    <option key={hospital.id} value={hospital.id}>
                      {hospital.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Password
                <input
                  onChange={(event) => setRegisterForm((current) => ({ ...current, password: event.target.value }))}
                  placeholder="Minimum 8 characters"
                  required
                  type="password"
                  value={registerForm.password}
                />
              </label>
              <button className="button button-primary" disabled={submitting} type="submit">
                {submitting ? 'Creating account...' : 'Create Patient Account'}
              </button>
            </form>
          )}
        </article>
      </section>
    </div>
  )
}