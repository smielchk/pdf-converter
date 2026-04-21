"""
GET /api/v1/health — service health check.
"""
from __future__ import annotations

from fastapi import APIRouter

from app.schemas.task import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return the service health status and version."""
    return HealthResponse(status="ok", version="1.0.0")
