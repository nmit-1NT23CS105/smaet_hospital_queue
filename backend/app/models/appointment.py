import enum
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import JSON, Boolean, Date, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class AppointmentStatus(str, enum.Enum):
    BOOKED = "booked"
    WAITING = "waiting"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    DELAYED = "delayed"
    NO_SHOW = "no_show"
    CANCELLED = "cancelled"


class Appointment(UUIDMixin, TimestampMixin, Base):
    hospital_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("hospital.id"), nullable=False, index=True)
    department_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("department.id"), nullable=False, index=True)
    doctor_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("user.id"), nullable=False, index=True)
    patient_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("user.id"), nullable=False, index=True)
    queue_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    token_number: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    is_emergency: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    status: Mapped[AppointmentStatus] = mapped_column(Enum(AppointmentStatus), default=AppointmentStatus.WAITING, nullable=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consultation_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consultation_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    skipped_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_wait_minutes: Mapped[int | None] = mapped_column(Integer)
    meta: Mapped[dict | None] = mapped_column(JSON)

    hospital = relationship("Hospital", back_populates="appointments")
    department = relationship("Department", back_populates="appointments")
    doctor = relationship("User", back_populates="doctor_appointments", foreign_keys=[doctor_id])
    patient = relationship("User", back_populates="patient_appointments", foreign_keys=[patient_id])
    queue_events = relationship("QueueEvent", back_populates="appointment", cascade="all, delete-orphan")


class QueueCounter(UUIDMixin, TimestampMixin, Base):
    __table_args__ = (UniqueConstraint("hospital_id", "queue_date", name="uq_queue_counter_hospital_date"),)

    hospital_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("hospital.id"), nullable=False)
    queue_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    hospital = relationship("Hospital", back_populates="counters")
