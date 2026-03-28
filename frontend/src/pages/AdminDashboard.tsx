import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import useSWR from 'swr'

import { StatCard } from '../components/StatCard'
import { StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useQueueSocket } from '../hooks/useQueueSocket'
import { apiRequest, swrFetcher } from '../services/api'
import type { AnalyticsResponse, Department, Doctor, Hospital, QueueSnapshot } from '../types/api'

export function AdminDashboard() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const { data: hospitals } = useSWR<Hospital[]>(user ? '/admin/hospitals' : null, swrFetcher)
  const managedHospital = useMemo(() => hospitals?.[0] ?? null, [hospitals])
  const managedHospitalId = managedHospital?.id ?? user?.primary_hospital_id ?? ''
  const [departmentForm, setDepartmentForm] = useState({ name: '', code: '', average_consultation_minutes: 12 })
  const [doctorForm, setDoctorForm] = useState({
    full_name: '',
    email: '',
    password: 'Doctor@123',
    phone: '',
    department_id: '',
    specialization: '',
    room_number: '',
    experience_years: 5,
    consultation_fee: 500,
  })

  const { data: departments, mutate: mutateDepartments } = useSWR<Department[]>(
    managedHospitalId ? `/admin/departments?hospital_id=${managedHospitalId}` : null,
    swrFetcher,
  )
  const { data: doctors, mutate: mutateDoctors } = useSWR<Doctor[]>(
    managedHospitalId ? `/admin/doctors?hospital_id=${managedHospitalId}` : null,
    swrFetcher,
  )
  const { data: queue, mutate: mutateQueue } = useSWR<QueueSnapshot>(
    managedHospitalId ? `/admin/queues?hospital_id=${managedHospitalId}` : null,
    swrFetcher,
  )
  const { data: analytics, mutate: mutateAnalytics } = useSWR<AnalyticsResponse>(
    managedHospitalId ? `/admin/analytics?hospital_id=${managedHospitalId}` : null,
    swrFetcher,
  )

  useEffect(() => {
    if (!doctorForm.department_id && departments?.length) {
      setDoctorForm((current) => ({ ...current, department_id: departments[0].id }))
    }
  }, [departments, doctorForm.department_id])

  useQueueSocket({
    hospitalId: managedHospitalId,
    enabled: Boolean(managedHospitalId),
    onSnapshot: (snapshot) => {
      void mutateQueue(snapshot, { revalidate: false })
      void mutateAnalytics()
    },
  })

  async function handleCreateDepartment(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    try {
      await apiRequest('/admin/departments', {
        method: 'POST',
        body: JSON.stringify({ ...departmentForm, hospital_id: managedHospitalId }),
      })
      showToast({ title: 'Department added', message: 'Department is ready for scheduling.', tone: 'success' })
      setDepartmentForm({ name: '', code: '', average_consultation_minutes: 12 })
      await mutateDepartments()
    } catch (error) {
      showToast({ title: 'Unable to add department', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleCreateDoctor(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault()
    try {
      await apiRequest('/admin/doctors', {
        method: 'POST',
        body: JSON.stringify({ ...doctorForm, hospital_id: managedHospitalId }),
      })
      showToast({ title: 'Doctor added', message: 'Doctor access has been provisioned.', tone: 'success' })
      setDoctorForm({
        full_name: '',
        email: '',
        password: 'Doctor@123',
        phone: '',
        department_id: departments?.[0]?.id ?? '',
        specialization: '',
        room_number: '',
        experience_years: 5,
        consultation_fee: 500,
      })
      await mutateDoctors()
    } catch (error) {
      showToast({ title: 'Unable to add doctor', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleDeleteDepartment(departmentId: string): Promise<void> {
    try {
      await apiRequest(`/admin/departments/${departmentId}`, { method: 'DELETE' })
      showToast({ title: 'Department removed', message: 'The department has been archived.', tone: 'success' })
      await mutateDepartments()
    } catch (error) {
      showToast({ title: 'Unable to remove department', message: (error as Error).message, tone: 'warning' })
    }
  }

  async function handleDeleteDoctor(doctorId: string): Promise<void> {
    try {
      await apiRequest(`/admin/doctors/${doctorId}`, { method: 'DELETE' })
      showToast({ title: 'Doctor removed', message: 'Doctor access has been deactivated.', tone: 'success' })
      await mutateDoctors()
    } catch (error) {
      showToast({ title: 'Unable to remove doctor', message: (error as Error).message, tone: 'warning' })
    }
  }

  return (
    <div className="page dashboard-page">
      <section className="page-header panel panel-wide">
        <div>
          <p className="eyebrow">Admin Dashboard</p>
          <h1>Manage your hospital operations</h1>
          <p>
            Control departments, clinicians, and queue performance inside {managedHospital?.name ?? 'your assigned hospital'}.
          </p>
        </div>
        <article className="mini-card hospital-summary-card">
          <div>
            <strong>{managedHospital?.name ?? 'No hospital assigned'}</strong>
            <p>{managedHospital?.address || 'Address not configured yet'}</p>
          </div>
          <span>{managedHospital?.timezone ?? 'Timezone unavailable'}</span>
          <span>{managedHospital?.contact_phone || 'Phone not configured'}</span>
        </article>
      </section>

      <section className="stats-grid overview-stats">
        <StatCard label="Daily Patients" value={analytics?.summary.total_patients ?? 0} helper="Bookings tracked today" />
        <StatCard label="Average Wait" value={`${analytics?.summary.average_wait_minutes ?? 0} min`} helper="Predicted and actual queue wait" />
        <StatCard label="Completed" value={analytics?.summary.completed_patients ?? 0} helper="Consultations closed today" />
        <StatCard label="No-Shows" value={analytics?.summary.no_show_count ?? 0} helper="Auto-skipped missed appointments" />
      </section>

      <section className="dashboard-grid admin-layout">
        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Managed Hospital</p>
              <h2>Department setup for your location</h2>
            </div>
          </div>
          <div className="detail-grid hospital-details-grid">
            <div className="detail-card">
              <span>Hospital</span>
              <strong>{managedHospital?.name ?? 'Not assigned'}</strong>
            </div>
            <div className="detail-card">
              <span>Timezone</span>
              <strong>{managedHospital?.timezone ?? 'Unavailable'}</strong>
            </div>
            <div className="detail-card detail-span">
              <span>Address</span>
              <p>{managedHospital?.address || 'Address not configured yet.'}</p>
            </div>
          </div>

          <form className="form-grid bordered-form" onSubmit={handleCreateDepartment}>
            <label>
              Department Name
              <input onChange={(event) => setDepartmentForm((current) => ({ ...current, name: event.target.value }))} required value={departmentForm.name} />
            </label>
            <label>
              Department Code
              <input onChange={(event) => setDepartmentForm((current) => ({ ...current, code: event.target.value.toUpperCase() }))} required value={departmentForm.code} />
            </label>
            <label>
              Avg Consultation (min)
              <input
                min={5}
                onChange={(event) => setDepartmentForm((current) => ({ ...current, average_consultation_minutes: Number(event.target.value) }))}
                required
                type="number"
                value={departmentForm.average_consultation_minutes}
              />
            </label>
            <button className="button button-secondary" type="submit">
              Add Department
            </button>
          </form>
        </article>

        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Doctor Provisioning</p>
              <h2>Add or deactivate clinicians</h2>
            </div>
          </div>
          <form className="form-grid" onSubmit={handleCreateDoctor}>
            <label>
              Full Name
              <input onChange={(event) => setDoctorForm((current) => ({ ...current, full_name: event.target.value }))} required value={doctorForm.full_name} />
            </label>
            <label>
              Email
              <input onChange={(event) => setDoctorForm((current) => ({ ...current, email: event.target.value }))} required type="email" value={doctorForm.email} />
            </label>
            <label>
              Password
              <input onChange={(event) => setDoctorForm((current) => ({ ...current, password: event.target.value }))} required type="text" value={doctorForm.password} />
            </label>
            <label>
              Department
              <select onChange={(event) => setDoctorForm((current) => ({ ...current, department_id: event.target.value }))} value={doctorForm.department_id}>
                {(departments ?? []).map((department) => (
                  <option key={department.id} value={department.id}>
                    {department.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Specialization
              <input onChange={(event) => setDoctorForm((current) => ({ ...current, specialization: event.target.value }))} value={doctorForm.specialization} />
            </label>
            <label>
              Room Number
              <input onChange={(event) => setDoctorForm((current) => ({ ...current, room_number: event.target.value }))} value={doctorForm.room_number} />
            </label>
            <button className="button button-primary" type="submit">
              Provision Doctor
            </button>
          </form>
        </article>
      </section>

      <section className="dashboard-grid admin-layout secondary-grid">
        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Departments</p>
              <h2>Capacity and configuration</h2>
            </div>
          </div>
          <div className="list-stack">
            {(departments ?? []).map((department) => (
              <div className="mini-card" key={department.id}>
                <div>
                  <strong>{department.name}</strong>
                  <p>{department.average_consultation_minutes} min average consultation time</p>
                </div>
                <button className="link-button" onClick={() => void handleDeleteDepartment(department.id)} type="button">
                  Remove
                </button>
              </div>
            ))}
          </div>
        </article>

        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Doctor Roster</p>
              <h2>Staff currently provisioned</h2>
            </div>
          </div>
          <div className="list-stack">
            {(doctors ?? []).map((doctor) => (
              <div className="mini-card" key={doctor.user_id}>
                <div>
                  <strong>{doctor.full_name}</strong>
                  <p>
                    {doctor.department_name} · {doctor.specialization ?? 'General practice'}
                  </p>
                </div>
                <button className="link-button" onClick={() => void handleDeleteDoctor(doctor.user_id)} type="button">
                  Deactivate
                </button>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="dashboard-grid admin-layout secondary-grid">
        <article className="panel">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Live Queue</p>
              <h2>Hospital-wide queue visibility</h2>
            </div>
          </div>
          <div className="table-shell">
            <table>
              <thead>
                <tr>
                  <th>Token</th>
                  <th>Patient</th>
                  <th>Problem</th>
                  <th>Position</th>
                  <th>ETA</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {(queue?.items ?? []).map((item) => (
                  <tr key={item.appointment_id}>
                    <td>{item.token_number}</td>
                    <td>{item.patient_name}</td>
                    <td>{item.reason || 'Not provided'}</td>
                    <td>{item.queue_position}</td>
                    <td>{item.estimated_wait_minutes} min</td>
                    <td>
                      <StatusBadge status={item.status} />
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
              <p className="eyebrow">Department Analytics</p>
              <h2>Daily throughput by department</h2>
            </div>
          </div>
          <div className="list-stack">
            {(analytics?.departments ?? []).map((department) => (
              <div className="mini-card" key={department.department_name}>
                <div>
                  <strong>{department.department_name}</strong>
                  <p>{department.total_patients} patients</p>
                </div>
                <span>{department.average_wait_minutes} min avg wait</span>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  )
}