export type UserRole = 'patient' | 'doctor' | 'admin'
export type AppointmentStatus = 'booked' | 'waiting' | 'in_progress' | 'completed' | 'skipped' | 'delayed' | 'no_show' | 'cancelled'

export interface User {
  id: string
  full_name: string
  email: string
  phone?: string | null
  role: UserRole
  is_active: boolean
  primary_hospital_id?: string | null
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Hospital {
  id: string
  name: string
  slug: string
  address?: string | null
  timezone: string
  contact_phone?: string | null
}

export interface Department {
  id: string
  hospital_id: string
  name: string
  code: string
  average_consultation_minutes: number
}

export interface Doctor {
  user_id: string
  profile_id: string
  full_name: string
  email: string
  phone?: string | null
  department_id: string
  department_name: string
  hospital_id: string
  hospital_name: string
  specialization?: string | null
  room_number?: string | null
  experience_years?: number | null
  consultation_fee?: number | null
  is_available: boolean
}

export interface Appointment {
  id: string
  token_number: string
  queue_date: string
  scheduled_start: string
  scheduled_end?: string | null
  reason?: string | null
  notes?: string | null
  is_emergency: boolean
  status: AppointmentStatus
  checked_in_at?: string | null
  called_at?: string | null
  consultation_started_at?: string | null
  consultation_completed_at?: string | null
  estimated_wait_minutes?: number | null
  queue_position?: number | null
  department_id: string
  department_name: string
  doctor_id: string
  doctor_name: string
  hospital_id: string
  hospital_name: string
  patient_id: string
  patient_name: string
  created_at: string
}

export interface QueueItem {
  appointment_id: string
  patient_id: string
  token_number: string
  patient_name: string
  masked_patient_name: string
  patient_phone?: string | null
  reason?: string | null
  notes?: string | null
  status: AppointmentStatus
  is_emergency: boolean
  scheduled_start: string
  queue_position: number
  estimated_wait_minutes: number
  checked_in: boolean
}

export interface QueueSnapshot {
  hospital_id: string
  hospital_name: string
  department_id?: string | null
  department_name?: string | null
  doctor_id?: string | null
  doctor_name?: string | null
  total_active: number
  average_wait_minutes: number
  current_token?: string | null
  current_patient_name?: string | null
  last_updated: string
  items: QueueItem[]
}

export interface HistoryItem {
  appointment_id: string
  token_number: string
  doctor_name: string
  department_name: string
  queue_date: string
  status: AppointmentStatus
  consultation_completed_at?: string | null
  reason?: string | null
}

export interface NotificationItem {
  id: string
  title: string
  message: string
  channel: 'in_app' | 'email' | 'sms'
  is_read: boolean
  created_at: string
}

export interface AnalyticsSummary {
  queue_date: string
  total_patients: number
  waiting_patients: number
  emergency_patients: number
  completed_patients: number
  average_wait_minutes: number
  average_consultation_minutes: number
  no_show_count: number
}

export interface DepartmentAnalytics {
  department_name: string
  total_patients: number
  average_wait_minutes: number
}

export interface AnalyticsResponse {
  summary: AnalyticsSummary
  departments: DepartmentAnalytics[]
}