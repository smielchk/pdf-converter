"""
FastAPI application — entry point, lifespan, middleware wiring.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.config import Settings, get_settings
from app.middleware.cors import setup_cors
from app.middleware.error_handler import register_exception_handlers
from app.ws.progress import router as ws_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application startup / shutdown hooks."""
    settings = get_settings()

    # ── Logging ──────────────────────────────────────────────────
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)-5s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Ensure data directories ──────────────────────────────────
    data_dir = Path(settings.data_dir)
    for sub in ("uploads", "outputs", "thumbnails"):
        (data_dir / sub).mkdir(parents=True, exist_ok=True)

    # ── Scheduled cleanup ────────────────────────────────────────
    from app.services.file_service import FileService
    from app.services.cleanup import setup_file_cleanup, shutdown_scheduler

    file_service = FileService(base_dir=data_dir, settings=settings)
    app.state.file_service = file_service

    setup_file_cleanup(settings, file_service)

    logger.info("PDF Converter backend started (v%s)", settings.app_version)
    yield

    # ── Shutdown ─────────────────────────────────────────────────
    shutdown_scheduler()
    logger.info("PDF Converter backend stopped")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS
    setup_cors(app, settings)

    # Global exception handling
    register_exception_handlers(app)

    # API routes
    app.include_router(v1_router)

    # WebSocket routes
    app.include_router(ws_router)

    return app


# Module-level instance for ``uvicorn app.main:app``
app = create_app()
