"""Convert common file types into PDF.

Office documents use LibreOffice when it is installed, which preserves layout
and embedded objects best. When LibreOffice is unavailable, Word, PowerPoint and
Excel files are rendered natively with workable, clean approximations.
"""

from __future__ import annotations

import csv
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

from pdftools.core.errors import PdfToolsError, UnsupportedFormat

DEFAULT_DOC_PAGE = (595.0, 842.0)
DEFAULT_LANDSCAPE_PAGE = (842.0, 595.0)
DEFAULT_MARGIN = 54.0
EMU_PER_POINT = 12700.0

IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".gif",
    ".tif",
    ".tiff",
    ".ico",
    ".ppm",
    ".pgm",
}
OFFICE_NATIVE_SUFFIXES = {".docx", ".pptx", ".xlsx", ".xlsm"}
OFFICE_SOFFICE_SUFFIXES = {
    ".doc",
    ".ppt",
    ".xls",
    ".odt",
    ".odp",
    ".ods",
    ".rtf",
    ".docm",
    ".pptm",
    ".xlsb",
}
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".html", ".htm", ".csv"}
SUPPORTED_SUFFIXES = (
    IMAGE_SUFFIXES
    | OFFICE_NATIVE_SUFFIXES
    | OFFICE_SOFFICE_SUFFIXES
    | TEXT_SUFFIXES
    | {".svg", ".pdf"}
)
# Formats that carry a real text layer and can be opened for cursor selection.
# Images and SVG are intentionally left out: they have no selectable text unless
# they are first converted and OCR'd.
OPENABLE_SUFFIXES = {".pdf"} | OFFICE_NATIVE_SUFFIXES | OFFICE_SOFFICE_SUFFIXES | TEXT_SUFFIXES

BASE_CSS = """
body { font-family: sans-serif; font-size: 11pt; color: #1b1b1b; line-height: 1.45; }
h1 { font-size: 24pt; margin: 0 0 10pt 0; color: #111111; }
h2 { font-size: 18pt; margin: 16pt 0 8pt 0; color: #141414; }
h3 { font-size: 14pt; margin: 14pt 0 6pt 0; color: #1b1b1b; }
h4, h5, h6 { font-size: 12pt; margin: 12pt 0 5pt 0; color: #222222; }
p { margin: 0 0 7pt 0; }
a { color: #005fb8; }
ul, ol { margin: 4pt 0 8pt 18pt; padding: 0; }
li { margin: 0 0 3pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 12pt 0; }
th, td { border: 0.6pt solid #d4d4d4; padding: 4pt 6pt; font-size: 9.5pt; vertical-align: top; }
th { background: #f3f4f6; text-align: left; font-weight: bold; }
code { font-family: monospace; font-size: 9.5pt; background: #f4f4f4; }
pre { font-family: monospace; font-size: 9pt; background: #f6f7f8; padding: 8pt; margin: 6pt 0 10pt 0; }
blockquote { border-left: 3pt solid #c9c9c9; margin: 8pt 0; padding: 2pt 0 2pt 10pt; color: #555555; }
img { max-width: 100%; }
hr { border: none; border-top: 0.8pt solid #d8d8d8; margin: 12pt 0; }
"""


def is_supported(path: str | Path) -> bool:
    return Path(path).suffix.lower() in SUPPORTED_SUFFIXES


def is_openable_document(path: str | Path) -> bool:
    """Return whether a file can be opened as a text-bearing document."""

    return Path(path).suffix.lower() in OPENABLE_SUFFIXES


def can_open_document(path: str | Path) -> bool:
    """Return whether this machine can open a text-bearing document directly.

    Native Office formats use the bundled Python renderers. Legacy Word/Office
    and OpenDocument formats need LibreOffice, so they must not appear as
    directly openable when ``soffice`` is unavailable.
    """

    suffix = Path(path).suffix.lower()
    if suffix not in OPENABLE_SUFFIXES:
        return False
    if suffix in OFFICE_SOFFICE_SUFFIXES:
        return find_soffice() is not None
    return True


