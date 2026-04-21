"""
Dependency injection helpers shared across API endpoints.
"""
from __future__ import annotations

from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, orm
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.services.file_service import FileService

# ── Settings singleton ───────────────────────────────────────────

_settings: Settings | None = None


def _get_or_create_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = get_settings()
    return _settings


# ── Database engine (created once at import time) ────────────────

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from app.models.task import Base
        settings = _get_or_create_settings()
        db_url = settings.database_url
        # Ensure the parent directory exists for SQLite
        if db_url.startswith("sqlite"):
            db_path = db_url.split("///")[-1]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(db_url, echo=False)
        Base.metadata.create_all(bind=_engine)
    return _engine


# ── Dependency: get_db ───────────────────────────────────────────


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a SQLAlchemy session."""
    engine = _get_engine()
    session_local = orm.sessionmaker(bind=engine, expire_on_commit=False)
    db = session_local()
    try:
        yield db
    finally:
        db.close()


# ── Dependency: get_settings ─────────────────────────────────────


def get_settings_dep() -> Settings:
    return _get_or_create_settings()


# ── Dependency: get_file_service ─────────────────────────────────


def get_file_service() -> FileService:
    """Return a FileService wired to the current settings."""
    settings = _get_or_create_settings()
    return FileService(base_dir=Path(settings.data_dir), settings=settings)
