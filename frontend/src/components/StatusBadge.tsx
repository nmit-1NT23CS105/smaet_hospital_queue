import type { AppointmentStatus } from '../types/api'

const labelMap: Record<AppointmentStatus, string> = {
  booked: 'Booked',
  waiting: 'Waiting',
  in_progress: 'In Progress',
  completed: 'Done',
  skipped: 'Skipped',
  delayed: 'Delayed',
  no_show: 'No Show',
  cancelled: 'Cancelled',
}

export function StatusBadge({ status }: { status: AppointmentStatus }) {
  return <span className={`status-badge status-${status}`}>{labelMap[status]}</span>
}
