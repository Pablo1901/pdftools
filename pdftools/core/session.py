"""An editing session around one PDF document."""

from __future__ import annotations

from pathlib import Path

from pdftools.core.document import DEFAULT_PAGE, PdfDocument
from pdftools.core.errors import NoDocument


class EditSession:
    """Holds the current document and a bounded snapshot history."""

    MAX_HISTORY = 18

    def __init__(self) -> None:
        self.doc: PdfDocument | None = None
        self._undo: list[bytes] = []
        self._redo: list[bytes] = []
        self.dirty = False
        self.revision = 0

    # ------------------------------------------------------------------ state
    @property
    def has_document(self) -> bool:
        return self.doc is not None

    @property
    def page_count(self) -> int:
        return self.doc.page_count if self.doc else 0

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def file_size(self) -> int:
        return self.doc.file_size if self.doc else 0

    # ------------------------------------------------------------------ files
    def open(self, path: str | Path, password: str | None = None) -> PdfDocument:
        # Open the candidate before releasing the current document. A wrong
        # password, a corrupt file or a cancelled prompt must never destroy
        # unsaved work.
        candidate = PdfDocument.open(path, password)
        return self._adopt(candidate)

    def _adopt(self, candidate: PdfDocument, *, dirty: bool = False) -> PdfDocument:
        """Install a successfully prepared document and reset edit history."""

        previous = self.doc
        self.doc = candidate
        if previous is not None:
            previous.close()
        self._undo.clear()
        self._redo.clear()
        self.dirty = dirty
        self.revision += 1
        return self.doc

    def open_bytes(self, data: bytes) -> PdfDocument:
        """Open an in-memory PDF (used for converted Office/text documents).

        The document intentionally has no path, so the first save asks the user
        for a PDF destination instead of writing beside the source document.
        """

        candidate = PdfDocument.from_bytes(data)
        return self._adopt(candidate)

    def new_blank(
        self,
        width: float = DEFAULT_PAGE[0],
        height: float = DEFAULT_PAGE[1],
        pages: int = 1,
    ) -> PdfDocument:
        candidate = PdfDocument.blank(width=width, height=height, pages=pages)
        return self._adopt(candidate, dirty=True)

    def close(self) -> None:
        if self.doc is not None:
            self.doc.close()
        self.doc = None
        self._undo.clear()
        self._redo.clear()
        self.dirty = False
        self.revision += 1

    def require_document(self) -> PdfDocument:
        if self.doc is None:
            raise NoDocument()
        return self.doc

    # ---------------------------------------------------------------- history
    def checkpoint(self) -> None:
        if self.doc is None:
            return
        snapshot = self.doc.to_bytes(preserve_encryption=self.doc.encrypted)
        self._undo.append(snapshot)
        if len(self._undo) > self.MAX_HISTORY:
            self._undo.pop(0)
        self._redo.clear()

    def discard_checkpoint(self) -> None:
        if self._undo:
            self._undo.pop()

    def touch(self) -> None:
        self.dirty = True
        self.revision += 1

    def _replace(self, data: bytes) -> None:
        if self.doc is None:
            return
        previous = self.doc
        restored = PdfDocument.from_bytes(
            data, path=previous.path, password=getattr(previous, "_password", "")
        )
        restored.encrypted = previous.encrypted
        self.doc = restored
        previous.close()
        self.dirty = True
        self.revision += 1

    def undo(self) -> bool:
        if self.doc is None or not self._undo:
            return False
        current = self.doc.to_bytes()
        data = self._undo.pop()
        self._redo.append(current)
        self._replace(data)
        return True

    def redo(self) -> bool:
        if self.doc is None or not self._redo:
            return False
        current = self.doc.to_bytes()
        data = self._redo.pop()
        self._undo.append(current)
        self._replace(data)
        return True

    # ------------------------------------------------------------------- save
    def save(self, path: str | Path | None = None) -> Path:
        doc = self.require_document()
        target = doc.save(path)
        self.dirty = False
        self.revision += 1
        return target


__all__ = ["EditSession"]
