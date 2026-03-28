from uuid import UUID

from sqlalchemy import Boolean, Enum, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class Hospital(UUIDMixin, TimestampMixin, Base):
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    address: Mapped[str | None] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(80), default="Asia/Kolkata", nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(String(25))

    departments = relationship("Department", back_populates="hospital", cascade="all, delete-orphan")
    doctors = relationship("DoctorProfile", back_populates="hospital")
    appointments = relationship("Appointment", back_populates="hospital")
    counters = relationship("QueueCounter", back_populates="hospital", cascade="all, delete-orphan")
    users = relationship("User", back_populates="primary_hospital")
