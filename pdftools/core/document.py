"""The PDF document model.

Every page edit is expressed against unrotated PDF page coordinates. The UI
works in rotated "display" coordinates, and the geometry module converts
between the two.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from pdftools.core.errors import (
    InvalidPassword,
    OpenFailed,
    PasswordRequired,
    PdfToolsError,
    SaveFailed,
)
from pdftools.core.geometry import Box, page_rect_to_box

DEFAULT_PAGE = (595.0, 842.0)

PAGE_PRESETS: dict[str, tuple[float, float]] = {
    "a4": (595.0, 842.0),
    "letter": (612.0, 792.0),
    "a3": (842.0, 1191.0),
    "a5": (420.0, 595.0),
}

_STANDARD_SIZES: tuple[tuple[str, float, float], ...] = (
    ("A5", 420.0, 595.0),
    ("A4", 595.0, 842.0),
    ("A3", 842.0, 1191.0),
    ("A2", 1191.0, 1684.0),
    ("Letter", 612.0, 792.0),
    ("Legal", 612.0, 1008.0),
    ("Tabloid", 792.0, 1224.0),
)


def _size_name(width: float, height: float) -> str:
    short, long = sorted((width, height))
    for name, standard_short, standard_long in _STANDARD_SIZES:
        if abs(short - standard_short) <= 3 and abs(long - standard_long) <= 3:
            return name
    return "Custom"


def _has_encryption(doc: pymupdf.Document) -> bool:
    """True when the PDF carries an /Encrypt dictionary.

    PyMuPDF reports ``is_encrypted == False`` for an owner-password-only file
    once it has been opened: there is no password to enter, but the document
    is still encrypted and permission-restricted. The trailer entry is the
    reliable signal.
    """

    if doc.needs_pass or doc.is_encrypted:
        return True
    try:
        kind, _ = doc.xref_get_key(-1, "Encrypt")
    except Exception:
        return False
    return kind not in {"null", "none", ""}


# Indirection so the save recovery path can be exercised in tests.
_atomic_replace = os.replace


@dataclass(frozen=True)
class PageInfo:
    """A page as the canvas needs it: displayed size, rotation and label."""

    index: int
    width: float
    height: float
    rotation: int
    size_name: str

    @property
    def number(self) -> int:
        return self.index + 1

    @property
    def orientation(self) -> str:
        return "Landscape" if self.width > self.height else "Portrait"

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "number": self.number,
            "width": self.width,
            "height": self.height,
            "rotation": self.rotation,
            "size": self.size_name,
            "orientation": self.orientation,
        }


class PdfDocument:
    """A small, explicit wrapper around a PyMuPDF document."""

    def __init__(
        self,
        doc: pymupdf.Document,
        path: Path | None = None,
        *,
        encrypted: bool | None = None,
        source_path: Path | None = None,
        password: str = "",
        encryption_available: bool | None = None,
    ) -> None:
        self._doc = doc
        self.path = path
        # The file PyMuPDF actually opened. Kept so a failed save can recover.
        self._source_path = source_path if source_path is not None else path
        self._password = password
        self._recovery_path: Path | None = None
        self.encrypted = _has_encryption(doc) if encrypted is None else encrypted
        # PyMuPDF clears is_encrypted once a file is authenticated. Track
        # separately whether the underlying PDF still carries an encryption
        # dictionary that PDF_ENCRYPT_KEEP can preserve.
        if encryption_available is None:
            encryption_available = bool(self.encrypted and source_path is not None)
        self._encryption_available = bool(encryption_available and self.encrypted)
        self.repaired = bool(getattr(doc, "is_repaired", False))
        self._permissions = int(doc.permissions) if self.encrypted else -1

    # ------------------------------------------------------------------ open
    @classmethod
    def open(cls, path: str | Path, password: str | None = None) -> "PdfDocument":
        target = Path(path)
        try:
            doc = pymupdf.open(os.fspath(target))
        except Exception as exc:  # pymupdf raises several low-level types
            raise OpenFailed(str(target), str(exc)) from exc
        encrypted = _has_encryption(doc)
        if doc.needs_pass:
            if not password:
                doc.close()
                raise PasswordRequired(str(target))
            if not doc.authenticate(password):
                doc.close()
                raise InvalidPassword()
        try:
            if doc.page_count == 0:
                raise OpenFailed(str(target), "The file contains no pages.")
            return cls(
                doc,
                target,
                encrypted=encrypted,
                source_path=target,
                password=password or "",
                encryption_available=encrypted,
            )
        except Exception:
            doc.close()
            raise

    @classmethod
    def probe_needs_password(cls, path: str | Path) -> bool:
        """Check encryption without leaving a document open."""

        try:
            doc = pymupdf.open(os.fspath(path))
        except Exception as exc:
            raise OpenFailed(str(path), str(exc)) from exc
        try:
            return bool(doc.needs_pass)
        finally:
            doc.close()

    @classmethod
    def from_bytes(
        cls, data: bytes, path: Path | None = None, *, password: str = ""
    ) -> "PdfDocument":
        try:
            doc = pymupdf.open(stream=data, filetype="pdf")
        except Exception as exc:
            raise OpenFailed(str(path or "memory"), str(exc)) from exc
        encrypted = _has_encryption(doc)
        if doc.needs_pass:
            if not password or not doc.authenticate(password):
                doc.close()
                raise InvalidPassword()
        # An in-memory snapshot is not backed by an open file, but an encrypted
        # snapshot still has its encryption dictionary for KEEP saves.
        return cls(
            doc,
            path,
            encrypted=encrypted,
            source_path=None,
            password=password,
            encryption_available=encrypted,
        )

    @classmethod
    def blank(
        cls,
        width: float = DEFAULT_PAGE[0],
        height: float = DEFAULT_PAGE[1],
        pages: int = 1,
    ) -> "PdfDocument":
        doc = pymupdf.open()
        for _ in range(max(1, pages)):
            doc.new_page(width=width, height=height)
        doc.set_metadata({"creator": "PDF Tools", "producer": "PDF Tools"})
        return cls(doc)

    # -------------------------------------------------------------- document
    @property
    def page_count(self) -> int:
        return self._doc.page_count

    @property
    def permissions(self) -> int:
        return self._permissions

    @property
    def file_size(self) -> int:
        if self.path and self.path.exists():
            return self.path.stat().st_size
        return 0

    def page(self, index: int) -> pymupdf.Page:
        if not 0 <= index < self.page_count:
            raise PdfToolsError(f"Page {index + 1} does not exist.")
        return self._doc[index]

    def page_info(self, index: int) -> PageInfo:
        page = self.page(index)
        rect = page.rect
        return PageInfo(
            index=index,
            width=float(rect.width),
            height=float(rect.height),
            rotation=int(page.rotation),
            size_name=_size_name(float(rect.width), float(rect.height)),
        )

    def page_infos(self) -> list[PageInfo]:
        return [self.page_info(index) for index in range(self.page_count)]

    def metadata(self) -> dict[str, str]:
        return {key: value or "" for key, value in self._doc.metadata.items()}

    def set_metadata(self, values: dict[str, str]) -> None:
        current = self.metadata()
        current.update({key: value for key, value in values.items() if value is not None})
        self._doc.set_metadata(current)

    # ------------------------------------------------------------------ view
    def render_png(
        self,
        index: int,
        zoom: float = 1.0,
        scale: float = 1.0,
        annots: bool = True,
    ) -> bytes:
        page = self.page(index)
        factor = max(zoom, 0.05) * max(scale, 0.1)
        matrix = pymupdf.Matrix(factor, factor)
        pixmap = page.get_pixmap(matrix=matrix, annots=annots, alpha=False)
        return pixmap.tobytes("png")

    # ----------------------------------------------------------------- tools
    def search(self, query: str, limit: int = 500) -> list[dict[str, object]]:
        query = query.strip()
        if not query:
            return []
        results: list[dict[str, object]] = []
        for index in range(self.page_count):
            page = self.page(index)
            for rect in page.search_for(query):
                box = page_rect_to_box(page, rect)
                snippet = page.get_textbox(rect).replace("\n", " ").strip() or query
                results.append(
                    {
                        "page": index,
                        **box.to_dict(),
                        "snippet": snippet[:160],
                    }
                )
                if len(results) >= limit:
                    return results
        return results

    # ------------------------------------------------------------- structure
    def rotate_page(self, index: int, clockwise: bool = True) -> None:
        page = self.page(index)
        step = 90 if clockwise else -90
        page.set_rotation((page.rotation + step) % 360)

    def delete_page(self, index: int) -> None:
        if self.page_count <= 1:
            page = self.page(0)
            width, height = float(page.mediabox.width), float(page.mediabox.height)
            self._doc.delete_page(0)
            self._doc.new_page(width=width, height=height)
            return
        self._doc.delete_page(index)

    def duplicate_page(self, index: int) -> None:
        target = min(index + 1, self.page_count)
        self._doc.copy_page(index, target)

    def insert_blank_after(self, index: int) -> None:
        page = self.page(index)
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)
        rotation = int(page.rotation)
        new_page = self._doc.new_page(
            pno=min(index + 1, self.page_count),
            width=width,
            height=height,
        )
        if rotation:
            new_page.set_rotation(rotation)

    def move_page(self, source: int, target: int) -> None:
        if source == target:
            return
        self._doc.move_page(source, target)

    def select_pages(self, pages: list[int]) -> None:
        if not pages:
            raise PdfToolsError("Choose at least one page.")
        self._doc.select(pages)

    # ------------------------------------------------------------------ save
    def _open_raw(self, path: Path) -> tuple[pymupdf.Document, bool]:
        """Open a PDF and authenticate it with this document's password."""

        raw = pymupdf.open(os.fspath(path))
        encrypted = _has_encryption(raw)
        if raw.needs_pass:
            if not self._password or not raw.authenticate(self._password):
                raw.close()
                raise SaveFailed(
                    str(path),
                    "The saved file is protected, but its password is no longer available.",
                )
        if raw.page_count == 0:
            raw.close()
            raise SaveFailed(str(path), "The saved file contains no pages.")
        return raw, encrypted

    def save(self, path: str | Path | None = None) -> Path:
        if path is None:
            if not self.path:
                raise SaveFailed("Untitled", "Choose a file name first.")
            target = self.path
        else:
            target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)

        if self.encrypted and not self._encryption_available:
            raise SaveFailed(
                str(target),
                "This edited protected document no longer carries its original "
                "protection. Use Protect to save a protected copy instead.",
            )

        old_path = self.path or self._source_path
        same_file = bool(
            old_path is not None and target.resolve() == old_path.resolve()
        )

        # Always write a complete PDF to a sibling temp file. Incremental saves
        # are not reliably repeatable in MuPDF: a second incremental save can
        # drop earlier edits, which is unacceptable for a Save button.
        handle, temp_name = tempfile.mkstemp(
            dir=target.parent, prefix=f".{target.stem}-", suffix=".pdf"
        )
        os.close(handle)
        temp_path = Path(temp_name)
        closed = False
        recovered = False
        old_recovery = self._recovery_path
        try:
            options: dict[str, object] = {
                "garbage": 3,
                "deflate": True,
                "deflate_images": True,
                "deflate_fonts": True,
                "clean": True,
            }
            if self.encrypted:
                # Keeps the original encryption, both passwords and the
                # permission bits without needing either password here.
                options["encryption"] = pymupdf.PDF_ENCRYPT_KEEP
            self._doc.save(os.fspath(temp_path), **options)

            # Prove the new file is readable and authenticated before touching
            # the target or closing the working document.
            check, _ = self._open_raw(temp_path)
            check.close()

            if same_file:
                # On Windows the target cannot be replaced while PyMuPDF holds
                # it open. Closing is safe because the validated temp is ready.
                self._doc.close()
                closed = True
            _atomic_replace(temp_path, target)
        except Exception as exc:
            if closed:
                # The validated temp holds the edits that were just written.
                # Reopen it rather than silently rolling back to the old file.
                try:
                    raw, encrypted = self._open_raw(temp_path)
                except Exception:
                    raw = None
                if raw is not None:
                    self._doc = raw
                    self.path = target
                    self._source_path = temp_path
                    self._recovery_path = temp_path
                    self.encrypted = encrypted
                    self._encryption_available = encrypted
                    self._permissions = int(raw.permissions) if encrypted else -1
                    recovered = True
                else:
                    try:
                        raw, encrypted = self._open_raw(old_path or target)
                        self._doc = raw
                        self.encrypted = encrypted
                    except Exception:
                        pass
            if recovered and old_recovery is not None and old_recovery != temp_path:
                try:
                    old_recovery.unlink()
                except OSError:
                    pass
            raise SaveFailed(
                str(target),
                f"{exc}. The target file was left unchanged"
                + ("; your edits are still open, try Save again." if recovered else "."),
            ) from exc
        finally:
            if not recovered and temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

        if not closed:
            self._doc.close()

        if self._recovery_path is not None and self._recovery_path != target:
            try:
                self._recovery_path.unlink()
            except OSError:
                pass
            self._recovery_path = None

        # Adopt the file we just wrote, so the next save starts from a fresh
        # file-backed document (and repeat saves stay reliable).
        raw, encrypted = self._open_raw(target)
        self._doc = raw
        self.path = target
        self._source_path = target
        self.encrypted = encrypted
        self._encryption_available = encrypted
        self._permissions = int(raw.permissions) if encrypted else -1
        return target

    def to_bytes(self, *, preserve_encryption: bool = False) -> bytes:
        try:
            options: dict[str, object] = {"garbage": 1, "deflate": True}
            if preserve_encryption and self.encrypted and self._encryption_available:
                options["encryption"] = pymupdf.PDF_ENCRYPT_KEEP
            return self._doc.tobytes(**options)
        except Exception as exc:
            raise PdfToolsError(f"Could not prepare an in-memory copy: {exc}") from exc

    def close(self) -> None:
        try:
            self._doc.close()
        except Exception:
            pass

    # ------------------------------------------------------------- converters
    def as_pymupdf(self) -> pymupdf.Document:
        """Raw access for modules that implement higher-level workflows."""

        return self._doc


__all__ = ["Box", "DEFAULT_PAGE", "PAGE_PRESETS", "PageInfo", "PdfDocument"]
