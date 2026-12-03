"""Qt bridge between the QML interface and the PDF engine."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QObject,
    QRect,
    QSettings,
    Qt,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QGuiApplication,
    QImage,
    QPageLayout,
    QPainter,
)
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo

from pdftools import __build_sha__, __version__, updater
from pdftools.printing import resolve_page_range
from pdftools.core.combine import (
    CombineItem,
    build_merged_pdf,
    export_page_image,
    export_pages_as_images,
    export_text,
    split_every,
    split_ranges,
    split_selected,
)
from pdftools.core.compress import compress_pdf
from pdftools.core.convert import (
    IMAGE_SUFFIXES,
    OFFICE_NATIVE_SUFFIXES,
    OFFICE_SOFFICE_SUFFIXES,
    SUPPORTED_SUFFIXES,
    TEXT_SUFFIXES,
    can_open_document,
    convert_to_pdf_bytes,
    find_soffice,
    is_openable_document,
    is_supported,
)
from pdftools.core.document import PAGE_PRESETS, PageInfo, PdfDocument
from pdftools.core.errors import InvalidPassword, PasswordRequired, PdfToolsError
from pdftools.core.forms import list_form_fields, set_form_value
from pdftools.core.geometry import Box
from pdftools.core.markup import (
    add_image,
    add_ink,
    add_note,
    add_shape,
    add_signature_image,
    add_signature_ink,
    add_text,
    add_text_markup,
    add_text_markup_lines,
    delete_annotation,
    erase_ink,
    ink_hits,
    list_annotations,
    render_signature_image,
)
from pdftools.core.redaction import apply_redactions, count_marked_redactions, mark_redaction
from pdftools.core.security import ProtectOptions, save_protected, save_unprotected
from pdftools.core.session import EditSession
from pdftools.core.text import TextSelection, Word, page_words, select_text

_KIND_LABELS = {
    ".pdf": "PDF",
    ".docx": "Word",
    ".doc": "Word",
    ".pptx": "PowerPoint",
    ".ppt": "PowerPoint",
    ".xlsx": "Excel",
    ".xlsm": "Excel",
    ".xls": "Excel",
    ".png": "Image",
    ".jpg": "Image",
    ".jpeg": "Image",
    ".webp": "Image",
    ".gif": "Image",
    ".bmp": "Image",
    ".tif": "Image",
    ".tiff": "Image",
    ".svg": "Image",
    ".md": "Markdown",
    ".markdown": "Markdown",
    ".txt": "Text",
    ".html": "HTML",
    ".htm": "HTML",
    ".csv": "CSV",
    ".odt": "Writer",
    ".rtf": "Rich text",
    ".odp": "Slides",
    ".ods": "Sheet",
}


def _human_size(size: int) -> str:
    if size <= 0:
        return "Not saved"
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return "Not saved"


def _rgb(value: str, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    if not value:
        return fallback
    colour = QColor(value)
    if not colour.isValid():
        return fallback
    return colour.redF(), colour.greenF(), colour.blueF()


class EditorBridge(QObject):
    """Stateful facade used directly by QML."""

    stateChanged = Signal()
    pagesChanged = Signal()
    documentChanged = Signal()
    darkModeChanged = Signal()
    textSelectionChanged = Signal()
    pageChanged = Signal()
    zoomChanged = Signal()
    searchChanged = Signal()
    combineChanged = Signal()
    recentChanged = Signal()
    busyChanged = Signal()
    passwordRequired = Signal(str)
    errorOccurred = Signal(str, str)
    notify = Signal(str, str, str)
    documentSaved = Signal(str)
    fileProduced = Signal(str)
    updateChanged = Signal()

    def __init__(self, *, persist_settings: bool = True, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.session = EditSession()
        self._lock = threading.RLock()
        self._current_page = 0
        self._zoom = 1.0
        self._annotations: list[dict[str, object]] = []
        self._forms: list[dict[str, object]] = []
        self._redactions = 0
        self._search: list[dict[str, object]] = []
        self._combine: list[dict[str, object]] = []
        self._pending_open: str | None = None
        self._busy = False
        self._settings = QSettings("PDFTools", "PDF Tools") if persist_settings else None
        self._recent: list[str] = []
        self._update_lock = threading.RLock()
        self._update_state = "idle"
        self._update_message = ""
        self._update_progress = 0.0
        self._update_info: updater.UpdateInfo | None = None
        self._update_path: Path | None = None
        self._update_cancel = threading.Event()
        self._update_thread: threading.Thread | None = None
        # The original Word/text file when the open document was converted into
        # an in-memory PDF. Saving must create a PDF, never overwrite the source.
        self._converted_source: Path | None = None
        self._dark = self._load_dark_mode()
        self._text_selection: TextSelection | None = None
        self._selection_page = -1
        self._word_cache: dict[int, tuple[int, list[Word]]] = {}
        self._load_recent()

    # ------------------------------------------------------------------ utils
    def _error(self, title: str, exc: object) -> None:
        self.errorOccurred.emit(title, str(exc))

    def _info(self, title: str, message: str, kind: str = "info") -> None:
        self.notify.emit(title, message, kind)

    @staticmethod
    def _path(value: str) -> Path:
        text = value or ""
        if text.startswith("file:"):
            return Path(QUrl(text).toLocalFile())
        return Path(text)

    @Slot(str, result=str)
    def localPath(self, value: str) -> str:
        """Normalize a dropped URL or relative path for comparisons."""

        if not str(value or "").strip():
            return ""
        target = self._path(value)
        try:
            return str(target.expanduser().resolve())
        except Exception:
            return str(target)

    def _load_dark_mode(self) -> bool:
        """Restore the theme, following the operating system on first launch."""

        if not self._settings:
            return False
        try:
            if self._settings.contains("darkMode"):
                value = self._settings.value("darkMode", False)
                if isinstance(value, str):
                    return value.strip().lower() in {"1", "true", "yes", "on", "dark"}
                return bool(value)
            hints = QGuiApplication.styleHints()
            if hasattr(hints, "colorScheme"):
                return hints.colorScheme() == Qt.ColorScheme.Dark
        except Exception:
            pass
        return False

    def _clear_text_selection(self) -> None:
        if self._text_selection is None and self._selection_page < 0:
            return
        self._text_selection = None
        self._selection_page = -1
        self.textSelectionChanged.emit()

    def _page_words(self, page: int) -> list[Word]:
        """Extract words once per page and revision, then reuse the boxes."""

        doc = self.session.doc
        if doc is None:
            return []
        index = max(0, min(int(page), doc.page_count - 1))
        cached = self._word_cache.get(index)
        if cached is not None and cached[0] == self.session.revision:
            return cached[1]
        words = page_words(doc, index)
        self._word_cache[index] = (self.session.revision, words)
        return words

    def _load_recent(self) -> None:
        if not self._settings:
            return
        raw = self._settings.value("recentFiles", [])
        if isinstance(raw, str):
            raw = [raw]
        if isinstance(raw, (list, tuple)):
            for item in raw:
                if item and Path(str(item)).exists():
                    self._recent.append(str(item))

    def _remember(self, path: str | Path) -> None:
        value = str(path)
        self._recent = [value] + [item for item in self._recent if item != value]
        self._recent = self._recent[:8]
        if self._settings:
            self._settings.setValue("recentFiles", self._recent)
        self.recentChanged.emit()
        self.stateChanged.emit()

    def _forget(self, path: str) -> None:
        self._recent = [item for item in self._recent if item != path]
        if self._settings:
            self._settings.setValue("recentFiles", self._recent)
        self.recentChanged.emit()

    def _refresh(self) -> None:
        with self._lock:
            self._annotations = []
            self._forms = []
            self._redactions = 0
            if self.session.doc is not None:
                try:
                    self._annotations = [
                        item.to_dict() for item in list_annotations(self.session.doc)
                    ]
                    self._forms = [item.to_dict() for item in list_form_fields(self.session.doc)]
                    self._redactions = count_marked_redactions(self.session.doc)
                except Exception:
                    self._annotations = []
                    self._forms = []
                    self._redactions = 0

    def _clamp_page(self) -> None:
        if self.session.doc is None:
            self._current_page = 0
            return
        self._current_page = max(0, min(self._current_page, self.session.doc.page_count - 1))

    def _finish_open(self, path: str | Path, remember_path: str | Path | None = None) -> None:
        self._current_page = 0
        self._zoom = 1.0
        self._search = []
        self._clear_text_selection()
        self._word_cache.clear()
        self._refresh()
        self.pagesChanged.emit()
        self._remember(remember_path if remember_path is not None else path)
        self.documentChanged.emit()
        self.zoomChanged.emit()
        self.searchChanged.emit()
        self.stateChanged.emit()

    def _save_result(self, path: Path) -> None:
        self._remember(path)
        self.documentSaved.emit(str(path))
        self._info("Saved", f"{path.name} was saved.")
        self.stateChanged.emit()

    # -------------------------------------------------------------- properties
    @Property(bool, notify=stateChanged)
    def hasDocument(self) -> bool:
        return self.session.has_document

    @Property(str, notify=stateChanged)
    def docTitle(self) -> str:
        if self._converted_source is not None and self.session.has_document:
            return self._converted_source.stem
        doc = self.session.doc
        if doc is None:
            return "PDF Tools"
        if doc.path:
            return doc.path.stem
        return "Untitled document"

    @Property(bool, notify=stateChanged)
    def isConvertedDocument(self) -> bool:
        """True while a Word/text source is open as an in-memory PDF."""

        return self._converted_source is not None and self.session.has_document

    @Property(str, notify=stateChanged)
    def docPath(self) -> str:
        doc = self.session.doc
        return str(doc.path) if doc and doc.path else ""

    @Property(str, notify=stateChanged)
    def docSubtitle(self) -> str:
        if not self.session.has_document:
            return "PDF editor"
        if self.session.dirty:
            return "Unsaved changes"
        doc = self.session.doc
        if doc and doc.path:
            return str(doc.path.parent)
        return "Not saved yet"

    @Property(int, notify=stateChanged)
    def pageCount(self) -> int:
        return self.session.page_count

    @Property(int, notify=stateChanged)
    def currentPage(self) -> int:
        return self._current_page

    @Property(float, notify=stateChanged)
    def pageWidth(self) -> float:
        if self.session.doc is None:
            return 0.0
        return self.session.doc.page_info(self._current_page).width

    @Property(float, notify=stateChanged)
    def pageHeight(self) -> float:
        if self.session.doc is None:
            return 0.0
        return self.session.doc.page_info(self._current_page).height

    @Property(str, notify=stateChanged)
    def pageSizeLabel(self) -> str:
        if self.session.doc is None:
            return ""
        info = self.session.doc.page_info(self._current_page)
        return f"{info.size_name} · {round(info.width)} × {round(info.height)} pt"

    @Property(str, notify=stateChanged)
    def pageOrientation(self) -> str:
        if self.session.doc is None:
            return ""
        return self.session.doc.page_info(self._current_page).orientation

    @Property("QVariantList", notify=pagesChanged)
    def pageItems(self) -> list[dict[str, object]]:
        doc = self.session.doc
        if doc is None:
            return []
        pages: list[dict[str, object]] = []
        for index, info in enumerate(doc.page_infos()):
            pages.append(
                {
                    "index": index,
                    "number": info.number,
                    "width": info.width,
                    "height": info.height,
                    "rotation": info.rotation,
                    "size": info.size_name,
                }
            )
        return pages

    @Property("QVariantList", notify=stateChanged)
    def pageAnnotations(self) -> list[dict[str, object]]:
        return [item for item in self._annotations if item.get("page") == self._current_page]

    @Property("QVariantList", notify=stateChanged)
    def redactionMarks(self) -> list[dict[str, object]]:
        return [
            item
            for item in self._annotations
            if item.get("page") == self._current_page and item.get("kind") == "Redact"
        ]

    @Property(int, notify=stateChanged)
    def redactionCount(self) -> int:
        return self._redactions

    @Property("QVariantList", notify=stateChanged)
    def formFields(self) -> list[dict[str, object]]:
        return self._forms

    @Property("QVariantList", notify=searchChanged)
    def searchResults(self) -> list[dict[str, object]]:
        return self._search

    @Property("QVariantList", notify=textSelectionChanged)
    def textSelectionRects(self) -> list[dict[str, float]]:
        if self._text_selection is None or self._selection_page != self._current_page:
            return []
        return [box.to_dict() for box in self._text_selection.boxes]

    @Property(str, notify=textSelectionChanged)
    def selectedText(self) -> str:
        if self._text_selection is None:
            return ""
        return self._text_selection.text

    @Property(bool, notify=textSelectionChanged)
    def hasTextSelection(self) -> bool:
        return self._text_selection is not None and bool(self._text_selection.boxes)

    @Property(float, notify=zoomChanged)
    def zoom(self) -> float:
        return self._zoom

    @zoom.setter
    def zoom(self, value: float) -> None:
        self.setZoom(value)

    @Property(int, notify=stateChanged)
    def revision(self) -> int:
        return self.session.revision

    @Property(bool, notify=stateChanged)
    def canUndo(self) -> bool:
        return self.session.can_undo

    @Property(bool, notify=stateChanged)
    def canRedo(self) -> bool:
        return self.session.can_redo

    @Property(bool, notify=stateChanged)
    def dirty(self) -> bool:
        return self.session.dirty

    @Property(bool, notify=stateChanged)
    def encrypted(self) -> bool:
        doc = self.session.doc
        return bool(doc.encrypted) if doc else False

    @Property(str, notify=stateChanged)
    def fileSizeLabel(self) -> str:
        doc = self.session.doc
        return _human_size(doc.file_size) if doc else ""

    @Property(str, notify=stateChanged)
    def metaTitle(self) -> str:
        return self.session.doc.metadata().get("title", "") if self.session.doc else ""

    @Property(str, notify=stateChanged)
    def metaAuthor(self) -> str:
        return self.session.doc.metadata().get("author", "") if self.session.doc else ""

    @Property(str, notify=stateChanged)
    def metaSubject(self) -> str:
        return self.session.doc.metadata().get("subject", "") if self.session.doc else ""

    @Property(str, notify=stateChanged)
    def metaKeywords(self) -> str:
        return self.session.doc.metadata().get("keywords", "") if self.session.doc else ""

    @Property("QVariantList", notify=recentChanged)
    def recentFiles(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        for value in self._recent:
            path = Path(value)
            items.append(
                {
                    "path": value,
                    "name": path.name,
                    "stem": path.stem,
                    "folder": str(path.parent),
                    "size": _human_size(path.stat().st_size) if path.exists() else "",
                }
            )
        return items

    @Property("QVariantList", notify=combineChanged)
    def combineItems(self) -> list[dict[str, object]]:
        return self._combine

    @Property(int, notify=combineChanged)
    def combineCount(self) -> int:
        return len(self._combine)

    @Property(str, notify=stateChanged)
    def lastFolder(self) -> str:
        if self._converted_source is not None:
            return str(self._converted_source.parent)
        doc = self.session.doc
        if doc and doc.path:
            return str(doc.path.parent)
        if self._recent:
            return str(Path(self._recent[0]).parent)
        return str(Path.home())

    @Property(bool, notify=busyChanged)
    def busy(self) -> bool:
        return self._busy

    @busy.setter
    def busy(self, value: bool) -> None:
        value = bool(value)
        if value != self._busy:
            self._busy = value
            self.busyChanged.emit()

    @Property(bool, notify=darkModeChanged)
    def darkMode(self) -> bool:
        return self._dark

    @Slot(bool)
    def setDarkMode(self, value: bool) -> None:
        value = bool(value)
        if value == self._dark:
            return
        self._dark = value
        if self._settings:
            self._settings.setValue("darkMode", value)
        self.darkModeChanged.emit()

    @Slot()
    def toggleDarkMode(self) -> None:
        self.setDarkMode(not self._dark)

    @Property(str, constant=True)
    def appVersion(self) -> str:
        return __version__

    # ----------------------------------------------------------------- updates
    @Property(str, notify=updateChanged)
    def updateState(self) -> str:
        """idle, checking, current, available, downloading, ready or error."""

        return self._update_state

    @Property(str, notify=updateChanged)
    def updateMessage(self) -> str:
        return self._update_message

    @Property(str, notify=updateChanged)
    def updateVersion(self) -> str:
        with self._update_lock:
            return self._update_info.version if self._update_info else ""

    @Property(str, notify=updateChanged)
    def updateNotes(self) -> str:
        with self._update_lock:
            return self._update_info.notes if self._update_info else ""

    @Property(str, notify=updateChanged)
    def updateSizeLabel(self) -> str:
        with self._update_lock:
            return self._update_info.size_label if self._update_info else ""

    @Property(float, notify=updateChanged)
    def updateProgress(self) -> float:
        return self._update_progress

    def _set_update_state(
        self,
        state: str,
        *,
        message: str | None = None,
        progress: float | None = None,
    ) -> None:
        with self._update_lock:
            self._update_state = state
            if message is not None:
                self._update_message = message
            if progress is not None:
                self._update_progress = max(0.0, min(1.0, float(progress)))
        self.updateChanged.emit()

    def _publish_update_progress(self, received: int, total: int) -> None:
        if total <= 0:
            return
        value = max(0.0, min(1.0, received / total))
        with self._update_lock:
            if value < 1.0 and abs(value - self._update_progress) < 0.01:
                return
            self._update_progress = value
        self.updateChanged.emit()

    def _check_update_worker(self) -> None:
        try:
            info = updater.fetch_latest()
            newer = updater.is_newer(
                info, __version__, updater.installed_mtime(), __build_sha__
            )
        except updater.UpdaterError as exc:
            self._set_update_state("error", message=str(exc), progress=0.0)
            return
        except Exception as exc:
            self._set_update_state(
                "error", message=f"Could not check for updates: {exc}", progress=0.0
            )
            return
        if not newer:
            self._set_update_state("current", message="", progress=0.0)
            return
        with self._update_lock:
            self._update_info = info
        self._set_update_state("available", message="", progress=0.0)

    def _download_update_worker(self, info: updater.UpdateInfo) -> None:
        try:
            path = updater.download(
                info,
                Path(tempfile.gettempdir()) / "PDFTools-update",
                progress=self._publish_update_progress,
                cancelled=self._update_cancel.is_set,
            )
        except updater.UpdateCancelled:
            self._set_update_state("available", message="", progress=0.0)
            return
        except updater.UpdaterError as exc:
            self._set_update_state("error", message=str(exc), progress=0.0)
            return
        except Exception as exc:
            self._set_update_state(
                "error", message=f"Could not download the update: {exc}", progress=0.0
            )
            return
        with self._update_lock:
            self._update_path = path
        self._set_update_state("ready", message="", progress=1.0)

    @Slot()
    def checkForUpdates(self) -> None:
        with self._update_lock:
            if self._update_thread is not None and self._update_thread.is_alive():
                return
            self._update_cancel.clear()
            self._update_info = None
            self._update_path = None
        self._set_update_state("checking", message="", progress=0.0)
        thread = threading.Thread(
            target=self._check_update_worker,
            name="pdftools-update-check",
            daemon=True,
        )
        with self._update_lock:
            self._update_thread = thread
        thread.start()

    @Slot()
    def downloadUpdate(self) -> None:
        with self._update_lock:
            info = self._update_info
            running = self._update_thread is not None and self._update_thread.is_alive()
            busy = running and self._update_state in {"checking", "downloading"}
        if busy:
            return
        if info is None:
            self._set_update_state(
                "error", message="Check for updates first.", progress=0.0
            )
            return
        with self._update_lock:
            self._update_cancel.clear()
            self._update_path = None
        self._set_update_state("downloading", message="", progress=0.0)
        thread = threading.Thread(
            target=self._download_update_worker,
            args=(info,),
            name="pdftools-update-download",
            daemon=True,
        )
        with self._update_lock:
            self._update_thread = thread
        thread.start()

    @Slot()
    def cancelUpdate(self) -> None:
        self._update_cancel.set()

    @Slot()
    def installUpdate(self) -> None:
        with self._update_lock:
            path = self._update_path
        if path is None:
            self._set_update_state(
                "error", message="Download the update before installing it.", progress=0.0
            )
            return
        if self.session.dirty:
            self._info(
                "Save your work first",
                "Save the open document before installing the update.",
                "info",
            )
            return
        try:
            updater.launch_installer(path)
        except updater.UpdaterError as exc:
            self._error("Could not start the update", exc)
            self._set_update_state("error", message=str(exc), progress=1.0)
            return
        self._info(
            "Installing update",
            "The installer is starting. PDF Tools will close now.",
            "success",
        )
        QTimer.singleShot(700, QGuiApplication.quit)

    @Slot()
    def openReleasesPage(self) -> None:
        QDesktopServices.openUrl(QUrl(updater.RELEASES_PAGE_URL))

    # ------------------------------------------------------------------ printing
    @Property("QVariantList", constant=True)
    def printers(self) -> list[str]:
        try:
            return [str(name) for name in QPrinterInfo.availablePrinterNames()]
        except Exception:
            return []

    @Slot(result=str)
    def defaultPrinterName(self) -> str:
        try:
            name = QPrinterInfo.defaultPrinterName()
            if name:
                return str(name)
            names = QPrinterInfo.availablePrinterNames()
            return str(names[0]) if names else ""
        except Exception:
            return ""

    @Slot(str, int, int, int, result=bool)
    def printDocument(
        self,
        printer_name: str,
        first_page: int,
        last_page: int,
        copies: int = 1,
    ) -> bool:
        """Print a page range at 300 DPI on an installed printer."""

        doc = self.session.doc
        if doc is None:
            self._info("Open a document first", "Open or create a PDF to print.", "info")
            return False
        try:
            first, last = resolve_page_range(doc.page_count, first_page, last_page)
        except ValueError as exc:
            self._error("Could not print", exc)
            return False

        name = str(printer_name or "").strip() or self.defaultPrinterName()
        if not name:
            self._info(
                "No printer found",
                "Add a printer in Windows, then try printing again.",
                "info",
            )
            return False

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPrinterName(name)
        printer.setDocName(self.docTitle)
        printer.setCopyCount(max(1, min(20, int(copies))))
        printer.setFullPage(True)
        printer.setResolution(300)
        first_info = doc.page_info(first - 1)
        printer.setPageOrientation(
            QPageLayout.Orientation.Landscape
            if first_info.width > first_info.height
            else QPageLayout.Orientation.Portrait
        )
        if not printer.isValid():
            self._error("Could not print", f"{name} is not available right now.")
            return False

        painter = QPainter()
        if not painter.begin(printer):
            self._error("Could not print", f"{name} did not accept the print job.")
            return False
        try:
            resolution = max(72, int(printer.resolution()))
            area = printer.pageLayout().paintRectPixels(resolution)
            for number in range(first, last + 1):
                if number != first:
                    printer.newPage()
                png = doc.render_png(
                    number - 1,
                    zoom=1.0,
                    scale=resolution / 72.0,
                    annots=True,
                )
                image = QImage.fromData(png)
                if image.isNull():
                    continue
                size = image.size().scaled(
                    area.size(), Qt.AspectRatioMode.KeepAspectRatio
                )
                target = QRect(
                    area.x() + (area.width() - size.width()) // 2,
                    area.y() + (area.height() - size.height()) // 2,
                    size.width(),
                    size.height(),
                )
                painter.drawImage(target, image)
        except Exception as exc:
            self._error("Could not print", exc)
            return False
        finally:
            if painter.isActive():
                painter.end()

        printed = last - first + 1
        self._info(
            "Sent to printer",
            f"{printed} page{'s' if printed != 1 else ''} sent to {name}.",
            "success",
        )
        return True

    def render_page_png(self, index: int, zoom: float, dpr: float) -> bytes:
        """Render a page for the QML image provider (called from render threads)."""

        with self._lock:
            if self.session.doc is None:
                return b""
            page = max(0, min(int(index), self.session.doc.page_count - 1))
            return self.session.doc.render_png(
                page,
                zoom=max(0.05, min(6.0, float(zoom))),
                scale=max(0.5, min(4.0, float(dpr))),
                annots=True,
            )

    # -------------------------------------------------------------------- open
    @Property("QVariantList", constant=True)
    def openNameFilters(self) -> list[str]:
        """File-dialog filters for formats this machine can open directly."""

        native = {".pdf"} | set(OFFICE_NATIVE_SUFFIXES) | set(TEXT_SUFFIXES)
        if find_soffice():
            native |= set(OFFICE_SOFFICE_SUFFIXES)
        patterns = " ".join(sorted(f"*{suffix}" for suffix in native))
        return [
            f"Documents ({patterns})",
            "PDF documents (*.pdf)",
            "All files (*)",
        ]

    @Slot(str, result=bool)
    def isOpenableDocument(self, path: str) -> bool:
        """Return whether this is a recognized text-bearing document type."""

        target = self._path(path)
        try:
            return target.is_file() and is_openable_document(target)
        except OSError:
            return False

    @Slot(str, result=bool)
    def canOpenDocument(self, path: str) -> bool:
        """Return whether Open can handle this path directly here."""

        target = self._path(path)
        try:
            return target.is_file() and can_open_document(target)
        except OSError:
            return False

    @Slot(str, result=bool)
    def openDocument(self, path: str) -> bool:
        target = self._path(path)
        if not target.exists():
            self._error("File not found", target.name)
            return False
        if not target.is_file():
            self._error("Could not open document", f"{target.name} is not a file.")
            return False

        if target.suffix.lower() != ".pdf":
            if not can_open_document(target):
                if is_openable_document(target):
                    self._info(
                        "LibreOffice required",
                        f"{target.name} is a legacy or OpenDocument file. Install "
                        "LibreOffice, then try opening it again.",
                        "info",
                    )
                else:
                    self._info(
                        "Unsupported document",
                        "Open PDFs, Word, Excel, PowerPoint, text, Markdown, HTML or CSV files. "
                        "Images can be added to Combine.",
                        "info",
                    )
                return False
            # Word, Office and text documents become an in-memory PDF with a
            # real text layer, so the existing Text tool can select and mark
            # their words. It is deliberately untitled: Save asks for a PDF path
            # instead of writing beside or over the original document.
            try:
                self.busy = True
                converted = convert_to_pdf_bytes(target)
            except Exception as exc:
                self._error("Could not open document", exc)
                return False
            finally:
                self.busy = False
            try:
                with self._lock:
                    self.session.open_bytes(converted)
            except Exception as exc:
                self._error("Could not open document", exc)
                return False
            self._converted_source = target
            self._pending_open = None
            self._finish_open(target, remember_path=target)
            self._info(
                "Opened as PDF",
                f"{target.name} was converted for editing. Drag over text to "
                "select it, then highlight or copy it. Save As keeps the PDF.",
                "success",
            )
            return True

        try:
            with self._lock:
                self.session.open(target)
        except PasswordRequired:
            self._pending_open = str(target)
            self.passwordRequired.emit(str(target))
            return False
        except InvalidPassword:
            self._pending_open = str(target)
            self.passwordRequired.emit(str(target))
            return False
        except Exception as exc:
            self._error("Could not open document", exc)
            return False
        self._converted_source = None
        self._pending_open = None
        self._finish_open(target)
        if self.session.doc and self.session.doc.repaired:
            self._info("Document recovered", "Minor repairs were applied while opening.", "info")
        return True

    @Slot(str, str, result=bool)
    def openDocumentWithPassword(self, path: str, password: str) -> bool:
        target = self._path(path)
        try:
            with self._lock:
                self.session.open(target, password)
        except InvalidPassword:
            self._error("Password not accepted", "Check the password and try again.")
            return False
        except Exception as exc:
            self._error("Could not open document", exc)
            return False
        self._converted_source = None
        self._pending_open = None
        self._finish_open(target)
        return True

    @Slot()
    def cancelPasswordPrompt(self) -> None:
        self._pending_open = None

    @Slot(str, int, result=bool)
    def newDocument(self, preset: str, pages: int) -> bool:
        width, height = PAGE_PRESETS.get(preset.lower(), PAGE_PRESETS["a4"])
        try:
            with self._lock:
                self.session.new_blank(width=width, height=height, pages=max(1, min(50, pages)))
        except Exception as exc:
            self._error("Could not create document", exc)
            return False
        self._current_page = 0
        self._zoom = 1.0
        self._search = []
        self._pending_open = None
        self._converted_source = None
        self._clear_text_selection()
        self._word_cache.clear()
        self._refresh()
        self.pagesChanged.emit()
        self.documentChanged.emit()
        self.zoomChanged.emit()
        self.searchChanged.emit()
        self.stateChanged.emit()
        return True

    @Slot()
    def closeDocument(self) -> None:
        with self._lock:
            self.session.close()
            self._converted_source = None
            self._current_page = 0
            self._search = []
            self._annotations = []
            self._forms = []
            self._redactions = 0
            self._clear_text_selection()
            self._word_cache.clear()
        self.pagesChanged.emit()
        self.searchChanged.emit()
        self.documentChanged.emit()
        self.stateChanged.emit()

    @Slot(str)
    def openRecent(self, path: str) -> None:
        target = self._path(path)
        if not target.exists():
            self._forget(str(target))
            self._info("File moved", "That recent file is no longer at this location.", "info")
            return
        self.openDocument(str(target))

    @Slot()
    def clearRecent(self) -> None:
        self._recent = []
        if self._settings:
            self._settings.setValue("recentFiles", [])
        self.recentChanged.emit()

    # ------------------------------------------------------------------- pages
    @Slot(int)
    def setCurrentPage(self, index: int) -> None:
        if self.session.doc is None:
            return
        index = max(0, min(int(index), self.session.doc.page_count - 1))
        if index == self._current_page:
            return
        self._current_page = index
        self._clear_text_selection()
        self.pageChanged.emit()
        self.stateChanged.emit()

    @Slot()
    def nextPage(self) -> None:
        self.setCurrentPage(self._current_page + 1)

    @Slot()
    def previousPage(self) -> None:
        self.setCurrentPage(self._current_page - 1)

    @Slot(float)
    def setZoom(self, value: float) -> None:
        value = max(0.2, min(5.0, float(value)))
        if abs(value - self._zoom) < 0.001:
            return
        self._zoom = value
        self.zoomChanged.emit()

    def _run_edit(
        self,
        action,
        success: tuple[str, str] | None = None,
        *,
        structure: bool = False,
    ) -> bool:
        if self.session.doc is None:
            self._info("Open a PDF first", "Open or create a document to start editing.", "info")
            return False
        # Thumbnails render on a separate thread. Serialize mutations with the
        # renderer so PyMuPDF is never reading a page while it is being changed.
        try:
            with self._lock:
                self.session.checkpoint()
                try:
                    action()
                except Exception:
                    self.session.discard_checkpoint()
                    raise
                self.session.touch()
                self._clamp_page()
                self._clean_word_cache()
                self._refresh()
        except Exception as exc:
            self._error("Could not apply change", exc)
            return False
        if structure:
            self.pagesChanged.emit()
        self.stateChanged.emit()
        if success:
            self._info(success[0], success[1], "success")
        return True

    @Slot(int, bool)
    def rotatePage(self, index: int, clockwise: bool = True) -> None:
        self._run_edit(
            lambda: self.session.require_document().rotate_page(index, clockwise),
            structure=True,
        )

    @Slot(int, result=bool)
    def deletePage(self, index: int) -> bool:
        def action() -> None:
            self.session.require_document().delete_page(index)

        if self._run_edit(action, structure=True):
            self._current_page = min(index, self.session.page_count - 1)
            self.pageChanged.emit()
            self.stateChanged.emit()
            return True
        return False

    @Slot(int, result=bool)
    def duplicatePage(self, index: int) -> bool:
        def action() -> None:
            self.session.require_document().duplicate_page(index)

        if self._run_edit(action, structure=True):
            self._current_page = min(index + 1, self.session.page_count - 1)
            self.pageChanged.emit()
            self.stateChanged.emit()
            return True
        return False

    @Slot(int, result=bool)
    def insertBlankPage(self, index: int) -> bool:
        def action() -> None:
            self.session.require_document().insert_blank_after(index)

        if self._run_edit(action, structure=True):
            self._current_page = min(index + 1, self.session.page_count - 1)
            self.pageChanged.emit()
            self.stateChanged.emit()
            return True
        return False

    @Slot(int, int, result=bool)
    def movePage(self, source: int, target: int) -> bool:
        if self.session.doc is None:
            return False
        target = max(0, min(int(target), self.session.page_count - 1))
        if source == target:
            return False
        def action() -> None:
            self.session.require_document().move_page(int(source), target)

        if self._run_edit(action, structure=True):
            self._current_page = target
            self.pageChanged.emit()
            self.stateChanged.emit()
            return True
        return False

    @Slot(str, str, result=bool)
    def extractPagesTo(self, ranges: str, path: str) -> bool:
        if self.session.doc is None:
            return False
        try:
            split_selected(self.session.doc, ranges, self._path(path))
        except Exception as exc:
            self._error("Could not extract pages", exc)
            return False
        self.fileProduced.emit(str(self._path(path)))
        self._info("Pages extracted", f"Saved to {self._path(path).name}.", "success")
        return True

    @Slot(str, str, result=bool)
    def splitRangesTo(self, ranges: str, folder: str) -> bool:
        if self.session.doc is None:
            return False
        try:
            files = split_ranges(
                self.session.doc,
                ranges,
                self._path(folder),
                self.docTitle,
            )
        except Exception as exc:
            self._error("Could not split document", exc)
            return False
        self._info("Split complete", f"{len(files)} PDFs were written.", "success")
        return True

    @Slot(int, str, result=bool)
    def splitEveryTo(self, every: int, folder: str) -> bool:
        if self.session.doc is None:
            return False
        try:
            files = split_every(
                self.session.doc,
                max(1, int(every)),
                self._path(folder),
                self.docTitle,
            )
        except Exception as exc:
            self._error("Could not split document", exc)
            return False
        self._info("Split complete", f"{len(files)} PDFs were written.", "success")
        return True

    # -------------------------------------------------------------------- save
    @Slot(result=bool)
    def saveDocument(self) -> bool:
        doc = self.session.doc
        if doc is None:
            return False
        if not doc.path:
            if self._converted_source is not None:
                self._info(
                    "Save as PDF",
                    "This document was converted for editing. Use Save As to "
                    "choose where to keep the PDF.",
                    "info",
                )
            return False
        try:
            with self._lock:
                path = self.session.save()
        except Exception as exc:
            self._error("Could not save", exc)
            return False
        self._save_result(path)
        return True

    @Slot(str, result=bool)
    def saveDocumentAs(self, path: str) -> bool:
        if self.session.doc is None:
            return False
        target = self._path(path)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        try:
            with self._lock:
                saved = self.session.save(target)
        except Exception as exc:
            self._error("Could not save", exc)
            return False
        # The converted source is now represented by a real PDF on disk.
        self._converted_source = None
        self._save_result(saved)
        return True

    @Slot()
    def undo(self) -> None:
        with self._lock:
            changed = self.session.undo()
            if changed:
                self._clamp_page()
                self._refresh()
        if changed:
            self._clear_text_selection()
            self.pagesChanged.emit()
            self._info("Undone", "The last change was undone.", "info")
            self.stateChanged.emit()
        else:
            self._info("Nothing to undo", "You are at the start of this session.", "info")

    @Slot()
    def redo(self) -> None:
        with self._lock:
            changed = self.session.redo()
            if changed:
                self._clamp_page()
                self._refresh()
        if changed:
            self._clear_text_selection()
            self.pagesChanged.emit()
            self._info("Redone", "The change was restored.", "info")
            self.stateChanged.emit()
        else:
            self._info("Nothing to redo", "There are no changes to reapply.", "info")

    # ------------------------------------------------------------- annotation
    @Slot(int, float, float, float, float, str, float, str, str, bool, str, result=bool)
    def addTextBox(
        self,
        page: int,
        x: float,
        y: float,
        width: float,
        height: float,
        text: str,
        font_size: float,
        color: str,
        align: str,
        bold: bool,
        fill: str,
    ) -> bool:
        try:
            fill_color = _rgb(fill, (0, 0, 0)) if fill else None
        except Exception:
            fill_color = None
        def action() -> None:
            add_text(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), float(height)),
                text,
                font_size=float(font_size),
                color=_rgb(color, (0.1, 0.1, 0.1)),
                fill=fill_color,
                align=align,
                bold=bool(bold),
            )

        return self._run_edit(action)

    @Slot(int, str, str, float, result=bool)
    def addInk(self, page: int, strokes_json: str, color: str, width: float) -> bool:
        try:
            raw = json.loads(strokes_json or "[]")
            strokes: list[list[tuple[float, float]]] = []
            for stroke in raw:
                points = [
                    (float(point[0]), float(point[1]))
                    for point in stroke
                    if isinstance(point, (list, tuple)) and len(point) >= 2
                ]
                if len(points) >= 2:
                    strokes.append(points)
            if not strokes:
                return False
        except Exception as exc:
            self._error("Could not read the stroke", exc)
            return False
        def action() -> None:
            add_ink(
                self.session.require_document(),
                int(page),
                strokes,
                color=_rgb(color, (0.06, 0.1, 0.2)),
                width=max(0.4, float(width)),
            )

        return self._run_edit(action)

    @Slot(int, float, float, float, float, str, str, result=bool)
    def addMarkup(
        self,
        page: int,
        x: float,
        y: float,
        width: float,
        height: float,
        kind: str,
        color: str,
    ) -> bool:
        if width < 3 or height < 3:
            return False
        def action() -> None:
            add_text_markup(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), float(height)),
                kind=kind,
                color=_rgb(color, (1.0, 0.85, 0.2)),
            )

        return self._run_edit(action)

    @Slot(int, str, float, float, float, str, str, float, float, float, float, float, result=bool)
    def addShape(
        self,
        page: int,
        kind: str,
        x: float,
        y: float,
        width: float,
        height: float,
        color: str,
        fill: str,
        stroke_width: float,
        from_x: float,
        from_y: float,
        to_x: float,
        to_y: float,
    ) -> bool:
        def action() -> None:
            add_shape(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), float(height)),
                kind=kind,
                color=_rgb(color, (0.0, 0.37, 0.72)),
                fill=_rgb(fill, (0, 0, 0)) if fill else None,
                width=float(stroke_width),
                line_from=(float(from_x), float(from_y)) if kind in {"line", "arrow"} else None,
                line_to=(float(to_x), float(to_y)) if kind in {"line", "arrow"} else None,
            )

        return self._run_edit(action)

    @Slot(int, float, float, str, result=bool)
    def addNote(self, page: int, x: float, y: float, text: str) -> bool:
        def action() -> None:
            add_note(self.session.require_document(), int(page), float(x), float(y), text)

        return self._run_edit(action)

    @Slot(int, str, float, float, float, result=bool)
    def addImageAt(self, page: int, path: str, x: float, y: float, width: float) -> bool:
        target = self._path(path)
        if not target.exists():
            self._error("Image not found", target.name)
            return False
        try:
            from PySide6.QtGui import QImage

            image = QImage(str(target))
            if image.isNull():
                raise PdfToolsError("That image could not be read.")
            height = max(24.0, float(width) * image.height() / max(1, image.width()))
        except Exception as exc:
            self._error("Could not read image", exc)
            return False

        def action() -> None:
            add_image(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), height),
                path=str(target),
            )

        return self._run_edit(action)

    @Slot(int, str, int, int, str, float, float, float, bool, result=bool)
    def placeInkSignature(
        self,
        page: int,
        strokes_json: str,
        pad_width: int,
        pad_height: int,
        color: str,
        x: float,
        y: float,
        width: float,
        flatten: bool,
    ) -> bool:
        try:
            raw = json.loads(strokes_json or "[]")
            strokes: list[list[tuple[float, float]]] = []
            for stroke in raw:
                points = [
                    (float(point[0]), float(point[1]))
                    for point in stroke
                    if isinstance(point, (list, tuple)) and len(point) >= 2
                ]
                if len(points) >= 2:
                    strokes.append(points)
            if not strokes:
                self._info("Draw your signature", "The signature pad is empty.", "info")
                return False
            all_points = [point for stroke in strokes for point in stroke]
            min_x = min(point[0] for point in all_points)
            max_x = max(point[0] for point in all_points)
            min_y = min(point[1] for point in all_points)
            max_y = max(point[1] for point in all_points)
            span_x = max(1.0, max_x - min_x)
            span_y = max(1.0, max_y - min_y)
            scale = float(width) / span_x
            target_height = span_y * scale
            placed: list[list[tuple[float, float]]] = [
                [
                    (
                        float(x) + (point[0] - min_x) * scale,
                        float(y) + (point[1] - min_y) * scale,
                    )
                    for point in stroke
                ]
                for stroke in strokes
            ]
        except Exception as exc:
            self._error("Could not place signature", exc)
            return False
        if target_height > 180:
            self._info("Signature is tall", "Try a wider placement for a better fit.", "info")
        def action() -> None:
            add_signature_ink(
                self.session.require_document(),
                int(page),
                placed,
                color=_rgb(color, (0.05, 0.09, 0.16)),
                width=max(1.0, float(width) / 90.0),
                flatten=bool(flatten),
            )

        return self._run_edit(action, ("Signed", "Your signature was added to the page."))

    @Slot(int, str, str, float, float, float, result=bool)
    def placeTypedSignature(
        self,
        page: int,
        text: str,
        color: str,
        x: float,
        y: float,
        width: float,
    ) -> bool:
        try:
            data, pixel_width, pixel_height = render_signature_image(
                text, color=_rgb(color, (0.05, 0.09, 0.16))
            )
        except Exception as exc:
            self._error("Could not create signature", exc)
            return False
        height = max(18.0, float(width) * pixel_height / max(1, pixel_width))
        def action() -> None:
            add_signature_image(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), height),
                data,
            )

        return self._run_edit(action, ("Signed", "Your typed signature was added."))

    @Slot(int, str, float, float, float, result=bool)
    def placeImageSignature(
        self,
        page: int,
        path: str,
        x: float,
        y: float,
        width: float,
    ) -> bool:
        target = self._path(path)
        if not target.exists():
            self._error("Signature image not found", target.name)
            return False
        try:
            from PySide6.QtGui import QImage

            image = QImage(str(target))
            if image.isNull():
                raise PdfToolsError("That signature image could not be read.")
            height = max(18.0, float(width) * image.height() / max(1, image.width()))
        except Exception as exc:
            self._error("Could not read signature image", exc)
            return False

        def action() -> None:
            add_signature_image(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), height),
                target.read_bytes(),
            )

        return self._run_edit(action, ("Signed", "Your signature image was added."))

    @Slot(int, float, float, float, float, result=bool)
    def markRedaction(self, page: int, x: float, y: float, width: float, height: float) -> bool:
        if width < 4 or height < 4:
            return False
        def action() -> None:
            mark_redaction(
                self.session.require_document(),
                int(page),
                Box(float(x), float(y), float(width), float(height)),
            )

        return self._run_edit(action)

    @Slot(result=int)
    def applyRedactions(self) -> int:
        if self.session.doc is None:
            return 0
        marked = self._redactions
        if not marked:
            self._info("No redactions", "Drag over content to mark it first.", "info")
            return 0
        def action() -> None:
            apply_redactions(self.session.require_document())

        if self._run_edit(action):
            self._info(
                "Redactions applied",
                f"{marked} area{'s' if marked != 1 else ''} permanently removed.",
                "success",
            )
            return marked
        return 0

    @Slot(int)
    def clearRedactions(self, page: int) -> None:
        if self.session.doc is None:
            return
        self.session.checkpoint()
        try:
            for item in [a for a in self._annotations if a.get("kind") == "Redact"]:
                if item.get("page") == page:
                    delete_annotation(
                        self.session.doc,
                        page,
                        int(item["xref"]),
                    )
        except Exception as exc:
            self.session.discard_checkpoint()
            self._error("Could not clear redactions", exc)
            return
        self.session.touch()
        self._refresh()
        self.stateChanged.emit()

    @Slot(int, int, result=bool)
    def removeAnnotation(self, page: int, xref: int) -> bool:
        def action() -> None:
            delete_annotation(self.session.require_document(), int(page), int(xref))

        if self._run_edit(action):
            self._info("Annotation removed", "The annotation was deleted.", "info")
            return True
        return False

    @Slot(int, int, int, result=bool)
    def fillFormField(self, page: int, xref: int, value: str) -> bool:
        def action() -> None:
            if not set_form_value(self.session.require_document(), int(page), int(xref), value):
                raise PdfToolsError("That field is no longer present.")

        return self._run_edit(action)

    @Slot(str, str, str)
    def showToast(self, title: str, message: str, kind: str = "info") -> None:
        self._info(title, message, kind)

    @Slot(str, str, str, str, result=bool)
    def setMetadata(self, title: str, author: str, subject: str, keywords: str) -> bool:
        def action() -> None:
            self.session.require_document().set_metadata(
                {
                    "title": title,
                    "author": author,
                    "subject": subject,
                    "keywords": keywords,
                }
            )

        return self._run_edit(action, ("Details updated", "Document information was saved."))

    def _clean_word_cache(self) -> None:
        """Drop extraction caches, keeping only the current page after an edit."""

        self._word_cache.clear()

    # ------------------------------------------------------------------ search
    @Slot(str, result=int)
    def search(self, query: str) -> int:
        if self.session.doc is None:
            return 0
        try:
            self._search = self.session.doc.search(query)
        except Exception as exc:
            self._error("Search failed", exc)
            self._search = []
        self.searchChanged.emit()
        return len(self._search)

    @Slot()
    def clearSearch(self) -> None:
        self._search = []
        self.searchChanged.emit()

    # -------------------------------------------------------------- text tools
    @Slot(int, float, float, float, float, result=int)
    def selectText(
        self,
        page: int,
        start_x: float,
        start_y: float,
        end_x: float,
        end_y: float,
    ) -> int:
        """Update the live cursor selection; returns the number of words."""

        if self.session.doc is None:
            return 0
        page = max(0, min(int(page), self.session.doc.page_count - 1))
        selection = select_text(
            self._page_words(page),
            float(start_x),
            float(start_y),
            float(end_x),
            float(end_y),
        )
        if selection.empty:
            self._text_selection = None
            self._selection_page = -1
        else:
            self._text_selection = selection
            self._selection_page = page
        self.textSelectionChanged.emit()
        return selection.word_count

    @Slot()
    def clearTextSelection(self) -> None:
        self._clear_text_selection()

    @Slot(result=bool)
    def copyTextSelection(self) -> bool:
        text = self.selectedText.strip()
        if not text:
            return False
        try:
            QGuiApplication.clipboard().setText(self.selectedText)
        except Exception as exc:
            self._error("Could not copy text", exc)
            return False
        count = len(text)
        self._info("Copied", f"{count} character{'s' if count != 1 else ''} copied.", "success")
        return True

    @Slot(str, str, result=bool)
    def highlightTextSelection(self, color: str, kind: str = "highlight") -> bool:
        """Mark the current cursor selection with whole-line annotations."""

        selection = self._text_selection
        if selection is None or not selection.boxes:
            self._info("Select text first", "Drag across text, then mark the selection.", "info")
            return False
        page = self._selection_page
        boxes = list(selection.boxes)

        def action() -> None:
            add_text_markup_lines(
                self.session.require_document(),
                page,
                boxes,
                kind=kind,
                color=_rgb(color, (1.0, 0.85, 0.2)),
            )

        if not self._run_edit(action, ("Marked", "The selected text was marked.")):
            return False
        self._clear_text_selection()
        return True

    @Slot(int, float, float, float, float, str, str, result=bool)
    def markText(
        self,
        page: int,
        start_x: float,
        start_y: float,
        end_x: float,
        end_y: float,
        kind: str,
        color: str,
    ) -> bool:
        """Snap a marker drag to text lines, or fall back to a rectangle."""

        if self.session.doc is None:
            return False
        page = max(0, min(int(page), self.session.doc.page_count - 1))
        selection = select_text(
            self._page_words(page),
            float(start_x),
            float(start_y),
            float(end_x),
            float(end_y),
        )
        if selection.boxes:
            boxes = list(selection.boxes)

            def mark_lines() -> None:
                add_text_markup_lines(
                    self.session.require_document(),
                    page,
                    boxes,
                    kind=kind,
                    color=_rgb(color, (1.0, 0.85, 0.2)),
                )

            return self._run_edit(mark_lines)

        width = abs(float(end_x) - float(start_x))
        height = abs(float(end_y) - float(start_y))
        if width < 3 or height < 3:
            return False
        box = Box(
            min(float(start_x), float(end_x)),
            min(float(start_y), float(end_y)),
            width,
            height,
        )

        def mark_area() -> None:
            add_text_markup(
                self.session.require_document(),
                page,
                box,
                kind=kind,
                color=_rgb(color, (1.0, 0.85, 0.2)),
            )

        return self._run_edit(mark_area)

    @Slot(int, str, float, result=int)
    def eraseInk(self, page: int, points_json: str, radius: float) -> int:
        """Delete ink strokes touched by an eraser drag."""

        if self.session.doc is None:
            return 0
        try:
            raw = json.loads(points_json or "[]")
            points = [
                (float(point[0]), float(point[1]))
                for point in raw
                if isinstance(point, (list, tuple)) and len(point) >= 2
            ]
        except Exception as exc:
            self._error("Could not read the eraser path", exc)
            return 0
        if not points:
            return 0
        page = max(0, min(int(page), self.session.doc.page_count - 1))
        hits = ink_hits(self.session.doc, page, points, float(radius))
        if not hits:
            return 0
        erased = 0

        def action() -> None:
            nonlocal erased
            erased = erase_ink(self.session.require_document(), page, hits)

        if self._run_edit(action):
            self._clear_text_selection()
        return erased

    # ------------------------------------------------------------------ export
    @Slot(str, float, result=bool)
    def exportPageImage(self, path: str, dpi: float = 150.0) -> bool:
        if self.session.doc is None:
            return False
        try:
            target = export_page_image(
                self.session.doc,
                self._current_page,
                self._path(path),
                dpi=int(dpi),
            )
        except Exception as exc:
            self._error("Could not export page", exc)
            return False
        self.fileProduced.emit(str(target))
        self._info("Page exported", f"Saved to {target.name}.", "success")
        return True

    @Slot(str, float, result=bool)
    def exportAllImages(self, folder: str, dpi: float = 150.0) -> bool:
        if self.session.doc is None:
            return False
        try:
            files = export_pages_as_images(
                self.session.doc, self._path(folder), dpi=int(dpi)
            )
        except Exception as exc:
            self._error("Could not export pages", exc)
            return False
        self._info("Pages exported", f"{len(files)} PNG files were written.", "success")
        return True

    @Slot(str, result=bool)
    def exportText(self, path: str) -> bool:
        if self.session.doc is None:
            return False
        try:
            export_text(self.session.doc, self._path(path))
        except Exception as exc:
            self._error("Could not export text", exc)
            return False
        self._info("Text exported", "A plain-text copy was written.", "success")
        return True

    # --------------------------------------------------------------- compress
    @Slot(str, int, int, bool, result=bool)
    def compressTo(self, path: str, dpi: int, quality: int, remove_metadata: bool) -> bool:
        if self.session.doc is None:
            return False
        target = self._path(path)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        self.busy = True
        try:
            result = compress_pdf(
                self.session.doc,
                target,
                dpi=int(dpi),
                quality=int(quality),
                remove_metadata=bool(remove_metadata),
            )
        except Exception as exc:
            self._error("Compression failed", exc)
            return False
        finally:
            self.busy = False
        self.fileProduced.emit(str(target))
        savings = result.savings
        self._info(
            "Compression complete",
            f"{_human_size(result.before)} → {_human_size(result.after)} ({savings:.0f}% smaller).",
            "success",
        )
        return True

    # -------------------------------------------------------------- protection
    @Slot(str, str, str, "QVariantMap", result=bool)
    def protectTo(self, path: str, user_password: str, owner_password: str, flags: dict) -> bool:
        if self.session.doc is None:
            return False
        if not owner_password:
            self._error("Owner password required", "Choose an owner password for permissions.")
            return False
        target = self._path(path)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        options = ProtectOptions(
            user_password=user_password,
            owner_password=owner_password,
            allow_print=bool(flags.get("print", True)),
            allow_copy=bool(flags.get("copy", True)),
            allow_modify=bool(flags.get("modify", True)),
            allow_annotate=bool(flags.get("annotate", True)),
            allow_forms=bool(flags.get("forms", True)),
            allow_accessibility=True,
        )
        try:
            save_protected(self.session.doc, target, options)
        except Exception as exc:
            self._error("Could not protect document", exc)
            return False
        self.fileProduced.emit(str(target))
        self._info("Protected copy saved", f"Saved to {target.name}.", "success")
        return True

    @Slot(str, result=bool)
    def unprotectTo(self, path: str) -> bool:
        if self.session.doc is None:
            return False
        target = self._path(path)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        try:
            save_unprotected(self.session.doc, target)
        except Exception as exc:
            self._error("Could not remove protection", exc)
            return False
        self.fileProduced.emit(str(target))
        self._info("Unprotected copy saved", f"Saved to {target.name}.", "success")
        return True

    # ----------------------------------------------------------------- combine
    @Slot("QVariantList", result=int)
    def combineAddFiles(self, urls: list) -> int:
        added = 0
        for value in urls:
            target = self._path(str(value))
            if not target.exists() or not target.is_file():
                continue
            if not is_supported(target):
                self._error(
                    "Unsupported file",
                    f"{target.name} cannot be added. {', '.join(sorted(SUPPORTED_SUFFIXES))}",
                )
                continue
            page_count = 0
            locked = False
            suffix = target.suffix.lower()
            if suffix == ".pdf":
                try:
                    doc = PdfDocument.open(target)
                    page_count = doc.page_count
                    doc.close()
                except PasswordRequired:
                    locked = True
                except Exception:
                    locked = True
            elif suffix in IMAGE_SUFFIXES or suffix in TEXT_SUFFIXES:
                page_count = 1
            self._combine.append(
                {
                    "path": str(target),
                    "name": target.name,
                    "stem": target.stem,
                    "folder": str(target.parent),
                    "pages": "",
                    "pageCount": page_count,
                    "locked": locked,
                    "kind": _KIND_LABELS.get(target.suffix.lower(), "File"),
                    "size": _human_size(target.stat().st_size),
                }
            )
            added += 1
        if added:
            self.combineChanged.emit()
            self.stateChanged.emit()
        return added

    @Slot(int)
    def combineRemove(self, index: int) -> None:
        if 0 <= index < len(self._combine):
            self._combine.pop(index)
            self.combineChanged.emit()
            self.stateChanged.emit()

    @Slot()
    def combineClear(self) -> None:
        self._combine = []
        self.combineChanged.emit()
        self.stateChanged.emit()

    @Slot(int, int)
    def combineMove(self, source: int, target: int) -> None:
        if not (0 <= source < len(self._combine)):
            return
        target = max(0, min(target, len(self._combine) - 1))
        item = self._combine.pop(source)
        self._combine.insert(target, item)
        self.combineChanged.emit()

    @Slot(int, str)
    def combineSetPages(self, index: int, pages: str) -> None:
        if 0 <= index < len(self._combine):
            self._combine[index]["pages"] = pages
            self.combineChanged.emit()

    @Slot(str, result=bool)
    def combineCreate(self, path: str) -> bool:
        if not self._combine:
            self._info("Add files first", "Choose at least one file to combine.", "info")
            return False
        target = self._path(path)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        items = [
            CombineItem(
                path=Path(str(item["path"])),
                label=str(item["stem"]),
                pages=str(item.get("pages", "")),
            )
            for item in self._combine
        ]
        self.busy = True
        try:
            output, pages = build_merged_pdf(
                items,
                target,
                title=target.stem,
            )
        except Exception as exc:
            self._error("Could not combine files", exc)
            return False
        finally:
            self.busy = False
        self._combine = []
        self.combineChanged.emit()
        self.openDocument(str(output))
        self._info(
            "PDF created",
            f"{pages} pages assembled into {output.name}.",
            "success",
        )
        return True


__all__ = ["EditorBridge"]
