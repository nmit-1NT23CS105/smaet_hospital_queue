import { NavLink, useNavigate } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'

const roleHome: Record<string, string> = {
  patient: '/patient',
  doctor: '/doctor',
  admin: '/admin',
}

export function Navbar() {
  const navigate = useNavigate()
  const { user, isAuthenticated, logout } = useAuth()

  function handleLogout(): void {
    logout()
    navigate('/')
  }

  return (
    <header className="navbar-shell">
      <nav className="navbar">
        <NavLink className="brand-mark" to={isAuthenticated && user ? roleHome[user.role] : '/'}>
          <span className="brand-pill">SQ</span>
          <span>
            Smart Hospital Queue
            <small>Transparent patient flow for every desk and doctor</small>
          </span>
        </NavLink>

        <div className="nav-links">
          {!isAuthenticated && (
            <>
              <NavLink className="nav-link" to="/auth">
                Sign In
              </NavLink>
              <NavLink className="button button-primary" to="/auth">
                Get Started
              </NavLink>
            </>
          )}
          {isAuthenticated && user && (
            <>
              <NavLink className="nav-link" to={roleHome[user.role]}>
                Dashboard
              </NavLink>
              <button className="button button-secondary" onClick={handleLogout} type="button">
                Logout
              </button>
            </>
          )}
        </div>
      </nav>
    </header>
  )
}