"""
File management service — save uploads, validate, cleanup.
"""
from __future__ import annotations

import logging
import re
import shutil
import time
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import FileTooLargeError, InvalidFileError

logger = logging.getLogger(__name__)

PDF_MAGIC = b"%PDF-"


def secure_filename(filename: str) -> str:
    """
    Sanitise a user-supplied file name to prevent path-traversal attacks.

    Keeps the stem (max 200 chars) and lowercases the extension.
    """
    filename = Path(filename).name
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", filename)
    name, ext = Path(filename).stem, Path(filename).suffix.lower()
    name = name[:200]
    if not ext:
        ext = ".pdf"
    return f"{name}{ext}"


class FileService:
    """Manages upload storage, output storage, and expiration cleanup."""

    def __init__(self, base_dir: Path, settings: Settings) -> None:
        self._base_dir = base_dir
        self.uploads_dir = base_dir / "uploads"
        self.outputs_dir = base_dir / "outputs"
        self.thumbnails_dir = base_dir / "thumbnails"
        self.max_file_size: int = settings.max_file_size
        self.allowed_extensions = {".pdf"}

        # Ensure directories exist
        for d in (self.uploads_dir, self.outputs_dir, self.thumbnails_dir):
            d.mkdir(parents=True, exist_ok=True)

    # ── Public API ───────────────────────────────────────────────

    async def save_upload(
        self,
        file: UploadFile,
        task_id: str,
    ) -> dict[str, object]:
        """
        Save an uploaded PDF file, validate type/size, extract page count.

        Returns dict with keys: path, filename, size, page_count
        Raises InvalidFileError / FileTooLargeError on validation failure.
        """
        filename = file.filename or "upload.pdf"

        # 1. Extension check
        if Path(filename).suffix.lower() not in self.allowed_extensions:
            raise InvalidFileError("Only PDF files are accepted")

        # 2. Content-Type soft check
        if file.content_type and file.content_type not in (
            "application/pdf",
            "application/x-pdf",
        ):
            raise InvalidFileError("Invalid content type")

        # 3. Read file in chunks to check magic bytes + size
        safe_name = secure_filename(filename)
        task_dir = self.uploads_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        dest = task_dir / safe_name

        total_size = 0
        chunk_size = 1024 * 1024  # 1 MB
        header = b""
        with open(dest, "wb") as f:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                if total_size == 0:
                    header = chunk[:5]
                total_size += len(chunk)
                if total_size > self.max_file_size:
                    # Clean up partial file
                    dest.unlink(missing_ok=True)
                    raise FileTooLargeError(
                        f"File too large (max {self.max_file_size // 1024 // 1024} MB)"
                    )
                f.write(chunk)

        # 4. Magic bytes check
        if header[:5] != PDF_MAGIC:
            dest.unlink(missing_ok=True)
            raise InvalidFileError(
                "File does not appear to be a valid PDF",
            )

        # 5. Extract page count with PyMuPDF
        page_count = self._get_page_count(dest)

        return {
            "path": str(dest),
            "filename": safe_name,
            "size": total_size,
            "page_count": page_count,
        }

    def get_output_path(self, task_id: str, filename: str) -> Path:
        """Return the expected output path for a task."""
        task_dir = self.outputs_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        return task_dir / filename

    def get_output_filename(self, original_filename: str, target_format: str) -> str:
        """Derive the output filename: <stem>.<target_format>."""
        stem = Path(original_filename).stem
        return f"{stem}.{target_format}"

    def cleanup_task_files(self, task_id: str) -> int:
        """Delete all files associated with a single task. Returns count of removed items."""
        count = 0
        for base in (self.uploads_dir, self.outputs_dir):
            d = base / task_id
            if d.is_dir():
                shutil.rmtree(d, ignore_errors=True)
                count += 1
        thumb = self.thumbnails_dir / f"{task_id}.png"
        if thumb.exists():
            thumb.unlink(missing_ok=True)
            count += 1
        return count

    def cleanup_expired_files(self, max_age_hours: int = 24) -> int:
        """
        Scan uploads/ and outputs/ for directories older than *max_age_hours*.

        Returns the number of task directories removed.
        """
        cutoff = time.time() - max_age_hours * 3600
        removed = 0
        for base in (self.uploads_dir, self.outputs_dir):
            if not base.is_dir():
                continue
            for entry in base.iterdir():
                if not entry.is_dir():
                    continue
                try:
                    mtime = entry.stat().st_mtime
                    if mtime < cutoff:
                        shutil.rmtree(entry, ignore_errors=True)
                        # Also try removing the thumbnail
                        thumb = self.thumbnails_dir / f"{entry.name}.png"
                        thumb.unlink(missing_ok=True)
                        removed += 1
                        logger.info("Cleaned up expired task directory: %s", entry.name)
                except OSError:
                    logger.warning("Failed to inspect directory: %s", entry, exc_info=True)
        return removed

    # ── Internals ────────────────────────────────────────────────

    @staticmethod
    def _get_page_count(path: Path) -> int:
        """Return the number of pages in a PDF, or 0 on failure."""
        try:
            doc = fitz.open(str(path))
            count = len(doc)
            doc.close()
            return count
        except Exception:
            logger.warning("Could not read page count for %s", path, exc_info=True)
            return 0
