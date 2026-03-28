import { Link } from 'react-router-dom'

export function LandingPage() {
  return (
    <div className="page page-landing">
      <section className="hero-panel">
        <div className="hero-copy">
          <p className="eyebrow">Smart Hospital Queue Management</p>
          <h1>Shorter waits. Clearer queues. Better care flow.</h1>
          <p className="hero-description">
            A production-ready queue platform for hospitals to manage appointments, priority cases, live queue visibility,
            and role-specific operations across patient, doctor, and admin teams.
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/auth">
              Launch Dashboard
            </Link>
          </div>
        </div>
        <div className="hero-card-stack">
          <article className="glass-card accent-card">
            <span>Live ETA</span>
            <strong>12 min</strong>
            <p>Dynamic wait-time prediction using recent consultation patterns.</p>
          </article>
          <article className="glass-card">
            <span>Emergency Override</span>
            <strong>Priority First</strong>
            <p>High-priority patients jump the queue without losing operational visibility.</p>
          </article>
          <article className="glass-card">
            <span>Transparent Queue</span>
            <strong>WebSocket Sync</strong>
            <p>Doctors, patients, and public screens update instantly from a shared live queue.</p>
          </article>
        </div>
      </section>

      <section className="feature-grid">
        <article className="feature-card">
          <h3>Patient Experience</h3>
          <p>Book appointments, receive token numbers, check in with QR, and track position in real time.</p>
        </article>
        <article className="feature-card">
          <h3>Doctor Control</h3>
          <p>Call next, delay, skip, complete consultations, and pull patient history from a single queue console.</p>
        </article>
        <article className="feature-card">
          <h3>Admin Visibility</h3>
          <p>Manage departments, staff availability, queue analytics, and multi-hospital operational oversight.</p>
        </article>
      </section>
    </div>
  )
}