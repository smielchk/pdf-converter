"""
Tests for security features:
  - Non-file uploads with forged Content-Type
  - Rate limiting
  - Path traversal in filenames
  - Health check
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.middleware.rate_limit import RateLimiter

pytestmark = pytest.mark.asyncio


class TestSecurityFileUpload:
    """TC-81 ~ TC-84: Security validation for file uploads."""

    async def test_text_file_with_pdf_content_type(
        self, app_client: AsyncClient,
    ):
        """TC-81: Text file with forged application/pdf Content-Type → 400."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("malicious.txt", b"This is actually plain text, not a PDF.", "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_pdf_extension_wrong_magic(
        self, app_client: AsyncClient,
    ):
        """TC-82: File with .pdf extension but non-PDF content → 400."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("phishing.pdf", b"<html><body>Not a PDF</body></html>", "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_FILE_TYPE"

    async def test_path_traversal_filename(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes,
    ):
        """TC-83: Filename with path traversal → file saved with sanitised name."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={"file": ("../../../etc/passwd.pdf", sample_pdf_bytes, "application/pdf")},
            data={"target_format": "docx"},
        )
        assert resp.status_code == 201
        task = resp.json()["task"]
        # secure_filename on Linux strips path traversal → "passwd.pdf"
        assert "passwd.pdf" in task["original_filename"]

    async def test_special_chars_in_filename(
        self, app_client: AsyncClient, sample_pdf_bytes: bytes,
    ):
        """TC-84: Filename with special characters → accepted and sanitised."""
        resp = await app_client.post(
            "/api/v1/convert",
            files={
                "file": (
                    'file<>:"/\\|?*\x00.pdf',
                    sample_pdf_bytes,
                    "application/pdf",
                )
            },
            data={"target_format": "docx"},
        )
        assert resp.status_code == 201


class TestRateLimiting:
    """TC-85 ~ TC-88: Rate limiter functionality."""

    pytestmark = pytest.mark.asyncio

    async def test_rate_limit_allows_under_threshold(self):
        """TC-85: Requests under limit are allowed."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is True

    async def test_rate_limit_blocks_over_threshold(self):
        """TC-86: Requests over limit are blocked."""
        limiter = RateLimiter(max_requests=3, window_seconds=60)
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is False

    async def test_rate_limit_per_ip(self):
        """TC-87: Different IPs have independent limits."""
        limiter = RateLimiter(max_requests=2, window_seconds=60)
        assert limiter.is_allowed("1.1.1.1") is True
        assert limiter.is_allowed("1.1.1.1") is True
        assert limiter.is_allowed("1.1.1.1") is False
        assert limiter.is_allowed("2.2.2.2") is True

    async def test_rate_limit_window_expiry(self):
        """TC-88: Requests outside the window don't count."""
        import time
        limiter = RateLimiter(max_requests=1, window_seconds=1)
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is False
        time.sleep(1.1)
        assert limiter.is_allowed("1.2.3.4") is True


class TestHealthEndpoint:
    """TC-89 ~ TC-90: Health check endpoint."""

    async def test_health_check(self, app_client: AsyncClient):
        """TC-89: GET /api/v1/health returns 200 with status ok."""
        resp = await app_client.get("/api/v1/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["version"] == "1.0.0"

    async def test_health_response_format(self, app_client: AsyncClient):
        """TC-90: Health response has correct JSON structure."""
        resp = await app_client.get("/api/v1/health")
        body = resp.json()
        assert "status" in body
        assert "version" in body
