from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_roles
from app.database.session import get_db
from app.models.department import Department
from app.models.doctor_profile import DoctorProfile
from app.models.hospital import Hospital
from app.models.user import User, UserRole
from app.schemas.appointment import AppointmentCreate, AppointmentRead, PatientHistoryItem, QueueCheckInResponse
from app.schemas.common import MessageResponse
from app.schemas.reference import DepartmentRead, DoctorRead, HospitalRead
from app.services.queue_service import queue_service
from app.services.realtime_service import broadcast_appointment_updates

router = APIRouter(prefix='/patients', tags=['Patients'])


def serialize_doctor(profile: DoctorProfile) -> DoctorRead:
    return DoctorRead(
        user_id=profile.user.id,
        profile_id=profile.id,
        full_name=profile.user.full_name,
        email=profile.user.email,
        phone=profile.user.phone,
        department_id=profile.department.id,
        department_name=profile.department.name,
        hospital_id=profile.hospital.id,
        hospital_name=profile.hospital.name,
        specialization=profile.specialization,
        room_number=profile.room_number,
        experience_years=profile.experience_years,
        consultation_fee=profile.consultation_fee,
        is_available=profile.is_available,
    )


@router.get('/hospitals', response_model=list[HospitalRead])
async def list_hospitals(db: Session = Depends(get_db)) -> list[HospitalRead]:
    hospitals = db.query(Hospital).order_by(Hospital.name.asc()).all()
    return [HospitalRead.model_validate(hospital) for hospital in hospitals]


@router.get('/departments', response_model=list[DepartmentRead])
async def list_departments(hospital_id: UUID, db: Session = Depends(get_db)) -> list[DepartmentRead]:
    departments = (
        db.query(Department)
        .filter(Department.hospital_id == hospital_id)
        .order_by(Department.name.asc())
        .all()
    )
    return [DepartmentRead.model_validate(department) for department in departments]


@router.get('/doctors', response_model=list[DoctorRead])
async def list_doctors(
    hospital_id: UUID,
    department_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> list[DoctorRead]:
    query = (
        db.query(DoctorProfile)
        .options(joinedload(DoctorProfile.user), joinedload(DoctorProfile.department), joinedload(DoctorProfile.hospital))
        .filter(DoctorProfile.hospital_id == hospital_id)
        .order_by(DoctorProfile.created_at.desc())
    )
    if department_id:
        query = query.filter(DoctorProfile.department_id == department_id)
    return [serialize_doctor(profile) for profile in query.all()]


@router.post('/appointments', response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
async def book_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    patient: User = Depends(require_roles(UserRole.PATIENT)),
) -> AppointmentRead:
    appointment = queue_service.book_appointment(
        db,
        patient=patient,
        hospital_id=payload.hospital_id,
        department_id=payload.department_id,
        doctor_id=payload.doctor_id,
        scheduled_start=payload.scheduled_start,
        reason=payload.reason,
        is_emergency=payload.is_emergency,
    )
    queue_position = queue_service.get_queue_position(db, appointment.id)
    await broadcast_appointment_updates(db, appointment)
    return queue_service.serialize_appointment(appointment, queue_position=queue_position, include_qr=False)


@router.get('/appointments', response_model=list[AppointmentRead])
async def my_appointments(
    db: Session = Depends(get_db),
    patient: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[AppointmentRead]:
    return queue_service.list_patient_appointments(db, patient_id=patient.id)


@router.get('/appointments/{appointment_id}/queue', response_model=AppointmentRead)
async def appointment_queue_status(
    appointment_id: UUID,
    db: Session = Depends(get_db),
    patient: User = Depends(require_roles(UserRole.PATIENT)),
) -> AppointmentRead:
    appointment = queue_service.get_appointment(db, appointment_id)
    if appointment.patient_id != patient.id:
        raise HTTPException(status_code=403, detail="You cannot view another patient's appointment")
    queue_position = queue_service.get_queue_position(db, appointment.id)
    return queue_service.serialize_appointment(appointment, queue_position=queue_position, include_qr=False)


@router.post('/appointments/{appointment_id}/check-in', response_model=QueueCheckInResponse)
async def check_in_appointment(
    appointment_id: UUID,
    db: Session = Depends(get_db),
    patient: User = Depends(require_roles(UserRole.PATIENT)),
) -> QueueCheckInResponse:
    appointment = queue_service.check_in(db, appointment_id=appointment_id, patient=patient)
    await broadcast_appointment_updates(db, appointment)
    return QueueCheckInResponse(
        appointment_id=appointment.id,
        checked_in_at=appointment.checked_in_at,
        message=f'Check-in complete for token {appointment.token_number}.',
    )


@router.get('/history', response_model=list[PatientHistoryItem])
async def patient_history(
    db: Session = Depends(get_db),
    patient: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[PatientHistoryItem]:
    return queue_service.get_patient_history(db, patient_id=patient.id)