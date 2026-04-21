"""
Abstract base class for all conversion engines.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable, Optional

from app.core.exceptions import ConversionError


class BaseConvertEngine(ABC):
    """
    Interface that every conversion engine must implement.

    Parameters
    ----------
    input_path:
        Path to the source PDF file.
    output_path:
        Desired path for the converted output file.
    """

    def __init__(self, input_path: Path, output_path: Path) -> None:
        self.input_path = input_path
        self.output_path = output_path

    @abstractmethod
    async def convert(
        self,
        progress_callback: Optional[Callable[[int, str, str], None]] = None,
    ) -> dict:
        """
        Execute the conversion.

        Parameters
        ----------
        progress_callback(current: int, stage: str, message: str):
            Called periodically with conversion progress.

        Returns
        -------
        dict with keys: output_path (Path), page_count (int),
                        output_size (int, bytes), warnings (list[str]).
        """
        ...

    @abstractmethod
    def validate_input(self) -> bool:
        """Return True if the input file is valid and can be converted."""
        ...

    @property
    @abstractmethod
    def target_format(self) -> str:
        """Target format identifier, e.g. ``'docx'`` or ``'pptx'``."""
        ...
