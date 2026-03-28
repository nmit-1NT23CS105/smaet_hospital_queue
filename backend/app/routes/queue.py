from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.queue_service import queue_service
from app.services.websocket_manager import manager

router = APIRouter(prefix="/queue", tags=["Queue"])


@router.get("/live")
async def live_queue(
    hospital_id: UUID,
    department_id: UUID | None = None,
    doctor_id: UUID | None = None,
    db: Session = Depends(get_db),
):
    return queue_service.get_queue_snapshot(
        db,
        hospital_id=hospital_id,
        department_id=department_id,
        doctor_id=doctor_id,
    )


@router.websocket("/ws/{hospital_id}")
async def queue_websocket(websocket: WebSocket, hospital_id: UUID, department_id: UUID | None = None, doctor_id: UUID | None = None):
    topic = f"hospital:{hospital_id}"
    if doctor_id:
        topic = f"doctor:{doctor_id}"
    elif department_id:
        topic = f"department:{department_id}"

    await manager.connect(topic, websocket)
    db = next(get_db())
    try:
        snapshot = queue_service.get_queue_snapshot(
            db,
            hospital_id=hospital_id,
            department_id=department_id,
            doctor_id=doctor_id,
        )
        await websocket.send_json({"type": "queue_snapshot", "scope": topic.split(":")[0], "snapshot": snapshot.model_dump(mode="json")})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    finally:
        db.close()
