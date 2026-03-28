from app.schemas.analytics import AnalyticsSummary, DepartmentAnalytics
from app.schemas.appointment import (
    AppointmentActionRequest,
    AppointmentCreate,
    AppointmentRead,
    PatientHistoryItem,
    QueueCheckInResponse,
    QueueItem,
    QueueSnapshot,
)
from app.schemas.auth import AuthLoginRequest, AuthRegisterRequest, TokenResponse, UserRead
from app.schemas.common import MessageResponse
from app.schemas.notification import NotificationRead
from app.schemas.reference import DepartmentCreate, DepartmentRead, DoctorCreate, DoctorRead, HospitalCreate, HospitalRead

__all__ = [
    "AnalyticsSummary",
    "AppointmentActionRequest",
    "AppointmentCreate",
    "AppointmentRead",
    "AuthLoginRequest",
    "AuthRegisterRequest",
    "DepartmentAnalytics",
    "DepartmentCreate",
    "DepartmentRead",
    "DoctorCreate",
    "DoctorRead",
    "HospitalCreate",
    "HospitalRead",
    "MessageResponse",
    "NotificationRead",
    "PatientHistoryItem",
    "QueueCheckInResponse",
    "QueueItem",
    "QueueSnapshot",
    "TokenResponse",
    "UserRead",
]
