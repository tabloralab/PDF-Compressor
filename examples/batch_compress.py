"""Compress every PDF in a folder, keep quality notes in a CSV report."""

import csv
import sys

from pdf_compressor import PDFCompressor
from pdf_compressor.strategies import Preset


def main(folder: str, preset: Preset = Preset.BALANCED) -> None:
    import glob, os

    paths = sorted(glob.glob(os.path.join(folder, "*.pdf")))
    out_dir = os.path.join(folder, "compressed")
    results = PDFCompressor(preset).compress_many(paths, out_dir=out_dir)

    with open(os.path.join(out_dir, "report.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "before_bytes", "after_bytes", "percent_saved", "preset", "note"])
        for r in results:
            w.writerow([r.source_path, r.source_bytes, r.output_bytes,
                        f"{r.percent_saved:.1f}", r.preset.value, r.quality_note])

    total_saved = sum(r.saved_bytes for r in results)
    print(f"compressed {len(results)} file(s), saved {total_saved / 1e6:.2f} MB total")


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "."
    main(folder)
