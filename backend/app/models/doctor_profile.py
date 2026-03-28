from uuid import UUID

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class DoctorProfile(UUIDMixin, TimestampMixin, Base):
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("user.id"), nullable=False, unique=True)
    department_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("department.id"), nullable=False, index=True)
    hospital_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("hospital.id"), nullable=False, index=True)
    specialization: Mapped[str | None] = mapped_column(String(120))
    room_number: Mapped[str | None] = mapped_column(String(30))
    experience_years: Mapped[int | None] = mapped_column(Integer)
    consultation_fee: Mapped[float | None] = mapped_column(Float)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="doctor_profile")
    department = relationship("Department", back_populates="doctors")
    hospital = relationship("Hospital", back_populates="doctors")
