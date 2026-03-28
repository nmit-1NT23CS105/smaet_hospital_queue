from datetime import date, datetime
from uuid import UUID

from pydantic import Field

from app.models.appointment import AppointmentStatus
from app.schemas.common import ORMModel


class AppointmentCreate(ORMModel):
    hospital_id: UUID
    department_id: UUID
    doctor_id: UUID
    scheduled_start: datetime
    reason: str | None = Field(default=None, max_length=1000)
    is_emergency: bool = False


class AppointmentActionRequest(ORMModel):
    notes: str | None = Field(default=None, max_length=1000)


class QueueCheckInResponse(ORMModel):
    appointment_id: UUID
    checked_in_at: datetime
    message: str


class AppointmentRead(ORMModel):
    id: UUID
    token_number: str
    queue_date: date
    scheduled_start: datetime
    scheduled_end: datetime | None = None
    reason: str | None = None
    notes: str | None = None
    is_emergency: bool
    status: AppointmentStatus
    checked_in_at: datetime | None = None
    called_at: datetime | None = None
    consultation_started_at: datetime | None = None
    consultation_completed_at: datetime | None = None
    estimated_wait_minutes: int | None = None
    queue_position: int | None = None
    department_id: UUID
    department_name: str
    doctor_id: UUID
    doctor_name: str
    hospital_id: UUID
    hospital_name: str
    patient_id: UUID
    patient_name: str
    qr_code_base64: str | None = None
    created_at: datetime


class QueueItem(ORMModel):
    appointment_id: UUID
    patient_id: UUID
    token_number: str
    patient_name: str
    masked_patient_name: str
    patient_phone: str | None = None
    reason: str | None = None
    notes: str | None = None
    status: AppointmentStatus
    is_emergency: bool
    scheduled_start: datetime
    queue_position: int
    estimated_wait_minutes: int
    checked_in: bool


class QueueSnapshot(ORMModel):
    hospital_id: UUID
    hospital_name: str
    department_id: UUID | None = None
    department_name: str | None = None
    doctor_id: UUID | None = None
    doctor_name: str | None = None
    total_active: int
    average_wait_minutes: int
    current_token: str | None = None
    current_patient_name: str | None = None
    last_updated: datetime
    items: list[QueueItem]


class PatientHistoryItem(ORMModel):
    appointment_id: UUID
    token_number: str
    doctor_name: str
    department_name: str
    queue_date: date
    status: AppointmentStatus
    consultation_completed_at: datetime | None = None
    reason: str | None = None