"""
Tests for GET /api/v1/tasks, GET /api/v1/tasks/{id}, DELETE /api/v1/tasks/{id}
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestGetTask:
    """TC-14 ~ TC-16: Single task query."""

    async def test_get_existing_task(
        self, app_client: AsyncClient, create_task
    ):
        """TC-14: GET /tasks/{id} for an existing task → 200."""
        task = create_task(task_id="t1" + "a" * 29, original_filename="report.pdf")
        resp = await app_client.get(f"/api/v1/tasks/{task.id}")
        assert resp.status_code == 200
        body = resp.json()["task"]
        assert body["id"] == task.id
        assert body["original_filename"] == "report.pdf"
        assert body["target_format"] == "docx"
        assert body["status"] == "pending"

    async def test_get_nonexistent_task(
        self, app_client: AsyncClient,
    ):
        """TC-15: GET /tasks/{id} for a non-existent ID → 404."""
        resp = await app_client.get("/api/v1/tasks/nonexistent000000")
        assert resp.status_code == 404
        err = resp.json()["error"]
        assert err["code"] == "TASK_NOT_FOUND"

    async def test_get_task_response_fields(
        self, app_client: AsyncClient, create_task
    ):
        """TC-16: Response contains all expected fields."""
        task = create_task(task_id="t2" + "a" * 29)
        resp = await app_client.get(f"/api/v1/tasks/{task.id}")
        body = resp.json()["task"]
        expected_keys = {
            "id", "original_filename", "output_filename", "target_format",
            "status", "progress", "page_count", "file_size", "error_message",
            "created_at", "updated_at", "completed_at", "expires_at", "download_url",
        }
        assert set(body.keys()) == expected_keys


class TestListTasks:
    """TC-17 ~ TC-21: Task listing with pagination and filtering."""

    async def test_list_tasks_empty(
        self, app_client: AsyncClient,
    ):
        """TC-17: No tasks → 200 with empty list."""
        resp = await app_client.get("/api/v1/tasks")
        assert resp.status_code == 200
        body = resp.json()
        assert body["tasks"] == []
        assert body["total"] == 0

    async def test_list_tasks_with_data(
        self, app_client: AsyncClient, create_task
    ):
        """TC-18: Create 3 tasks → list returns all 3."""
        for i in range(3):
            create_task(task_id=f"list{i}" + "a" * 27)
        resp = await app_client.get("/api/v1/tasks")
        body = resp.json()
        assert body["total"] == 3
        assert len(body["tasks"]) == 3

    async def test_list_tasks_pagination(
        self, app_client: AsyncClient, create_task
    ):
        """TC-19: Pagination with limit and offset."""
        for i in range(5):
            create_task(task_id=f"pg{i}" + "a" * 28)
        # Page 1: limit=2, offset=0
        resp = await app_client.get("/api/v1/tasks?limit=2&offset=0")
        body = resp.json()
        assert body["total"] == 5
        assert len(body["tasks"]) == 2
        assert body["limit"] == 2
        assert body["offset"] == 0

        # Page 2: limit=2, offset=2
        resp = await app_client.get("/api/v1/tasks?limit=2&offset=2")
        body = resp.json()
        assert len(body["tasks"]) == 2

        # Page 3: limit=2, offset=4
        resp = await app_client.get("/api/v1/tasks?limit=2&offset=4")
        body = resp.json()
        assert len(body["tasks"]) == 1

    async def test_list_tasks_status_filter(
        self, app_client: AsyncClient, create_task
    ):
        """TC-20: Filter by status=completed."""
        create_task(task_id="c1" + "a" * 29, status="completed", progress=100)
        create_task(task_id="c2" + "a" * 29, status="completed", progress=100)
        create_task(task_id="f1" + "a" * 29, status="failed", error_message="oops")
        create_task(task_id="p1" + "a" * 29, status="pending")

        resp = await app_client.get("/api/v1/tasks?status=completed")
        body = resp.json()
        assert body["total"] == 2
        for t in body["tasks"]:
            assert t["status"] == "completed"

        resp = await app_client.get("/api/v1/tasks?status=failed")
        body = resp.json()
        assert body["total"] == 1

    async def test_list_tasks_limit_validation(
        self, app_client: AsyncClient,
    ):
        """TC-21: limit > 100 → clamped or validation error."""
        resp = await app_client.get("/api/v1/tasks?limit=200")
        assert resp.status_code == 422


class TestDeleteTask:
    """TC-22 ~ TC-24: Task deletion."""

    async def test_delete_existing_task(
        self, app_client: AsyncClient, create_task, db_session
    ):
        """TC-22: DELETE /tasks/{id} → 204, task removed from DB."""
        task = create_task(task_id="del1" + "a" * 28)
        resp = await app_client.delete(f"/api/v1/tasks/{task.id}")
        assert resp.status_code == 204

        # Verify task is gone
        resp = await app_client.get(f"/api/v1/tasks/{task.id}")
        assert resp.status_code == 404

    async def test_delete_nonexistent_task(
        self, app_client: AsyncClient,
    ):
        """TC-23: DELETE non-existent task → 404."""
        resp = await app_client.delete("/api/v1/tasks/nonexistent000000")
        assert resp.status_code == 404

    async def test_delete_idempotent(
        self, app_client: AsyncClient, create_task,
    ):
        """TC-24: Deleting same task twice → first 204, second 404."""
        task = create_task(task_id="del2" + "a" * 28)
        resp1 = await app_client.delete(f"/api/v1/tasks/{task.id}")
        assert resp1.status_code == 204
        resp2 = await app_client.delete(f"/api/v1/tasks/{task.id}")
        assert resp2.status_code == 404
