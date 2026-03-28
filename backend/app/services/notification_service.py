import smtplib
from email.message import EmailMessage
from urllib import request
import json

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notification import Notification, NotificationChannel
from app.models.user import User


class NotificationService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def create_notification(
        self,
        db: Session,
        *,
        user: User,
        title: str,
        message: str,
        channels: list[NotificationChannel] | None = None,
        meta: dict | None = None,
    ) -> list[Notification]:
        target_channels = channels or [NotificationChannel.IN_APP]
        notifications: list[Notification] = []

        for channel in target_channels:
            notification = Notification(
                user_id=user.id,
                title=title,
                message=message,
                channel=channel,
                meta=meta or {},
            )
            db.add(notification)
            notifications.append(notification)

        db.flush()

        if NotificationChannel.EMAIL in target_channels and user.email:
            self._send_email(user.email, title, message)
        if NotificationChannel.SMS in target_channels and user.phone:
            self._send_sms(user.phone, title, message)

        return notifications

    def _send_email(self, recipient: str, subject: str, body: str) -> None:
        if not all([self.settings.smtp_host, self.settings.smtp_username, self.settings.smtp_password, self.settings.smtp_sender]):
            return

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self.settings.smtp_sender
        message["To"] = recipient
        message.set_content(body)

        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as server:
                server.starttls()
                server.login(self.settings.smtp_username, self.settings.smtp_password)
                server.send_message(message)
        except Exception:
            return

    def _send_sms(self, phone: str, title: str, body: str) -> None:
        if not self.settings.sms_webhook_url:
            return

        payload = json.dumps({"phone": phone, "title": title, "message": body}).encode("utf-8")
        req = request.Request(
            self.settings.sms_webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            request.urlopen(req, timeout=8)
        except Exception:
            return


notification_service = NotificationService()
