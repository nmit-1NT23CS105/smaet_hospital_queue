from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.appointment import AppointmentActionRequest, AppointmentRead, PatientHistoryItem, QueueSnapshot
from app.services.queue_service import queue_service
from app.services.realtime_service import broadcast_appointment_updates

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.get("/me/queue", response_model=QueueSnapshot)
async def my_queue(
    queue_date: date | None = None,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> QueueSnapshot:
    profile = doctor.doctor_profile
    return queue_service.get_queue_snapshot(
        db,
        hospital_id=profile.hospital_id,
        department_id=profile.department_id,
        doctor_id=doctor.id,
        queue_date=queue_date,
    )


@router.post("/me/queue/next", response_model=AppointmentRead)
async def call_next_patient(
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> AppointmentRead:
    appointment = queue_service.call_next(db, doctor=doctor)
    queue_position = queue_service.get_queue_position(db, appointment.id)
    await broadcast_appointment_updates(db, appointment)
    return queue_service.serialize_appointment(appointment, queue_position=queue_position, include_qr=False)


@router.post("/appointments/{appointment_id}/skip", response_model=AppointmentRead)
async def skip_patient(
    appointment_id: UUID,
    payload: AppointmentActionRequest,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> AppointmentRead:
    appointment = queue_service.skip(db, appointment_id=appointment_id, doctor=doctor, notes=payload.notes)
    await broadcast_appointment_updates(db, appointment)
    return queue_service.serialize_appointment(appointment, include_qr=False)


@router.post("/appointments/{appointment_id}/delay", response_model=AppointmentRead)
async def delay_patient(
    appointment_id: UUID,
    payload: AppointmentActionRequest,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> AppointmentRead:
    appointment = queue_service.delay(db, appointment_id=appointment_id, doctor=doctor, notes=payload.notes)
    queue_position = queue_service.get_queue_position(db, appointment.id)
    await broadcast_appointment_updates(db, appointment)
    return queue_service.serialize_appointment(appointment, queue_position=queue_position, include_qr=False)


@router.post("/appointments/{appointment_id}/complete", response_model=AppointmentRead)
async def complete_consultation(
    appointment_id: UUID,
    payload: AppointmentActionRequest,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> AppointmentRead:
    appointment = queue_service.complete(db, appointment_id=appointment_id, doctor=doctor, notes=payload.notes)
    await broadcast_appointment_updates(db, appointment)
    return queue_service.serialize_appointment(appointment, include_qr=False)


@router.get("/patients/{patient_id}/history", response_model=list[PatientHistoryItem])
async def patient_history(
    patient_id: UUID,
    db: Session = Depends(get_db),
    doctor: User = Depends(require_roles(UserRole.DOCTOR)),
) -> list[PatientHistoryItem]:
    return queue_service.get_patient_history(db, patient_id=patient_id)
