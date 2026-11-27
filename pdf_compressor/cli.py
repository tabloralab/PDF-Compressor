"""Command-line interface.

Examples:
    python -m pdf_compressor report.pdf
    python -m pdf_compressor -p aggressive *.pdf
    python -m pdf_compressor -p balanced input.pdf -o small.pdf
    python -m pdf_compressor --batch ./docs --out ./compressed --preset lossless
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

from .compressor import PDFCompressor, CompressionResult
from .strategies import Preset


def _human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024  # type: ignore[assignment]
    return f"{n} B"


def _print_result(r: CompressionResult, quiet: bool) -> None:
    if quiet:
        print(r.output_path)
        return
    print(f"  {os.path.basename(r.source_path)}")
    print(f"    {_human(r.source_bytes)} -> {_human(r.output_bytes)}"
          f"  ({r.percent_saved:.1f}% smaller, preset={r.preset.value})")
    if r.quality_note:
        print(f"    note: {r.quality_note}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pdf-compressor",
        description="Compress PDF files: smaller size, same or near-same quality.",
    )
    p.add_argument("files", nargs="*", help="PDF file(s) to compress")
    p.add_argument(
        "-p", "--preset",
        choices=[x.value for x in Preset],
        default=Preset.BALANCED.value,
        help="compression preset (default: balanced)",
    )
    p.add_argument("-o", "--output", help="output path (single input only)")
    p.add_argument("--batch", metavar="DIR", help="compress every PDF in DIR")
    p.add_argument("--out", metavar="DIR", help="output directory for batch mode")
    p.add_argument("-q", "--quiet", action="store_true", help="only print output paths")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    paths: list[str] = list(args.files)
    if args.batch:
        paths.extend(sorted(glob.glob(os.path.join(args.batch, "*.pdf"))))

    if not paths:
        print("error: no input files (pass files or --batch DIR)", file=sys.stderr)
        return 2

    if args.output and len(paths) != 1:
        print("error: -o/--output only valid with a single input file", file=sys.stderr)
        return 2

    compressor = PDFCompressor(preset=Preset(args.preset))

    try:
        if args.output:
            result = compressor.compress(paths[0], dst=args.output)
            _print_result(result, args.quiet)
        else:
            for r in compressor.compress_many(paths, out_dir=args.out):
                _print_result(r, args.quiet)
    except Exception as exc:  # keep CLI friendly
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
