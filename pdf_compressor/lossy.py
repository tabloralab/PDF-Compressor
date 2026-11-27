"""Quality-controlled lossy compression (rasterize + re-encode).

Pipeline per page:
1. Render page to a raster at the target effective DPI (via pdf2image/poppler).
2. Re-encode as JPEG with a configurable quality factor.
3. Assemble the JPEGs back into a PDF with img2pdf (no generation loss).

Caveat: pages become flattened images, so text is no longer selectable.
If you need to preserve the text layer, use the Ghostscript strategy
(`strategies.py`) instead.
"""

from __future__ import annotations

import io
import os
import tempfile
from dataclasses import dataclass

import img2pdf
from pdf2image import convert_from_path

from .lossless import structural_cleanup


@dataclass(frozen=True)
class RasterOptions:
    dpi: int = 150          # effective resolution of output pages
    jpeg_quality: int = 80  # 1..100; 80 is a solid quality/size sweet spot
    grayscale: bool = False


def rasterize_to_pdf(src: str, dst: str, opts: RasterOptions) -> None:
    """Render every page to JPEG and assemble a new PDF, then lossless-optimize."""
    pages = convert_from_path(
        src,
        dpi=opts.dpi,
        grayscale=opts.grayscale,
        fmt="jpeg",
        jpegopt={"quality": opts.jpeg_quality, "optimize": True, "progressive": False},
    )

    jpeg_bufs = []
    for image in pages:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=opts.jpeg_quality, optimize=True)
        jpeg_bufs.append(buf.getvalue())

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        with open(tmp_path, "wb") as f:
            f.write(img2pdf.convert(jpeg_bufs))
        # Structural cleanup on top squeezes out container overhead too.
        structural_cleanup(tmp_path, dst)
    finally:
        os.unlink(tmp_path)
