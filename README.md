# pdf-compressor

Reduce PDF file size with **no or minimal visible quality loss**.

Compression levels, from "identical pixels" to "smallest possible":

| Preset      | What it does                                                        | Quality impact |
|-------------|---------------------------------------------------------------------|----------------|
| `lossless`  | Structural rewrite: garbage collection, object streams, metadata stripped | **Zero** — rendering is bit-identical |
| `balanced`  | Ghostscript `/ebook`: images resampled to ~150 DPI, JPEG re-encode    | Barely noticeable |
| `aggressive`| Ghostscript `/screen`: images resampled to ~100 DPI                   | Visible but acceptable on screens |
| `maximum`   | Pages rasterized to JPEG images (~120 DPI)                            | Text no longer selectable |

**Safety guarantee:** if a run would produce a file *larger* than the input,
the tool keeps the original bytes instead — output never grows.

## Requirements

- Python ≥ 3.9
- [Ghostscript](https://www.ghostscript.com/) (`gs` on PATH) — for `balanced` / `aggressive`
- [poppler](https://poppler.freedesktop.org/) (`pdftoppm`) — for `maximum` (`pdf2image` backend)

```bash
# Debian/Ubuntu
sudo apt-get install ghostscript poppler-utils
# macOS
brew install ghostscript poppler
```

## Install

```bash
pip install -r requirements.txt
# or, as a package:
pip install .
```

## Usage

```bash
# single file, default 'balanced' preset
python -m pdf_compressor report.pdf            # -> report.compressed.pdf

# choose a preset
python -m pdf_compressor -p lossless scan.pdf

# batch a folder
python -m pdf_compressor --batch ./docs --out ./compressed -p balanced
```

### As a library

```python
from pdf_compressor import PDFCompressor
from pdf_compressor.strategies import Preset

r = PDFCompressor(preset=Preset.BALANCED).compress("report.pdf")
print(r.percent_saved)  # e.g. 62.4
```

### Python API for `maximum` quality control

```python
from pdf_compressor.lossy import RasterOptions, rasterize_to_pdf

rasterize_to_pdf("scan.pdf", "out.pdf",
                 RasterOptions(dpi=200, jpeg_quality=85))
```

## How it works

1. **Lossless pass** (always applied): `pikepdf` removes unreferenced
   resources, strips metadata, enables object streams, and recompresses
   uncompressed streams.
2. **Lossy pass** (per preset): Ghostscript downsamples embedded images and
   re-encodes them as JPEG while preserving the text layer; or the
   rasterizer flattens pages entirely for maximum savings.
3. **Fallback**: compare sizes; keep whichever is smaller.

## Tests

```bash
pip install pytest
pytest
```

## Project layout

```
pdf_compressor/
├── cli.py          # argparse CLI + batch mode
├── compressor.py   # PDFCompressor facade + CompressionResult
├── strategies.py   # presets, Ghostscript runner, fallback logic
├── lossless.py     # pikepdf structural optimization
└── lossy.py        # rasterize -> JPEG -> rebuild pipeline
```

## License

MIT
