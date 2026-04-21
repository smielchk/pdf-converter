"""
GET  /api/v1/tasks       — list tasks (paginated)
GET  /api/v1/tasks/{id}  — task detail
DELETE /api/v1/tasks/{id} — delete task
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_file_service, get_settings_dep
from app.core.config import Settings
from app.models.task import ConversionTask
from app.schemas.task import TaskDetailResponse, TaskListResponse, TaskResponse
from app.services.file_service import FileService
from app.services.task_service import TaskService
from app.ws.manager import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=TaskListResponse)
def list_tasks(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> TaskListResponse:
    """Return a paginated list of conversion tasks."""
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    tasks, total = task_service.list_tasks(status=status, limit=limit, offset=offset)
    return TaskListResponse(
        tasks=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{task_id}", response_model=TaskDetailResponse)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> TaskDetailResponse:
    """Retrieve details for a single conversion task."""
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    task = task_service.get_task(task_id)
    return TaskDetailResponse(task=TaskResponse.model_validate(task))


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
):
    """Delete a task and all its associated files."""
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    task_service.delete_task(task_id)
    logger.info("Deleted task %s", task_id)