def convert_to_pdf(path: str | Path, out_path: str | Path | None = None) -> Path:
    """Convert one file to PDF and return the written path."""

    source = Path(path)
    if not source.exists():
        raise PdfToolsError(f"{source.name} does not exist.")
    suffix = source.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedFormat(suffix)

    target = Path(out_path) if out_path else source.with_suffix(".pdf")
    target.parent.mkdir(parents=True, exist_ok=True)

    if suffix == ".pdf":
        if target.resolve() == source.resolve():
            return target
        shutil.copyfile(source, target)
        return target

    if suffix in IMAGE_SUFFIXES:
        _image_to_pdf(source, target)
    elif suffix == ".svg":
        _svg_to_pdf(source, target)
    elif suffix in OFFICE_NATIVE_SUFFIXES or suffix in OFFICE_SOFFICE_SUFFIXES:
        if not _office_with_libreoffice(source, target):
            if suffix == ".docx":
                _docx_to_pdf(source, target)
            elif suffix == ".pptx":
                _pptx_to_pdf(source, target)
            elif suffix in {".xlsx", ".xlsm"}:
                _xlsx_to_pdf(source, target)
            else:
                raise UnsupportedFormat(suffix)
    elif suffix in TEXT_SUFFIXES:
        _text_to_pdf(source, target)
    else:
        raise UnsupportedFormat(suffix)

    if not target.exists() or target.stat().st_size == 0:
        raise PdfToolsError(f"{source.name} could not be converted.")
    return target


def convert_to_pdf_bytes(path: str | Path) -> bytes:
    """Convert a file to PDF in a temporary folder and return its bytes.

    Opening a Word or text document should not leave a converted PDF next to
    the source before the user chooses where to save it. Keeping the working
    copy in memory also gives the editor an untitled PDF, so Ctrl+S naturally
    asks for a destination instead of writing over the original document.
    """

    with tempfile.TemporaryDirectory(prefix="pdftools-open-") as temporary:
        target = Path(temporary) / "document.pdf"
        convert_to_pdf(path, target)
        return target.read_bytes()


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #
def _write_story(
    html_text: str,
    target: Path,
    *,
    page_size: tuple[float, float] = DEFAULT_DOC_PAGE,
    margin: float = DEFAULT_MARGIN,
    extra_css: str = "",
    archive: str | Path | None = None,
    title: str = "",
) -> None:
    width, height = page_size
    try:
        story = pymupdf.Story(
            html=html_text,
            user_css=BASE_CSS + extra_css,
            archive=str(archive) if archive else None,
        )
        writer = pymupdf.DocumentWriter(str(target))
        pages = 0
        while True:
            device = writer.begin_page(pymupdf.Rect(0, 0, width, height))
            more, _ = story.place(
                pymupdf.Rect(margin, margin, width - margin, height - margin)
            )
            story.draw(device)
            writer.end_page()
            pages += 1
            if not more or pages > 2000:
                break
        writer.close()
    except Exception as exc:
        raise PdfToolsError(f"The document could not be laid out: {exc}") from exc
    if title:
        _set_title(target, title)


def _set_title(path: Path, title: str) -> None:
    try:
        doc = pymupdf.open(str(path))
    except Exception:
        return
    try:
        metadata = doc.metadata
        metadata["title"] = title
        metadata["creator"] = "PDF Tools"
        metadata["producer"] = "PDF Tools"
        doc.set_metadata(metadata)
        part = path.with_name(path.stem + ".meta.pdf")
        doc.save(str(part), garbage=2, deflate=True)
        doc.close()
        os.replace(part, path)
    except Exception:
        try:
            doc.close()
        except Exception:
            pass


def _normalise_for_pdf(path: Path) -> tuple[bytes, int, int, float]:
    """Return a clean PNG of an image plus pixel size and source dpi."""

    try:
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image)
            dpi_pair = image.info.get("dpi") or (96, 96)
            dpi = float(dpi_pair[0]) if isinstance(dpi_pair, tuple) else float(dpi_pair)
            if not (20 <= dpi <= 1200):
                dpi = 96.0
            if image.mode in {"RGBA", "LA", "P", "PA"}:
                image = image.convert("RGBA")
            else:
                image = image.convert("RGB")
            buffer = __import__("io").BytesIO()
            image.save(buffer, format="PNG", optimize=True)
            return buffer.getvalue(), image.width, image.height, dpi
    except Exception as exc:
        raise PdfToolsError(f"{path.name} is not a readable image: {exc}") from exc


