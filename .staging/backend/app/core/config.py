"""
Application settings — Pydantic Settings with .env support.
"""
from __future__ import annotations

from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration loaded from environment variables / .env file."""

    # ── App ──────────────────────────────────────────────────────
    app_name: str = "PDF Converter"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    # ── Database ─────────────────────────────────────────────────
    database_url: str = "sqlite:///data/converter.db"

    # ── File storage ─────────────────────────────────────────────
    data_dir: str = "/app/data"
    max_file_size: int = 50 * 1024 * 1024  # 50 MB
    max_batch_size: int = 10

    # ── Cleanup ──────────────────────────────────────────────────
    file_retention_hours: int = 24
    db_retention_days: int = 7
    cleanup_interval_hours: int = 1

    # ── CORS ─────────────────────────────────────────────────────
    cors_origins: List[str] = ["*"]

    # ── Rate limiting ────────────────────────────────────────────
    rate_limit_max_requests: int = 30
    rate_limit_window_seconds: int = 60

    # ── Conversion engine ────────────────────────────────────────
    pptx_image_dpi: int = 200
    conversion_timeout: int = 300  # 5 minutes per file

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


# Singleton — created once at import time
def get_settings() -> Settings:
    return Settings()
