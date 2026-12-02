"""Error types raised by the PDF engine."""

from __future__ import annotations


class PdfToolsError(Exception):
    """Base class for expected, user-presentable engine errors."""


class OpenFailed(PdfToolsError):
    """A file could not be opened as a PDF."""

    def __init__(self, path: str, detail: str = "") -> None:
        message = f"Could not open {path}."
        if detail:
            message = f"{message} {detail}"
        super().__init__(message)
        self.path = path


class PasswordRequired(PdfToolsError):
    """The document is encrypted and needs a password."""

    def __init__(self, path: str) -> None:
        super().__init__("This document is password protected. Enter its password to continue.")
        self.path = path


class InvalidPassword(PdfToolsError):
    """The supplied password was rejected."""

    def __init__(self) -> None:
        super().__init__("That password is not correct. Try again.")


class NoDocument(PdfToolsError):
    """An operation needs an open document."""

    def __init__(self) -> None:
        super().__init__("Open a PDF first.")


class SaveFailed(PdfToolsError):
    """The document could not be written."""

    def __init__(self, path: str, detail: str = "") -> None:
        message = f"Could not save {path}."
        if detail:
            message = f"{message} {detail}"
        super().__init__(message)
        self.path = path


class UnsupportedFormat(PdfToolsError):
    """A file type cannot be converted."""

    def __init__(self, suffix: str) -> None:
        label = suffix.lstrip(".").upper() or "This file"
        super().__init__(
            f"{label} files are not supported here. Add images, PDF, Word, PowerPoint, "
            "Excel, text, Markdown or HTML instead."
        )
        self.suffix = suffix


class ExportFailed(PdfToolsError):
    """Exporting pages or text failed."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