def _image_to_pdf(path: Path, target: Path) -> None:
    data, width_px, height_px, dpi = _normalise_for_pdf(path)
    width_pt = max(18.0, width_px / dpi * 72.0)
    height_pt = max(18.0, height_px / dpi * 72.0)
    scale = min(1.0, 1600.0 / max(width_pt, height_pt))
    width_pt *= scale
    height_pt *= scale
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=width_pt, height=height_pt)
        page.insert_image(page.rect, stream=data, keep_proportion=False)
        _save_doc(doc, target, path.stem)
    finally:
        doc.close()


def _svg_to_pdf(source: Path, target: Path) -> None:
    try:
        svg = pymupdf.open(str(source), filetype="svg")
    except Exception as exc:
        raise PdfToolsError(f"{source.name} could not be read as SVG: {exc}") from exc
    try:
        if svg.page_count == 0:
            raise PdfToolsError(f"{source.name} has no drawable content.")
        svg.convert_to_pdf()
        svg.save(str(target), garbage=3, deflate=True)
    except Exception as exc:
        raise PdfToolsError(f"{source.name} could not be converted: {exc}") from exc
    finally:
        svg.close()


def _save_doc(doc: pymupdf.Document, target: Path, title: str) -> None:
    try:
        metadata = doc.metadata
        metadata["title"] = title
        metadata["creator"] = "PDF Tools"
        metadata["producer"] = "PDF Tools"
        doc.set_metadata(metadata)
        doc.save(str(target), garbage=3, deflate=True, deflate_images=True, deflate_fonts=True)
    except Exception as exc:
        raise PdfToolsError(f"{target.name} could not be saved: {exc}") from exc


# --------------------------------------------------------------------------- #
# Text, Markdown, HTML and CSV
# --------------------------------------------------------------------------- #
def _read_text(source: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return source.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            raise PdfToolsError(f"{source.name} could not be read: {exc}") from exc
    return source.read_text(encoding="utf-8", errors="replace")


def _inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    placeholders: list[str] = []

    def stash(value: str) -> str:
        placeholders.append(value)
        return f"\x00{len(placeholders) - 1}\x00"

    escaped = re.sub(
        r"`([^`]+)`",
        lambda match: stash(f"<code>{html.escape(match.group(1), quote=False)}</code>"),
        escaped,
    )
    escaped = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)\)",
        lambda match: stash(
            '<img src="{}" alt="{}">'.format(
                html.escape(match.group(2), quote=True),
                html.escape(match.group(1), quote=True),
            )
        ),
        escaped,
    )
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda match: stash(
            '<a href="{}">{}</a>'.format(
                html.escape(match.group(2), quote=True),
                match.group(1),
            )
        ),
        escaped,
    )
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"__(.+?)__", r"<b>\1</b>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", escaped)
    escaped = re.sub(r"(?<!_)_([^_\n]+)_(?!_)", r"<i>\1</i>", escaped)
    escaped = re.sub(r"~~(.+?)~~", r"<s>\1</s>", escaped)
    for index, value in enumerate(placeholders):
        escaped = escaped.replace(f"\x00{index}\x00", value)
    return escaped


