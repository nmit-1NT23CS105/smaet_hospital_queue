import { useEffect, useState } from 'react'
import useSWR from 'swr'

import { QueueProgressBar } from '../components/QueueProgressBar'
import { StatusBadge } from '../components/StatusBadge'
import { TokenCard } from '../components/TokenCard'
import { useQueueSocket } from '../hooks/useQueueSocket'
import { swrFetcher } from '../services/api'
import { formatDateTime } from '../services/format'
import type { Department, Doctor, Hospital, QueueSnapshot } from '../types/api'

export function LiveQueuePage() {
  const { data: hospitals } = useSWR<Hospital[]>('/patients/hospitals', swrFetcher)
  const [selectedHospitalId, setSelectedHospitalId] = useState('')
  const [selectedDepartmentId, setSelectedDepartmentId] = useState('')
  const [selectedDoctorId, setSelectedDoctorId] = useState('')
  const [liveSnapshot, setLiveSnapshot] = useState<QueueSnapshot | null>(null)

  const { data: departments } = useSWR<Department[]>(
    selectedHospitalId ? `/patients/departments?hospital_id=${selectedHospitalId}` : null,
    swrFetcher,
  )
  const { data: doctors } = useSWR<Doctor[]>(
    selectedHospitalId ? `/patients/doctors?hospital_id=${selectedHospitalId}${selectedDepartmentId ? `&department_id=${selectedDepartmentId}` : ''}` : null,
    swrFetcher,
  )
  const queuePath = selectedHospitalId
    ? `/queue/live?hospital_id=${selectedHospitalId}${selectedDepartmentId ? `&department_id=${selectedDepartmentId}` : ''}${selectedDoctorId ? `&doctor_id=${selectedDoctorId}` : ''}`
    : null
  const { data: queue } = useSWR<QueueSnapshot>(queuePath, swrFetcher)

  useEffect(() => {
    if (!selectedHospitalId && hospitals?.length) {
      setSelectedHospitalId(hospitals[0].id)
    }
  }, [hospitals, selectedHospitalId])

  useQueueSocket({
    hospitalId: selectedHospitalId,
    departmentId: selectedDepartmentId || undefined,
    doctorId: selectedDoctorId || undefined,
    enabled: Boolean(selectedHospitalId),
    onSnapshot: (snapshot) => {
      setLiveSnapshot(snapshot)
    },
  })

  const snapshot = liveSnapshot ?? queue

  return (
    <div className="page queue-live-page">
      <section className="page-header panel panel-wide">
        <div>
          <p className="eyebrow">Public Queue Display</p>
          <h1>Live queue transparency for waiting areas and kiosks</h1>
          <p>Share a clean, privacy-friendly queue feed across lobby screens, tablets, or kiosk monitors.</p>
        </div>
        <div className="toolbar-row three-up">
          <label className="toolbar-field">
            Hospital
            <select
              onChange={(event) => {
                setSelectedHospitalId(event.target.value)
                setSelectedDepartmentId('')
                setSelectedDoctorId('')
                setLiveSnapshot(null)
              }}
              value={selectedHospitalId}
            >
              {(hospitals ?? []).map((hospital) => (
                <option key={hospital.id} value={hospital.id}>
                  {hospital.name}
                </option>
              ))}
            </select>
          </label>
          <label className="toolbar-field">
            Department
            <select
              onChange={(event) => {
                setSelectedDepartmentId(event.target.value)
                setSelectedDoctorId('')
                setLiveSnapshot(null)
              }}
              value={selectedDepartmentId}
            >
              <option value="">All departments</option>
              {(departments ?? []).map((department) => (
                <option key={department.id} value={department.id}>
                  {department.name}
                </option>
              ))}
            </select>
          </label>
          <label className="toolbar-field">
            Doctor
            <select onChange={(event) => setSelectedDoctorId(event.target.value)} value={selectedDoctorId}>
              <option value="">All doctors</option>
              {(doctors ?? []).map((doctor) => (
                <option key={doctor.user_id} value={doctor.user_id}>
                  {doctor.full_name}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      {snapshot?.current_token ? (
        <TokenCard
          departmentName={snapshot.department_name ?? 'Hospital Queue'}
          doctorName={snapshot.doctor_name ?? snapshot.hospital_name}
          estimatedWaitMinutes={snapshot.average_wait_minutes}
          queuePosition={1}
          token={snapshot.current_token}
        />
      ) : (
        <article className="panel empty-state panel-wide">
          <h3>No active queue</h3>
          <p>The selected hospital does not currently have any active patients in line.</p>
        </article>
      )}

      <section className="panel panel-wide">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Queue Feed</p>
            <h2>Masked, lobby-safe queue order</h2>
          </div>
        </div>
        <div className="card-grid live-feed-grid">
          {(snapshot?.items ?? []).map((item) => (
            <article className="queue-card lobby-card" key={item.appointment_id}>
              <div className="queue-card-head">
                <div>
                  <strong>{item.token_number}</strong>
                  <p>{item.masked_patient_name}</p>
                </div>
                <StatusBadge status={item.status} />
              </div>
              <p>Scheduled at {formatDateTime(item.scheduled_start)}</p>
              <QueueProgressBar position={item.queue_position} total={snapshot?.total_active ?? 0} />
              <div className="queue-meta-row">
                <span>Position {item.queue_position}</span>
                <span>ETA {item.estimated_wait_minutes} min</span>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}
