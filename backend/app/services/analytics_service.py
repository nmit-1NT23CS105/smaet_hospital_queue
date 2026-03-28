from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.analytics import AnalyticsSummary, DepartmentAnalytics


class AnalyticsService:
    def get_summary(self, db: Session, *, hospital_id, queue_date: date) -> AnalyticsSummary:
        appointments = (
            db.query(Appointment)
            .options(joinedload(Appointment.department))
            .filter(Appointment.hospital_id == hospital_id, Appointment.queue_date == queue_date)
            .all()
        )

        wait_samples: list[float] = []
        consultation_samples: list[float] = []
        for appointment in appointments:
            if appointment.called_at:
                wait_samples.append((appointment.called_at - appointment.scheduled_start).total_seconds() / 60)
            elif appointment.estimated_wait_minutes is not None:
                wait_samples.append(float(appointment.estimated_wait_minutes))

            if appointment.consultation_started_at and appointment.consultation_completed_at:
                consultation_samples.append(
                    (appointment.consultation_completed_at - appointment.consultation_started_at).total_seconds() / 60
                )

        return AnalyticsSummary(
            queue_date=queue_date,
            total_patients=len(appointments),
            waiting_patients=len(
                [item for item in appointments if item.status in {AppointmentStatus.WAITING, AppointmentStatus.BOOKED, AppointmentStatus.DELAYED}]
            ),
            emergency_patients=len([item for item in appointments if item.is_emergency]),
            completed_patients=len([item for item in appointments if item.status == AppointmentStatus.COMPLETED]),
            average_wait_minutes=round(sum(wait_samples) / max(len(wait_samples), 1), 2),
            average_consultation_minutes=round(sum(consultation_samples) / max(len(consultation_samples), 1), 2),
            no_show_count=len([item for item in appointments if item.status == AppointmentStatus.NO_SHOW]),
        )

    def get_department_breakdown(self, db: Session, *, hospital_id, queue_date: date) -> list[DepartmentAnalytics]:
        appointments = (
            db.query(Appointment)
            .options(joinedload(Appointment.department))
            .filter(Appointment.hospital_id == hospital_id, Appointment.queue_date == queue_date)
            .all()
        )

        grouped: dict[str, list[Appointment]] = {}
        for appointment in appointments:
            grouped.setdefault(appointment.department.name, []).append(appointment)

        results: list[DepartmentAnalytics] = []
        for department_name, entries in grouped.items():
            wait_samples = [
                (entry.called_at - entry.scheduled_start).total_seconds() / 60
                for entry in entries
                if entry.called_at is not None
            ]
            results.append(
                DepartmentAnalytics(
                    department_name=department_name,
                    total_patients=len(entries),
                    average_wait_minutes=round(sum(wait_samples) / max(len(wait_samples), 1), 2),
                )
            )
        return sorted(results, key=lambda item: item.total_patients, reverse=True)


analytics_service = AnalyticsService()
