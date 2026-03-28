from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class Department(UUIDMixin, TimestampMixin, Base):
    __table_args__ = (UniqueConstraint("hospital_id", "name", name="uq_department_hospital_name"),)

    hospital_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("hospital.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    average_consultation_minutes: Mapped[int] = mapped_column(Integer, default=12, nullable=False)

    hospital = relationship("Hospital", back_populates="departments")
    doctors = relationship("DoctorProfile", back_populates="department")
    appointments = relationship("Appointment", back_populates="department")
