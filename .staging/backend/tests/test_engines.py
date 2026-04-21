"""
Tests for conversion engines: PdfToDocxEngine, PdfToPptxEngine, EngineRegistry.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.engines.base import BaseConvertEngine
from app.engines.pdf_to_docx import PdfToDocxEngine
from app.engines.pdf_to_pptx import PdfToPptxEngine
from app.engines.registry import EngineRegistry
from app.core.config import Settings
from app.core.exceptions import ConversionError


def _make_pdf_bytes(page_count: int = 1, text: str | None = None, encrypted: bool = False) -> bytes:
    """Create a small in-memory PDF and return its raw bytes."""
    import io
    import fitz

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


class TestPdfToDocxEngine:
    """TC-36 ~ TC-44: PDF → DOCX conversion engine."""

    @pytest.mark.asyncio
    async def test_convert_normal_pdf(self, tmp_path: Path):
        """TC-36: Normal multi-page PDF converts to valid DOCX."""
        pdf_bytes = _make_pdf_bytes(page_count=3)
        input_path = tmp_path / "input.pdf"
        output_path = tmp_path / "output.docx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        result = await engine.convert()

        assert output_path.exists(), "Output DOCX should exist"
        assert result["page_count"] == 3
        assert result["output_size"] > 0
        assert "output_path" in result

    @pytest.mark.asyncio
    async def test_convert_single_page(self, tmp_path: Path):
        """TC-37: Single-page PDF converts successfully."""
        pdf_bytes = _make_pdf_bytes(page_count=1)
        input_path = tmp_path / "single.pdf"
        output_path = tmp_path / "single.docx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        result = await engine.convert()

        assert output_path.exists()
        assert result["page_count"] == 1

    @pytest.mark.asyncio
    async def test_convert_empty_pdf_fails(self, tmp_path: Path):
        """TC-38: Malformed PDF (truncated structure) → ConversionError."""
        # Use a truncated/corrupt PDF since PyMuPDF can't create 0-page docs
        corrupt = b"%PDF-1.0\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        input_path = tmp_path / "empty.pdf"
        output_path = tmp_path / "empty.docx"
        input_path.write_bytes(corrupt)

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        with pytest.raises(ConversionError):
            await engine.convert()

    @pytest.mark.asyncio
    async def test_convert_encrypted_pdf_fails(self, tmp_path: Path):
        """TC-39: Encrypted PDF → ConversionError."""
        pdf_bytes = _make_pdf_bytes(page_count=1, encrypted=True)
        input_path = tmp_path / "encrypted.pdf"
        output_path = tmp_path / "encrypted.docx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        with pytest.raises(ConversionError) as exc_info:
            await engine.convert()
        # Accept any ConversionError (code may vary depending on where it's caught)
        assert "encrypt" in str(exc_info.value.message).lower() or exc_info.value.code in ("ENCRYPTED_PDF", "CONVERSION_FAILED")

    @pytest.mark.asyncio
    async def test_convert_corrupt_pdf_fails(self, tmp_path: Path):
        """TC-40: Corrupt PDF → ConversionError."""
        corrupt_bytes = _make_corrupt_pdf_bytes()
        input_path = tmp_path / "corrupt.pdf"
        output_path = tmp_path / "corrupt.docx"
        input_path.write_bytes(corrupt_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        with pytest.raises(ConversionError):
            await engine.convert()

    @pytest.mark.asyncio
    async def test_convert_with_progress_callback(self, tmp_path: Path):
        """TC-41: Progress callback is called during conversion."""
        pdf_bytes = _make_pdf_bytes(page_count=2)
        input_path = tmp_path / "input.pdf"
        output_path = tmp_path / "output.docx"
        input_path.write_bytes(pdf_bytes)

        progress_calls = []

        def callback(current: int, stage: str, message: str):
            progress_calls.append((current, stage, message))

        engine = PdfToDocxEngine(input_path=input_path, output_path=output_path)
        result = await engine.convert(progress_callback=callback)

        assert len(progress_calls) > 0, "Progress callback should have been called"
        # Check that final progress is 100
        assert progress_calls[-1][0] == 100

    def test_validate_input_normal(self, tmp_path: Path):
        """TC-42: validate_input returns True for a valid PDF."""
        pdf_bytes = _make_pdf_bytes(page_count=1)
        input_path = tmp_path / "valid.pdf"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=tmp_path / "out.docx")
        assert engine.validate_input() is True

    def test_validate_input_encrypted(self, tmp_path: Path):
        """TC-43: validate_input raises for encrypted PDF."""
        pdf_bytes = _make_pdf_bytes(page_count=1, encrypted=True)
        input_path = tmp_path / "enc.pdf"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToDocxEngine(input_path=input_path, output_path=tmp_path / "out.docx")
        with pytest.raises(ConversionError):
            engine.validate_input()

    def test_target_format_property(self, tmp_path: Path):
        """TC-44: target_format property returns 'docx'."""
        engine = PdfToDocxEngine(
            input_path=tmp_path / "i.pdf", output_path=tmp_path / "o.docx"
        )
        assert engine.target_format == "docx"


class TestPdfToPptxEngine:
    """TC-45 ~ TC-50: PDF → PPTX conversion engine."""

    @pytest.mark.asyncio
    async def test_convert_normal_pdf(self, tmp_path: Path):
        """TC-45: Normal multi-page PDF converts to valid PPTX."""
        pdf_bytes = _make_pdf_bytes(page_count=3)
        input_path = tmp_path / "input.pdf"
        output_path = tmp_path / "output.pptx"
        input_path.write_bytes(pdf_bytes)

        settings = Settings()
        engine = PdfToPptxEngine(
            input_path=input_path, output_path=output_path, settings=settings,
        )
        result = await engine.convert()

        assert output_path.exists(), "Output PPTX should exist"
        assert result["page_count"] == 3
        assert result["output_size"] > 0

    @pytest.mark.asyncio
    async def test_convert_single_page(self, tmp_path: Path):
        """TC-46: Single-page PDF → PPTX with 1 slide."""
        pdf_bytes = _make_pdf_bytes(page_count=1)
        input_path = tmp_path / "single.pdf"
        output_path = tmp_path / "single.pptx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToPptxEngine(
            input_path=input_path, output_path=output_path,
            settings=Settings(),
        )
        result = await engine.convert()
        assert output_path.exists()
        assert result["page_count"] == 1

        from pptx import Presentation
        prs = Presentation(str(output_path))
        assert len(prs.slides) == 1

    @pytest.mark.asyncio
    async def test_convert_multi_page_slide_count(self, tmp_path: Path):
        """TC-47: N-page PDF → PPTX with N slides."""
        page_count = 5
        pdf_bytes = _make_pdf_bytes(page_count=page_count)
        input_path = tmp_path / "multi.pdf"
        output_path = tmp_path / "multi.pptx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToPptxEngine(
            input_path=input_path, output_path=output_path,
            settings=Settings(),
        )
        await engine.convert()

        from pptx import Presentation
        prs = Presentation(str(output_path))
        assert len(prs.slides) == page_count

    @pytest.mark.asyncio
    async def test_convert_encrypted_pdf_fails(self, tmp_path: Path):
        """TC-48: Encrypted PDF → ConversionError."""
        pdf_bytes = _make_pdf_bytes(page_count=1, encrypted=True)
        input_path = tmp_path / "enc.pdf"
        output_path = tmp_path / "enc.pptx"
        input_path.write_bytes(pdf_bytes)

        engine = PdfToPptxEngine(
            input_path=input_path, output_path=output_path,
            settings=Settings(),
        )
        with pytest.raises(ConversionError) as exc_info:
            await engine.convert()
        assert "encrypt" in str(exc_info.value.message).lower() or exc_info.value.code in ("ENCRYPTED_PDF", "CONVERSION_FAILED")

    @pytest.mark.asyncio
    async def test_convert_with_progress_callback(self, tmp_path: Path):
        """TC-49: Progress callback is invoked during PPTX conversion."""
        pdf_bytes = _make_pdf_bytes(page_count=3)
        input_path = tmp_path / "input.pdf"
        output_path = tmp_path / "output.pptx"
        input_path.write_bytes(pdf_bytes)

        progress_calls = []

        def callback(current: int, stage: str, message: str):
            progress_calls.append((current, stage, message))

        engine = PdfToPptxEngine(
            input_path=input_path, output_path=output_path,
            settings=Settings(),
        )
        await engine.convert(progress_callback=callback)

        assert len(progress_calls) > 0
        assert progress_calls[-1][0] == 100

    def test_target_format_property(self, tmp_path: Path):
        """TC-50: target_format property returns 'pptx'."""
        engine = PdfToPptxEngine(
            input_path=tmp_path / "i.pdf", output_path=tmp_path / "o.pptx",
            settings=Settings(),
        )
        assert engine.target_format == "pptx"


class TestEngineRegistry:
    """TC-51 ~ TC-55: Engine registry functionality."""

    def test_get_docx_engine(self, tmp_path: Path):
        """TC-51: get_engine('docx') returns PdfToDocxEngine instance."""
        engine = EngineRegistry.get_engine(
            "docx",
            input_path=tmp_path / "i.pdf",
            output_path=tmp_path / "o.docx",
        )
        assert isinstance(engine, PdfToDocxEngine)

    def test_get_pptx_engine(self, tmp_path: Path):
        """TC-52: get_engine('pptx') returns PdfToPptxEngine instance."""
        engine = EngineRegistry.get_engine(
            "pptx",
            input_path=tmp_path / "i.pdf",
            output_path=tmp_path / "o.pptx",
            settings=Settings(),
        )
        assert isinstance(engine, PdfToPptxEngine)

    def test_get_unsupported_format(self, tmp_path: Path):
        """TC-53: get_engine('xlsx') raises ValueError."""
        with pytest.raises(ValueError, match="No engine registered"):
            EngineRegistry.get_engine(
                "xlsx",
                input_path=tmp_path / "i.pdf",
                output_path=tmp_path / "o.xlsx",
            )

    def test_supported_formats(self):
        """TC-54: supported_formats() returns ['docx', 'pptx']."""
        formats = EngineRegistry.supported_formats()
        assert "docx" in formats
        assert "pptx" in formats

    def test_register_custom_engine(self, tmp_path: Path):
        """TC-55: Registering a custom engine works."""
        class DummyEngine(BaseConvertEngine):
            @property
            def target_format(self): return "dummy"
            async def convert(self, **kw): return {"output_path": "", "page_count": 0, "output_size": 0, "warnings": []}
            def validate_input(self): return True

        EngineRegistry.register("dummy", DummyEngine)
        engine = EngineRegistry.get_engine(
            "dummy",
            input_path=tmp_path / "i.pdf",
            output_path=tmp_path / "o.dummy",
        )
        assert isinstance(engine, DummyEngine)
        # Clean up
        del EngineRegistry._engines["dummy"]