def _markdown_to_html(text: str) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    output: list[str] = []
    index = 0
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        if paragraph:
            output.append("<p>" + " ".join(paragraph) + "</p>")
            paragraph.clear()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            index += 1
            code_lines: list[str] = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1
            output.append(
                "<pre><code>"
                + html.escape("\n".join(code_lines), quote=False)
                + "</code></pre>"
            )
            continue

        if not stripped:
            flush_paragraph()
            index += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            output.append(f"<h{level}>{_inline_markdown(heading.group(2))}</h{level}>")
            index += 1
            continue

        if re.match(r"^([-*_])\1{2,}$", stripped):
            flush_paragraph()
            output.append("<hr>")
            index += 1
            continue

        if stripped.startswith(">"):
            flush_paragraph()
            quote: list[str] = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quote.append(lines[index].strip()[1:].strip())
                index += 1
            output.append("<blockquote>" + _inline_markdown(" ".join(quote)) + "</blockquote>")
            continue

        if re.match(r"^[-*+]\s+", stripped):
            flush_paragraph()
            items: list[str] = []
            while index < len(lines) and re.match(r"^[-*+]\s+", lines[index].strip()):
                items.append(re.sub(r"^[-*+]\s+", "", lines[index].strip()))
                index += 1
            output.append(
                "<ul>" + "".join(f"<li>{_inline_markdown(item)}</li>" for item in items) + "</ul>"
            )
            continue

        if re.match(r"^\d+[.)]\s+", stripped):
            flush_paragraph()
            items = []
            while index < len(lines) and re.match(r"^\d+[.)]\s+", lines[index].strip()):
                items.append(re.sub(r"^\d+[.)]\s+", "", lines[index].strip()))
                index += 1
            output.append(
                "<ol>" + "".join(f"<li>{_inline_markdown(item)}</li>" for item in items) + "</ol>"
            )
            continue

        if (
            "|" in stripped
            and index + 1 < len(lines)
            and re.match(r"^\s*\|?\s*:?-{2,}", lines[index + 1].strip())
        ):
            flush_paragraph()
            header_cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            index += 2
            rows: list[list[str]] = []
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                rows.append([cell.strip() for cell in lines[index].strip().strip("|").split("|")])
                index += 1
            table = ["<table><thead><tr>"]
            table.extend(f"<th>{_inline_markdown(cell)}</th>" for cell in header_cells)
            table.append("</tr></thead><tbody>")
            for row in rows:
                table.append("<tr>" + "".join(f"<td>{_inline_markdown(cell)}</td>" for cell in row) + "</tr>")
            table.append("</tbody></table>")
            output.append("".join(table))
            continue

        paragraph.append(_inline_markdown(stripped))
        index += 1

    flush_paragraph()
    return "\n".join(output)


def _text_to_pdf(source: Path, target: Path) -> None:
    suffix = source.suffix.lower()
    raw = _read_text(source)
    title = source.stem
    if suffix in {".html", ".htm"}:
        body = raw
        archive = source.parent
    elif suffix in {".md", ".markdown"}:
        body = _markdown_to_html(raw)
        archive = source.parent
    elif suffix == ".csv":
        body = _csv_to_html(raw)
        archive = None
    else:
        body = "<p>" + html.escape(raw, quote=False).replace("\n", "<br>") + "</p>"
        archive = None
    _write_story(body, target, archive=archive, title=title)


