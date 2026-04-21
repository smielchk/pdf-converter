"""
Task service — CRUD and async conversion orchestration.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    ConversionError,
    FileExpiredError,
    TaskNotFoundError,
)
from app.engines.registry import EngineRegistry
from app.models.task import ConversionTask
from app.services.file_service import FileService
from app.ws.manager import WebSocketManager

logger = logging.getLogger(__name__)

MAX_RETRIES = 1


class TaskService:
    """Business logic for conversion tasks."""

    def __init__(
        self,
        db: Session,
        file_service: FileService,
        ws_manager: WebSocketManager,
        settings: Settings,
    ) -> None:
        self.db = db
        self.file_service = file_service
        self.ws_manager = ws_manager
        self.settings = settings

    # ── Create ───────────────────────────────────────────────────

    def create_task(
        self,
        original_filename: str,
        original_file_path: str,
        target_format: str,
        file_size: int,
        page_count: Optional[int],
        id: Optional[str] = None,
    ) -> ConversionTask:
        task = ConversionTask(
            id=id or uuid.uuid4().hex,
            original_filename=original_filename,
            original_file_path=original_file_path,
            target_format=target_format,
            file_size=file_size,
            page_count=page_count,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    # ── Read ─────────────────────────────────────────────────────

    def get_task(self, task_id: str) -> ConversionTask:
        task = self.db.get(ConversionTask, task_id)
        if task is None:
            raise TaskNotFoundError()
        return task

    def list_tasks(
        self,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ConversionTask], int]:
        query = self.db.query(ConversionTask)
        if status:
            query = query.filter(ConversionTask.status == status)
        total = query.count()
        tasks = query.order_by(ConversionTask.created_at.desc()).offset(offset).limit(limit).all()
        return tasks, total

    # ── Delete ───────────────────────────────────────────────────

    def delete_task(self, task_id: str) -> None:
        task = self.get_task(task_id)
        self.file_service.cleanup_task_files(task_id)
        self.db.delete(task)
        self.db.commit()

    # ── Conversion orchestration ─────────────────────────────────

    async def run_conversion(self, task_id: str) -> None:
        """
        Execute the conversion for *task_id* in a thread pool, pushing
        progress via WebSocket and updating the DB along the way.
        """
        from app.models.task import Base
        from sqlalchemy import create_engine, orm

        # We need a fresh session inside this background coroutine.
        settings = self.settings
        db_engine = create_engine(settings.database_url, echo=False)
        session_local = orm.sessionmaker(bind=db_engine, expire_on_commit=False)
        db = session_local()

        try:
            task = db.get(ConversionTask, task_id)
            if task is None:
                logger.error("Task %s not found for conversion", task_id)
                return

            task.status = "processing"
            db.commit()

            input_path = Path(task.original_file_path)
            output_filename = self.file_service.get_output_filename(
                task.original_filename, task.target_format
            )
            output_path = self.file_service.get_output_path(task_id, output_filename)

            def progress_callback(current: int, stage: str, message: str) -> None:
                task.progress = min(current, 100)
                task.error_message = None
                db.commit()
                # Schedule WS push on the event loop from this sync callback
                asyncio.get_event_loop().call_soon_threadsafe(
                    _safe_ws_progress, self.ws_manager, task_id, current, stage, message
                )

            convert_engine = EngineRegistry.get_engine(
                task.target_format,
                input_path=input_path,
                output_path=output_path,
                settings=settings,
            )

            result = await _execute_with_retry(convert_engine, progress_callback)

            # Success
            task.status = "completed"
            task.progress = 100
            task.output_filename = output_filename
            task.output_file_path = str(output_path)
            task.completed_at = datetime.now(timezone.utc)
            db.commit()

            await self.ws_manager.send_complete(
                task_id,
                output_filename=output_filename,
                download_url=f"/api/v1/tasks/{task_id}/download",
            )

            logger.info("Task %s conversion completed → %s", task_id, output_filename)

        except ConversionError as exc:
            db.rollback()
            task = db.get(ConversionTask, task_id)
            if task:
                task.status = "failed"
                task.error_message = exc.message
                db.commit()
            await self.ws_manager.send_error(task_id, str(exc))
            logger.error("Task %s failed: %s", task_id, exc.message)

        except Exception as exc:
            db.rollback()
            task = db.get(ConversionTask, task_id)
            if task:
                task.status = "failed"
                task.error_message = str(exc)
                db.commit()
            await self.ws_manager.send_error(task_id, "Internal conversion error")
            logger.exception("Task %s unexpected error", task_id)

        finally:
            db.close()
            db_engine.dispose()

    # ── Cleanup ──────────────────────────────────────────────────

    def cleanup_expired_db_records(self, retention_days: int = 7) -> int:
        """Remove completed/failed records older than *retention_days*."""
        from datetime import timedelta

        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        count = (
            self.db.query(ConversionTask)
            .filter(
                ConversionTask.status.in_(["completed", "failed"]),
                ConversionTask.updated_at < cutoff,
            )
            .delete()
        )
        self.db.commit()
        return count

    def cleanup_zombie_tasks(self, timeout_minutes: int = 30) -> int:
        """Mark pending/processing tasks that have been stuck for too long as failed."""
        from datetime import timedelta

        cutoff = datetime.now(timezone.utc) - timedelta(minutes=timeout_minutes)
        rows = (
            self.db.query(ConversionTask)
            .filter(
                ConversionTask.status.in_(["pending", "processing"]),
                ConversionTask.updated_at < cutoff,
            )
            .update(
                {"status": "failed", "error_message": "Task timed out"},
                synchronize_session="fetch",
            )
        )
        self.db.commit()
        return rows


# ── Helpers ──────────────────────────────────────────────────────


async def _execute_with_retry(
    engine_instance,
    progress_callback: Optional[Callable] = None,
) -> dict:
    """Run a conversion with at most 1 automatic retry for retryable errors."""
    last_error: Optional[Exception] = None
    for attempt in range(1 + MAX_RETRIES):
        try:
            return await engine_instance.convert(progress_callback=progress_callback)
        except ConversionError as exc:
            last_error = exc
            if attempt < MAX_RETRIES and exc.code in ("MEMORY_ERROR", "EMPTY_OUTPUT"):
                logger.warning("Retry %d for conversion: %s", attempt + 1, exc.message)
                await asyncio.sleep(1)
            else:
                raise
    raise last_error  # type: ignore[misc]


def _safe_ws_progress(
    manager: WebSocketManager,
    task_id: str,
    progress: int,
    stage: str,
    message: str,
) -> None:
    """Fire-and-forget WS progress push (called from a sync thread)."""
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(manager.send_progress(task_id, progress, stage, message))
    except RuntimeError:
        pass  # no running loop
