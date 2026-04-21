"""
WebSocket endpoint — progress subscription per task.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ws.manager import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/progress/{task_id}")
async def ws_progress(websocket: WebSocket, task_id: str) -> None:
    """
    Client connects to receive real-time progress updates for a conversion task.

    Protocol:
    - Client may send "ping" → server replies "pong".
    - Server pushes JSON messages with type: progress | complete | error.
    """
    await ws_manager.connect(websocket, task_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, task_id)
        logger.debug("WS disconnected for task %s", task_id)
    except Exception:
        await ws_manager.disconnect(websocket, task_id)
        logger.warning("WS error for task %s", task_id, exc_info=True)
