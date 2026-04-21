"""
Shared pytest fixtures — test PDF generation, test client, in-memory DB.
"""
from __future__ import annotations

import asyncio
import io
import sys
from pathlib import Path
from typing import Generator

import fitz  # PyMuPDF
import pytest
from sqlalchemy import create_engine, orm
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.task import Base, ConversionTask
from app.services.file_service import FileService


# ── Settings ─────────────────────────────────────────────────────

@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Return a Settings instance pointing at a temp directory + file-based test DB."""
    db_file = tmp_path / "test.db"
    return Settings(
        data_dir=str(tmp_path / "data"),
        database_url=f"sqlite:///{db_file}",
        max_file_size=5 * 1024 * 1024,  # 5 MB for tests
        max_batch_size=10,
        cors_origins=["*"],
        log_level="WARNING",
        app_version="1.0.0",
    )


# ── Database ─────────────────────────────────────────────────────

@pytest.fixture()
def db_engine(test_settings: Settings):
    """Create a file-based SQLite engine with all tables.

    Uses a file-based DB so that background tasks (which create their own
    engine from settings.database_url) can see the same tables and data.
    """
    engine = create_engine(test_settings.database_url, echo=False)
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine) -> Generator[Session, None, None]:
    """Yield a plain session. Data is visible across connections in the same engine."""
    session = orm.sessionmaker(bind=db_engine, expire_on_commit=False)()
    yield session
    session.close()


# ── FileService ──────────────────────────────────────────────────

@pytest.fixture()
def file_service(test_settings: Settings, tmp_path: Path) -> FileService:
    """Return a FileService wired to temp directories."""
    return FileService(base_dir=Path(test_settings.data_dir), settings=test_settings)


# ── PDF generation helpers ───────────────────────────────────────

def _make_pdf_bytes(page_count: int = 1, text: str | None = None, encrypted: bool = False) -> bytes:
    """Create a small in-memory PDF and return its raw bytes."""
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


def _make_corrupt_pdf_bytes() -> bytes:
    """Return bytes that start with the PDF magic but are otherwise invalid."""
    return b"%PDF-1.4\n%%EOF\nthis is not a real PDF"


def _make_non_pdf_bytes(extension: str = ".txt") -> tuple[bytes, str]:
    """Return non-PDF content with a given extension."""
    content = b"This is plain text, not a PDF file."
    filename = f"upload{extension}"
    return content, filename


@pytest.fixture()
def sample_pdf_bytes() -> bytes:
    return _make_pdf_bytes(page_count=1)


@pytest.fixture()
def sample_multi_page_pdf_bytes() -> bytes:
    return _make_pdf_bytes(page_count=3)


@pytest.fixture()
def sample_encrypted_pdf_bytes() -> bytes:
    return _make_pdf_bytes(page_count=1, encrypted=True)


@pytest.fixture()
def sample_corrupt_pdf_bytes() -> bytes:
    return _make_corrupt_pdf_bytes()


@pytest.fixture()
def large_pdf_bytes() -> bytes:
    return _make_pdf_bytes(page_count=10)


# ── FastAPI test client ──────────────────────────────────────────

@pytest.fixture()
async def app_client(test_settings: Settings, db_engine, tmp_path: Path):
    """
    Create an httpx AsyncClient wired to the FastAPI app with test overrides.
    """
    from httpx import ASGITransport, AsyncClient

    # 1. Import app (DO NOT clear modules — causes middleware chain corruption)
    from app.main import app
    from app.api import deps

    # 2. Patch deps singleton state
    deps._settings = test_settings
    deps._engine = db_engine

    # 3. Reset rate limiter so tests don't trip over accumulated counts
    import app.api.v1.convert as convert_mod
    convert_mod._upload_limiter = convert_mod.RateLimiter(max_requests=1000, window_seconds=60)

    # 4. Set up FastAPI dependency overrides
    def _override_get_db():
        session_local = orm.sessionmaker(bind=db_engine, expire_on_commit=False)
        db = session_local()
        try:
            yield db
        finally:
            db.close()

    fs = FileService(base_dir=Path(test_settings.data_dir), settings=test_settings)

    app.dependency_overrides[deps.get_db] = _override_get_db
    app.dependency_overrides[deps.get_file_service] = lambda: fs
    app.dependency_overrides[deps.get_settings_dep] = lambda: test_settings

    # 5. Create and yield client
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    # Cleanup
    app.dependency_overrides.clear()
    deps._settings = None
    deps._engine = None


# ── Task creation helper ─────────────────────────────────────────

@pytest.fixture()
def create_task(db_session: Session, tmp_path: Path):
    """Factory fixture to create a ConversionTask in the DB (committed)."""
    def _create(
        task_id: str | None = None,
        original_filename: str = "test.pdf",
        original_file_path: str | None = None,
        target_format: str = "docx",
        status: str = "pending",
        progress: int = 0,
        page_count: int = 3,
        file_size: int = 1024,
        **kwargs,
    ) -> ConversionTask:
        tid = task_id or "a" * 32
        task = ConversionTask(
            id=tid,
            original_filename=original_filename,
            original_file_path=original_file_path or str(tmp_path / "uploads" / tid / original_filename),
            target_format=target_format,
            status=status,
            progress=progress,
            page_count=page_count,
            file_size=file_size,
            **kwargs,
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)
        return task
    return _create


# ── pytest-asyncio config ────────────────────────────────────────

@pytest.fixture(scope="session")
def event_loop_policy():
    """Use the default event loop policy."""
    return asyncio.DefaultEventLoopPolicy()
