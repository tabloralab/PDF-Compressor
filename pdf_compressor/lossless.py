"""Lossless optimizations: structural cleanup + stream recompression.

Nothing here changes a single rendered pixel. All operations only remove
dead weight (unused objects, metadata bloat, uncompressed streams).
"""

from __future__ import annotations

import io

import pikepdf


def structural_cleanup(src: str, dst: str) -> None:
    """Rewrite the PDF: drop unused objects, garbage-collect, recompress streams."""
    with pikepdf.open(src) as pdf:
        # Remove metadata extensions / XMP junk that editors leave behind.
        try:
            del pdf.docinfo
        except Exception:
            pass
        try:
            del pdf.Root.Metadata
        except Exception:
            pass

        pdf.remove_unreferenced_resources()
        pdf.save(
            dst,
            # Object streams (compress_objstm) merge many small objects into
            # compressed streams -> big win on heavy-OOP files.
            compress_streams=True,
            compress_objstm=True,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
            linearize=False,
            recompress_flate=True,
        )


def lossless_bytes(src_path: str) -> bytes:
    """Run structural cleanup and return the resulting bytes."""
    buf = io.BytesIO()
    with pikepdf.open(src_path) as pdf:
        try:
            del pdf.docinfo
        except Exception:
            pass
        try:
            del pdf.Root.Metadata
        except Exception:
            pass
        pdf.remove_unreferenced_resources()
        pdf.save(
            buf,
            compress_streams=True,
            compress_objstm=True,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
            linearize=False,
            recompress_flate=True,
        )
    return buf.getvalue()
