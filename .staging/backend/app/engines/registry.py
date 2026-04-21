"""
Engine registry — maps format strings to engine classes.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Type

from app.engines.base import BaseConvertEngine


class EngineRegistry:
    """
    Pluggable registry of conversion engines.

    Usage::

        EngineRegistry.register("docx", MyDocxEngine)
        engine = EngineRegistry.get_engine("docx", input_path=..., output_path=...)
    """

    _engines: Dict[str, Type[BaseConvertEngine]] = {}

    @classmethod
    def register(cls, fmt: str, engine: Type[BaseConvertEngine]) -> None:
        cls._engines[fmt] = engine

    @classmethod
    def get_engine(
        cls,
        fmt: str,
        input_path: Path,
        output_path: Path,
        **kwargs,
    ) -> BaseConvertEngine:
        engine_cls = cls._engines.get(fmt)
        if engine_cls is None:
            raise ValueError(f"No engine registered for format: {fmt}")
        return engine_cls(input_path=input_path, output_path=output_path, **kwargs)

    @classmethod
    def supported_formats(cls) -> list[str]:
        return list(cls._engines.keys())


# Register built-in engines lazily to avoid circular imports
def _ensure_registered() -> None:
    if not EngineRegistry._engines:
        from app.engines.pdf_to_docx import PdfToDocxEngine
        from app.engines.pdf_to_pptx import PdfToPptxEngine
        EngineRegistry.register("docx", PdfToDocxEngine)
        EngineRegistry.register("pptx", PdfToPptxEngine)


# Call on import so engines are always available
_ensure_registered()
