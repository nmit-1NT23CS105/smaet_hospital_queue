from datetime import date

from app.schemas.common import ORMModel


class AnalyticsSummary(ORMModel):
    queue_date: date
    total_patients: int
    waiting_patients: int
    emergency_patients: int
    completed_patients: int
    average_wait_minutes: float
    average_consultation_minutes: float
    no_show_count: int


class DepartmentAnalytics(ORMModel):
    department_name: str
    total_patients: int
    average_wait_minutes: float
