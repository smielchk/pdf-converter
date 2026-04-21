"""
POST /api/v1/convert  — single-file conversion
POST /api/v1/convert/batch  — batch conversion
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import List, Literal

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.api.deps import get_db, get_file_service, get_settings_dep
from app.core.config import Settings
from app.core.exceptions import RateLimitError
from app.middleware.rate_limit import RateLimiter
from app.models.task import ConversionTask
from app.schemas.task import (
    BatchConvertResponse,
    TaskCreateResponse,
    TaskResponse,
)
from app.services.file_service import FileService
from app.services.task_service import TaskService
from app.ws.manager import ws_manager
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter(tags=["convert"])

# Rate limiter for upload endpoints
_upload_limiter = RateLimiter(max_requests=5, window_seconds=60)


def _check_upload_rate(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    if not _upload_limiter.is_allowed(client_ip):
        raise RateLimitError("Upload rate limit exceeded. Please try again later.")


@router.post("/convert", response_model=TaskCreateResponse, status_code=201)
async def convert_file(
    request: Request,
    file: UploadFile = File(...),
    target_format: Literal["docx", "pptx"] = Form(...),
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> TaskCreateResponse:
    """
    Upload a single PDF and start a conversion task.
    """
    _check_upload_rate(request)

    task_service = TaskService(
        db=db,
        file_service=file_service,
        ws_manager=ws_manager,
        settings=settings,
    )

    # Generate task_id first, then save file with that ID, then create DB record
    task_id = uuid.uuid4().hex

    meta = await file_service.save_upload(file, task_id=task_id)

    # Create task record with the same ID
    task = task_service.create_task(
        id=task_id,
        original_filename=file.filename or "upload.pdf",
        original_file_path=meta["path"],
        target_format=target_format,
        file_size=meta["size"],
        page_count=meta["page_count"],
    )

    # Fire-and-forget the background conversion
    asyncio.create_task(task_service.run_conversion(task.id))

    logger.info("Created conversion task %s (%s → %s)", task.id, task.original_filename, target_format)
    return TaskCreateResponse(task=TaskResponse.model_validate(task))


@router.post("/convert/batch", response_model=BatchConvertResponse, status_code=201)
async def convert_batch(
    request: Request,
    files: List[UploadFile] = File(...),
    target_format: Literal["docx", "pptx"] = Form(...),
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> BatchConvertResponse:
    """
    Upload multiple PDF files (2–10) and create conversion tasks for all.
    """
    if not (2 <= len(files) <= settings.max_batch_size):
        from app.core.exceptions import InvalidFileError
        raise InvalidFileError(
            f"Batch size must be between 2 and {settings.max_batch_size}"
        )

    _check_upload_rate(request)

    task_service = TaskService(
        db=db,
        file_service=file_service,
        ws_manager=ws_manager,
        settings=settings,
    )

    responses: list[TaskResponse] = []
    for f in files:
        task_id = uuid.uuid4().hex

        meta = await file_service.save_upload(f, task_id=task_id)

        task = task_service.create_task(
            id=task_id,
            original_filename=f.filename or "upload.pdf",
            original_file_path=meta["path"],
            target_format=target_format,
            file_size=meta["size"],
            page_count=meta["page_count"],
        )
        asyncio.create_task(task_service.run_conversion(task.id))
        responses.append(TaskResponse.model_validate(task))
        logger.info("Created batch task %s (%s → %s)", task.id, task.original_filename, target_format)

    return BatchConvertResponse(tasks=responses)
