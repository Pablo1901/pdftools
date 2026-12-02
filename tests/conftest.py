from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest


@pytest.fixture()
def sample_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "sample.pdf"
    doc = pymupdf.open()
    for index in range(3):
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 96), f"Page {index + 1} alpha report", fontname="hebo", fontsize=20)
        page.insert_text(
            (72, 132),
            f"Beta section {index + 1}: the quarterly numbers and review notes.",
            fontname="helv",
            fontsize=11,
        )
    doc.set_metadata({"title": "Sample report", "author": "Tests"})
    doc.save(path)
    doc.close()
    return path


@pytest.fixture()
def image_pdf(tmp_path: Path) -> Path:
    from PIL import Image

    png = tmp_path / "noise.png"
    pdf = tmp_path / "photo.pdf"
    width, height = 1400, 1000
    payload = (bytes(range(256)) * (width * height * 3 // 256 + 1))[: width * height * 3]
    image = Image.frombytes("RGB", (width, height), payload)
    image.save(png)
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, filename=str(png))
    doc.save(pdf, deflate=True)
    doc.close()
    return pdf
