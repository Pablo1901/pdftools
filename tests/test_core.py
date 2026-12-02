from __future__ import annotations

import json
from pathlib import Path

import pymupdf
import pytest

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
from pdftools.core.convert import convert_to_pdf
import pdftools.core.document as document_module
from pdftools.core.document import PdfDocument
from pdftools.core.errors import InvalidPassword, PasswordRequired, SaveFailed
from pdftools.core.forms import list_form_fields, set_form_value
from pdftools.core.geometry import Box
from pdftools.core.markup import (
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


def test_open_render_and_page_info(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        assert doc.page_count == 3
        info = doc.page_info(0)
        assert info.width == pytest.approx(595, abs=1)
        assert info.height == pytest.approx(842, abs=1)
        assert info.size_name == "A4"
        assert info.orientation == "Portrait"
        png = doc.render_png(0, zoom=1.0, scale=1.0)
        assert png.startswith(b"\x89PNG")
        assert len(png) > 2000
    finally:
        doc.close()


def test_search_and_text_extraction(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        hits = doc.search("alpha")
        assert len(hits) == 3
        assert {hit["page"] for hit in hits} == {0, 1, 2}
        assert doc.search("missing phrase") == []
    finally:
        doc.close()


def test_text_annotation_survives_save(tmp_path: Path, sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    add_text(
        doc,
        0,
        Box(80, 220, 260, 52),
        "Approved for release",
        font_size=14,
        bold=True,
        color=(0.05, 0.37, 0.72),
    )
    items = list_annotations(doc)
    assert len(items) == 1
    assert items[0].kind == "FreeText"
    assert "Approved" in items[0].content

    target = tmp_path / "annotated.pdf"
    doc.save(target)
    doc.close()

    reopened = PdfDocument.open(target)
    try:
        kinds = [item.kind for item in list_annotations(reopened)]
        assert "FreeText" in kinds
    finally:
        reopened.close()


def test_ink_markup_shape_note_and_delete(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        add_ink(doc, 0, [[(90, 300), (140, 320), (190, 295)]], color=(0.0, 0.37, 0.72), width=3)
        add_text_markup(doc, 0, Box(72, 118, 380, 22), kind="highlight", color=(1, 0.85, 0.2))
        add_text_markup(doc, 0, Box(72, 118, 380, 22), kind="underline", color=(1, 0.85, 0.2))
        add_shape(doc, 0, Box(250, 250, 160, 90), kind="ellipse", width=2)
        add_note(doc, 0, 340, 380, "Remember to check the appendix.")
        items = list_annotations(doc)
        kinds = {item.kind for item in items}
        assert {"Ink", "Highlight", "Underline", "Circle", "Text"} <= kinds
        assert any(item.content.startswith("Remember") for item in items)

        target = next(item for item in items if item.kind == "Text")
        assert delete_annotation(doc, 0, target.xref)
        assert not any(item.xref == target.xref for item in list_annotations(doc))
    finally:
        doc.close()


def test_image_only_page_has_no_selectable_text(image_pdf: Path) -> None:
    from pdftools.core.text import page_words

    doc = PdfDocument.open(image_pdf)
    try:
        assert page_words(doc, 0) == []
    finally:
        doc.close()


def test_cursor_text_selection_and_line_markup(sample_pdf: Path) -> None:
    from pdftools.core.text import page_words, select_text

    doc = PdfDocument.open(sample_pdf)
    try:
        words = page_words(doc, 0)
        assert words
        alpha = next(word for word in words if word.text == "alpha")
        midline = alpha.box.y + alpha.box.height / 2
        selection = select_text(words, 50, midline, 520, midline + 1)
        assert selection.word_count >= 3
        assert "alpha" in selection.text
        assert "report" in selection.text
        assert selection.boxes

        created = add_text_markup_lines(
            doc,
            0,
            selection.boxes,
            kind="highlight",
            color=(1.0, 0.85, 0.2),
        )
        assert created == len(selection.boxes)
        highlights = [item for item in list_annotations(doc) if item.kind == "Highlight"]
        assert len(highlights) == created
        assert highlights[0].box.height < 40
    finally:
        doc.close()


def test_text_selection_and_markup_on_rotated_page(sample_pdf: Path) -> None:
    from pdftools.core.text import page_words, select_text

    doc = PdfDocument.open(sample_pdf)
    try:
        doc.rotate_page(0, True)
        info = doc.page_info(0)
        words = page_words(doc, 0)
        assert words
        assert all(0 <= word.box.x <= info.width + 1 for word in words)
        assert all(0 <= word.box.y <= info.height + 1 for word in words)

        selection = select_text(words, 0, 0, info.width, info.height)
        assert selection.word_count == len(words)
        assert add_text_markup_lines(doc, 0, selection.boxes, kind="underline") == len(
            selection.boxes
        )
        assert any(item.kind == "Underline" for item in list_annotations(doc))
    finally:
        doc.close()


def test_eraser_removes_whole_ink_strokes(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        add_ink(doc, 0, [[(100, 300), (160, 320), (220, 300)]], width=3)
        add_ink(doc, 0, [[(100, 500), (160, 520), (220, 500)]], width=3)

        assert ink_hits(doc, 0, [(400, 650)], 12) == []
        hits = ink_hits(doc, 0, [(110, 305)], 24)
        assert len(hits) == 1
        assert erase_ink(doc, 0, hits) == 1
        remaining = [item for item in list_annotations(doc) if item.kind == "Ink"]
        assert len(remaining) == 1
        assert erase_ink(doc, 0, []) == 0
    finally:
        doc.close()


def test_eraser_uses_stroke_segments_not_bounding_boxes(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        # This diagonal's bounding box covers the whole upper-right area.
        add_ink(doc, 0, [[(100, 300), (300, 500)]], width=2)
        add_ink(doc, 0, [[(280, 300), (320, 300)]], width=2)

        hits = ink_hits(doc, 0, [(300, 300)], 12)
        assert len(hits) == 1
        assert erase_ink(doc, 0, hits) == 1
        remaining = [item for item in list_annotations(doc) if item.kind == "Ink"]
        assert len(remaining) == 1
    finally:
        doc.close()


def test_eraser_hits_ink_on_a_rotated_page(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        doc.rotate_page(0, clockwise=True)
        add_ink(doc, 0, [[(100, 300), (160, 320)]], width=2)
        assert ink_hits(doc, 0, [(120, 306)], 12)
    finally:
        doc.close()


def test_rotate_page_and_place_text_in_rotated_space(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        doc.rotate_page(0, clockwise=True)
        assert doc.page_info(0).rotation == 90
        assert doc.page_info(0).width > doc.page_info(0).height
        add_text(doc, 0, Box(40, 50, 220, 44), "Rotated note", font_size=12)
        assert any(item.kind == "FreeText" for item in list_annotations(doc, 0))
    finally:
        doc.close()


def test_save_over_opened_file(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    add_text(doc, 0, Box(80, 220, 240, 44), "Saved in place", font_size=12)
    saved = doc.save()
    doc.close()
    assert saved == sample_pdf

    reopened = PdfDocument.open(sample_pdf)
    try:
        assert any(item.kind == "FreeText" for item in list_annotations(reopened))
    finally:
        reopened.close()


def test_repeated_saves_keep_every_edit(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        for index, text in enumerate(("First edit", "Second edit", "Third edit")):
            add_text(doc, 0, Box(80, 240 + index * 52, 260, 44), text, font_size=12)
            doc.save()
        assert doc.page_count == 3
    finally:
        doc.close()

    reopened = PdfDocument.open(sample_pdf)
    try:
        contents = [item.content for item in list_annotations(reopened)]
        assert len(contents) == 3
        for text in ("First edit", "Second edit", "Third edit"):
            assert any(text in content for content in contents)
    finally:
        reopened.close()


def test_repeated_save_as_keeps_every_edit(sample_pdf: Path, tmp_path: Path) -> None:
    copy = tmp_path / "copy.pdf"
    doc = PdfDocument.open(sample_pdf)
    try:
        add_text(doc, 0, Box(80, 220, 240, 40), "Before copy", font_size=12)
        doc.save(copy)
        add_text(doc, 0, Box(80, 280, 240, 40), "After copy", font_size=12)
        doc.save()
    finally:
        doc.close()

    reopened = PdfDocument.open(copy)
    try:
        contents = [item.content for item in list_annotations(reopened)]
        assert any("Before copy" in content for content in contents)
        assert any("After copy" in content for content in contents)
    finally:
        reopened.close()


def test_protected_save_preserves_password(sample_pdf: Path, tmp_path: Path) -> None:
    source = PdfDocument.open(sample_pdf)
    protected = tmp_path / "locked.pdf"
    save_protected(
        source,
        protected,
        ProtectOptions(user_password="secret", owner_password="owner", allow_copy=False),
    )
    source.close()

    doc = PdfDocument.open(protected, "secret")
    try:
        add_text(doc, 0, Box(80, 240, 240, 44), "Still protected", font_size=12)
        doc.save()
        add_text(doc, 0, Box(80, 300, 240, 44), "Second protected edit", font_size=12)
        doc.save()
    finally:
        doc.close()

    with pytest.raises(PasswordRequired):
        PdfDocument.open(protected)
    reopened = PdfDocument.open(protected, "secret")
    try:
        contents = [item.content for item in list_annotations(reopened)]
        assert any("Still protected" in content for content in contents)
        assert any("Second protected edit" in content for content in contents)
    finally:
        reopened.close()


def test_protected_save_as_keeps_protection(sample_pdf: Path, tmp_path: Path) -> None:
    source = PdfDocument.open(sample_pdf)
    protected = tmp_path / "locked.pdf"
    save_protected(
        source,
        protected,
        ProtectOptions(user_password="secret", owner_password="owner"),
    )
    source.close()

    doc = PdfDocument.open(protected, "secret")
    try:
        add_text(doc, 0, Box(80, 260, 240, 44), "Protected copy", font_size=12)
        copy = tmp_path / "copy.pdf"
        doc.save(copy)
        add_text(doc, 0, Box(80, 320, 240, 44), "After protected copy", font_size=12)
        doc.save()
    finally:
        doc.close()

    with pytest.raises(PasswordRequired):
        PdfDocument.open(copy)
    reopened = PdfDocument.open(copy, "secret")
    try:
        contents = [item.content for item in list_annotations(reopened)]
        assert any("Protected copy" in content for content in contents)
        assert any("After protected copy" in content for content in contents)
    finally:
        reopened.close()


def test_owner_only_protection_survives_save(sample_pdf: Path, tmp_path: Path) -> None:
    source = PdfDocument.open(sample_pdf)
    protected = tmp_path / "owner-only.pdf"
    save_protected(
        source,
        protected,
        ProtectOptions(
            user_password="",
            owner_password="owner",
            allow_copy=False,
            allow_print=False,
        ),
    )
    source.close()

    doc = PdfDocument.open(protected)  # no open password is required
    assert doc.encrypted
    assert doc.permissions & pymupdf.PDF_PERM_COPY == 0
    try:
        add_text(doc, 0, Box(80, 220, 240, 40), "Owner-only edit", font_size=12)
        doc.save()
        copy = tmp_path / "owner-only-copy.pdf"
        doc.save(copy)
    finally:
        doc.close()

    for path in (protected, copy):
        reopened = PdfDocument.open(path)
        try:
            assert reopened.encrypted
            assert reopened.permissions & pymupdf.PDF_PERM_COPY == 0
            assert any(
                "Owner-only edit" in item.content for item in list_annotations(reopened)
            )
        finally:
            reopened.close()


def test_failed_replace_keeps_unsaved_edits(
    sample_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        add_text(doc, 0, Box(80, 220, 240, 40), "Survives a locked file", font_size=12)

        real_replace = document_module._atomic_replace

        def locked_replace(source, target):
            raise PermissionError("file is locked")

        monkeypatch.setattr(document_module, "_atomic_replace", locked_replace)
        with pytest.raises(SaveFailed):
            doc.save()

        assert any("Survives a locked file" in item.content for item in list_annotations(doc))
        recovery = doc._recovery_path
        assert recovery is not None and recovery.exists()

        monkeypatch.setattr(document_module, "_atomic_replace", real_replace)
        doc.save()
        assert doc._recovery_path is None
        assert not recovery.exists()
    finally:
        doc.close()

    reopened = PdfDocument.open(sample_pdf)
    try:
        assert any("Survives a locked file" in item.content for item in list_annotations(reopened))
    finally:
        reopened.close()


def test_protected_undo_and_save(sample_pdf: Path, tmp_path: Path) -> None:
    source = PdfDocument.open(sample_pdf)
    protected = tmp_path / "locked.pdf"
    save_protected(
        source,
        protected,
        ProtectOptions(user_password="secret", owner_password="owner"),
    )
    source.close()

    session = EditSession()
    session.open(protected, "secret")
    try:
        session.checkpoint()
        add_text(session.require_document(), 0, Box(80, 220, 240, 40), "Undone edit", font_size=12)
        session.touch()
        assert session.undo()
        add_text(session.require_document(), 0, Box(80, 280, 240, 40), "Kept edit", font_size=12)
        session.touch()
        session.save()
    finally:
        session.close()

    with pytest.raises(PasswordRequired):
        PdfDocument.open(protected)
    reopened = PdfDocument.open(protected, "secret")
    try:
        contents = [item.content for item in list_annotations(reopened)]
        assert any("Kept edit" in content for content in contents)
        assert not any("Undone edit" in content for content in contents)
    finally:
        reopened.close()


def test_failed_open_keeps_current_document(sample_pdf: Path, tmp_path: Path) -> None:
    locked = tmp_path / "locked.pdf"
    source = PdfDocument.open(sample_pdf)
    save_protected(source, locked, ProtectOptions(user_password="secret", owner_password="owner"))
    source.close()

    session = EditSession()
    session.open(sample_pdf)
    try:
        with pytest.raises(PasswordRequired):
            session.open(locked)
        assert session.doc is not None
        assert session.doc.path == sample_pdf
        assert session.page_count == 3

        with pytest.raises(InvalidPassword):
            session.open(locked, "wrong")
        assert session.doc is not None
        assert session.doc.path == sample_pdf

        broken = tmp_path / "broken.pdf"
        broken.write_bytes(b"not a pdf")
        with pytest.raises(Exception):
            session.open(broken)
        assert session.doc is not None
        assert session.page_count == 3
    finally:
        session.close()


def test_signature_paths(tmp_path: Path, sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        data, width, height = render_signature_image("Alex Morgan")
        assert data.startswith(b"\x89PNG")
        assert width > 0 and height > 0
        add_signature_image(doc, 0, Box(80, 500, 180, 60), data)
        add_signature_ink(doc, 0, [[(90, 600), (130, 590), (170, 605)]], flatten=True)
        assert doc.render_png(0, zoom=1.0).startswith(b"\x89PNG")
    finally:
        doc.close()


def test_redaction_removes_text(sample_pdf: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        page = doc.page(0)
        words = page.search_for("alpha")
        assert words
        mark_redaction(doc, 0, Box(words[0].x0 - 2, words[0].y0 - 3, 60, 20))
        assert count_marked_redactions(doc) == 1
        removed = apply_redactions(doc)
        assert removed == 1
        assert count_marked_redactions(doc) == 0
        assert "alpha" not in page.get_text()
    finally:
        doc.close()


def test_compress_reduces_file_size(image_pdf: Path, tmp_path: Path) -> None:
    doc = PdfDocument.open(image_pdf)
    try:
        target = tmp_path / "compressed.pdf"
        result = compress_pdf(doc, target, dpi=110, quality=55)
        assert target.exists()
        assert result.after < result.before
        reopened = PdfDocument.open(target)
        assert reopened.page_count == doc.page_count
        reopened.close()
    finally:
        doc.close()


def test_protect_and_remove_protection(sample_pdf: Path, tmp_path: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    protected = tmp_path / "protected.pdf"
    try:
        save_protected(
            doc,
            protected,
            ProtectOptions(user_password="secret", owner_password="owner", allow_print=False),
        )
        with pytest.raises(PasswordRequired):
            PdfDocument.open(protected)
        with pytest.raises(InvalidPassword):
            PdfDocument.open(protected, "wrong")
        opened = PdfDocument.open(protected, "secret")
        assert opened.page_count == 3
        clean = tmp_path / "clean.pdf"
        save_unprotected(opened, clean)
        opened.close()
        reopened = PdfDocument.open(clean)
        assert reopened.encrypted is False
        assert reopened.page_count == 3
        reopened.close()
    finally:
        doc.close()


def test_split_merge_and_extract(sample_pdf: Path, tmp_path: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        every = split_every(doc, 2, tmp_path / "every", "sample")
        assert len(every) == 2
        counts = []
        for path in every:
            part = PdfDocument.open(path)
            counts.append(part.page_count)
            part.close()
        assert counts == [2, 1]

        ranges = split_ranges(doc, "1-2;3", tmp_path / "ranges", "sample")
        assert len(ranges) == 2

        extracted = split_selected(doc, "2", tmp_path / "single.pdf")
        single = PdfDocument.open(extracted)
        assert single.page_count == 1
        single.close()

        merged_path, merged_pages = build_merged_pdf(
            [CombineItem(every[0], "Part 1"), CombineItem(every[1], "Part 2")],
            tmp_path / "merged.pdf",
            title="Merged",
        )
        assert merged_pages == 3
        merged = PdfDocument.open(merged_path)
        assert merged.page_count == 3
        assert merged.metadata().get("title") == "Merged"
        assert merged.metadata().get("author") == "Tests"
        merged.close()
    finally:
        doc.close()


def test_convert_image_markdown_and_docx(tmp_path: Path) -> None:
    from PIL import Image

    png = tmp_path / "picture.png"
    Image.new("RGB", (600, 400), "#005FB8").save(png)
    image_pdf = convert_to_pdf(png, tmp_path / "picture.pdf")
    opened = PdfDocument.open(image_pdf)
    assert opened.page_count == 1
    opened.close()

    markdown = tmp_path / "notes.md"
    markdown.write_text("# Release notes\n\nPDF Tools now supports **redaction** and merge.\n", encoding="utf-8")
    markdown_pdf = convert_to_pdf(markdown, tmp_path / "notes.pdf")
    opened = PdfDocument.open(markdown_pdf)
    text = "".join(opened.page(i).get_text() for i in range(opened.page_count))
    assert "Release notes" in text
    assert "redaction" in text.lower()
    opened.close()

    from docx import Document

    docx = tmp_path / "brief.docx"
    document = Document()
    document.add_heading("Quarterly brief", level=1)
    document.add_paragraph("Steady growth across every region.")
    document.save(docx)
    docx_pdf = convert_to_pdf(docx, tmp_path / "brief.pdf")
    opened = PdfDocument.open(docx_pdf)
    text = "".join(opened.page(i).get_text() for i in range(opened.page_count))
    assert "Quarterly brief" in text
    opened.close()


def test_form_fields_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "form.pdf"
    raw = pymupdf.open()
    page = raw.new_page()
    page.insert_text((72, 60), "Application", fontsize=16)
    widget = pymupdf.Widget()
    widget.field_name = "full_name"
    widget.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
    widget.rect = pymupdf.Rect(72, 80, 320, 108)
    widget.field_value = ""
    page.add_widget(widget)

    choice = pymupdf.Widget()
    choice.field_name = "plan"
    choice.field_type = pymupdf.PDF_WIDGET_TYPE_COMBOBOX
    choice.rect = pymupdf.Rect(72, 130, 320, 158)
    choice.choice_values = ["Starter", "Team", "Enterprise"]
    choice.field_value = "Starter"
    page.add_widget(choice)

    check = pymupdf.Widget()
    check.field_name = "agree"
    check.field_type = pymupdf.PDF_WIDGET_TYPE_CHECKBOX
    check.rect = pymupdf.Rect(72, 180, 96, 204)
    check.field_value = False
    page.add_widget(check)

    raw.save(path)
    raw.close()

    doc = PdfDocument.open(path)
    try:
        fields = list_form_fields(doc)
        assert len(fields) == 3
        by_name = {field.name: field for field in fields}
        assert set(by_name) == {"full_name", "plan", "agree"}
        assert set(by_name["plan"].choices) == {"Starter", "Team", "Enterprise"}
        assert set_form_value(doc, by_name["full_name"].page, by_name["full_name"].xref, "Alex Morgan")
        assert set_form_value(doc, by_name["plan"].page, by_name["plan"].xref, "Team")
        assert set_form_value(doc, by_name["agree"].page, by_name["agree"].xref, "Yes")
        target = tmp_path / "form-filled.pdf"
        doc.save(target)
    finally:
        doc.close()

    reopened = PdfDocument.open(target)
    try:
        values = {field.name: field.value for field in list_form_fields(reopened)}
        assert values["full_name"] == "Alex Morgan"
        assert values["plan"] == "Team"
        assert values["agree"] == "Yes"
    finally:
        reopened.close()


def test_export_page_text_and_images(sample_pdf: Path, tmp_path: Path) -> None:
    doc = PdfDocument.open(sample_pdf)
    try:
        png = export_page_image(doc, 0, tmp_path / "page.png", dpi=120)
        assert png.exists() and png.stat().st_size > 1000
        many = export_pages_as_images(doc, tmp_path / "pages", dpi=96)
        assert len(many) == 3
        text_file = export_text(doc, tmp_path / "text.txt")
        content = text_file.read_text(encoding="utf-8")
        assert "Page 1 alpha report" in content
        assert "Page 3 alpha report" in content
    finally:
        doc.close()


def test_session_undo_redo_and_dirty(sample_pdf: Path) -> None:
    session = EditSession()
    session.open(sample_pdf)
    assert session.page_count == 3
    assert not session.can_undo
    session.checkpoint()
    add_text(session.require_document(), 0, Box(80, 220, 240, 40), "Draft", font_size=12)
    session.touch()
    assert session.dirty
    assert list_annotations(session.doc)
    assert session.undo()
    assert not list_annotations(session.doc)
    assert session.can_redo
    assert session.redo()
    assert list_annotations(session.doc)
    session.close()
    assert not session.has_document


def test_page_structure_operations() -> None:
    doc = PdfDocument.blank(pages=3)
    try:
        doc.insert_blank_after(0)
        assert doc.page_count == 4
        doc.duplicate_page(1)
        assert doc.page_count == 5
        doc.move_page(0, 3)
        assert doc.page_count == 5
        doc.delete_page(0)
        assert doc.page_count == 4
        doc.rotate_page(0, clockwise=False)
        assert doc.page_info(0).rotation == 270
    finally:
        doc.close()


def test_broken_file_reports_error(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")
    with pytest.raises(Exception):
        PdfDocument.open(broken)
