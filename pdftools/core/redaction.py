"""Irreversible redaction support."""

from __future__ import annotations

import pymupdf

from pdftools.core.document import PdfDocument
from pdftools.core.errors import PdfToolsError
from pdftools.core.geometry import Box, display_rect


def _kind(annot: pymupdf.Annot) -> str:
    try:
        return annot.type[1]
    except Exception:
        return ""


def mark_redaction(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    *,
    color: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    page = doc.page(page_index)
    rect = display_rect(page, box)
    if rect.is_empty or rect.width < 1 or rect.height < 1:
        raise PdfToolsError("Drag a box to redact.")
    page.add_redact_annot(rect, fill=color, cross_out=True)


def count_marked_redactions(doc: PdfDocument) -> int:
    total = 0
    for index in range(doc.page_count):
        for annot in doc.page(index).annots():
            if _kind(annot) == "Redact":
                total += 1
    return total


def apply_redactions(
    doc: PdfDocument,
    *,
    remove_images: bool = True,
    remove_graphics: bool = True,
) -> int:
    """Apply every marked redaction. This deletes the underlying content."""

    total = 0
    images = 2 if remove_images else 0
    graphics = 1 if remove_graphics else 0
    for index in range(doc.page_count):
        page = doc.page(index)
        marked = [annot for annot in page.annots() if _kind(annot) == "Redact"]
        if not marked:
            continue
        total += len(marked)
        page.apply_redactions(images=images, graphics=graphics, text=0)
    return total


__all__ = ["apply_redactions", "count_marked_redactions", "mark_redaction"]
