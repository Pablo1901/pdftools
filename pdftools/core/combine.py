"""Combine, split and export PDFs."""

from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from pdftools.core.convert import convert_to_pdf
from pdftools.core.document import PdfDocument
from pdftools.core.errors import ExportFailed, PdfToolsError


@dataclass(frozen=True)
class CombineItem:
    path: Path
    label: str
    pages: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"path": str(self.path), "label": self.label, "pages": self.pages}


_PAGE_PART = re.compile(r"^(\d+)(?:\s*-\s*(\d*))?$")


def parse_page_ranges(text: str, page_count: int) -> list[int]:
    """Parse a 1-based range string such as ``1-3, 5, 8-`` into indexes."""

    value = (text or "").strip()
    if page_count <= 0:
        return []
    if not value or value.lower() == "all":
        return list(range(page_count))

    result: list[int] = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        match = _PAGE_PART.match(chunk)
        if not match:
            raise PdfToolsError(f"'{chunk}' is not a page range. Use 1-3, 5 or 8-.")
        start = int(match.group(1))
        end_text = match.group(2)
        if end_text is None:
            end = start
        elif end_text == "":
            end = page_count
        else:
            end = int(end_text)
        if start < 1 or end < 1 or start > page_count:
            raise PdfToolsError(f"Page {start} is outside this document ({page_count} pages).")
        end = min(end, page_count)
        if start > end:
            start, end = end, start
        for page in range(start, end + 1):
            if page - 1 not in result:
                result.append(page - 1)
    if not result:
        raise PdfToolsError("No pages were selected.")
    return result


def parse_range_groups(text: str, page_count: int) -> list[list[int]]:
    """Parse groups separated by semicolons or newlines (one output per group)."""

    groups: list[list[int]] = []
    for line in re.split(r"[;\n]", text or ""):
        if line.strip():
            groups.append(parse_page_ranges(line, page_count))
    if not groups:
        raise PdfToolsError("Add at least one page range.")
    return groups


