from datetime import datetime
from uuid import UUID

from app.models.notification import NotificationChannel
from app.schemas.common import ORMModel


class NotificationRead(ORMModel):
    id: UUID
    title: str
    message: str
    channel: NotificationChannel
    is_read: bool
    created_at: datetime
