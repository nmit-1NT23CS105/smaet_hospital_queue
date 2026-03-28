import { Route, Routes } from 'react-router-dom'

import { Navbar } from './components/Navbar'
import { ProtectedRoute } from './components/ProtectedRoute'
import { ToastViewport } from './components/ToastViewport'
import { AdminDashboard } from './pages/AdminDashboard'
import { AuthPage } from './pages/AuthPage'
import { DoctorDashboard } from './pages/DoctorDashboard'
import { LandingPage } from './pages/LandingPage'
import { PatientDashboard } from './pages/PatientDashboard'

export function App() {
  return (
    <div className="app-shell">
      <Navbar />
      <ToastViewport />
      <Routes>
        <Route element={<LandingPage />} path="/" />
        <Route element={<AuthPage />} path="/auth" />
        <Route
          element={
            <ProtectedRoute roles={['patient']}>
              <PatientDashboard />
            </ProtectedRoute>
          }
          path="/patient"
        />
        <Route
          element={
            <ProtectedRoute roles={['doctor']}>
              <DoctorDashboard />
            </ProtectedRoute>
          }
          path="/doctor"
        />
        <Route
          element={
            <ProtectedRoute roles={['admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          }
          path="/admin"
        />
      </Routes>
    </div>
  )
}