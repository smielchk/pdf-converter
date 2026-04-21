"""
Scheduled file & database cleanup via APScheduler.
"""
from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import create_engine, orm

from app.core.config import Settings
from app.models.task import ConversionTask
from app.services.file_service import FileService
from app.services.task_service import TaskService

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def setup_file_cleanup(
    settings: Settings,
    file_service: FileService,
) -> AsyncIOScheduler:
    """
    Register periodic cleanup jobs on an APScheduler instance
    and return it so the caller can shut it down on app exit.
    """
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    scheduler = AsyncIOScheduler()
    _scheduler = scheduler

    # ── File cleanup (every hour) ────────────────────────────────
    async def cleanup_files():
        count = await asyncio.to_thread(
            file_service.cleanup_expired_files,
            settings.file_retention_hours,
        )
        if count:
            logger.info("Cleaned up %d expired file directories", count)

    scheduler.add_job(
        cleanup_files,
        "interval",
        hours=settings.cleanup_interval_hours,
        id="file_cleanup",
        replace_existing=True,
    )

    # ── DB record cleanup (once daily) ───────────────────────────
    async def cleanup_db_records():
        engine = create_engine(settings.database_url, echo=False)
        session_local = orm.sessionmaker(bind=engine, expire_on_commit=False)
        db = session_local()
        try:
            ts = TaskService(
                db=db,
                file_service=file_service,
                ws_manager=None,  # not needed for cleanup
                settings=settings,
            )
            removed = ts.cleanup_expired_db_records(settings.db_retention_days)
            if removed:
                logger.info("Cleaned up %d expired DB records", removed)
            zombies = ts.cleanup_zombie_tasks()
            if zombies:
                logger.warning("Marked %d zombie tasks as failed", zombies)
        finally:
            db.close()
            engine.dispose()

    scheduler.add_job(
        cleanup_db_records,
        "cron",
        hour=3,  # 03:00 UTC daily
        id="db_cleanup",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("File cleanup scheduler started (interval=%dh, db at 03:00 UTC)",
                settings.cleanup_interval_hours)
    return scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Scheduler shut down")
