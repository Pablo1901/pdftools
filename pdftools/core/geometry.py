"""Coordinate helpers.

PDF content is addressed in unrotated page space while the canvas displays the
page after applying its /Rotate value. Every editing operation passes through
these helpers so annotations land exactly where the pointer was.
"""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

Color = tuple[float, float, float]


@dataclass(frozen=True)
class Box:
    """A rectangle in display (rotated view) coordinates, origin top-left."""

    x: float
    y: float
    width: float
    height: float

    @classmethod
    def from_xywh(cls, x: float, y: float, width: float, height: float) -> "Box":
        return cls(x=min(x, x + width), y=min(y, y + height), width=abs(width), height=abs(height))

    @property
    def x1(self) -> float:
        return self.x + self.width

    @property
    def y1(self) -> float:
        return self.y + self.height

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px <= self.x1 and self.y <= py <= self.y1

    def to_pymupdf(self) -> pymupdf.Rect:
        return pymupdf.Rect(self.x, self.y, self.x1, self.y1)

    def to_dict(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}


def display_point(page: pymupdf.Page, x: float, y: float) -> pymupdf.Point:
    """Convert a point from the rotated canvas view to unrotated page space."""

    return pymupdf.Point(x, y) * page.derotation_matrix


def display_rect(page: pymupdf.Page, box: Box) -> pymupdf.Rect:
    """Convert a display rectangle to the smallest page-space rectangle."""

    matrix = page.derotation_matrix
    corners = (
        pymupdf.Point(box.x, box.y) * matrix,
        pymupdf.Point(box.x1, box.y) * matrix,
        pymupdf.Point(box.x1, box.y1) * matrix,
        pymupdf.Point(box.x, box.y1) * matrix,
    )
    xs = [corner.x for corner in corners]
    ys = [corner.y for corner in corners]
    return pymupdf.Rect(min(xs), min(ys), max(xs), max(ys))


def page_rect_to_box(page: pymupdf.Page, rect: pymupdf.Rect) -> Box:
    """Convert an unrotated page rectangle back to display coordinates."""

    matrix = page.rotation_matrix
    corners = (
        pymupdf.Point(rect.x0, rect.y0) * matrix,
        pymupdf.Point(rect.x1, rect.y0) * matrix,
        pymupdf.Point(rect.x1, rect.y1) * matrix,
        pymupdf.Point(rect.x0, rect.y1) * matrix,
    )
    xs = [corner.x for corner in corners]
    ys = [corner.y for corner in corners]
    return Box(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def clamp_box(page: pymupdf.Page, box: Box) -> Box:
    """Keep a box inside the displayed page."""

    width, height = page.rect.width, page.rect.height
    x0 = max(0.0, min(box.x, width))
    y0 = max(0.0, min(box.y, height))
    x1 = max(0.0, min(box.x1, width))
    y1 = max(0.0, min(box.y1, height))
    return Box(x0, y0, max(0.0, x1 - x0), max(0.0, y1 - y0))


def parse_color(values: object) -> Color:
    """Normalise an RGB triple or hex string to three floats in 0..1."""

    if isinstance(values, str):
        text = values.strip().lstrip("#")
        if len(text) in (6, 8):
            if len(text) == 8:  # AARRGGBB from QML's color.toString()
                text = text[-6:]
            return tuple(int(text[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]
        raise ValueError(f"Unsupported colour {values!r}")
    red, green, blue = (float(item) for item in values)  # type: ignore[misc]
    if max(red, green, blue) > 1.0:
        return (red / 255.0, green / 255.0, blue / 255.0)
    return (red, green, blue)
