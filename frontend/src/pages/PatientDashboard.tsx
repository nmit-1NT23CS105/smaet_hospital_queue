import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import useSWR from 'swr'

import { QueueProgressBar } from '../components/QueueProgressBar'
import { StatCard } from '../components/StatCard'
import { StatusBadge } from '../components/StatusBadge'
import { TokenCard } from '../components/TokenCard'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useQueueSocket } from '../hooks/useQueueSocket'
import { apiRequest, swrFetcher } from '../services/api'
import { formatDateTime, toDatetimeLocalValue } from '../services/format'
import type { Appointment, Department, Doctor, HistoryItem, Hospital, NotificationItem, QueueSnapshot } from '../types/api'

const activeStatuses = ['booked', 'waiting', 'delayed', 'in_progress'] as const

export function PatientDashboard() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const { data: hospitals } = useSWR<Hospital[]>('/patients/hospitals', swrFetcher)
  const { data: appointments, mutate: mutateAppointments } = useSWR<Appointment[]>(user ? '/patients/appointments' : null, swrFetcher)
  const { data: history } = useSWR<HistoryItem[]>(user ? '/patients/history' : null, swrFetcher)
  const { data: notifications, mutate: mutateNotifications } = useSWR<NotificationItem[]>(user ? '/notifications' : null, swrFetcher)

  const [selectedHospitalId, setSelectedHospitalId] = useState('')
  const [selectedDepartmentId, setSelectedDepartmentId] = useState('')
  const [selectedDoctorId, setSelectedDoctorId] = useState('')
  const [scheduledStart, setScheduledStart] = useState('')
  const [reason, setReason] = useState('')
  const [isEmergency, setIsEmergency] = useState(false)
  const [liveSnapshot, setLiveSnapshot] = useState<QueueSnapshot | null>(null)

  const { data: departments } = useSWR<Department[]>(
    selectedHospitalId ? `/patients/departments?hospital_id=${selectedHospitalId}` : null,
    swrFetcher,
  )
  const { data: doctors } = useSWR<Doctor[]>(
    selectedHospitalId ? `/patients/doctors?hospital_id=${selectedHospitalId}${selectedDepartmentId ? `&department_id=${selectedDepartmentId}` : ''}` : null,
    swrFetcher,
  )

  useEffect(() => {
    if (!selectedHospitalId && hospitals?.length) {
      setSelectedHospitalId(user?.primary_hospital_id ?? hospitals[0].id)
    }
  }, [hospitals, selectedHospitalId, user?.primary_hospital_id])

  useEffect(() => {
    if (!selectedDepartmentId && departments?.length) {
      setSelectedDepartmentId(departments[0].id)
    }
  }, [departments, selectedDepartmentId])

  useEffect(() => {
    if (!selectedDoctorId && doctors?.length) {
      setSelectedDoctorId(doctors[0].user_id)
    }
  }, [doctors, selectedDoctorId])

  const activeAppointment = (appointments ?? []).find((appointment) => activeStatuses.includes(appointment.status as (typeof activeStatuses)[number]))
  const liveItem = activeAppointment && liveSnapshot ? liveSnapshot.items.find((item) => item.appointment_id === activeAppointment.id) : undefined

  useQueueSocket({
    hospitalId: activeAppointment?.hospital_id,
    doctorId: activeAppointment?.doctor_id,
    enabled: Boolean(activeAppointment),
    announce: true,
    onSnapshot: (snapshot) => {
      setLiveSnapshot(snapshot)
      void mutateAppointments()
      void mutateNotifications()
    },
  })

  async function handleBook(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    try {
      await apiRequest<Appointment>('/patients/appointments', {
        method: 'POST',
        body: JSON.stringify({
          hospital_id: selectedHospitalId,
          department_id: selectedDepartmentId,
          doctor_id: selectedDoctorId,
          scheduled_start: new Date(scheduledStart).toISOString(),
          reason,
          is_emergency: isEmergency,
        }),
      })
      showToast({ title: 'Appointment booked', message: 'Your token has been generated successfully.', tone: 'success' })
      setReason('')
      setIsEmergency(false)
      setScheduledStart('')
      await mutateAppointments()
      await mutateNotifications()
    } catch (error) {
      showToast({ title: 'Booking failed', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleCheckIn(appointmentId: string): Promise<void> {
    try {
      await apiRequest(`/patients/appointments/${appointmentId}/check-in`, { method: 'POST' })
      showToast({ title: 'Checked in', message: 'Your arrival has been registered.', tone: 'success' })
      await mutateAppointments()
    } catch (error) {
      showToast({ title: 'Check-in failed', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleMarkNotificationRead(notificationId: string): Promise<void> {
    await apiRequest(`/notifications/${notificationId}/read`, { method: 'POST' })
    await mutateNotifications()
  }

  return (
    <div className="page dashboard-page">
      <section className="page-header panel panel-wide">
        <div>
          <p className="eyebrow">Patient Dashboard</p>
          <h1>Today's bookings and queue status</h1>
          <p>Book a slot, get your token, and track where you stand in the queue without extra waiting-room clutter.</p>
        </div>
        <div className="stats-grid compact-stats">
          <StatCard label="Appointments" value={(appointments ?? []).length} helper="All bookings linked to your account" />
          <StatCard label="Unread Alerts" value={(notifications ?? []).filter((item) => !item.is_read).length} helper="In-app updates from the queue" />
          <StatCard label="History" value={(history ?? []).length} helper="Completed and past consultations" />
        </div>
      </section>

      <section className="dashboard-grid patient-layout">
        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Book Appointment</p>
              <h2>Choose department, doctor, and time slot</h2>
            </div>
          </div>
          <form className="form-grid" onSubmit={handleBook}>
            <label>
              Hospital
              <select
                onChange={(event) => {
                  setSelectedHospitalId(event.target.value)
                  setSelectedDepartmentId('')
                  setSelectedDoctorId('')
                }}
                required
                value={selectedHospitalId}
              >
                <option value="">Select hospital</option>
                {(hospitals ?? []).map((hospital) => (
                  <option key={hospital.id} value={hospital.id}>
                    {hospital.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Department
              <select
                onChange={(event) => {
                  setSelectedDepartmentId(event.target.value)
                  setSelectedDoctorId('')
                }}
                required
                value={selectedDepartmentId}
              >
                <option value="">Select department</option>
                {(departments ?? []).map((department) => (
                  <option key={department.id} value={department.id}>
                    {department.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Doctor
              <select onChange={(event) => setSelectedDoctorId(event.target.value)} required value={selectedDoctorId}>
                <option value="">Select doctor</option>
                {(doctors ?? []).map((doctor) => (
                  <option key={doctor.user_id} value={doctor.user_id}>
                    {doctor.full_name} · {doctor.specialization ?? doctor.department_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Appointment Time
              <input
                min={toDatetimeLocalValue(new Date().toISOString())}
                onChange={(event) => setScheduledStart(event.target.value)}
                required
                type="datetime-local"
                value={scheduledStart}
              />
            </label>
            <label className="field-span">
              Consultation Reason
              <textarea onChange={(event) => setReason(event.target.value)} placeholder="Symptoms or visit purpose" rows={4} value={reason} />
            </label>
            <label className="checkbox-row">
              <input checked={isEmergency} onChange={(event) => setIsEmergency(event.target.checked)} type="checkbox" />
              Mark as emergency priority
            </label>
            <button className="button button-primary" type="submit">
              Book & Generate Token
            </button>
          </form>
        </article>

        <div className="stack-column">
          {activeAppointment ? (
            <TokenCard
              departmentName={activeAppointment.department_name}
              doctorName={activeAppointment.doctor_name}
              emergency={activeAppointment.is_emergency}
              estimatedWaitMinutes={liveItem?.estimated_wait_minutes ?? activeAppointment.estimated_wait_minutes}
              queuePosition={liveItem?.queue_position ?? activeAppointment.queue_position}
              token={activeAppointment.token_number}
            />
          ) : (
            <article className="panel empty-state">
              <h3>No active token</h3>
              <p>Your next live token will appear here once you book an appointment.</p>
            </article>
          )}

          <article className="panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Notifications</p>
                <h2>Recent updates</h2>
              </div>
            </div>
            <div className="list-stack">
              {(notifications ?? []).slice(0, 5).map((notification) => (
                <div className="mini-card" key={notification.id}>
                  <div>
                    <strong>{notification.title}</strong>
                    <p>{notification.message}</p>
                  </div>
                  {!notification.is_read && (
                    <button className="link-button" onClick={() => void handleMarkNotificationRead(notification.id)} type="button">
                      Mark read
                    </button>
                  )}
                </div>
              ))}
            </div>
          </article>
        </div>
      </section>

      <section className="panel panel-wide">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Your Appointments</p>
            <h2>Live queue tracking and check-in</h2>
          </div>
        </div>
        <div className="card-grid appointments-grid">
          {(appointments ?? []).map((appointment) => (
            <article className="queue-card" key={appointment.id}>
              <div className="queue-card-head">
                <div>
                  <strong>{appointment.token_number}</strong>
                  <p>
                    {appointment.department_name} · {appointment.doctor_name}
                  </p>
                </div>
                <StatusBadge status={appointment.status} />
              </div>
              <p>{formatDateTime(appointment.scheduled_start)}</p>
              <p>{appointment.reason || 'General consultation'}</p>
              <QueueProgressBar
                position={appointment.id === activeAppointment?.id ? (liveItem?.queue_position ?? appointment.queue_position) : appointment.queue_position}
                total={appointment.id === activeAppointment?.id ? liveSnapshot?.total_active : appointment.queue_position}
              />
              <div className="queue-meta-row">
                <span>Position: {appointment.id === activeAppointment?.id ? (liveItem?.queue_position ?? appointment.queue_position ?? '-') : (appointment.queue_position ?? '-')}</span>
                <span>ETA: {appointment.id === activeAppointment?.id ? (liveItem?.estimated_wait_minutes ?? appointment.estimated_wait_minutes ?? '-') : (appointment.estimated_wait_minutes ?? '-')} min</span>
              </div>
              {!appointment.checked_in_at && activeStatuses.includes(appointment.status as (typeof activeStatuses)[number]) && (
                <button className="button button-secondary" onClick={() => void handleCheckIn(appointment.id)} type="button">
                  Quick Check-In
                </button>
              )}
            </article>
          ))}
        </div>
      </section>

      <section className="panel panel-wide">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Consultation History</p>
            <h2>Previous visits and outcomes</h2>
          </div>
        </div>
        <div className="table-shell">
          <table>
            <thead>
              <tr>
                <th>Token</th>
                <th>Doctor</th>
                <th>Department</th>
                <th>Date</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {(history ?? []).map((entry) => (
                <tr key={entry.appointment_id}>
                  <td>{entry.token_number}</td>
                  <td>{entry.doctor_name}</td>
                  <td>{entry.department_name}</td>
                  <td>{formatDateTime(entry.consultation_completed_at ?? entry.queue_date)}</td>
                  <td>
                    <StatusBadge status={entry.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}