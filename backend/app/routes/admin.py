from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_roles
from app.database.session import get_db
from app.models.appointment import Appointment
from app.models.department import Department
from app.models.doctor_profile import DoctorProfile
from app.models.hospital import Hospital
from app.models.user import User, UserRole
from app.schemas.common import MessageResponse
from app.schemas.reference import DepartmentCreate, DepartmentRead, DoctorCreate, DoctorRead, HospitalCreate, HospitalRead
from app.services.analytics_service import analytics_service
from app.services.auth_service import auth_service
from app.services.queue_service import queue_service

router = APIRouter(prefix='/admin', tags=['Admin'])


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


def _require_admin_hospital(admin: User) -> UUID:
    if not admin.primary_hospital_id:
        raise HTTPException(status_code=400, detail='Admin is not linked to a hospital')
    return admin.primary_hospital_id


def _ensure_hospital_scope(admin: User, hospital_id: UUID | None = None) -> UUID:
    managed_hospital_id = _require_admin_hospital(admin)
    if hospital_id and hospital_id != managed_hospital_id:
        raise HTTPException(status_code=403, detail='You can only manage your assigned hospital')
    return managed_hospital_id


@router.get('/hospitals', response_model=list[HospitalRead])
async def list_hospitals(
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[HospitalRead]:
    managed_hospital_id = _require_admin_hospital(admin)
    hospital = db.get(Hospital, managed_hospital_id)
    if not hospital:
        return []
    return [HospitalRead.model_validate(hospital)]


@router.post('/hospitals', response_model=HospitalRead, status_code=status.HTTP_201_CREATED)
async def create_hospital(
    _: HospitalCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> HospitalRead:
    _require_admin_hospital(admin)
    raise HTTPException(status_code=403, detail='Admins can only manage their assigned hospital')


@router.get('/departments', response_model=list[DepartmentRead])
async def list_departments(
    hospital_id: UUID | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[DepartmentRead]:
    managed_hospital_id = _ensure_hospital_scope(admin, hospital_id)
    departments = db.query(Department).filter(Department.hospital_id == managed_hospital_id).order_by(Department.name.asc()).all()
    return [DepartmentRead.model_validate(department) for department in departments]


@router.post('/departments', response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> DepartmentRead:
    managed_hospital_id = _ensure_hospital_scope(admin, payload.hospital_id)
    department = Department(
        hospital_id=managed_hospital_id,
        name=payload.name,
        code=payload.code.upper(),
        average_consultation_minutes=payload.average_consultation_minutes,
    )
    db.add(department)
    db.commit()
    db.refresh(department)
    return DepartmentRead.model_validate(department)


@router.delete('/departments/{department_id}', response_model=MessageResponse)
async def delete_department(
    department_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> MessageResponse:
    managed_hospital_id = _require_admin_hospital(admin)
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(status_code=404, detail='Department not found')
    if department.hospital_id != managed_hospital_id:
        raise HTTPException(status_code=403, detail='You can only manage your assigned hospital')
    if db.query(DoctorProfile).filter(DoctorProfile.department_id == department_id).count() > 0:
        raise HTTPException(status_code=400, detail='Remove or reassign doctors before deleting this department')
    if db.query(Appointment).filter(Appointment.department_id == department_id).count() > 0:
        raise HTTPException(status_code=400, detail='Department has appointment history and cannot be deleted')
    db.delete(department)
    db.commit()
    return MessageResponse(message='Department removed successfully')


@router.get('/doctors', response_model=list[DoctorRead])
async def list_doctors(
    hospital_id: UUID | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[DoctorRead]:
    managed_hospital_id = _ensure_hospital_scope(admin, hospital_id)
    profiles = (
        db.query(DoctorProfile)
        .options(joinedload(DoctorProfile.user), joinedload(DoctorProfile.department), joinedload(DoctorProfile.hospital))
        .filter(DoctorProfile.hospital_id == managed_hospital_id)
        .order_by(DoctorProfile.created_at.desc())
        .all()
    )
    return [serialize_doctor(profile) for profile in profiles]


@router.post('/doctors', response_model=DoctorRead, status_code=status.HTTP_201_CREATED)
async def create_doctor(
    payload: DoctorCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> DoctorRead:
    managed_hospital_id = _ensure_hospital_scope(admin, payload.hospital_id)
    department = db.get(Department, payload.department_id)
    if not department or department.hospital_id != managed_hospital_id:
        raise HTTPException(status_code=400, detail='Department does not belong to your hospital')

    try:
        user = auth_service.register_user(
            db,
            full_name=payload.full_name,
            email=payload.email,
            password=payload.password,
            phone=payload.phone,
            role=UserRole.DOCTOR,
            primary_hospital_id=managed_hospital_id,
            allow_staff=True,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    profile = DoctorProfile(
        user_id=user.id,
        department_id=department.id,
        hospital_id=managed_hospital_id,
        specialization=payload.specialization,
        room_number=payload.room_number,
        experience_years=payload.experience_years,
        consultation_fee=payload.consultation_fee,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    profile = (
        db.query(DoctorProfile)
        .options(joinedload(DoctorProfile.user), joinedload(DoctorProfile.department), joinedload(DoctorProfile.hospital))
        .filter(DoctorProfile.id == profile.id)
        .first()
    )
    return serialize_doctor(profile)


@router.delete('/doctors/{doctor_user_id}', response_model=MessageResponse)
async def remove_doctor(
    doctor_user_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> MessageResponse:
    managed_hospital_id = _require_admin_hospital(admin)
    doctor = db.get(User, doctor_user_id)
    if not doctor or doctor.role != UserRole.DOCTOR:
        raise HTTPException(status_code=404, detail='Doctor not found')
    doctor_hospital_id = doctor.doctor_profile.hospital_id if doctor.doctor_profile else doctor.primary_hospital_id
    if doctor_hospital_id != managed_hospital_id:
        raise HTTPException(status_code=403, detail='You can only manage your assigned hospital')
    doctor.is_active = False
    if doctor.doctor_profile:
        doctor.doctor_profile.is_available = False
    db.commit()
    return MessageResponse(message='Doctor deactivated successfully')


@router.get('/queues')
async def view_all_queues(
    hospital_id: UUID | None = None,
    department_id: UUID | None = None,
    doctor_id: UUID | None = None,
    queue_date: date | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    managed_hospital_id = _ensure_hospital_scope(admin, hospital_id)
    return queue_service.get_queue_snapshot(
        db,
        hospital_id=managed_hospital_id,
        department_id=department_id,
        doctor_id=doctor_id,
        queue_date=queue_date,
    )


@router.get('/analytics')
async def analytics_dashboard(
    hospital_id: UUID | None = None,
    queue_date: date | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    managed_hospital_id = _ensure_hospital_scope(admin, hospital_id)
    selected_date = queue_date or datetime.utcnow().date()
    summary = analytics_service.get_summary(db, hospital_id=managed_hospital_id, queue_date=selected_date)
    departments = analytics_service.get_department_breakdown(db, hospital_id=managed_hospital_id, queue_date=selected_date)
    return {
        'summary': summary.model_dump(mode='json'),
        'departments': [item.model_dump(mode='json') for item in departments],
    }