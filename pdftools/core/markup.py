"""Annotation authoring for the editor.

These functions mutate a document and assume the caller has already recorded an
undo checkpoint. All inputs arrive in display coordinates.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import pymupdf
from PIL import Image, ImageColor, ImageDraw, ImageFont

from pdftools.assets import font_path
from pdftools.core.document import PdfDocument
from pdftools.core.errors import PdfToolsError
from pdftools.core.geometry import Box, Color, display_point, display_rect, page_rect_to_box

_ALIGN = {
    "left": pymupdf.TEXT_ALIGN_LEFT,
    "center": pymupdf.TEXT_ALIGN_CENTER,
    "right": pymupdf.TEXT_ALIGN_RIGHT,
    "justify": pymupdf.TEXT_ALIGN_JUSTIFY,
}

_FONTS = {
    ("sans", False): "helv",
    ("sans", True): "hebo",
    ("serif", False): "tiro",
    ("serif", True): "tibo",
    ("mono", False): "cour",
    ("mono", True): "cobo",
}

_LABELS = {
    "FreeText": "Text box",
    "Ink": "Handwriting",
    "Highlight": "Highlight",
    "Underline": "Underline",
    "StrikeOut": "Strikeout",
    "Square": "Rectangle",
    "Circle": "Ellipse",
    "Line": "Line",
    "Polygon": "Polygon",
    "Text": "Note",
    "Redact": "Redaction",
    "Stamp": "Stamp",
}


@dataclass(frozen=True)
class AnnotationItem:
    page: int
    xref: int
    kind: str
    label: str
    content: str
    box: Box

    def to_dict(self) -> dict[str, object]:
        return {
            "page": self.page,
            "xref": self.xref,
            "kind": self.kind,
            "label": self.label,
            "content": self.content,
            **self.box.to_dict(),
        }


def _annot_kind(annot: pymupdf.Annot) -> str:
    try:
        return annot.type[1]
    except Exception:
        return "Annotation"


def add_text(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    text: str,
    *,
    font_size: float = 14.0,
    color: Color = (0.1, 0.1, 0.1),
    fill: Color | None = None,
    align: str = "left",
    font: str = "sans",
    bold: bool = False,
) -> None:
    if not text.strip():
        raise PdfToolsError("Type something to add.")
    page = doc.page(page_index)
    rect = display_rect(page, box)
    fontname = _FONTS.get((font.lower(), bold), "helv")
    kwargs: dict[str, object] = {
        "fontsize": max(4.0, float(font_size)),
        "fontname": fontname,
        "text_color": color,
        "align": _ALIGN.get(align.lower(), pymupdf.TEXT_ALIGN_LEFT),
        # FreeText is authored in unrotated page space. Counter-rotate it so it
        # reads upright on the rotated canvas.
        "rotate": int(page.rotation) % 360,
    }
    if fill is not None:
        kwargs["fill_color"] = fill
    annot = page.add_freetext_annot(rect, text, **kwargs)
    try:
        annot.set_border(width=0)
    except Exception:
        pass
    annot.update()


def add_ink(
    doc: PdfDocument,
    page_index: int,
    strokes: list[list[tuple[float, float]]],
    *,
    color: Color = (0.08, 0.12, 0.2),
    width: float = 2.0,
    opacity: float = 1.0,
) -> None:
    page = doc.page(page_index)
    converted: list[list[tuple[float, float]]] = []
    for stroke in strokes:
        points = [tuple(display_point(page, x, y)) for x, y in stroke]
        if len(points) == 1:
            points.append((points[0][0] + 0.01, points[0][1] + 0.01))
        if len(points) >= 2:
            converted.append(points)
    if not converted:
        raise PdfToolsError("Draw a stroke first.")
    annot = page.add_ink_annot(converted)
    annot.set_border(width=max(0.3, float(width)))
    annot.set_colors(stroke=color)
    if opacity < 1.0:
        annot.set_opacity(max(0.05, min(1.0, float(opacity))))
    annot.update()


def add_text_markup(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    *,
    kind: str = "highlight",
    color: Color = (1.0, 0.86, 0.28),
    opacity: float = 0.45,
) -> None:
    page = doc.page(page_index)
    rect = display_rect(page, box)
    if rect.is_empty:
        raise PdfToolsError("Drag across something to mark it.")
    kinds = {
        "highlight": page.add_highlight_annot,
        "underline": page.add_underline_annot,
        "strikeout": page.add_strikeout_annot,
    }
    factory = kinds.get(kind.lower(), page.add_highlight_annot)
    annot = factory(rect)
    if annot is None:
        raise PdfToolsError("That area cannot be marked.")
    try:
        annot.set_colors(stroke=color)
    except Exception:
        pass
    if kind.lower() == "highlight" and opacity < 1.0:
        try:
            annot.set_opacity(opacity)
        except Exception:
            pass
    annot.update()

    rotation = int(page.rotation) % 360
    if rotation and kind.lower() in {"underline", "strikeout"}:
        # Underlines and strikeouts are drawn along the page-space baseline. On
        # a rotated page that line would appear at the side of the box, so use a
        # line annotation along the displayed edge instead.
        try:
            page.delete_annot(annot)
        except Exception:
            pass
        box = Box(box.x, box.y, box.width, max(1.0, box.height))
        if kind.lower() == "underline":
            from_y = from_y_2 = box.y1
        else:
            from_y = from_y_2 = box.y + box.height / 2
        start = display_point(page, box.x, from_y)
        end = display_point(page, box.x1, from_y_2)
        line = page.add_line_annot(start, end)
        try:
            line.set_border(width=1.2)
            line.set_colors(stroke=color)
            line.update()
        except Exception:
            pass


def add_shape(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    *,
    kind: str = "rect",
    color: Color = (0.01, 0.37, 0.72),
    fill: Color | None = None,
    width: float = 2.0,
    line_from: tuple[float, float] | None = None,
    line_to: tuple[float, float] | None = None,
) -> None:
    page = doc.page(page_index)
    rect = display_rect(page, box)
    stroke_width = max(0.3, float(width))
    kind = kind.lower()

    if kind in {"line", "arrow"}:
        if line_from is None or line_to is None:
            if rect.width < 1 or rect.height < 1:
                raise PdfToolsError("Drag to draw a line.")
            start = (rect.x0, rect.y0)
            end = (rect.x1, rect.y1)
        else:
            start = tuple(display_point(page, *line_from))
            end = tuple(display_point(page, *line_to))
        annot = page.add_line_annot(start, end)
        try:
            annot.set_border(width=stroke_width)
            annot.set_colors(stroke=color)
            if kind == "arrow":
                annot.set_line_ends(pymupdf.PDF_ANNOT_LE_OPEN_ARROW, pymupdf.PDF_ANNOT_LE_NONE)
            annot.update()
        except Exception as exc:
            raise PdfToolsError(f"That line could not be added: {exc}") from exc
        return

    if rect.is_empty:
        raise PdfToolsError("Drag to draw a shape.")
    if kind == "ellipse":
        annot = page.add_circle_annot(rect)
    else:
        annot = page.add_rect_annot(rect)
    annot.set_border(width=stroke_width)
    annot.set_colors(stroke=color, fill=fill)
    if fill is not None:
        try:
            annot.set_opacity(0.28)
        except Exception:
            pass
    annot.update()


def add_note(
    doc: PdfDocument,
    page_index: int,
    x: float,
    y: float,
    text: str,
) -> None:
    if not text.strip():
        raise PdfToolsError("Write a note first.")
    page = doc.page(page_index)
    point = display_point(page, x, y)
    annot = page.add_text_annot(point, text, icon="Comment")
    annot.update()


def _normalise_image(data: bytes) -> tuple[bytes, int, int]:
    try:
        with Image.open(io.BytesIO(data)) as image:
            image = image.convert("RGBA")
            buffer = io.BytesIO()
            image.save(buffer, format="PNG", optimize=True)
            return buffer.getvalue(), image.width, image.height
    except Exception as exc:
        raise PdfToolsError(f"That image could not be read: {exc}") from exc


def add_image(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    data: bytes | None = None,
    *,
    path: str | Path | None = None,
) -> None:
    if data is None:
        if path is None:
            raise PdfToolsError("Choose an image first.")
        try:
            data = Path(path).read_bytes()
        except OSError as exc:
            raise PdfToolsError(f"That image could not be opened: {exc}") from exc

    image_bytes, pixel_width, pixel_height = _normalise_image(data)
    if pixel_width <= 0 or pixel_height <= 0:
        raise PdfToolsError("That image has no usable size.")
    page = doc.page(page_index)
    width, height = float(page.rect.width), float(page.rect.height)
    box = Box(
        max(0.0, min(box.x, width - 8)),
        max(0.0, min(box.y, height - 8)),
        max(8.0, box.width),
        max(8.0, box.height),
    )
    target_width = min(box.width, width - box.x)
    target_height = target_width * pixel_height / pixel_width
    if target_height > height - box.y:
        target_height = height - box.y
        target_width = target_height * pixel_width / pixel_height
    target_box = Box(box.x, box.y, target_width, target_height)

    # Page content is rotated with the page. Pre-rotate images so they land
    # upright on a rotated canvas, and use the rotated page-space rectangle.
    rotation = int(page.rotation) % 360
    if rotation:
        try:
            with Image.open(io.BytesIO(image_bytes)) as picture:
                picture = picture.rotate(
                    rotation, expand=True, resample=Image.Resampling.BICUBIC
                )
                rotated = io.BytesIO()
                picture.save(rotated, format="PNG", optimize=True)
                image_bytes = rotated.getvalue()
        except Exception as exc:
            raise PdfToolsError(f"That image could not be placed: {exc}") from exc

    rect = display_rect(page, target_box)
    page.insert_image(rect, stream=image_bytes, keep_proportion=False, overlay=True)


def add_signature_ink(
    doc: PdfDocument,
    page_index: int,
    strokes: list[list[tuple[float, float]]],
    *,
    color: Color = (0.05, 0.09, 0.16),
    width: float = 2.2,
    flatten: bool = False,
) -> None:
    add_ink(doc, page_index, strokes, color=color, width=width)
    if flatten:
        try:
            doc.as_pymupdf().bake()
        except Exception as exc:
            raise PdfToolsError(f"The signature was added but could not be flattened: {exc}") from exc


def add_signature_image(
    doc: PdfDocument,
    page_index: int,
    box: Box,
    data: bytes,
) -> None:
    add_image(doc, page_index, box, data)


def render_signature_image(
    text: str,
    *,
    color: Color = (0.05, 0.09, 0.16),
    font_size: int = 140,
) -> tuple[bytes, int, int]:
    """Render a typed signature to a transparent PNG."""

    value = text.strip()
    if not value:
        raise PdfToolsError("Type your name first.")
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont
    try:
        font = ImageFont.truetype(str(font_path()), font_size)
    except Exception:
        font = ImageFont.load_default()
    rgb = tuple(int(round(channel * 255)) for channel in color)
    probe = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)
    try:
        left, top, right, bottom = draw.textbbox((0, 0), value, font=font)
    except Exception:
        left, top, right, bottom = 0, 0, 600, 160
    padding = max(12, font_size // 6)
    width = max(1, right - left + padding * 2)
    height = max(1, bottom - top + padding * 2)
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(image).text(
        (padding - left, padding - top),
        value,
        font=font,
        fill=(*rgb, 255),
    )
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue(), width, height


def list_annotations(doc: PdfDocument, page_index: int | None = None) -> list[AnnotationItem]:
    pages = range(doc.page_count) if page_index is None else [page_index]
    items: list[AnnotationItem] = []
    for index in pages:
        page = doc.page(index)
        for annot in page.annots():
            kind = _annot_kind(annot)
            content = ""
            try:
                content = (annot.info.get("content") or "").strip()
            except Exception:
                content = ""
            if not content and kind == "FreeText":
                try:
                    content = page.get_textbox(annot.rect).strip()
                except Exception:
                    content = ""
            items.append(
                AnnotationItem(
                    page=index,
                    xref=int(annot.xref),
                    kind=kind,
                    label=_LABELS.get(kind, kind),
                    content=content[:200],
                    box=page_rect_to_box(page, annot.rect),
                )
            )
    return items


def count_redactions(doc: PdfDocument) -> int:
    total = 0
    for index in range(doc.page_count):
        for annot in doc.page(index).annots():
            if _annot_kind(annot) == "Redact":
                total += 1
    return total


def delete_annotation(doc: PdfDocument, page_index: int, xref: int) -> bool:
    page = doc.page(page_index)
    for annot in page.annots():
        if int(annot.xref) == int(xref):
            page.delete_annot(annot)
            return True
    return False


def rgb_from_hex(value: str) -> Color:
    try:
        red, green, blue = ImageColor.getrgb(value)[:3]
    except Exception as exc:
        raise PdfToolsError(f"Unsupported colour {value!r}") from exc
    return red / 255.0, green / 255.0, blue / 255.0


__all__ = [
    "AnnotationItem",
    "add_image",
    "add_ink",
    "add_note",
    "add_shape",
    "add_signature_image",
    "add_signature_ink",
    "add_text",
    "add_text_markup",
    "count_redactions",
    "delete_annotation",
    "list_annotations",
    "render_signature_image",
    "rgb_from_hex",
]
