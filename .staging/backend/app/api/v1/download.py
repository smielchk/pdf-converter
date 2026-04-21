"""
GET /api/v1/tasks/{task_id}/download — download converted file
GET /api/v1/tasks/batch-download — batch download as ZIP
GET /api/v1/tasks/{task_id}/thumbnail — PDF first-page thumbnail
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from zipfile import ZIP_DEFLATED, ZipFile

import fitz  # PyMuPDF
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_file_service, get_settings_dep
from app.core.config import Settings
from app.core.exceptions import ConversionError, FileExpiredError, TaskNotFoundError
from app.services.file_service import FileService
from app.services.task_service import TaskService
from app.ws.manager import ws_manager
from app.models.task import ConversionTask

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["download"])


@router.get("/batch-download")
def batch_download(
    task_ids: str = Query(..., description="Comma-separated task IDs"),
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> StreamingResponse:
    """
    Download multiple completed tasks as a single ZIP archive.
    """
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    ids = [tid.strip() for tid in task_ids.split(",") if tid.strip()]

    if not ids:
        raise HTTPException(status_code=400, detail="No task IDs provided")

    files_to_zip: list[tuple[str, Path]] = []  # (filename, path)
    for tid in ids:
        task = task_service.get_task(tid)
        if task.status != "completed" or not task.output_file_path:
            raise ConversionError(f"Task {tid} has not completed yet")
        output_path = Path(task.output_file_path)
        if not output_path.exists():
            raise FileExpiredError(f"Output file for task {tid} has been removed")
        if task.expires_at and task.expires_at < datetime.now(timezone.utc):
            raise FileExpiredError(f"Output file for task {tid} has expired")
        files_to_zip.append((task.output_filename or output_path.name, output_path))

    buf = io.BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as zf:
        for filename, fpath in files_to_zip:
            zf.write(fpath, filename)
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=converted_files.zip"},
    )


@router.get("/{task_id}/download")
def download_file(
    task_id: str,
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> FileResponse:
    """
    Download the converted output file for a completed task.
    """
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    task = task_service.get_task(task_id)

    if task.status != "completed" or not task.output_file_path:
        raise ConversionError("Task has not completed yet")

    output_path = Path(task.output_file_path)
    if not output_path.exists():
        # File may have been cleaned up
        raise FileExpiredError("Output file has been removed")

    # Check expiration
    if task.expires_at and task.expires_at < datetime.now(timezone.utc):
        raise FileExpiredError("Output file has expired")

    return FileResponse(
        path=str(output_path),
        filename=task.output_filename or output_path.name,
        media_type=_media_type(task.target_format),
    )


@router.get("/{task_id}/thumbnail")
def get_thumbnail(
    task_id: str,
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service),
    settings: Settings = Depends(get_settings_dep),
) -> FileResponse:
    """
    Return a PNG thumbnail of the first page of the original PDF.
    Cached on disk; generated on first request.
    """
    task_service = TaskService(db=db, file_service=file_service, ws_manager=ws_manager, settings=settings)
    task = task_service.get_task(task_id)

    pdf_path = Path(task.original_file_path)
    if not pdf_path.exists():
        raise FileExpiredError("Original PDF file has been removed")

    thumb_dir = file_service.thumbnails_dir
    thumb_path = thumb_dir / f"{task_id}.png"

    if not thumb_path.exists():
        thumb_dir.mkdir(parents=True, exist_ok=True)
        try:
            doc = fitz.open(str(pdf_path))
            page = doc.load_page(0)
            pix = page.get_pixmap(dpi=150)
            pix.save(str(thumb_path))
            doc.close()
        except Exception as exc:
            raise ConversionError(f"Failed to generate thumbnail: {exc}")

    return FileResponse(
        path=str(thumb_path),
        media_type="image/png",
    )


def _media_type(fmt: str) -> str:
    return {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }.get(fmt, "application/octet-stream")
