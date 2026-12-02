"""PDF compression pipeline.

PyMuPDF can downsample and recompress embedded images and subset fonts before
saving with strong object-stream compression. The original document in the
session is never modified; compression always writes a new file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from pdftools.core.document import PdfDocument
from pdftools.core.errors import PdfToolsError


@dataclass(frozen=True)
class CompressPreset:
    key: str
    label: str
    description: str
    dpi: int
    quality: int


PRESETS: tuple[CompressPreset, ...] = (
    CompressPreset(
        "smallest",
        "Smallest file",
        "Aggressive image reduction for email and web uploads.",
        72,
        45,
    ),
    CompressPreset(
        "balanced",
        "Balanced",
        "A good everyday trade-off between clarity and size.",
        110,
        62,
    ),
    CompressPreset(
        "high",
        "High quality",
        "Keeps detail crisp for screens and light printing.",
        150,
        78,
    ),
    CompressPreset(
        "print",
        "Print ready",
        "Light compression that keeps pages suitable for print.",
        220,
        88,
    ),
)


@dataclass(frozen=True)
class CompressResult:
    path: Path
    before: int
    after: int

    @property
    def savings(self) -> float:
        if not self.before:
            return 0.0
        return max(0.0, (1.0 - self.after / self.before) * 100.0)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": str(self.path),
            "before": self.before,
            "after": self.after,
            "savings": round(self.savings, 1),
        }


def preset(key: str) -> CompressPreset:
    for item in PRESETS:
        if item.key == key:
            return item
    return PRESETS[1]


def compress_pdf(
    doc: PdfDocument,
    path: str | Path,
    *,
    dpi: int = 110,
    quality: int = 62,
    remove_metadata: bool = False,
) -> CompressResult:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    before = doc.file_size or len(doc.to_bytes())
    try:
        work = pymupdf.open(stream=doc.to_bytes(), filetype="pdf")
    except Exception as exc:
        raise PdfToolsError(f"The document could not be prepared for compression: {exc}") from exc

    try:
        dpi = max(50, min(600, int(dpi)))
        quality = max(20, min(95, int(quality)))
        # PyMuPDF requires dpi_target < dpi_threshold. Images already below the
        # working resolution are left alone.
        threshold = max(dpi + 24, int(round(dpi * 1.45)))
        try:
            work.rewrite_images(dpi_threshold=threshold, dpi_target=dpi, quality=quality)
        except Exception:
            try:
                work.rewrite_images(dpi_target=dpi, quality=quality)
            except Exception:
                # Image rewriting is best-effort; structural compression still helps.
                pass
        try:
            work.subset_fonts()
        except Exception:
            pass
        if remove_metadata:
            work.set_metadata({})
        work.save(
            str(target),
            garbage=4,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
            clean=True,
            use_objstms=1,
        )
    except Exception as exc:
        raise PdfToolsError(f"Compression failed: {exc}") from exc
    finally:
        work.close()

    after = target.stat().st_size if target.exists() else 0
    if after > before:
        # Compression should not grow files; keep the smaller original copy.
        try:
            target.write_bytes(doc.to_bytes())
            after = target.stat().st_size
        except OSError:
            pass
    return CompressResult(path=target, before=before, after=after)


__all__ = ["CompressPreset", "CompressResult", "PRESETS", "compress_pdf", "preset"]
