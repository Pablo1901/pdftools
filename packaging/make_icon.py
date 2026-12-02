"""Render the app artwork into the multi-size Windows icon.

Run from the repository root:

    python packaging/make_icon.py

Qt renders every size from the SVG, so the 16 px title-bar and taskbar icons
stay sharp instead of being downscaled from a 256 px bitmap. The result is
committed at ``pdftools/assets/app_icon.ico`` and used by both PyInstaller
and Inno Setup.
"""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pdftools" / "assets" / "app_icon.svg"
TARGET = ROOT / "pdftools" / "assets" / "app_icon.ico"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def render(renderer: QSvgRenderer, size: int) -> Image.Image:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()

    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise SystemExit(f"Qt could not encode the {size}px icon")
    buffer.close()
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA")


def main() -> int:
    application = QGuiApplication(sys.argv[:1])
    renderer = QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        raise SystemExit(f"Qt could not read {SOURCE}")

    frames = [render(renderer, size) for size in SIZES]
    # Uncompressed BMP frames keep Inno Setup's compiler and older Windows
    # shell versions happy; the file is a few hundred kilobytes either way.
    frames[-1].save(
        TARGET,
        format="ICO",
        sizes=[(size, size) for size in SIZES],
        append_images=frames[:-1],
        bitmap_format="bmp",
    )
    application.quit()
    print(f"wrote {TARGET.relative_to(ROOT)} ({TARGET.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
