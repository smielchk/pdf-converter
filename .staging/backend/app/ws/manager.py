"""
WebSocket connection manager — per-task-id fan-out.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Dict, Set

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Manages WebSocket connections grouped by *task_id*."""

    def __init__(self) -> None:
        self._connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    # ── Connection lifecycle ─────────────────────────────────────

    async def connect(self, websocket: WebSocket, task_id: str) -> None:
        await websocket.accept()
        async with self._lock:
            if task_id not in self._connections:
                self._connections[task_id] = set()
            self._connections[task_id].add(websocket)
        logger.debug("WS connected for task %s (total: %d)", task_id, self.active_connections)

    async def disconnect(self, websocket: WebSocket, task_id: str) -> None:
        async with self._lock:
            conns = self._connections.get(task_id)
            if conns:
                conns.discard(websocket)
                if not conns:
                    del self._connections[task_id]

    # ── Broadcasting ─────────────────────────────────────────────

    async def broadcast_to_task(self, task_id: str, message: dict) -> None:
        """Send *message* to every connection subscribed to *task_id*."""
        async with self._lock:
            connections = self._connections.get(task_id, set()).copy()

        dead: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)

        # Clean up dead sockets
        for ws in dead:
            await self.disconnect(ws, task_id)

    # ── Typed message helpers ────────────────────────────────────

    async def send_progress(
        self, task_id: str, progress: int, stage: str, message: str
    ) -> None:
        await self.broadcast_to_task(task_id, {
            "type": "progress",
            "task_id": task_id,
            "status": "processing",
            "progress": progress,
            "stage": stage,
            "message": message,
        })

    async def send_complete(
        self, task_id: str, output_filename: str, download_url: str
    ) -> None:
        await self.broadcast_to_task(task_id, {
            "type": "complete",
            "task_id": task_id,
            "status": "completed",
            "progress": 100,
            "output_filename": output_filename,
            "download_url": download_url,
        })

    async def send_error(self, task_id: str, error: str) -> None:
        await self.broadcast_to_task(task_id, {
            "type": "error",
            "task_id": task_id,
            "status": "failed",
            "error": error,
        })

    # ── Introspection ────────────────────────────────────────────

    @property
    def active_connections(self) -> int:
        return sum(len(conns) for conns in self._connections.values())


# Module-level singleton
ws_manager = WebSocketManager()
