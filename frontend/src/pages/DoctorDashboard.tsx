import { useEffect, useMemo, useState } from 'react'
import useSWR from 'swr'

import { QueueProgressBar } from '../components/QueueProgressBar'
import { StatCard } from '../components/StatCard'
import { StatusBadge } from '../components/StatusBadge'
import { TokenCard } from '../components/TokenCard'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useQueueSocket } from '../hooks/useQueueSocket'
import { apiRequest, swrFetcher } from '../services/api'
import { formatDateTime, formatShortTime } from '../services/format'
import type { Appointment, HistoryItem, NotificationItem, QueueItem, QueueSnapshot } from '../types/api'

export function DoctorDashboard() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const { data: queue, mutate: mutateQueue } = useSWR<QueueSnapshot>(user ? '/doctors/me/queue' : null, swrFetcher)
  const { data: notifications } = useSWR<NotificationItem[]>(user ? '/notifications' : null, swrFetcher)
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null)
  const { data: patientHistory, mutate: mutateHistory } = useSWR<HistoryItem[]>(
    user && selectedPatientId ? `/doctors/patients/${selectedPatientId}/history` : null,
    swrFetcher,
  )

  useEffect(() => {
    if (!queue?.items.length) {
      setSelectedPatientId(null)
      return
    }

    const selectionStillExists = selectedPatientId && queue.items.some((item) => item.patient_id === selectedPatientId)
    if (!selectionStillExists) {
      setSelectedPatientId(queue.items[0].patient_id)
    }
  }, [queue?.items, selectedPatientId])

  useQueueSocket({
    hospitalId: user?.primary_hospital_id ?? queue?.hospital_id,
    departmentId: queue?.department_id,
    doctorId: user?.id,
    enabled: Boolean(user),
    onSnapshot: (snapshot) => {
      void mutateQueue(snapshot, { revalidate: false })
    },
  })

  const currentQueueItem = queue?.items.find((item) => item.status === 'in_progress') ?? queue?.items[0]
  const selectedQueueItem = useMemo<QueueItem | undefined>(
    () => queue?.items.find((item) => item.patient_id === selectedPatientId) ?? currentQueueItem,
    [currentQueueItem, queue?.items, selectedPatientId],
  )

  async function handleCallNext(): Promise<void> {
    try {
      await apiRequest<Appointment>('/doctors/me/queue/next', { method: 'POST' })
      await mutateQueue()
      showToast({ title: 'Patient called', message: 'The next patient has been moved into consultation.', tone: 'success' })
    } catch (error) {
      showToast({ title: 'Unable to call next', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleAppointmentAction(action: 'skip' | 'delay' | 'complete', appointmentId: string): Promise<void> {
    try {
      await apiRequest<Appointment>(`/doctors/appointments/${appointmentId}/${action}`, {
        method: 'POST',
        body: JSON.stringify({ notes: `${action} triggered from doctor dashboard` }),
      })
      await mutateQueue()
      await mutateHistory()
      showToast({ title: `Patient ${action}ed`, message: 'Queue state updated instantly for all viewers.', tone: 'success' })
    } catch (error) {
      showToast({ title: `Unable to ${action}`, message: (error as Error).message, tone: 'warning' })
    }
  }

  return (
    <div className="page dashboard-page">
      <section className="page-header panel panel-wide">
        <div>
          <p className="eyebrow">Doctor Dashboard</p>
          <h1>Today's queue and patient context</h1>
          <p>See who is next, what they came in for, and move each consultation with less guesswork.</p>
        </div>
        <div className="stats-grid compact-stats">
          <StatCard label="Patients in Queue" value={queue?.total_active ?? 0} helper="Active patient load for your desk" />
          <StatCard label="Average ETA" value={`${queue?.average_wait_minutes ?? 0} min`} helper="Live predicted wait time" />
          <StatCard label="Notifications" value={(notifications ?? []).length} helper="Operational alerts and updates" />
        </div>
      </section>

      <section className="dashboard-grid doctor-layout">
        <div className="stack-column">
          {currentQueueItem ? (
            <TokenCard
              departmentName={queue?.department_name ?? 'Department'}
              doctorName={queue?.doctor_name ?? 'Doctor'}
              emergency={currentQueueItem.is_emergency}
              estimatedWaitMinutes={currentQueueItem.estimated_wait_minutes}
              queuePosition={currentQueueItem.queue_position}
              token={currentQueueItem.token_number}
            />
          ) : (
            <article className="panel empty-state">
              <h3>Queue clear</h3>
              <p>No active patients are currently waiting in your queue.</p>
            </article>
          )}

          <article className="panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Selected Patient</p>
                <h2>Visit details and problem summary</h2>
              </div>
            </div>
            {selectedQueueItem ? (
              <div className="detail-grid">
                <div className="detail-card">
                  <span>Patient</span>
                  <strong>{selectedQueueItem.patient_name}</strong>
                </div>
                <div className="detail-card">
                  <span>Contact</span>
                  <strong>{selectedQueueItem.patient_phone || 'Not provided'}</strong>
                </div>
                <div className="detail-card detail-span">
                  <span>Problem</span>
                  <p>{selectedQueueItem.reason || 'No consultation reason submitted.'}</p>
                </div>
                <div className="detail-card">
                  <span>Scheduled</span>
                  <strong>{formatDateTime(selectedQueueItem.scheduled_start)}</strong>
                </div>
                <div className="detail-card">
                  <span>Check-In</span>
                  <strong>{selectedQueueItem.checked_in ? 'Checked in' : 'Not checked in'}</strong>
                </div>
                <div className="detail-card">
                  <span>Priority</span>
                  <strong>{selectedQueueItem.is_emergency ? 'Emergency' : 'Standard'}</strong>
                </div>
              </div>
            ) : (
              <p className="info-note">Select a patient from the queue to see their reason and contact details.</p>
            )}
          </article>

          <article className="panel action-panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Queue Controls</p>
                <h2>Run your next consultation</h2>
              </div>
            </div>
            <div className="action-row">
              <button className="button button-primary" onClick={() => void handleCallNext()} type="button">
                Call Next Patient
              </button>
              {currentQueueItem && (
                <>
                  <button className="button button-secondary" onClick={() => void handleAppointmentAction('delay', currentQueueItem.appointment_id)} type="button">
                    Delay Current
                  </button>
                  <button className="button button-secondary" onClick={() => void handleAppointmentAction('skip', currentQueueItem.appointment_id)} type="button">
                    Skip Current
                  </button>
                  <button className="button button-secondary" onClick={() => void handleAppointmentAction('complete', currentQueueItem.appointment_id)} type="button">
                    Complete Visit
                  </button>
                </>
              )}
            </div>
          </article>
        </div>

        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Live Queue</p>
              <h2>Today's patient order</h2>
            </div>
          </div>
          <div className="list-stack">
            {(queue?.items ?? []).map((item) => (
              <button className="queue-list-item" key={item.appointment_id} onClick={() => setSelectedPatientId(item.patient_id)} type="button">
                <div className="queue-list-meta">
                  <strong>{item.token_number}</strong>
                  <span>{item.patient_name}</span>
                  <span className="queue-problem">{item.reason || 'No issue submitted'}</span>
                  <small>
                    {formatShortTime(item.scheduled_start)} · {item.checked_in ? 'Checked in' : 'Waiting to check in'} · ETA {item.estimated_wait_minutes} min
                  </small>
                </div>
                <div className="queue-list-side">
                  <StatusBadge status={item.status} />
                  <QueueProgressBar position={item.queue_position} total={queue?.total_active ?? 0} />
                </div>
              </button>
            ))}
          </div>
        </article>
      </section>

      <section className="dashboard-grid doctor-layout secondary-grid">
        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Patient History</p>
              <h2>Recent visits for the selected patient</h2>
            </div>
          </div>
          <div className="table-shell">
            <table>
              <thead>
                <tr>
                  <th>Token</th>
                  <th>Department</th>
                  <th>Reason</th>
                  <th>Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {(patientHistory ?? []).map((entry) => (
                  <tr key={entry.appointment_id}>
                    <td>{entry.token_number}</td>
                    <td>{entry.department_name}</td>
                    <td>{entry.reason || 'Not recorded'}</td>
                    <td>{formatDateTime(entry.consultation_completed_at ?? entry.queue_date)}</td>
                    <td>
                      <StatusBadge status={entry.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>

        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Notifications</p>
              <h2>Operational updates</h2>
            </div>
          </div>
          <div className="list-stack">
            {(notifications ?? []).map((notification) => (
              <div className="mini-card" key={notification.id}>
                <strong>{notification.title}</strong>
                <p>{notification.message}</p>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  )
}