"""
PDF → DOCX conversion engine using pdf2docx.
"""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Callable, Optional

import fitz  # PyMuPDF

from app.engines.base import BaseConvertEngine
from app.core.exceptions import ConversionError

logger = logging.getLogger(__name__)


class PdfToDocxEngine(BaseConvertEngine):
    """Converts a PDF file to DOCX using the ``pdf2docx`` library."""

    @property
    def target_format(self) -> str:
        return "docx"

    def validate_input(self) -> bool:
        try:
            doc = fitz.open(str(self.input_path))
            if doc.is_encrypted:
                doc.close()
                raise ConversionError(
                    "PDF is encrypted and cannot be converted",
                    code="ENCRYPTED_PDF",
                )
            doc.close()
            return True
        except ConversionError:
            raise
        except Exception as exc:
            raise ConversionError(f"Failed to read PDF: {exc}")

    async def convert(
        self,
        progress_callback: Optional[Callable[[int, str, str], None]] = None,
    ) -> dict:
        def _do_convert() -> dict:
            try:
                from pdf2docx import Converter as Pdf2DocxConverter

                # Step 1 — parse PDF and get page count
                doc = fitz.open(str(self.input_path))
                page_count = len(doc)
                doc.close()

                if page_count == 0:
                    raise ConversionError("PDF has no pages")

                if progress_callback:
                    progress_callback(0, "parsing", f"Parsing {page_count}-page PDF...")

                # Step 2 — create converter
                cv = Pdf2DocxConverter(str(self.input_path))

                # Step 3 — wire pdf2docx's internal progress to our callback
                def _internal_progress(percent: float) -> None:
                    if progress_callback is None:
                        return
                    if percent < 20:
                        stage = "parsing"
                        message = f"Parsing PDF ({percent:.0f}%)..."
                    else:
                        approx_page = int(page_count * percent / 100)
                        stage = "converting"
                        message = f"Converting page {approx_page}/{page_count}..."
                    progress_callback(int(percent), stage, message)

                # Step 4 — execute conversion
                if progress_callback:
                    progress_callback(5, "converting", "Starting conversion...")
                cv.convert(str(self.output_path), progress_callback=_internal_progress)
                cv.close()

                # Step 5 — validate output
                output = Path(str(self.output_path))
                if not output.exists():
                    raise ConversionError("Output file was not created")
                output_size = output.stat().st_size
                if output_size == 0:
                    raise ConversionError("Output file is empty", code="EMPTY_OUTPUT")

                if progress_callback:
                    progress_callback(100, "generating", "Conversion complete!")

                return {
                    "output_path": str(output),
                    "page_count": page_count,
                    "output_size": output_size,
                    "warnings": [],
                }

            except ConversionError:
                raise
            except Exception as exc:
                logger.exception("PDF → DOCX conversion failed")
                raise ConversionError(f"Conversion failed: {exc}")

        # Run the synchronous conversion in a thread pool
        return await asyncio.to_thread(_do_convert)
