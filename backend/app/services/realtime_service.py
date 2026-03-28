from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.services.queue_service import queue_service
from app.services.websocket_manager import manager


async def broadcast_appointment_updates(db: Session, appointment: Appointment) -> None:
    hospital_snapshot = queue_service.get_queue_snapshot(db, hospital_id=appointment.hospital_id)
    await manager.broadcast(
        f"hospital:{appointment.hospital_id}",
        {"type": "queue_snapshot", "scope": "hospital", "snapshot": hospital_snapshot.model_dump(mode="json")},
    )

    department_snapshot = queue_service.get_queue_snapshot(
        db,
        hospital_id=appointment.hospital_id,
        department_id=appointment.department_id,
    )
    await manager.broadcast(
        f"department:{appointment.department_id}",
        {"type": "queue_snapshot", "scope": "department", "snapshot": department_snapshot.model_dump(mode="json")},
    )

    doctor_snapshot = queue_service.get_queue_snapshot(
        db,
        hospital_id=appointment.hospital_id,
        department_id=appointment.department_id,
        doctor_id=appointment.doctor_id,
    )
    await manager.broadcast(
        f"doctor:{appointment.doctor_id}",
        {"type": "queue_snapshot", "scope": "doctor", "snapshot": doctor_snapshot.model_dump(mode="json")},
    )
