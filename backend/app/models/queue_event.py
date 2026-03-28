from uuid import UUID

from sqlalchemy import JSON, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class QueueEvent(UUIDMixin, TimestampMixin, Base):
    appointment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("appointment.id"), nullable=False, index=True)
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("user.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    meta: Mapped[dict | None] = mapped_column(JSON)

    appointment = relationship("Appointment", back_populates="queue_events")
    actor = relationship("User", back_populates="queue_events")
