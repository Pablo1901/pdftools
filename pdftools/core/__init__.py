"""Headless PDF engine used by the PDF Tools UI.

The engine has no Qt dependency and can be exercised from tests or scripts.
"""

from pdftools.core.combine import (
    CombineItem,
    build_merged_pdf,
    export_page_image,
    export_pages_as_images,
    export_text,
    parse_page_ranges,
    split_every,
    split_ranges,
    split_selected,
)
from pdftools.core.compress import CompressPreset, compress_pdf
from pdftools.core.convert import SUPPORTED_SUFFIXES, convert_to_pdf, is_supported
from pdftools.core.document import PdfDocument, PageInfo
from pdftools.core.errors import (
    InvalidPassword,
    PasswordRequired,
    PdfToolsError,
    UnsupportedFormat,
)
from pdftools.core.forms import FormField, list_form_fields, set_form_value
from pdftools.core.geometry import Box
from pdftools.core.markup import (
    AnnotationItem,
    add_image,
    add_ink,
    add_note,
    add_shape,
    add_signature_image,
    add_signature_ink,
    add_text,
    add_text_markup,
    delete_annotation,
    list_annotations,
    render_signature_image,
)
from pdftools.core.redaction import apply_redactions, mark_redaction
from pdftools.core.security import ProtectOptions, save_protected, save_unprotected
from pdftools.core.session import EditSession

__all__ = [
    "AnnotationItem",
    "Box",
    "CombineItem",
    "CompressPreset",
    "EditSession",
    "FormField",
    "InvalidPassword",
    "PageInfo",
    "PasswordRequired",
    "PdfDocument",
    "PdfToolsError",
    "ProtectOptions",
    "SUPPORTED_SUFFIXES",
    "UnsupportedFormat",
    "add_image",
    "add_ink",
    "add_note",
    "add_shape",
    "add_signature_image",
    "add_signature_ink",
    "add_text",
    "add_text_markup",
    "apply_redactions",
    "build_merged_pdf",
    "compress_pdf",
    "convert_to_pdf",
    "delete_annotation",
    "export_page_image",
    "export_pages_as_images",
    "export_text",
    "is_supported",
    "list_annotations",
    "list_form_fields",
    "mark_redaction",
    "parse_page_ranges",
    "render_signature_image",
    "save_protected",
    "save_unprotected",
    "set_form_value",
    "split_every",
    "split_ranges",
    "split_selected",
]
