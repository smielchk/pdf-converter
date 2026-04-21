"""
PDF → PPTX conversion engine using PyMuPDF + python-pptx (image-slide mode).
"""
from __future__ import annotations

import asyncio
import logging
from io import BytesIO
from pathlib import Path
from typing import Callable, Optional

import fitz  # PyMuPDF
from pptx import Presentation
from pptx.util import Emu

from app.core.config import Settings
from app.engines.base import BaseConvertEngine
from app.core.exceptions import ConversionError

logger = logging.getLogger(__name__)


class PdfToPptxEngine(BaseConvertEngine):
    """
    Converts a PDF file to PPTX by rendering each page as a high-fidelity image.

    Parameters
    ----------
    settings:
        Application settings (used for DPI and timeout).
    """

    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        settings: Settings | None = None,
        mode: str = "image",
    ) -> None:
        super().__init__(input_path, output_path)
        self.settings = settings or Settings()
        self.mode = mode
        self.dpi = settings.pptx_image_dpi if settings else 200

    @property
    def target_format(self) -> str:
        return "pptx"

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
                # Step 1 — open PDF
                doc = fitz.open(str(self.input_path))
                page_count = len(doc)
                if page_count == 0:
                    doc.close()
                    raise ConversionError("PDF has no pages")

                if progress_callback:
                    progress_callback(0, "parsing", f"Parsing {page_count}-page PDF...")

                # Step 2 — create presentation (16 : 9)
                prs = Presentation()
                prs.slide_width = Emu(12192000)   # 13.333 in
                prs.slide_height = Emu(6858000)   # 7.5 in

                # Compute PDF page aspect ratio from the first page
                first_page = doc[0]
                page_ratio = first_page.rect.width / first_page.rect.height

                slide_w = prs.slide_width
                slide_h = prs.slide_height

                if page_ratio > 0:
                    # Calculate centred image dimensions preserving ratio
                    if page_ratio > slide_w / slide_h:
                        img_w = slide_w
                        img_h = int(slide_w / page_ratio)
                    else:
                        img_h = slide_h
                        img_w = int(slide_h * page_ratio)
                else:
                    img_w = slide_w
                    img_h = slide_h

                left = (slide_w - img_w) // 2
                top = (slide_h - img_h) // 2

                blank_layout = prs.slide_layouts[6]  # blank layout

                # Step 3 — render each page as an image slide
                mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)

                for page_idx in range(page_count):
                    page = doc[page_idx]

                    if progress_callback:
                        pct = int((page_idx + 1) / page_count * 90) + 5
                        progress_callback(
                            pct,
                            "converting",
                            f"Converting page {page_idx + 1}/{page_count}...",
                        )

                    # Re-calculate ratio per page in case page sizes differ
                    p_rect = page.rect
                    p_ratio = p_rect.width / p_rect.height if p_rect.height else 1.0
                    if p_ratio > slide_w / slide_h:
                        pw = slide_w
                        ph = int(slide_w / p_ratio)
                    else:
                        ph = slide_h
                        pw = int(slide_h * p_ratio)
                    pl = (slide_w - pw) // 2
                    pt = (slide_h - ph) // 2

                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("png")

                    slide = prs.slides.add_slide(blank_layout)
                    slide.shapes.add_picture(BytesIO(img_data), pl, pt, pw, ph)

                doc.close()

                # Step 4 — save
                prs.save(str(self.output_path))

                output = Path(str(self.output_path))
                output_size = output.stat().st_size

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
                logger.exception("PDF → PPTX conversion failed")
                raise ConversionError(f"Conversion failed: {exc}")

        return await asyncio.to_thread(_do_convert)
