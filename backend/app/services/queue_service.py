import base64
import io
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import qrcode
from fastapi import HTTPException
from sqlalchemy import case, desc
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.appointment import Appointment, AppointmentStatus, QueueCounter
from app.models.department import Department
from app.models.hospital import Hospital
from app.models.queue_event import QueueEvent
from app.models.user import User
from app.schemas.appointment import AppointmentRead, PatientHistoryItem, QueueItem, QueueSnapshot
from app.services.notification_service import notification_service
from app.services.prediction_service import predictor

ACTIVE_STATUSES = {
    AppointmentStatus.BOOKED,
    AppointmentStatus.WAITING,
    AppointmentStatus.DELAYED,
    AppointmentStatus.IN_PROGRESS,
}
OPEN_STATUSES = {
    AppointmentStatus.BOOKED,
    AppointmentStatus.WAITING,
    AppointmentStatus.DELAYED,
}


class QueueService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _appointment_query(self, db: Session):
        return db.query(Appointment).options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor),
            joinedload(Appointment.department),
            joinedload(Appointment.hospital),
        )

    def _ordered_query(self, db: Session):
        in_progress_rank = case((Appointment.status == AppointmentStatus.IN_PROGRESS, 1), else_=0)
        return self._appointment_query(db).order_by(
            desc(in_progress_rank),
            desc(Appointment.is_emergency),
            Appointment.scheduled_start.asc(),
            Appointment.created_at.asc(),
        )

    def _mask_name(self, full_name: str) -> str:
        parts = [part for part in full_name.split() if part]
        if len(parts) <= 1:
            return f"{full_name[:1]}***"
        return f"{parts[0]} {' '.join(part[:1] + '*' for part in parts[1:])}"

    def _create_qr_code(self, appointment: Appointment) -> str:
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr.add_data(
            {
                "appointment_id": str(appointment.id),
                "token_number": appointment.token_number,
                "hospital_id": str(appointment.hospital_id),
                "check_in_url": f"/api/patients/appointments/{appointment.id}/check-in",
            }
        )
        qr.make(fit=True)
        image = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _create_event(
        self,
        db: Session,
        *,
        appointment: Appointment,
        action: str,
        actor_id=None,
        notes: str | None = None,
        meta: dict | None = None,
    ) -> None:
        db.add(
            QueueEvent(
                appointment_id=appointment.id,
                actor_id=actor_id,
                action=action,
                notes=notes,
                meta=meta or {},
            )
        )

    def serialize_appointment(
        self,
        appointment: Appointment,
        queue_position: int | None = None,
        include_qr: bool = False,
    ) -> AppointmentRead:
        return AppointmentRead(
            id=appointment.id,
            token_number=appointment.token_number,
            queue_date=appointment.queue_date,
            scheduled_start=appointment.scheduled_start,
            scheduled_end=appointment.scheduled_end,
            reason=appointment.reason,
            notes=appointment.notes,
            is_emergency=appointment.is_emergency,
            status=appointment.status,
            checked_in_at=appointment.checked_in_at,
            called_at=appointment.called_at,
            consultation_started_at=appointment.consultation_started_at,
            consultation_completed_at=appointment.consultation_completed_at,
            estimated_wait_minutes=appointment.estimated_wait_minutes,
            queue_position=queue_position,
            department_id=appointment.department_id,
            department_name=appointment.department.name,
            doctor_id=appointment.doctor_id,
            doctor_name=appointment.doctor.full_name,
            hospital_id=appointment.hospital_id,
            hospital_name=appointment.hospital.name,
            patient_id=appointment.patient_id,
            patient_name=appointment.patient.full_name,
            qr_code_base64=self._create_qr_code(appointment) if include_qr else None,
            created_at=appointment.created_at,
        )

    def _queue_position_map(self, appointments: list[Appointment]) -> dict[UUID, int]:
        return {appointment.id: index for index, appointment in enumerate(appointments, start=1)}

    def _generate_token_number(self, db: Session, *, hospital_id, department_code: str, queue_date: date) -> str:
        counter = (
            db.query(QueueCounter)
            .filter(QueueCounter.hospital_id == hospital_id, QueueCounter.queue_date == queue_date)
            .with_for_update()
            .first()
        )
        if not counter:
            counter = QueueCounter(hospital_id=hospital_id, queue_date=queue_date, last_value=0)
            db.add(counter)
            db.flush()

        counter.last_value += 1
        prefix = (department_code or "GEN")[:4].upper()
        return f"{prefix}-{queue_date:%y%m%d}-{counter.last_value:03d}"

    def process_missed_appointments(
        self,
        db: Session,
        *,
        doctor_id=None,
        department_id=None,
        hospital_id=None,
        queue_date: date | None = None,
    ) -> list[Appointment]:
        now = datetime.now(timezone.utc)
        grace_limit = now - timedelta(minutes=self.settings.auto_skip_minutes)
        query = self._appointment_query(db).filter(
            Appointment.status.in_(list(OPEN_STATUSES)),
            Appointment.checked_in_at.is_(None),
            Appointment.scheduled_start < grace_limit,
        )
        if doctor_id:
            query = query.filter(Appointment.doctor_id == doctor_id)
        if department_id:
            query = query.filter(Appointment.department_id == department_id)
        if hospital_id:
            query = query.filter(Appointment.hospital_id == hospital_id)
        if queue_date:
            query = query.filter(Appointment.queue_date == queue_date)

        appointments = query.all()
        for appointment in appointments:
            appointment.status = AppointmentStatus.NO_SHOW
            self._create_event(db, appointment=appointment, action="auto_no_show", notes="Auto skipped after grace period")
            notification_service.create_notification(
                db,
                user=appointment.patient,
                title="Appointment marked as missed",
                message=f"Token {appointment.token_number} was auto-marked as no-show after the grace window.",
            )
        if appointments:
            db.commit()
        return appointments

    def book_appointment(
        self,
        db: Session,
        *,
        patient: User,
        hospital_id,
        department_id,
        doctor_id,
        scheduled_start: datetime,
        reason: str | None,
        is_emergency: bool,
    ) -> Appointment:
        if scheduled_start.tzinfo is None:
            scheduled_start = scheduled_start.replace(tzinfo=timezone.utc)
        if scheduled_start < datetime.now(timezone.utc) - timedelta(hours=1):
            raise HTTPException(status_code=400, detail="Appointments cannot be booked in the past")

        queue_date = scheduled_start.date()
        department = db.get(Department, department_id)
        doctor = db.get(User, doctor_id)
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")
        if not doctor or not doctor.doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor not found")
        if doctor.doctor_profile.department_id != department_id or doctor.doctor_profile.hospital_id != hospital_id:
            raise HTTPException(status_code=400, detail="Doctor does not belong to the selected department/hospital")

        token_number = self._generate_token_number(
            db,
            hospital_id=hospital_id,
            department_code=department.code,
            queue_date=queue_date,
        )
        appointment = Appointment(
            hospital_id=hospital_id,
            department_id=department_id,
            doctor_id=doctor_id,
            patient_id=patient.id,
            queue_date=queue_date,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_start + timedelta(minutes=department.average_consultation_minutes),
            token_number=token_number,
            reason=reason,
            is_emergency=is_emergency,
            status=AppointmentStatus.WAITING,
        )
        db.add(appointment)
        db.flush()
        self._create_event(
            db,
            appointment=appointment,
            action="booked",
            actor_id=patient.id,
            meta={"is_emergency": is_emergency},
        )
        notification_service.create_notification(
            db,
            user=patient,
            title="Appointment confirmed",
            message=f"Your token {appointment.token_number} for {doctor.full_name} has been booked.",
        )
        db.commit()
        return self.get_appointment(db, appointment.id)

    def get_appointment(self, db: Session, appointment_id) -> Appointment:
        appointment = self._appointment_query(db).filter(Appointment.id == appointment_id).first()
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        return appointment

    def list_patient_appointments(self, db: Session, *, patient_id) -> list[AppointmentRead]:
        appointments = (
            self._appointment_query(db)
            .filter(Appointment.patient_id == patient_id)
            .order_by(Appointment.created_at.desc())
            .all()
        )
        results: list[AppointmentRead] = []
        for appointment in appointments:
            position = self.get_queue_position(db, appointment.id)
            results.append(self.serialize_appointment(appointment, queue_position=position, include_qr=False))
        return results

    def get_queue_position(self, db: Session, appointment_id) -> int | None:
        appointment = self.get_appointment(db, appointment_id)
        if appointment.status not in ACTIVE_STATUSES:
            return None
        queue = (
            self._ordered_query(db)
            .filter(
                Appointment.doctor_id == appointment.doctor_id,
                Appointment.queue_date == appointment.queue_date,
                Appointment.status.in_(list(ACTIVE_STATUSES)),
            )
            .all()
        )
        positions = self._queue_position_map(queue)
        return positions.get(appointment.id)

    def check_in(self, db: Session, *, appointment_id, patient: User) -> Appointment:
        appointment = self.get_appointment(db, appointment_id)
        if appointment.patient_id != patient.id:
            raise HTTPException(status_code=403, detail="You cannot check in for another patient")
        appointment.checked_in_at = datetime.now(timezone.utc)
        appointment.status = AppointmentStatus.WAITING
        self._create_event(db, appointment=appointment, action="checked_in", actor_id=patient.id)
        db.commit()
        return self.get_appointment(db, appointment.id)

    def get_queue_snapshot(
        self,
        db: Session,
        *,
        hospital_id,
        department_id=None,
        doctor_id=None,
        queue_date: date | None = None,
    ) -> QueueSnapshot:
        queue_date = queue_date or datetime.now(timezone.utc).date()
        self.process_missed_appointments(
            db,
            doctor_id=doctor_id,
            department_id=department_id,
            hospital_id=hospital_id,
            queue_date=queue_date,
        )
        query = self._ordered_query(db).filter(
            Appointment.hospital_id == hospital_id,
            Appointment.queue_date == queue_date,
            Appointment.status.in_(list(ACTIVE_STATUSES)),
        )
        if department_id:
            query = query.filter(Appointment.department_id == department_id)
        if doctor_id:
            query = query.filter(Appointment.doctor_id == doctor_id)

        appointments = query.all()
        hospital = db.get(Hospital, hospital_id)
        if not appointments:
            return QueueSnapshot(
                hospital_id=hospital_id,
                hospital_name=hospital.name if hospital else "",
                department_id=department_id,
                department_name=None,
                doctor_id=doctor_id,
                doctor_name=None,
                total_active=0,
                average_wait_minutes=0,
                current_token=None,
                current_patient_name=None,
                last_updated=datetime.now(timezone.utc),
                items=[],
            )

        average_cache: dict[tuple[UUID, UUID], int] = {}
        items: list[QueueItem] = []
        emergency_before = 0
        for index, appointment in enumerate(appointments, start=1):
            key = (appointment.doctor_id, appointment.department_id)
            if key not in average_cache:
                average_cache[key] = predictor.estimate_consultation_minutes(
                    db,
                    doctor_id=appointment.doctor_id,
                    department_id=appointment.department_id,
                )
            appointment.estimated_wait_minutes = predictor.estimate_wait_minutes(average_cache[key], index, emergency_before)
            items.append(
                QueueItem(
                    appointment_id=appointment.id,
                    patient_id=appointment.patient_id,
                    token_number=appointment.token_number,
                    patient_name=appointment.patient.full_name,
                    masked_patient_name=self._mask_name(appointment.patient.full_name),
                    patient_phone=appointment.patient.phone,
                    reason=appointment.reason,
                    notes=appointment.notes,
                    status=appointment.status,
                    is_emergency=appointment.is_emergency,
                    scheduled_start=appointment.scheduled_start,
                    queue_position=index,
                    estimated_wait_minutes=appointment.estimated_wait_minutes or 0,
                    checked_in=appointment.checked_in_at is not None,
                )
            )
            if appointment.is_emergency:
                emergency_before += 1

        db.commit()
        current = next((item for item in appointments if item.status == AppointmentStatus.IN_PROGRESS), appointments[0])
        return QueueSnapshot(
            hospital_id=appointments[0].hospital_id,
            hospital_name=appointments[0].hospital.name,
            department_id=appointments[0].department_id if department_id else None,
            department_name=appointments[0].department.name if department_id else None,
            doctor_id=appointments[0].doctor_id if doctor_id else None,
            doctor_name=appointments[0].doctor.full_name if doctor_id else None,
            total_active=len(items),
            average_wait_minutes=round(sum(item.estimated_wait_minutes for item in items) / max(len(items), 1)),
            current_token=current.token_number,
            current_patient_name=current.patient.full_name,
            last_updated=datetime.now(timezone.utc),
            items=items,
        )

    def call_next(self, db: Session, *, doctor: User) -> Appointment:
        if not doctor.doctor_profile:
            raise HTTPException(status_code=400, detail="Doctor profile is missing")
        queue_date = datetime.now(timezone.utc).date()
        self.process_missed_appointments(db, doctor_id=doctor.id, queue_date=queue_date)
        current = (
            self._appointment_query(db)
            .filter(
                Appointment.doctor_id == doctor.id,
                Appointment.queue_date == queue_date,
                Appointment.status == AppointmentStatus.IN_PROGRESS,
            )
            .first()
        )
        if current:
            return current

        appointment = (
            self._ordered_query(db)
            .filter(
                Appointment.doctor_id == doctor.id,
                Appointment.queue_date == queue_date,
                Appointment.status.in_(list(OPEN_STATUSES)),
            )
            .first()
        )
        if not appointment:
            raise HTTPException(status_code=404, detail="No patients waiting in queue")

        appointment.status = AppointmentStatus.IN_PROGRESS
        appointment.called_at = datetime.now(timezone.utc)
        appointment.consultation_started_at = appointment.called_at
        self._create_event(db, appointment=appointment, action="called_next", actor_id=doctor.id)
        notification_service.create_notification(
            db,
            user=appointment.patient,
            title="Doctor is ready for you",
            message=f"Please proceed now. Token {appointment.token_number} is in progress.",
        )
        db.commit()
        return self.get_appointment(db, appointment.id)

    def skip(self, db: Session, *, appointment_id, doctor: User, notes: str | None = None) -> Appointment:
        appointment = self.get_appointment(db, appointment_id)
        if appointment.doctor_id != doctor.id:
            raise HTTPException(status_code=403, detail="This appointment is not assigned to you")
        if appointment.status not in ACTIVE_STATUSES:
            raise HTTPException(status_code=400, detail="Appointment is no longer active")
        appointment.status = AppointmentStatus.SKIPPED
        appointment.skipped_count += 1
        appointment.notes = notes or appointment.notes
        self._create_event(db, appointment=appointment, action="skipped", actor_id=doctor.id, notes=notes)
        notification_service.create_notification(
            db,
            user=appointment.patient,
            title="Appointment skipped",
            message=f"Token {appointment.token_number} was skipped. Please contact the front desk if needed.",
        )
        db.commit()
        return self.get_appointment(db, appointment.id)

    def delay(self, db: Session, *, appointment_id, doctor: User, notes: str | None = None) -> Appointment:
        appointment = self.get_appointment(db, appointment_id)
        if appointment.doctor_id != doctor.id:
            raise HTTPException(status_code=403, detail="This appointment is not assigned to you")
        if appointment.status not in ACTIVE_STATUSES:
            raise HTTPException(status_code=400, detail="Appointment is no longer active")
        appointment.status = AppointmentStatus.DELAYED
        appointment.scheduled_start = appointment.scheduled_start + timedelta(minutes=self.settings.delayed_slot_minutes)
        if appointment.scheduled_end:
            appointment.scheduled_end = appointment.scheduled_end + timedelta(minutes=self.settings.delayed_slot_minutes)
        appointment.notes = notes or appointment.notes
        self._create_event(db, appointment=appointment, action="delayed", actor_id=doctor.id, notes=notes)
        notification_service.create_notification(
            db,
            user=appointment.patient,
            title="Appointment delayed",
            message=f"Token {appointment.token_number} has been moved back by {self.settings.delayed_slot_minutes} minutes.",
        )
        db.commit()
        return self.get_appointment(db, appointment.id)

    def complete(self, db: Session, *, appointment_id, doctor: User, notes: str | None = None) -> Appointment:
        appointment = self.get_appointment(db, appointment_id)
        if appointment.doctor_id != doctor.id:
            raise HTTPException(status_code=403, detail="This appointment is not assigned to you")
        if appointment.status not in ACTIVE_STATUSES:
            raise HTTPException(status_code=400, detail="Appointment is no longer active")
        appointment.status = AppointmentStatus.COMPLETED
        appointment.notes = notes or appointment.notes
        appointment.consultation_completed_at = datetime.now(timezone.utc)
        if not appointment.consultation_started_at:
            appointment.consultation_started_at = appointment.consultation_completed_at - timedelta(minutes=10)
        self._create_event(db, appointment=appointment, action="completed", actor_id=doctor.id, notes=notes)
        notification_service.create_notification(
            db,
            user=appointment.patient,
            title="Consultation completed",
            message=f"Your visit for token {appointment.token_number} has been marked complete.",
        )
        db.commit()
        return self.get_appointment(db, appointment.id)

    def get_patient_history(self, db: Session, *, patient_id) -> list[PatientHistoryItem]:
        appointments = (
            self._appointment_query(db)
            .filter(Appointment.patient_id == patient_id)
            .order_by(Appointment.queue_date.desc(), Appointment.created_at.desc())
            .all()
        )
        return [
            PatientHistoryItem(
                appointment_id=appointment.id,
                token_number=appointment.token_number,
                doctor_name=appointment.doctor.full_name,
                department_name=appointment.department.name,
                queue_date=appointment.queue_date,
                status=appointment.status,
                consultation_completed_at=appointment.consultation_completed_at,
                reason=appointment.reason,
            )
            for appointment in appointments
        ]


queue_service = QueueService()
