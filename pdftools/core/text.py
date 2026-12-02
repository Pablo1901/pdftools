"""Text extraction and cursor selection in displayed page coordinates.

The canvas works in rotated "display" coordinates; selection therefore returns
word boxes already converted with :func:`page_rect_to_box`. Nothing here
mutates a document, so it is safe to call on every pointer move.
"""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

from pdftools.core.document import PdfDocument
from pdftools.core.geometry import Box, page_rect_to_box


@dataclass(frozen=True)
class Word:
    """A single PDF word with its box in display coordinates."""

    text: str
    box: Box
    block: int
    line: int


@dataclass(frozen=True)
class TextSelection:
    """The lines covered by a drag and the text they contain."""

    boxes: tuple[Box, ...]
    text: str
    word_count: int

    @property
    def empty(self) -> bool:
        return self.word_count == 0


def page_words(doc: PdfDocument, page_index: int) -> list[Word]:
    """Extract every word on a page in display coordinates."""

    page = doc.page(page_index)
    words: list[Word] = []
    for item in page.get_text("words"):
        if len(item) < 8:
            continue
        x0, y0, x1, y1, value = item[0], item[1], item[2], item[3], item[4]
        text = str(value).strip()
        if not text:
            continue
        rect = pymupdf.Rect(float(x0), float(y0), float(x1), float(y1))
        if rect.is_empty:
            continue
        words.append(
            Word(
                text=text,
                box=page_rect_to_box(page, rect),
                block=int(item[5]),
                line=int(item[6]),
            )
        )
    return words


def select_text(
    words: list[Word],
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
) -> TextSelection:
    """Select the words touched by the drag rectangle.

    Dragging is treated like a rectangular text selection, the behaviour most
    desktop PDF readers use for a pointer drag. The selection keeps document
    order, so dragging upwards still produces readable text.
    """

    left, right = sorted((float(start_x), float(end_x)))
    top, bottom = sorted((float(start_y), float(end_y)))
    if right - left < 1.0 and bottom - top < 1.0:
        return TextSelection((), "", 0)

    # A horizontal drag has almost no height; give it the height of a text line
    # so a straight sweep across a sentence still catches it.
    top -= 2.5
    bottom += 2.5

    chosen: list[Word] = []
    for word in words:
        box = word.box
        if box.y1 <= top or box.y >= bottom:
            continue
        if box.x1 <= left or box.x >= right:
            continue
        chosen.append(word)

    if not chosen:
        return TextSelection((), "", 0)

    lines: list[tuple[int, int]] = []
    grouped: dict[tuple[int, int], list[Word]] = {}
    for word in chosen:
        key = (word.block, word.line)
        if key not in grouped:
            grouped[key] = []
            lines.append(key)
        grouped[key].append(word)

    boxes: list[Box] = []
    text_lines: list[str] = []
    for key in lines:
        line_words = grouped[key]
        x0 = min(word.box.x for word in line_words)
        y0 = min(word.box.y for word in line_words)
        x1 = max(word.box.x1 for word in line_words)
        y1 = max(word.box.y1 for word in line_words)
        boxes.append(Box(x0, y0, x1 - x0, y1 - y0))
        text_lines.append(" ".join(word.text for word in line_words))

    return TextSelection(
        boxes=tuple(boxes),
        text="\n".join(text_lines),
        word_count=len(chosen),
    )


__all__ = ["TextSelection", "Word", "page_words", "select_text"]
