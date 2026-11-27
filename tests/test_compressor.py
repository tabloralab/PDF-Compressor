import os

import pikepdf
import pytest

from pdf_compressor import PDFCompressor
from pdf_compressor.strategies import Preset


@pytest.fixture
def sample_pdf(tmp_path):
    """Build a small real PDF with an embedded image so compression has work to do."""
    from PIL import Image
    import img2pdf, io

    img = Image.new("RGB", (1200, 1600), (200, 30, 30))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    path = tmp_path / "sample.pdf"
    path.write_bytes(img2pdf.convert([buf.getvalue()]))
    return str(path)


def test_lossless_output_not_bigger(sample_pdf, tmp_path):
    out = str(tmp_path / "out.pdf")
    r = PDFCompressor().compress(sample_pdf, dst=out, preset=Preset.LOSSLESS)
    assert os.path.getsize(out) <= os.path.getsize(sample_pdf)
    assert r.output_bytes <= r.source_bytes


def test_output_is_valid_pdf(sample_pdf, tmp_path):
    out = str(tmp_path / "out.pdf")
    PDFCompressor().compress(sample_pdf, dst=out, preset=Preset.LOSSLESS)
    with pikepdf.open(out) as pdf:
        assert len(pdf.pages) == 1


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        PDFCompressor().compress("/nonexistent/file.pdf")


def test_default_output_naming(sample_pdf, tmp_path):
    r = PDFCompressor().compress(sample_pdf, preset=Preset.LOSSLESS)
    assert r.output_path.endswith(".compressed.pdf")
    os.unlink(r.output_path)
