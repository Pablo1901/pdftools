"""AcroForm field discovery and filling."""

from __future__ import annotations

from dataclasses import dataclass

import pymupdf

from pdftools.core.document import PdfDocument
from pdftools.core.errors import PdfToolsError
from pdftools.core.geometry import Box, page_rect_to_box

_KIND_LABELS = {
    pymupdf.PDF_WIDGET_TYPE_TEXT: "Text",
    pymupdf.PDF_WIDGET_TYPE_CHECKBOX: "Checkbox",
    pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON: "Radio",
    pymupdf.PDF_WIDGET_TYPE_COMBOBOX: "Dropdown",
    pymupdf.PDF_WIDGET_TYPE_LISTBOX: "List",
    pymupdf.PDF_WIDGET_TYPE_BUTTON: "Button",
    pymupdf.PDF_WIDGET_TYPE_SIGNATURE: "Signature",
}


@dataclass(frozen=True)
class FormField:
    page: int
    xref: int
    name: str
    kind: str
    value: str
    box: Box
    choices: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "page": self.page,
            "xref": self.xref,
            "name": self.name,
            "kind": self.kind,
            "value": self.value,
            "choices": list(self.choices),
            **self.box.to_dict(),
        }


def _value_as_text(widget: pymupdf.Widget) -> str:
    value = widget.field_value
    if isinstance(value, bool):
        return "Yes" if value else "Off"
    if value is None:
        return ""
    return str(value)


def list_form_fields(doc: PdfDocument) -> list[FormField]:
    fields: list[FormField] = []
    for index in range(doc.page_count):
        page = doc.page(index)
        try:
            widgets = list(page.widgets())
        except Exception:
            continue
        for widget in widgets:
            try:
                name = widget.field_name or ""
                kind = _KIND_LABELS.get(widget.field_type, "Field")
                choices: tuple[str, ...] = ()
                try:
                    choices = tuple(widget.choice_values or ())
                except Exception:
                    choices = ()
                fields.append(
                    FormField(
                        page=index,
                        xref=int(widget.xref),
                        name=name,
                        kind=kind,
                        value=_value_as_text(widget),
                        box=page_rect_to_box(page, widget.rect),
                        choices=choices,
                    )
                )
            except Exception:
                continue
    return fields


def _coerce_value(widget: pymupdf.Widget, value: str) -> object:
    field_type = widget.field_type
    if field_type == pymupdf.PDF_WIDGET_TYPE_CHECKBOX:
        return value.strip().lower() in {"yes", "true", "on", "1", "checked"}
    if field_type == pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON:
        if value.strip().lower() in {"off", "false", "no", ""}:
            return False
        # A radio widget is selected by its own "on" state name, not by a
        # generic boolean. Fall back to True for malformed widgets.
        try:
            state = widget.on_state()
        except Exception:
            state = None
        if isinstance(state, str) and state not in {"", "Off"}:
            return state
        return True
    return value


def set_form_value(doc: PdfDocument, page_index: int, xref: int, value: str) -> bool:
    page = doc.page(page_index)
    try:
        widgets = page.widgets()
    except Exception as exc:
        raise PdfToolsError(f"Form fields could not be read: {exc}") from exc
    for widget in widgets:
        if int(widget.xref) != int(xref):
            continue
        try:
            widget.field_value = _coerce_value(widget, value)
            widget.update()
        except Exception as exc:
            raise PdfToolsError(f"That field could not be filled: {exc}") from exc
        return True
    return False


__all__ = ["FormField", "list_form_fields", "set_form_value"]
