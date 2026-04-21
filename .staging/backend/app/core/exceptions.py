"""
Custom exception hierarchy for the PDF Converter backend.
"""
from __future__ import annotations


class AppError(Exception):
    """Base for all application-level errors."""

    def __init__(self, message: str, code: str = "APP_ERROR"):
        self.code = code
        self.message = message
        super().__init__(message)


class InvalidFileError(AppError):
    """Uploaded file is not a valid PDF."""

    def __init__(self, message: str = "Invalid file type"):
        super().__init__(message, code="INVALID_FILE_TYPE")


class FileTooLargeError(AppError):
    """File exceeds the maximum allowed size."""

    def __init__(self, message: str = "File too large"):
        super().__init__(message, code="FILE_TOO_LARGE")


class TaskNotFoundError(AppError):
    """Requested task does not exist."""

    def __init__(self, message: str = "Task not found"):
        super().__init__(message, code="TASK_NOT_FOUND")


class FileExpiredError(AppError):
    """The converted file has expired and been cleaned up."""

    def __init__(self, message: str = "File has expired"):
        super().__init__(message, code="FILE_EXPIRED")


class ConversionError(AppError):
    """Something went wrong during PDF conversion."""

    def __init__(self, message: str, code: str = "CONVERSION_FAILED"):
        super().__init__(message, code=code)


class RateLimitError(AppError):
    """Client exceeded the allowed request rate."""

    def __init__(self, message: str = "Too many requests, please try again later"):
        super().__init__(message, code="RATE_LIMITED")