def _csv_to_html(raw: str) -> str:
    rows = list(csv.reader(raw.splitlines()))
    if not rows:
        return "<p>This spreadsheet is empty.</p>"
    header = rows[0]
    cells = "".join(f"<th>{html.escape(cell)}</th>" for cell in header)
    body: list[str] = [f"<table><thead><tr>{cells}</tr></thead><tbody>"]
    for row in rows[1:]:
        body.append("<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in row) + "</tr>")
    body.append("</tbody></table>")
    return "".join(body)


# --------------------------------------------------------------------------- #
# LibreOffice
# --------------------------------------------------------------------------- #
def find_soffice() -> str | None:
    override = os.environ.get("SOFFICE_PATH")
    if override and Path(override).exists():
        return override
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    candidates = []
    if os.name == "nt":
        candidates = [
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        ]
    elif sys.platform == "darwin":
        candidates = ["/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def _office_with_libreoffice(source: Path, target: Path) -> bool:
    soffice = find_soffice()
    if not soffice:
        return False
    with tempfile.TemporaryDirectory(prefix="pdftools-office-") as temporary:
        command = [
            soffice,
            "--headless",
            "--norestore",
            "--convert-to",
            "pdf",
            "--outdir",
            temporary,
            str(source),
        ]
        try:
            subprocess.run(
                command,
                check=False,
                timeout=180,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except Exception:
            return False
        produced = sorted(Path(temporary).glob("*.pdf"))
        if not produced:
            return False
        try:
            preferred = Path(temporary) / (source.stem + ".pdf")
            chosen = preferred if preferred.exists() else produced[0]
            shutil.move(str(chosen), str(target))
        except OSError:
            return False
    return target.exists() and target.stat().st_size > 0


# --------------------------------------------------------------------------- #
# Word (native fallback)
# --------------------------------------------------------------------------- #
def _rgb_hex(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if re.fullmatch(r"[0-9A-Fa-f]{6}", text):
        return f"#{text}"
    return None


_DOCX_NS = {
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _docx_to_pdf(source: Path, target: Path) -> None:
    try:
        import docx
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except Exception as exc:
        raise PdfToolsError(f"Word support is unavailable: {exc}") from exc

    try:
        document = docx.Document(str(source))
    except Exception as exc:
        raise PdfToolsError(f"{source.name} could not be read as a Word file: {exc}") from exc

    from docx.enum.text import WD_ALIGN_PARAGRAPH

    alignment_map = {
        WD_ALIGN_PARAGRAPH.CENTER: "center",
        WD_ALIGN_PARAGRAPH.RIGHT: "right",
        WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
        WD_ALIGN_PARAGRAPH.DISTRIBUTE: "justify",
    }

    with tempfile.TemporaryDirectory(prefix="pdftools-docx-") as temporary:
        archive = Path(temporary)
        image_counter = [0]
        parts: list[str] = []

        def save_image(blob: bytes, width_pt: float) -> str | None:
            try:
                with Image.open(__import__("io").BytesIO(blob)) as image:
                    image = image.convert("RGBA" if image.mode in {"RGBA", "LA", "P", "PA"} else "RGB")
                    image_counter[0] += 1
                    name = f"word-image-{image_counter[0]}.png"
                    image.save(archive / name, format="PNG")
                    width = max(30.0, min(width_pt or 300.0, 460.0))
                    return f'<p><img src="{name}" style="width:{width:.1f}pt"></p>'
            except Exception:
                return None
            return None

        def paragraph_html(paragraph: object) -> str:
            style = ((paragraph.style.name if paragraph.style else "") or "").lower()
            align = alignment_map.get(paragraph.alignment, "")
            if style == "title":
                tag, extra = "h1", ""
            elif style == "subtitle":
                tag, extra = "p", " style=\"color:#555555;font-size:13pt\""
            elif style.startswith("heading "):
                level = style.split()[-1]
                tag = f"h{min(int(level), 6)}" if level.isdigit() else "h3"
                extra = ""
            else:
                tag, extra = "p", ""

            align_style = f"text-align:{align};" if align else ""
            if align_style or extra:
                if tag == "p":
                    extra = f' style="{align_style}{extra.replace(" style=", "").strip(chr(34))}"'
            runs: list[str] = []
            for run in paragraph.runs:
                text = html.escape(run.text, quote=False).replace("\n", "<br>")
                if not text:
                    continue
                if run.bold:
                    text = f"<b>{text}</b>"
                if run.italic:
                    text = f"<i>{text}</i>"
                if run.underline:
                    text = f"<u>{text}</u>"
                styles: list[str] = []
                try:
                    if run.font.size and run.font.size.pt:
                        styles.append(f"font-size:{max(6, run.font.size.pt):.1f}pt")
                except Exception:
                    pass
                colour = _rgb_hex(getattr(getattr(run.font, "color", None), "rgb", None))
                if colour:
                    styles.append(f"color:{colour}")
                if styles:
                    text = f'<span style="{";".join(styles)}">{text}</span>'
                runs.append(text)
            content = "".join(runs) or html.escape(paragraph.text or "", quote=False)
            if not content.strip():
                return ""
            if style in {"list bullet", "list number"}:
                list_tag = "ul" if "bullet" in style else "ol"
                return f"<{list_tag}><li>{content}</li></{list_tag}>"
            return f"<{tag}{extra}>{content}</{tag}>"

        def table_html(table: object) -> str:
            rows_html: list[str] = ["<table><tbody>"]
            for row in table.rows:
                cells = "".join(
                    "<td>" + "<br>".join(
                        html.escape(paragraph.text or "", quote=False)
                        for paragraph in cell.paragraphs
                    ) + "</td>"
                    for cell in row.cells
                )
                rows_html.append(f"<tr>{cells}</tr>")
            rows_html.append("</tbody></table>")
            return "".join(rows_html)

        def text_box_parts(element: object) -> list[str]:
            """Extract paragraphs and tables inside Word text boxes."""

            found: list[str] = []
            try:
                for node in element.iter():
                    if not node.tag.endswith("}txbxContent"):
                        continue
                    for child in node.iterchildren():
                        tag = child.tag.split("}")[-1]
                        if tag == "p":
                            found.append(paragraph_html(Paragraph(child, document)))
                        elif tag == "tbl":
                            found.append(table_html(Table(child, document)))
            except Exception:
                return found
            return found

        def container_parts(container: object) -> list[str]:
            found: list[str] = []
            try:
                for paragraph in container.paragraphs:
                    found.append(paragraph_html(paragraph))
                for table in container.tables:
                    found.append(table_html(table))
                found.extend(text_box_parts(container._element))
            except Exception:
                pass
            return found

        def images_html(paragraph: object) -> list[str]:
            found: list[str] = []
            try:
                elements = [el for el in paragraph._p.iter() if el.tag.endswith("}drawing")]
            except Exception:
                return found
            for drawing in elements:
                try:
                    extent = next(
                        (el for el in drawing.iter() if el.tag.endswith("}extent")), None
                    )
                    width_pt = float(extent.get("cx", "0")) / EMU_PER_POINT if extent is not None else 300.0
                    blips = [el for el in drawing.iter() if el.tag.endswith("}blip")]
                    for blip in blips:
                        rel_id = blip.get(f"{{{_DOCX_NS['r']}}}embed")
                        if not rel_id:
                            continue
                        part = document.part.related_parts.get(rel_id)
                        if part is None:
                            continue
                        rendered = save_image(part.blob, width_pt)
                        if rendered:
                            found.append(rendered)
                except Exception:
                    continue
            return found

        header_parts: list[str] = []
        footer_parts: list[str] = []
        seen_parts: set[str] = set()
        try:
            for section in document.sections:
                for container, destination in (
                    (section.header, header_parts),
                    (section.footer, footer_parts),
                ):
                    try:
                        key = str(container.part.partname)
                    except Exception:
                        key = str(id(container._element))
                    if key in seen_parts:
                        continue
                    seen_parts.add(key)
                    destination.extend(container_parts(container))
        except Exception:
            # Headers and footers are optional and vary by producer.
            pass

        try:
            body = document.element.body
            for child in body.iterchildren():
                tag = child.tag.split("}")[-1]
                if tag == "p":
                    paragraph = Paragraph(child, document)
                    parts.append(paragraph_html(paragraph))
                    parts.extend(images_html(paragraph))
                elif tag == "tbl":
                    parts.append(table_html(Table(child, document)))

            # Word stores text boxes outside the normal paragraph text. Include
            # their visible text so it is searchable and selectable after the
            # native fallback conversion. Header/footer text boxes use the same
            # helper through container_parts().
            parts.extend(text_box_parts(body))
        except Exception as exc:
            raise PdfToolsError(f"The Word document could not be laid out: {exc}") from exc

        parts = header_parts + parts + footer_parts

        def note_texts(part_name: str) -> list[str]:
            """Read visible text from a footnote/endnote package part.

            python-docx exposes these parts as generic OPC parts, so parse
            their XML blob instead of expecting an ``.element`` property.
            """

            found: list[str] = []
            try:
                for part in document.part.package.parts:
                    if not str(part.partname).endswith(part_name):
                        continue
                    root = ET.fromstring(part.blob)
                    for node in root.iter():
                        if node.tag.rsplit("}", 1)[-1] not in {"footnote", "endnote"}:
                            continue
                        kind = next(
                            (value for key, value in node.attrib.items() if key.endswith("}type")),
                            "",
                        )
                        if kind in {"separator", "continuationSeparator", "continuationNotice"}:
                            continue
                        text = " ".join(
                            item.text
                            for item in node.iter()
                            if item.tag.endswith("}t") and item.text
                        )
                        if text.strip():
                            found.append(html.escape(text, quote=False))
            except Exception:
                return []
            return found

        for part_name, heading in (("footnotes.xml", "Footnotes"), ("endnotes.xml", "Endnotes")):
            notes = note_texts(part_name)
            if notes:
                parts.append(
                    f"<h3>{heading}</h3>" + "".join(f"<p>{note}</p>" for note in notes)
                )

        if not any(part.strip() for part in parts):
            parts = ["<p>This document has no page content.</p>"]

        properties = document.core_properties
        title = (properties.title or source.stem).strip()
        _write_story(
            "".join(parts),
            target,
            archive=archive,
            title=title,
        )


# --------------------------------------------------------------------------- #
# PowerPoint (native fallback)
# --------------------------------------------------------------------------- #
def _pptx_to_pdf(source: Path, target: Path) -> None:
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except Exception as exc:
        raise PdfToolsError(f"PowerPoint support is unavailable: {exc}") from exc

    try:
        presentation = Presentation(str(source))
    except Exception as exc:
        raise PdfToolsError(f"{source.name} could not be read as a PowerPoint file: {exc}") from exc

    width = max(200.0, presentation.slide_width / EMU_PER_POINT)
    height = max(200.0, presentation.slide_height / EMU_PER_POINT)
    doc = pymupdf.open()
    try:
        for slide in presentation.slides:
            page = doc.new_page(width=width, height=height)
            try:
                background = slide.background.fill
                if background.type == 1:  # solid
                    rgb = background.fore_color.rgb
                    colour = tuple(int(str(rgb)[i : i + 2], 16) / 255 for i in (0, 2, 4))
                    page.draw_rect(page.rect, color=None, fill=colour)
            except Exception:
                pass

            for shape in slide.shapes:
                try:
                    left = float(shape.left or 0) / EMU_PER_POINT
                    top = float(shape.top or 0) / EMU_PER_POINT
                    box_width = float(shape.width or 0) / EMU_PER_POINT
                    box_height = float(shape.height or 0) / EMU_PER_POINT
                except Exception:
                    continue
                if box_width <= 1 or box_height <= 1:
                    continue
                rect = pymupdf.Rect(left, top, left + box_width, top + box_height)

                try:
                    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                        blob = shape.image.blob
                        page.insert_image(rect, stream=blob, keep_proportion=True, overlay=True)
                        continue
                except Exception:
                    pass

                try:
                    if shape.has_table:
                        table_lines: list[str] = []
                        for row in shape.table.rows:
                            table_lines.append(
                                " | ".join(cell.text.replace("\n", " ") for cell in row.cells)
                            )
                        if table_lines:
                            page.insert_textbox(
                                rect,
                                "\n".join(table_lines),
                                fontsize=9,
                                fontname="helv",
                                color=(0.1, 0.1, 0.1),
                            )
                        continue
                except Exception:
                    pass

                try:
                    if not shape.has_text_frame:
                        continue
                    text_frame = shape.text_frame
                    fragments: list[str] = []
                    for paragraph in text_frame.paragraphs:
                        runs = [run for run in paragraph.runs if run.text]
                        if not runs:
                            continue
                        first = runs[0]
                        size = 16.0
                        try:
                            if first.font.size and first.font.size.pt:
                                size = float(first.font.size.pt)
                        except Exception:
                            pass
                        colour = _rgb_hex(getattr(getattr(first.font, "color", None), "rgb", None))
                        align = "left"
                        try:
                            align = str(paragraph.alignment.name).lower() if paragraph.alignment else "left"
                        except Exception:
                            align = "left"
                        if align not in {"center", "right", "justify"}:
                            align = "left"
                        run_html: list[str] = []
                        for run in runs:
                            value = html.escape(run.text, quote=False).replace("\n", "<br>")
                            if run.font.bold:
                                value = f"<b>{value}</b>"
                            if run.font.italic:
                                value = f"<i>{value}</i>"
                            run_html.append(value)
                        fragments.append(
                            f'<p style="font-size:{max(6, size):.1f}pt;text-align:{align};'
                            f'margin:0 0 4pt 0;color:{colour or "#1b1b1b"}">'
                            + "".join(run_html)
                            + "</p>"
                        )
                    if fragments:
                        page.insert_htmlbox(
                            rect + (-2, -2, 2, 2),
                            "".join(fragments),
                            css="@page{margin:0;}",
                            scale_low=0,
                        )
                except Exception:
                    continue
        if doc.page_count == 0:
            doc.new_page(width=width, height=height)
        _save_doc(doc, target, source.stem)
    finally:
        doc.close()


# --------------------------------------------------------------------------- #
# Excel (native fallback)
# --------------------------------------------------------------------------- #
def _xlsx_to_pdf(source: Path, target: Path) -> None:
    try:
        import openpyxl
    except Exception as exc:
        raise PdfToolsError(f"Excel support is unavailable: {exc}") from exc

    try:
        workbook = openpyxl.load_workbook(str(source), read_only=True, data_only=True)
    except Exception as exc:
        raise PdfToolsError(f"{source.name} could not be read as a workbook: {exc}") from exc

    sheet_documents: list[Path] = []
    try:
        with tempfile.TemporaryDirectory(prefix="pdftools-xlsx-") as temporary:
            for order, sheet in enumerate(workbook.worksheets):
                rows: list[list[str]] = []
                for row in sheet.iter_rows(max_row=5000, max_col=60):
                    values: list[str] = []
                    for cell in row:
                        value = cell.value
                        if value is None:
                            values.append("")
                        elif isinstance(value, datetime):
                            values.append(value.strftime("%Y-%m-%d %H:%M"))
                        elif isinstance(value, date):
                            values.append(value.strftime("%Y-%m-%d"))
                        elif isinstance(value, float):
                            values.append(f"{value:.12g}")
                        else:
                            values.append(str(value))
                    while values and not values[-1]:
                        values.pop()
                    if any(values):
                        rows.append(values)
                columns = max((len(row) for row in rows), default=0)
                landscape = columns > 7
                page_size = DEFAULT_LANDSCAPE_PAGE if landscape else DEFAULT_DOC_PAGE
                html_rows: list[str] = [f"<h1>{html.escape(sheet.title)}</h1>"]
                if rows:
                    header = rows[0]
                    html_rows.append("<table><thead><tr>")
                    html_rows.extend(f"<th>{html.escape(cell)}</th>" for cell in header)
                    html_rows.append("</tr></thead><tbody>")
                    for row in rows[1:]:
                        html_rows.append(
                            "<tr>"
                            + "".join(f"<td>{html.escape(cell)}</td>" for cell in row)
                            + "</tr>"
                        )
                    html_rows.append("</tbody></table>")
                else:
                    html_rows.append("<p>This sheet is empty.</p>")
                part = Path(temporary) / f"sheet-{order}.pdf"
                _write_story("".join(html_rows), part, page_size=page_size, title=sheet.title)
                sheet_documents.append(part)

            output = pymupdf.open()
            try:
                for part in sheet_documents:
                    sheet_pdf = pymupdf.open(str(part))
                    output.insert_pdf(sheet_pdf)
                    sheet_pdf.close()
                _save_doc(output, target, source.stem)
            finally:
                output.close()
    finally:
        workbook.close()


__all__ = [
    "IMAGE_SUFFIXES",
    "OFFICE_NATIVE_SUFFIXES",
    "OPENABLE_SUFFIXES",
    "SUPPORTED_SUFFIXES",
    "can_open_document",
    "convert_to_pdf",
    "convert_to_pdf_bytes",
    "find_soffice",
    "is_openable_document",
    "is_supported",
]
