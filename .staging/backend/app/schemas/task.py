"""
Pydantic request / response schemas.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Literal

from pydantic import BaseModel, Field


# ── Responses ────────────────────────────────────────────────────


class TaskResponse(BaseModel):
    """Single task returned by the API."""

    id: str
    original_filename: str
    output_filename: Optional[str] = None
    target_format: str
    status: str
    progress: int
    page_count: Optional[int] = None
    file_size: int
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    expires_at: datetime
    download_url: Optional[str] = None

    model_config = {"from_attributes": True}


class TaskCreateResponse(BaseModel):
    task: TaskResponse


class TaskDetailResponse(BaseModel):
    task: TaskResponse


class TaskListResponse(BaseModel):
    tasks: List[TaskResponse]
    total: int
    limit: int
    offset: int


class BatchConvertResponse(BaseModel):
    tasks: List[TaskResponse]


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"


# ── Common / Error ───────────────────────────────────────────────


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[str] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


# ── Query helpers (used as dependency-injection schemas) ─────────


class TaskListQuery(BaseModel):
    status: Optional[Literal["pending", "processing", "completed", "failed"]] = None
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)
