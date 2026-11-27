"""High-level compression API."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Iterable

from .strategies import Preset, StrategyResult, apply_preset


@dataclass(frozen=True)
class CompressionResult:
    source_path: str
    output_path: str
    source_bytes: int
    output_bytes: int
    preset: Preset
    quality_note: str = field(default="")

    @property
    def saved_bytes(self) -> int:
        return self.source_bytes - self.output_bytes

    @property
    def ratio(self) -> float:
        """Output size as a fraction of source size (e.g. 0.35 = 65% smaller)."""
        if self.source_bytes == 0:
            return 1.0
        return self.output_bytes / self.source_bytes

    @property
    def percent_saved(self) -> float:
        return (1.0 - self.ratio) * 100.0


_QUALITY_NOTES = {
    Preset.LOSSLESS: "bit-identical rendering; only structural savings",
    Preset.BALANCED: "text layer preserved; images resampled to ~150 DPI",
    Preset.AGGRESSIVE: "text layer preserved; images resampled to ~100 DPI",
    Preset.MAXIMUM: "pages flattened to images; text not selectable",
}


class PDFCompressor:
    """Facade over the strategy layer with batch support."""

    def __init__(self, preset: Preset = Preset.BALANCED):
        self.preset = preset

    def compress(
        self,
        src: str,
        dst: str | None = None,
        preset: Preset | None = None,
    ) -> CompressionResult:
        src = os.path.abspath(src)
        if not os.path.isfile(src):
            raise FileNotFoundError(src)
        if dst is None:
            root, ext = os.path.splitext(src)
            dst = f"{root}.compressed{ext or '.pdf'}"
        preset = preset or self.preset

        result: StrategyResult = apply_preset(src, dst, preset)

        return CompressionResult(
            source_path=src,
            output_path=result.path,
            source_bytes=os.path.getsize(src),
            output_bytes=result.bytes_written,
            preset=preset,
            quality_note=_QUALITY_NOTES[preset],
        )

    def compress_many(
        self,
        paths: Iterable[str],
        out_dir: str | None = None,
        preset: Preset | None = None,
    ) -> list[CompressionResult]:
        results = []
        for p in paths:
            dst = None
            if out_dir is not None:
                os.makedirs(out_dir, exist_ok=True)
                dst = os.path.join(out_dir, os.path.basename(p))
            results.append(self.compress(p, dst=dst, preset=preset))
        return results
