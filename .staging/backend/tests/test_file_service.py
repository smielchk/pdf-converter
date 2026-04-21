"""
Tests for FileService — save uploads, validation, cleanup.
"""
from __future__ import annotations

import io
import shutil
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import Settings
from app.core.exceptions import FileTooLargeError, InvalidFileError
from app.services.file_service import FileService, secure_filename


def _make_pdf_bytes(page_count: int = 1, text: str | None = None, encrypted: bool = False) -> bytes:
    """Create a small in-memory PDF and return its raw bytes."""
    import fitz

    doc = fitz.open()
    for i in range(page_count):
        page = doc.new_page(width=595, height=842)  # A4
        page_text = text or f"Test PDF — page {i + 1}"
        page.insert_text((72, 72), page_text, fontsize=14, fontname="helv")
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()

    if encrypted:
        doc = fitz.open(stream=buf.getvalue(), filetype="pdf")
        buf = io.BytesIO()
        doc.save(buf, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="secret", owner_pw="test")
        doc.close()

    return buf.getvalue()


def _make_upload_mock(filename: str, content: bytes, content_type: str | None = "application/pdf"):
    """Create a mock UploadFile that reads content in chunks like a real upload."""
    file_mock = MagicMock()
    file_mock.filename = filename
    file_mock.content_type = content_type

    _pos = 0
    _data = content

    async def mock_read(n: int = -1):
        nonlocal _pos
        if n == -1:
            result = _data[_pos:]
            _pos = len(_data)
            return result
        result = _data[_pos:_pos + n]
        _pos += len(result)
        return result if result else b""

    file_mock.read = mock_read
    return file_mock


class TestSecureFilename:
    """TC-56 ~ TC-60: Filename sanitisation."""

    def test_normal_filename(self):
        """TC-56: Normal filename passes through."""
        assert secure_filename("report.pdf") == "report.pdf"

    def test_path_traversal_forward_slash(self):
        """TC-57a: Forward-slash path traversal is stripped by Path.name."""
        assert secure_filename("../../../etc/passwd.pdf") == "passwd.pdf"

    def test_path_traversal_backslash(self):
        """TC-57b: Backslash is a valid filename char on Linux, but gets sanitized."""
        result = secure_filename("..\\windows\\system32.pdf")
        assert "passwd" not in result  # doesn't fully resolve
        assert ".pdf" in result

    def test_special_characters_no_slash(self):
        """TC-58a: Special characters (except /) are replaced with underscores."""
        assert secure_filename('file<>:"\\|?*.pdf') == 'file________.pdf'

    def test_special_characters_with_slash(self):
        """TC-58b: / acts as path separator on Path.name."""
        # The / splits the path, so only the last part survives
        result = secure_filename('file<>:"/\\|?*.pdf')
        assert result == '____.pdf'

    def test_long_filename(self):
        """TC-59: Filename is truncated to 200 chars + extension."""
        long_name = "a" * 300 + ".pdf"
        result = secure_filename(long_name)
        assert len(result) == 204  # 200 + ".pdf"
        assert result.endswith(".pdf")

    def test_no_extension(self):
        """TC-60: Filename without extension gets .pdf appended."""
        result = secure_filename("filename_without_ext")
        assert result.endswith(".pdf")


