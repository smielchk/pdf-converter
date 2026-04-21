"""
SQLAlchemy ORM model — ConversionTask.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    Text,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""

    pass


class ConversionTask(Base):
    """Represents a single PDF conversion job."""

    __tablename__ = "conversion_tasks"

    id = Column(
        String(32),
        primary_key=True,
        default=lambda: uuid.uuid4().hex,
    )
    original_filename = Column(String(512), nullable=False, comment="Original file name")
    original_file_path = Column(String(1024), nullable=False, comment="Path to uploaded PDF")
    output_filename = Column(String(512), nullable=True, comment="Output file name")
    output_file_path = Column(String(1024), nullable=True, comment="Path to converted file")
    target_format = Column(
        String(10),
        nullable=False,
        comment="Target format: docx / pptx",
    )
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        comment="pending | processing | completed | failed",
    )
    progress = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Progress percentage 0-100",
    )
    page_count = Column(Integer, nullable=True, comment="Number of PDF pages")
    file_size = Column(Integer, nullable=False, comment="Original file size in bytes")
    error_message = Column(Text, nullable=True, comment="Error message on failure")
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    completed_at = Column(DateTime, nullable=True, comment="Completion timestamp")
    expires_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc) + timedelta(hours=24),
        comment="File expiration time",
    )

    __table_args__ = (
        CheckConstraint(
            "target_format IN ('docx', 'pptx')",
            name="ck_target_format",
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_status",
        ),
        CheckConstraint(
            "progress >= 0 AND progress <= 100",
            name="ck_progress_range",
        ),
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_created_at", "created_at"),
        Index("idx_tasks_expires_at", "expires_at"),
    )

    def to_dict(self) -> dict[str, object]:
        """Serialise to a plain dict (for internal use)."""
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "output_filename": self.output_filename,
            "target_format": self.target_format,
            "status": self.status,
            "progress": self.progress,
            "page_count": self.page_count,
            "file_size": self.file_size,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "download_url": (
                f"/api/v1/tasks/{self.id}/download"
                if self.status == "completed" and self.output_file_path
                else None
            ),
        }
