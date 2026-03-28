import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, topic: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[topic].add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            for topic in list(self._connections.keys()):
                if websocket in self._connections[topic]:
                    self._connections[topic].remove(websocket)
                if not self._connections[topic]:
                    del self._connections[topic]

    async def broadcast(self, topic: str, payload: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        for websocket in list(self._connections.get(topic, set())):
            try:
                await websocket.send_json(payload)
            except Exception:
                stale.append(websocket)
        for websocket in stale:
            await self.disconnect(websocket)


manager = ConnectionManager()