class TestFileServiceSaveUpload:
    """TC-61 ~ TC-66: FileService.save_upload validation."""

    @pytest.mark.asyncio
    async def test_save_valid_pdf(self, file_service: FileService, sample_pdf_bytes: bytes):
        """TC-61: Valid PDF upload succeeds."""
        file_mock = _make_upload_mock("test.pdf", sample_pdf_bytes, "application/pdf")
        result = await file_service.save_upload(file_mock, task_id="save1")
        assert result["filename"] == "test.pdf"
        assert result["size"] == len(sample_pdf_bytes)
        assert result["page_count"] == 1

    @pytest.mark.asyncio
    async def test_reject_non_pdf_extension(self, file_service: FileService):
        """TC-62: Non-.pdf extension → InvalidFileError."""
        file_mock = _make_upload_mock("document.docx", b"data", "application/octet-stream")
        with pytest.raises(InvalidFileError):
            await file_service.save_upload(file_mock, task_id="save2")

    @pytest.mark.asyncio
    async def test_reject_wrong_content_type(self, file_service: FileService):
        """TC-63: Wrong Content-Type → InvalidFileError."""
        pdf_bytes = _make_pdf_bytes()
        file_mock = _make_upload_mock("file.pdf", pdf_bytes, "image/png")
        with pytest.raises(InvalidFileError, match="Invalid content type"):
            await file_service.save_upload(file_mock, task_id="save3")

    @pytest.mark.asyncio
    async def test_reject_file_too_large(self, file_service: FileService):
        """TC-64: File exceeding max_file_size → FileTooLargeError."""
        header = b"%PDF-1.4\n"
        oversized = header + b"x" * (6 * 1024 * 1024)  # 6 MB
        file_mock = _make_upload_mock("big.pdf", oversized, content_type=None)
        with pytest.raises(FileTooLargeError, match="too large"):
            await file_service.save_upload(file_mock, task_id="save4")

    @pytest.mark.asyncio
    async def test_reject_bad_magic_bytes(self, file_service: FileService):
        """TC-65: File with .pdf extension but non-PDF magic bytes → InvalidFileError."""
        fake_content = b"This is not a PDF at all."
        file_mock = _make_upload_mock("fake.pdf", fake_content, content_type=None)
        with pytest.raises(InvalidFileError, match="valid PDF"):
            await file_service.save_upload(file_mock, task_id="save5")

    @pytest.mark.asyncio
    async def test_no_content_type_passes_validation(self, file_service: FileService, sample_pdf_bytes: bytes):
        """TC-66: content_type=None skips content-type check and file passes."""
        file_mock = _make_upload_mock("test.pdf", sample_pdf_bytes, content_type=None)
        result = await file_service.save_upload(file_mock, task_id="save6")
        assert result["page_count"] == 1


class TestFileServiceOutput:
    """TC-67 ~ TC-68: Output path helpers."""

    def test_get_output_path(self, file_service: FileService, tmp_path: Path):
        """TC-67: get_output_path returns correct path."""
        path = file_service.get_output_path("task123", "report.docx")
        assert path.name == "report.docx"
        assert "task123" in str(path)
        assert "outputs" in str(path)

    def test_get_output_filename(self, file_service: FileService):
        """TC-68: get_output_filename derives correct name."""
        assert file_service.get_output_filename("report.pdf", "docx") == "report.docx"
        assert file_service.get_output_filename("slides.PDF", "pptx") == "slides.pptx"


class TestFileServiceCleanup:
    """TC-69 ~ TC-71: File cleanup."""

    def test_cleanup_task_files(self, file_service: FileService, tmp_path: Path):
        """TC-69: cleanup_task_files removes all task directories."""
        task_id = "clean1"
        upload_dir = file_service.uploads_dir / task_id
        output_dir = file_service.outputs_dir / task_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / "file.pdf").write_text("x")

        count = file_service.cleanup_task_files(task_id)
        assert count >= 2
        assert not upload_dir.exists()
        assert not output_dir.exists()

    def test_cleanup_task_files_nonexistent(self, file_service: FileService):
        """TC-70: cleanup_task_files for nonexistent task returns 0."""
        count = file_service.cleanup_task_files("ghost")
        assert count == 0

    def test_cleanup_expired_files(self, file_service: FileService, tmp_path: Path):
        """TC-71: cleanup_expired_files removes old directories."""
        import os
        old_dir = file_service.uploads_dir / "old_task"
        old_dir.mkdir(parents=True, exist_ok=True)
        (old_dir / "file.pdf").write_text("x")
        old_time = time.time() - 25 * 3600  # 25 hours ago
        os.utime(old_dir, (old_time, old_time))

        new_dir = file_service.uploads_dir / "new_task"
        new_dir.mkdir(parents=True, exist_ok=True)
        (new_dir / "file.pdf").write_text("x")

        removed = file_service.cleanup_expired_files(max_age_hours=24)
        assert removed >= 1
        assert not old_dir.exists()
        assert new_dir.exists()
