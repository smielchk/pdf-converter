"""
V1 API router — aggregates all endpoint sub-routers.
"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.convert import router as convert_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.download import router as download_router
from app.api.v1.health import router as health_router

router = APIRouter(prefix="/api/v1")

router.include_router(convert_router)
router.include_router(tasks_router)
router.include_router(download_router)
router.include_router(health_router)
