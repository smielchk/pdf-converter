"""
Tests for POST /api/v1/convert and POST /api/v1/convert/batch.
"""
from __future__ import annotations

import asyncio

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


# ── POST /api/v1/convert — single file ───────────────────────────

class TestConvertSingle:
    """TC-01 ~ TC-08: Single file conversion endpoint."""

    async def test_convert_valid_pdf_to_docx(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-01: Upload a valid PDF requesting DOCX conversion → 201 + task."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("report.pdf", sample_pdf_bytes, "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        body = resp.json()
        assert "task" in body
        task = body["task"]
        assert task["original_filename"] == "report.pdf"
        assert task["target_format"] == "docx"
        assert task["status"] in ("pending", "processing")
        assert task["id"] is not None
        assert task["file_size"] == len(sample_pdf_bytes)
        await asyncio.sleep(0.5)

    async def test_convert_valid_pdf_to_pptx(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-02: Upload a valid PDF requesting PPTX conversion → 201."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("slides.pdf", sample_pdf_bytes, "application/pdf")},
            data={"target_format": "pptx"},
        )
        assert resp.status_code == 201
        task = resp.json()["task"]
        assert task["target_format"] == "pptx"
        assert task["status"] in ("pending", "processing")
        await asyncio.sleep(0.5)

    async def test_convert_missing_file(self, app_client: AsyncClient):
        """TC-03: POST /convert without a file → 422 Validation Error."""
        resp = await app_client.post(
            "/api/v1/convert",
            data={"target_format": "docx"},
        )
        assert resp.status_code == 422

    async def test_convert_missing_target_format(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-04: POST /convert without target_format → 422."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("report.pdf", sample_pdf_bytes, "application/pdf")},
        )
        assert resp.status_code == 422

    async def test_convert_invalid_target_format(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-05: POST /convert with target_format=xlsx → 422."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("report.pdf", sample_pdf_bytes, "application/pdf")},
            data={"target_format": "xlsx"},
        )
        assert resp.status_code == 422

    async def test_convert_non_pdf_file(self, app_client: AsyncClient):
        """TC-06: Upload a .txt file → 400 INVALID_FILE_TYPE."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("notes.txt", b"This is not a PDF.", "text/plain")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_convert_pdf_with_wrong_magic_bytes(self, app_client: AsyncClient):
        """TC-07: File with .pdf extension but wrong content → 400."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("fake.pdf", b"Not a PDF at all.", "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_convert_file_too_large(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes,
    ):
        """TC-08: Upload a file exceeding max_file_size → 400 FILE_TOO_LARGE."""
        header = b"%PDF-1.4\n"
        oversized = header + b"x" * (6 * 1024 * 1024)  # ~6 MB
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("big.pdf", oversized, "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "FILE_TOO_LARGE"


# ── POST /api/v1/convert/batch ───────────────────────────────────

class TestConvertBatch:
    """TC-09 ~ TC-13: Batch conversion endpoint."""

    async def test_batch_convert_valid_pdfs(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-09: Batch upload 2 PDFs → 201 with list of tasks."""
        resp = await app_client.post(
            "/api/v1/convert/batch",
            files=[
                ("files", ("file1.pdf", sample_pdf_bytes, "application/pdf")),
                ("files", ("file2.pdf", sample_pdf_bytes, "application/pdf")),
            ],
            data={"target_format": "docx"},
        )
        assert resp.status_code == 201, f"Got {resp.status_code}: {resp.text}"
        body = resp.json()
        assert "tasks" in body
        assert len(body["tasks"]) == 2
        for task in body["tasks"]:
            assert task["target_format"] == "docx"
        await asyncio.sleep(0.5)

    async def test_batch_convert_single_file_rejected(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-10: Batch with only 1 file → 400 (minimum is 2)."""
        resp = await app_client.post(
            "/api/v1/convert/batch",
            files=[
                ("files", ("one.pdf", sample_pdf_bytes, "application/pdf")),
            ],
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_batch_convert_exceeds_max(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-11: Batch with >10 files → 400."""
        files = [("files", (f"f{i}.pdf", sample_pdf_bytes, "application/pdf")) for i in range(11)]
        resp = await app_client.post(
            "/api/v1/convert/batch",
            files=files,
            data={"target_format": "pptx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_batch_convert_two_formats(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-12: Batch endpoint uses single target_format for all files."""
        resp = await app_client.post(
            "/api/v1/convert/batch",
            files=[
                ("files", ("a.pdf", sample_pdf_bytes, "application/pdf")),
                ("files", ("b.pdf", sample_pdf_bytes, "application/pdf")),
            ],
            data={"target_format": "pptx"},
        )
        assert resp.status_code == 201
        for task in resp.json()["tasks"]:
            assert task["target_format"] == "pptx"
        await asyncio.sleep(0.5)

    async def test_batch_convert_with_non_pdf(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes
    ):
        """TC-13: Batch with a non-PDF file → 400."""
        resp = await app_client.post(
            "/api/v1/convert/batch",
            files=[
                ("files", ("good.pdf", sample_pdf_bytes, "application/pdf")),
                ("files", ("bad.txt", b"not a pdf", "text/plain")),
            ],
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"
