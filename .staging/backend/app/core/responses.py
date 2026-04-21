"""
Unified API response helpers.
"""
from __future__ import annotations

from typing import Any, Optional

from app.core.exceptions import AppError


def error_response(exc: AppError) -> dict[str, Any]:
    """Build a standardised error payload from an *AppError*."""
    return {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "details": None,
        }
    }
