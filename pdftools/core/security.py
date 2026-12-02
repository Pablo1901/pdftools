"""Password protection utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from pdftools.core.document import PdfDocument
from pdftools.core.errors import InvalidPassword, PasswordRequired, PdfToolsError

_ALL_PERMISSIONS = (
    pymupdf.PDF_PERM_PRINT
    | pymupdf.PDF_PERM_PRINT_HQ
    | pymupdf.PDF_PERM_MODIFY
    | pymupdf.PDF_PERM_COPY
    | pymupdf.PDF_PERM_ANNOTATE
    | pymupdf.PDF_PERM_FORM
    | pymupdf.PDF_PERM_ACCESSIBILITY
    | pymupdf.PDF_PERM_ASSEMBLE
)


@dataclass(frozen=True)
class ProtectOptions:
    user_password: str = ""
    owner_password: str = ""
    allow_print: bool = True
    allow_copy: bool = True
    allow_modify: bool = True
    allow_annotate: bool = True
    allow_forms: bool = True
    allow_accessibility: bool = True


def _permissions(options: ProtectOptions) -> int:
    permissions = 0
    if options.allow_print:
        permissions |= pymupdf.PDF_PERM_PRINT | pymupdf.PDF_PERM_PRINT_HQ
    if options.allow_copy:
        permissions |= pymupdf.PDF_PERM_COPY
    if options.allow_modify:
        permissions |= pymupdf.PDF_PERM_MODIFY
    if options.allow_annotate:
        permissions |= pymupdf.PDF_PERM_ANNOTATE
    if options.allow_forms:
        permissions |= pymupdf.PDF_PERM_FORM
    if options.allow_accessibility:
        permissions |= pymupdf.PDF_PERM_ACCESSIBILITY
    permissions |= pymupdf.PDF_PERM_ASSEMBLE
    return permissions if permissions else _ALL_PERMISSIONS


def save_protected(doc: PdfDocument, path: str | Path, options: ProtectOptions) -> Path:
    if not options.owner_password:
        raise PdfToolsError("An owner password is required. It unlocks permission changes.")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.as_pymupdf().save(
            str(target),
            garbage=3,
            deflate=True,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw=options.owner_password,
            user_pw=options.user_password or None,
            permissions=_permissions(options),
        )
    except Exception as exc:
        raise PdfToolsError(f"Protection could not be applied: {exc}") from exc
    return target


def save_unprotected(doc: PdfDocument, path: str | Path, password: str = "") -> Path:
    """Write a decrypted copy by copying the authenticated pages into a new file."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    source = doc.as_pymupdf()
    try:
        clean = pymupdf.open()
        try:
            clean.insert_pdf(source, links=True, annots=True)
            metadata = source.metadata
            metadata["creator"] = "PDF Tools"
            metadata["producer"] = "PDF Tools"
            clean.set_metadata(metadata)
            outline = source.get_toc(simple=True)
            if outline:
                clean.set_toc(outline)
            clean.save(
                str(target),
                garbage=3,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
            )
        finally:
            clean.close()
    except Exception as exc:
        raise PdfToolsError(f"A decrypted copy could not be written: {exc}") from exc
    return target


def open_encrypted(path: str | Path, password: str) -> PdfDocument:
    try:
        doc = pymupdf.open(str(path))
    except Exception as exc:
        raise PdfToolsError(f"That file could not be opened: {exc}") from exc
    encrypted = bool(doc.needs_pass or doc.is_encrypted)
    if not doc.needs_pass:
        return PdfDocument(doc, Path(path), encrypted=encrypted)
    if not doc.authenticate(password):
        doc.close()
        if not password:
            raise PasswordRequired(str(path))
        raise InvalidPassword()
    return PdfDocument(doc, Path(path), encrypted=encrypted)


__all__ = ["ProtectOptions", "open_encrypted", "save_protected", "save_unprotected"]
