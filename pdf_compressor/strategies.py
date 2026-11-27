"""Named compression presets and the strategy runner.

Two families of strategies:

* Ghostscript (`gs`) — keeps the text layer, downsamples images and
  re-encodes them with JPEG. Best "same quality, much smaller" trade-off
  for documents that must stay searchable/copyable.
* Rasterize (`raster`) — flattens pages to images. Maximum compression,
  but text is no longer selectable.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from enum import Enum

from .lossless import structural_cleanup


class Preset(Enum):
    LOSSLESS = "lossless"        # zero quality change, modest savings
    BALANCED = "balanced"        # ebook-grade Ghostscript settings
    AGGRESSIVE = "aggressive"    # screen-grade settings
    MAXIMUM = "maximum"          # rasterize pages; smallest output


@dataclass(frozen=True)
class StrategyResult:
    path: str
    bytes_written: int


# Per-preset Ghostscript image-resolution targets (DPI).
_GS_IMAGE_DPI = {
    Preset.BALANCED: 150,
    Preset.AGGRESSIVE: 100,
}


def _require_gs() -> str:
    gs = shutil.which("gs")
    if gs is None:
        raise RuntimeError(
            "Ghostscript (gs) is required for this preset but was not found on PATH."
        )
    return gs


def run_gs(src: str, dst: str, preset: Preset) -> None:
    """Run Ghostscript with the preset's downsampling parameters."""
    gs = _require_gs()
    dpi = _GS_IMAGE_DPI[preset]
    pdf_settings = "/ebook" if preset is Preset.BALANCED else "/screen"

    cmd = [
        gs, "-dNOPAUSE", "-dBATCH", "-dQUIET", "-dSAFER",
        "-sDEVICE=pdfwrite",
        f"-dPDFSETTINGS={pdf_settings}",
        "-dCompatibilityLevel=1.5",
        f"-dColorImageResolution={dpi}",
        f"-dGrayImageResolution={dpi}",
        "-dMonoImageResolution=300",
        "-dDownsampleColorImages=true",
        "-dDownsampleGrayImages=true",
        "-dDownsampleMonoImages=true",
        "-dColorImageDownsampleType=/Bicubic",
        "-dGrayImageDownsampleType=/Bicubic",
        "-dMonoImageDownsampleType=/Subsample",
        "-dAutoFilterColorImages=false",
        "-dColorImageFilter=/DCTEncode",
        "-dAutoFilterGrayImages=false",
        "-dGrayImageFilter=/DCTEncode",
        "-dEmbedAllFonts=true",
        "-dSubsetFonts=true",
        "-dCompressFonts=true",
        "-dDetectDuplicateImages=true",
        "-dPreserveHalftoneInfo=false",
        "-dPreserveOverprintSettings=false",
        "-dUCRandBGInfo=/Remove",
        "-o", dst, src,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Ghostscript failed: {proc.stderr.strip()}")


def apply_preset(
    src: str,
    dst: str,
    preset: Preset,
    workdir: str | None = None,
) -> StrategyResult:
    """Apply a preset.

    Guarantees: writes `dst` only if the result is actually smaller than
    the source; otherwise it copies the source, so output size never
    increases.
    """
    tmp = workdir or tempfile.mkdtemp(prefix="pdfc-")
    os.makedirs(tmp, exist_ok=True)
    stage1 = os.path.join(tmp, "stage1.pdf")
    final = os.path.join(tmp, "final.pdf")

    if preset is Preset.LOSSLESS:
        structural_cleanup(src, final)
    elif preset in (Preset.BALANCED, Preset.AGGRESSIVE):
        run_gs(src, stage1, preset)
        structural_cleanup(stage1, final)
    elif preset is Preset.MAXIMUM:
        from .lossy import RasterOptions, rasterize_to_pdf  # lazy: needs pdf2image/img2pdf

        rasterize_to_pdf(src, final, RasterOptions(dpi=120, jpeg_quality=75))
    else:  # pragma: no cover
        raise ValueError(f"unknown preset: {preset}")

    src_size = os.path.getsize(src)
    if os.path.getsize(final) < src_size:
        shutil.move(final, dst)
    else:
        # Never produce a bigger file: fall back to the original bytes.
        shutil.copyfile(src, dst)

    if workdir is None:
        shutil.rmtree(tmp, ignore_errors=True)

    return StrategyResult(path=dst, bytes_written=os.path.getsize(dst))
