"""
Tests for WebSocket manager — connection management and message broadcasting.
"""
from __future__ import annotations

import asyncio
import json

import pytest

from app.ws.manager import WebSocketManager


class TestWebSocketManager:
    """TC-72 ~ TC-79: WebSocket connection management."""

    def _make_mock_ws(self):
        """Create a mock WebSocket that records sent messages."""
        sent = []

        class MockWS:
            async def accept(self):
                pass

            async def send_json(self, data):
                sent.append(data)

            async def send_text(self, data):
                sent.append(data)

            async def receive_text(self):
                await asyncio.sleep(10)  # block until cancelled

        mock = MockWS()
        mock._sent = sent
        return mock

    @pytest.mark.asyncio
    async def test_connect_and_disconnect(self):
        """TC-72: Connect and disconnect a single client."""
        manager = WebSocketManager()
        ws = self._make_mock_ws()
        await manager.connect(ws, "task1")
        assert manager.active_connections == 1
        await manager.disconnect(ws, "task1")
        assert manager.active_connections == 0

    @pytest.mark.asyncio
    async def test_multiple_connections_same_task(self):
        """TC-73: Multiple connections for the same task."""
        manager = WebSocketManager()
        ws1 = self._make_mock_ws()
        ws2 = self._make_mock_ws()
        await manager.connect(ws1, "task1")
        await manager.connect(ws2, "task1")
        assert manager.active_connections == 2

    @pytest.mark.asyncio
    async def test_connections_different_tasks(self):
        """TC-74: Connections for different tasks are tracked separately."""
        manager = WebSocketManager()
        ws1 = self._make_mock_ws()
        ws2 = self._make_mock_ws()
        await manager.connect(ws1, "task1")
        await manager.connect(ws2, "task2")
        assert manager.active_connections == 2

        await manager.disconnect(ws1, "task1")
        assert manager.active_connections == 1

    @pytest.mark.asyncio
    async def test_send_progress(self):
        """TC-75: send_progress broadcasts to all task subscribers."""
        manager = WebSocketManager()
        ws1 = self._make_mock_ws()
        ws2 = self._make_mock_ws()
        await manager.connect(ws1, "task1")
        await manager.connect(ws2, "task1")

        await manager.send_progress("task1", 50, "converting", "Halfway done")

        assert len(ws1._sent) == 1
        assert len(ws2._sent) == 1

        msg = ws1._sent[0]
        assert msg["type"] == "progress"
        assert msg["progress"] == 50
        assert msg["stage"] == "converting"
        assert msg["task_id"] == "task1"

    @pytest.mark.asyncio
    async def test_send_complete(self):
        """TC-76: send_complete broadcasts completion message."""
        manager = WebSocketManager()
        ws = self._make_mock_ws()
        await manager.connect(ws, "task1")

        await manager.send_complete("task1", "report.docx", "/api/v1/tasks/task1/download")

        msg = ws._sent[0]
        assert msg["type"] == "complete"
        assert msg["status"] == "completed"
        assert msg["progress"] == 100
        assert msg["output_filename"] == "report.docx"
        assert msg["download_url"] == "/api/v1/tasks/task1/download"

    @pytest.mark.asyncio
    async def test_send_error(self):
        """TC-77: send_error broadcasts error message."""
        manager = WebSocketManager()
        ws = self._make_mock_ws()
        await manager.connect(ws, "task1")

        await manager.send_error("task1", "PDF is encrypted")

        msg = ws._sent[0]
        assert msg["type"] == "error"
        assert msg["status"] == "failed"
        assert msg["error"] == "PDF is encrypted"

    @pytest.mark.asyncio
    async def test_broadcast_only_to_subscribed_task(self):
        """TC-78: broadcast_to_task only sends to connections for the given task."""
        manager = WebSocketManager()
        ws1 = self._make_mock_ws()  # subscribed to task1
        ws2 = self._make_mock_ws()  # subscribed to task2
        await manager.connect(ws1, "task1")
        await manager.connect(ws2, "task2")

        await manager.send_progress("task1", 30, "parsing", "Starting...")

        assert len(ws1._sent) == 1  # received the message
        assert len(ws2._sent) == 0  # did NOT receive the message

    @pytest.mark.asyncio
    async def test_disconnect_cleans_up_empty_groups(self):
        """TC-79: Disconnecting the last connection for a task removes the task entry."""
        manager = WebSocketManager()
        ws = self._make_mock_ws()
        await manager.connect(ws, "task1")
        assert manager.active_connections == 1
        await manager.disconnect(ws, "task1")
        assert manager.active_connections == 0
        # The internal dict should have no entry for task1
        assert "task1" not in manager._connections

    @pytest.mark.asyncio
    async def test_send_to_empty_task_no_error(self):
        """TC-80: Sending to a task with no connections doesn't raise."""
        manager = WebSocketManager()
        await manager.send_progress("nonexistent", 50, "converting", "test")
        # Should complete without error