def _require_pdf_openable(path: Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(str(path))
    except Exception as exc:
        raise PdfToolsError(f"{path.name} could not be opened: {exc}") from exc
    if doc.needs_pass:
        doc.close()
        raise PdfToolsError(f"{path.name} is password protected. Unlock it before combining.")
    return doc


def _safe_name(stem: str, suffix: str) -> str:
    return f"{stem}{suffix}"


def build_merged_pdf(
    items: list[CombineItem],
    out_path: str | Path,
    *,
    title: str = "",
) -> tuple[Path, int]:
    if not items:
        raise PdfToolsError("Add at least one file to combine.")
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    output = pymupdf.open()
    outline: list[list[object]] = []
    first_metadata: dict[str, str] | None = None

    with tempfile.TemporaryDirectory(prefix="pdftools-merge-") as tmp:
        for item in items:
            source_path = Path(item.path)
            if source_path.suffix.lower() != ".pdf":
                try:
                    source_path = Path(tmp) / (source_path.stem[:60] + ".pdf")
                    convert_to_pdf(item.path, source_path)
                except Exception as exc:
                    output.close()
                    raise PdfToolsError(f"{Path(item.path).name} could not be converted: {exc}") from exc
            source = _require_pdf_openable(source_path)
            try:
                if first_metadata is None:
                    first_metadata = source.metadata
                count = source.page_count
                pages = parse_page_ranges(item.pages, count)
                start_page = output.page_count
                runs: list[tuple[int, int]] = []
                run_start = pages[0]
                previous = pages[0]
                for page in pages[1:]:
                    if page == previous + 1:
                        previous = page
                        continue
                    runs.append((run_start, previous))
                    run_start = page
                    previous = page
                runs.append((run_start, previous))
                for from_page, to_page in runs:
                    output.insert_pdf(
                        source,
                        from_page=from_page,
                        to_page=to_page,
                        links=True,
                        annots=True,
                    )
                outline.append([1, item.label or source_path.name, start_page + 1])
                try:
                    for level, heading, page_number in source.get_toc(simple=True):
                        if not heading:
                            continue
                        outline.append([min(level + 1, 6), heading, start_page + page_number])
                except Exception:
                    pass
            finally:
                source.close()

    try:
        if first_metadata:
            metadata = {
                key: first_metadata.get(key, "")
                for key in ("title", "author", "subject", "keywords")
            }
            metadata["title"] = title or metadata.get("title") or "Combined document"
            metadata["creator"] = "PDF Tools"
            metadata["producer"] = "PDF Tools"
            output.set_metadata(metadata)
        if outline:
            output.set_toc(outline)
        output.save(
            str(target),
            garbage=3,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
        )
    except Exception as exc:
        output.close()
        raise PdfToolsError(f"The combined PDF could not be saved: {exc}") from exc
    pages_total = output.page_count
    output.close()
    return target, pages_total


def _copy(doc: PdfDocument) -> pymupdf.Document:
    try:
        return pymupdf.open(stream=doc.to_bytes(), filetype="pdf")
    except Exception as exc:
        raise PdfToolsError(f"The document could not be copied: {exc}") from exc


def _write_selected(doc: PdfDocument, pages: list[int], target: Path) -> Path:
    work = _copy(doc)
    try:
        work.select(pages)
        target.parent.mkdir(parents=True, exist_ok=True)
        work.save(str(target), garbage=3, deflate=True, deflate_images=True, deflate_fonts=True)
    except Exception as exc:
        raise PdfToolsError(f"{target.name} could not be written: {exc}") from exc
    finally:
        work.close()
    return target


def split_selected(doc: PdfDocument, pages_text: str, out_path: str | Path) -> Path:
    pages = parse_page_ranges(pages_text, doc.page_count)
    return _write_selected(doc, pages, Path(out_path))


def split_ranges(
    doc: PdfDocument,
    groups_text: str,
    out_dir: str | Path,
    base_name: str,
) -> list[Path]:
    groups = parse_range_groups(groups_text, doc.page_count)
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for order, pages in enumerate(groups, start=1):
        label = _label_for(pages)
        target = _unique_path(directory, f"{base_name} - {label}.pdf")
        written.append(_write_selected(doc, pages, target))
        if order > 200:
            break
    return written


def split_every(
    doc: PdfDocument,
    every: int,
    out_dir: str | Path,
    base_name: str,
) -> list[Path]:
    every = max(1, int(every))
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for start in range(0, doc.page_count, every):
        stop = min(start + every, doc.page_count)
        pages = list(range(start, stop))
        label = _label_for(pages)
        target = _unique_path(directory, f"{base_name} - {label}.pdf")
        written.append(_write_selected(doc, pages, target))
    return written


def _label_for(pages: list[int]) -> str:
    if not pages:
        return "pages"
    contiguous = pages == list(range(pages[0], pages[-1] + 1))
    if contiguous and len(pages) > 1:
        return f"pages {pages[0] + 1}-{pages[-1] + 1}"
    if len(pages) == 1:
        return f"page {pages[0] + 1}"
    return "pages " + ", ".join(str(page + 1) for page in pages[:8])


def _unique_path(directory: Path, filename: str) -> Path:
    target = directory / filename
    if not target.exists():
        return target
    stem, suffix = target.stem, target.suffix
    counter = 2
    while True:
        candidate = directory / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def export_text(doc: PdfDocument, out_path: str | Path) -> Path:
    target = Path(out_path)
    try:
        chunks: list[str] = []
        for index in range(doc.page_count):
            text = doc.page(index).get_text("text").strip()
            chunks.append(f"Page {index + 1}\n{text}" if text else f"Page {index + 1}\n")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
    except OSError as exc:
        raise ExportFailed(f"The text could not be written: {exc}") from exc
    return target


def export_page_image(
    doc: PdfDocument,
    page_index: int,
    out_path: str | Path,
    *,
    dpi: int = 150,
) -> Path:
    target = Path(out_path)
    try:
        page = doc.page(page_index)
        pixmap = page.get_pixmap(dpi=max(36, min(600, int(dpi))), annots=True, alpha=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        pixmap.save(str(target))
    except Exception as exc:
        raise ExportFailed(f"The page image could not be written: {exc}") from exc
    return target


def export_pages_as_images(
    doc: PdfDocument,
    out_dir: str | Path,
    *,
    dpi: int = 150,
    pages: list[int] | None = None,
) -> list[Path]:
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    selected = pages if pages is not None else list(range(doc.page_count))
    base = doc.path.stem if doc.path else "PDF Tools"
    written: list[Path] = []
    for index in selected:
        target = directory / f"{base} - page {index + 1}.png"
        export_page_image(doc, index, target, dpi=dpi)
        written.append(target)
    return written


__all__ = [
    "CombineItem",
    "build_merged_pdf",
    "export_page_image",
    "export_pages_as_images",
    "export_text",
    "parse_page_ranges",
    "parse_range_groups",
    "split_every",
    "split_ranges",
    "split_selected",
]
