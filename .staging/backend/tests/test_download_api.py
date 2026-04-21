"""
Tests for download endpoints:
  GET /api/v1/tasks/{id}/download
  GET /api/v1/tasks/batch-download
  GET /api/v1/tasks/{id}/thumbnail
"""
from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestDownloadFile:
    """TC-25 ~ TC-28: Single file download."""

    async def test_download_nonexistent_task(
        self, app_client: AsyncClient,
    ):
        """TC-26: Download for non-existent task → 404."""
        resp = await app_client.get("/api/v1/tasks/nonexistent000000/download")
        assert resp.status_code == 404

    async def test_download_pending_task(
        self, app_client: AsyncClient, create_task, db_session,
    ):
        """TC-27: Download for a pending (not completed) task → error."""
        task = create_task(task_id="dl2" + "a" * 28, status="pending")
        resp = await app_client.get(f"/api/v1/tasks/{task.id}/download")
        # Should be an error since task isn't completed
        assert resp.status_code in (400, 404, 500)
        assert "error" in resp.json()

    async def test_download_completed_but_file_missing(
        self, app_client: AsyncClient, create_task, db_session,
    ):
        """TC-28: Task is completed but output file was removed → 410 FILE_EXPIRED."""
        task = create_task(
            task_id="dl3" + "a" * 28,
            status="completed",
            progress=100,
        )
        # Update output_file_path to a non-existent path
        task.output_file_path = "/nonexistent/path/report.docx"
        task.output_filename = "report.docx"
        db_session.commit()
        db_session.refresh(task)

        resp = await app_client.get(f"/api/v1/tasks/{task.id}/download")
        assert resp.status_code == 410
        err = resp.json()["error"]
        assert err["code"] == "FILE_EXPIRED"


class TestBatchDownload:
    """TC-29 ~ TC-31: Batch ZIP download."""

    async def test_batch_download_nonexistent_task(
        self, app_client: AsyncClient,
    ):
        """TC-29: Batch download with non-existent task IDs → 404."""
        resp = await app_client.get("/api/v1/tasks/batch-download?task_ids=nonexistent000000")
        assert resp.status_code == 404

    async def test_batch_download_empty_ids(
        self, app_client: AsyncClient,
    ):
        """TC-30: Batch download with empty task_ids → 404."""
        resp = await app_client.get("/api/v1/tasks/batch-download?task_ids=")
        assert resp.status_code == 404

    async def test_batch_download_pending_task(
        self, app_client: AsyncClient, create_task,
    ):
        """TC-31: Batch download with a pending (incomplete) task → 404."""
        task = create_task(task_id="bd1" + "a" * 28, status="pending")
        resp = await app_client.get(f"/api/v1/tasks/batch-download?task_ids={task.id}")
        assert resp.status_code == 404


class TestThumbnail:
    """TC-32 ~ TC-35: Thumbnail generation and caching."""

    async def test_thumbnail_nonexistent_task(
        self, app_client: AsyncClient,
    ):
        """TC-32: Thumbnail for non-existent task → 404."""
        resp = await app_client.get("/api/v1/tasks/nonexistent000000/thumbnail")
        assert resp.status_code == 404

    async def test_thumbnail_original_file_missing(
        self, app_client: AsyncClient, create_task, db_session,
    ):
        """TC-33: Task exists but original PDF file is missing → 410."""
        task = create_task(task_id="th1" + "a" * 28)
        # Point to a non-existent path
        task.original_file_path = "/nonexistent/upload.pdf"
        db_session.commit()
        db_session.refresh(task)

        resp = await app_client.get(f"/api/v1/tasks/{task.id}/thumbnail")
        assert resp.status_code == 410

    async def test_thumbnail_generated_successfully(
        self, app_client: AsyncClient, create_task, db_session,
        tmp_path: Path, sample_pdf_bytes: bytes,
    ):
        """TC-34: Thumbnail is generated for a valid task with an existing PDF."""
        task_id = "th2" + "a" * 28
        # Create a real PDF file on disk
        uploads_dir = tmp_path / "data" / "uploads" / task_id
        uploads_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = uploads_dir / "test.pdf"
        pdf_path.write_bytes(sample_pdf_bytes)

        task = create_task(task_id=task_id)
        task.original_file_path = str(pdf_path)
        db_session.commit()
        db_session.refresh(task)

        resp = await app_client.get(f"/api/v1/tasks/{task.id}/thumbnail")
        assert resp.status_code == 200, f"Got {resp.status_code}: {resp.text}"
        assert resp.headers["content-type"] == "image/png"
        # Verify thumbnail content is a valid PNG
        assert resp.content[:4] == b"\x89PNG"

    async def test_thumbnail_cache_hit(
        self, app_client: AsyncClient, create_task, db_session,
        tmp_path: Path, sample_pdf_bytes: bytes,
    ):
        """TC-35: Second thumbnail request returns cached version."""
        task_id = "th3" + "a" * 28
        uploads_dir = tmp_path / "data" / "uploads" / task_id
        uploads_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = uploads_dir / "test.pdf"
        pdf_path.write_bytes(sample_pdf_bytes)

        task = create_task(task_id=task_id)
        task.original_file_path = str(pdf_path)
        db_session.commit()
        db_session.refresh(task)

        resp1 = await app_client.get(f"/api/v1/tasks/{task.id}/thumbnail")
        assert resp1.status_code == 200, f"Got {resp1.status_code}: {resp1.text}"

        resp2 = await app_client.get(f"/api/v1/tasks/{task.id}/thumbnail")
        assert resp2.status_code == 200
        assert resp1.content == resp2.content
