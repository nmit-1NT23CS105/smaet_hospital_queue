from collections import deque
from statistics import mean

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.appointment import Appointment, AppointmentStatus
from app.models.department import Department


class WaitTimePredictor:
    def __init__(self) -> None:
        self.settings = get_settings()

    def estimate_consultation_minutes(self, db: Session, *, doctor_id, department_id) -> int:
        completed = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == doctor_id,
                Appointment.status == AppointmentStatus.COMPLETED,
                Appointment.consultation_started_at.is_not(None),
                Appointment.consultation_completed_at.is_not(None),
            )
            .order_by(Appointment.consultation_completed_at.desc())
            .limit(25)
            .all()
        )

        durations: deque[float] = deque(maxlen=25)
        for item in completed:
            duration = (item.consultation_completed_at - item.consultation_started_at).total_seconds() / 60
            if duration > 0:
                durations.append(duration)

        if durations:
            weighted = list(durations)
            midpoint = max(len(weighted) // 2, 1)
            recent_bias = weighted[midpoint:]
            return max(5, round((mean(weighted) * 0.45) + (mean(recent_bias) * 0.55)))

        department_average = db.query(Department.average_consultation_minutes).filter(Department.id == department_id).scalar()
        return int(department_average or self.settings.default_consultation_minutes)

    def estimate_wait_minutes(self, average_consultation_minutes: int, queue_position: int, emergency_load: int) -> int:
        base_wait = max(queue_position - 1, 0) * average_consultation_minutes
        emergency_penalty = emergency_load * 3
        return max(0, round(base_wait + emergency_penalty))


predictor = WaitTimePredictor()
