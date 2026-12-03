from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QGuiApplication

from pdftools.bridge import EditorBridge
from pdftools.core.document import PdfDocument
from pdftools.core.markup import list_annotations, render_signature_image
from pdftools.core.security import ProtectOptions, save_protected
from pdftools.core.text import page_words


@pytest.fixture(scope="module", autouse=True)
def qapp() -> QGuiApplication:
    app = QGuiApplication.instance() or QGuiApplication([])
    return app


@pytest.fixture()
def bridge(sample_pdf: Path) -> EditorBridge:
    view = EditorBridge(persist_settings=False)
    assert view.openDocument(str(sample_pdf))
    return view


def test_state_and_page_items(bridge: EditorBridge) -> None:
    assert bridge.hasDocument
    assert bridge.pageCount == 3
    assert len(bridge.pageItems) == 3
    assert bridge.docTitle == "sample"
    assert bridge.docSubtitle
    assert bridge.pageSizeLabel.startswith("A4")
    assert not bridge.dirty


def test_annotation_slots(bridge: EditorBridge) -> None:
    assert bridge.addTextBox(0, 80, 220, 220, 44, "Hello from QML", 12, "#1B1B1B", "left", False, "")
    assert bridge.addInk(0, json.dumps([[[90, 300], [130, 290], [170, 305]]]), "#005FB8", 2.5)
    assert bridge.addMarkup(0, 90, 320, 200, 20, "highlight", "#FFD84D")
    assert bridge.addShape(0, "rect", 240, 380, 120, 70, "#005FB8", "", 1.5, 240, 380, 360, 450)
    assert bridge.addNote(0, 320, 240, "A note")
    kinds = {item["kind"] for item in bridge.pageAnnotations}
    assert {"FreeText", "Ink", "Highlight", "Square", "Text"} <= kinds
    assert bridge.dirty
    assert bridge.canUndo

    first = next(item for item in bridge.pageAnnotations if item["kind"] == "Text")
    assert bridge.removeAnnotation(0, int(first["xref"]))
    assert not any(item["kind"] == "Text" for item in bridge.pageAnnotations)

    while bridge.canUndo:
        bridge.undo()
    assert not bridge.canUndo
    assert bridge.canRedo
    assert not bridge.pageAnnotations
    while bridge.canRedo:
        bridge.redo()
    assert bridge.canUndo
    assert bridge.pageAnnotations


def test_search_zoom_and_navigation(bridge: EditorBridge) -> None:
    assert bridge.search("alpha") == 3
    assert len(bridge.searchResults) == 3
    bridge.clearSearch()
    assert bridge.searchResults == []

    bridge.setCurrentPage(2)
    assert bridge.currentPage == 2
    bridge.nextPage()
    assert bridge.currentPage == 2
    bridge.previousPage()
    assert bridge.currentPage == 1

    bridge.setZoom(1.5)
    assert bridge.zoom == pytest.approx(1.5, abs=0.01)
    bridge.setZoom(9)
    assert bridge.zoom <= 5.0


def test_page_structure_slots(bridge: EditorBridge) -> None:
    assert bridge.insertBlankPage(0)
    assert bridge.pageCount == 4
    assert bridge.duplicatePage(1)
    assert bridge.pageCount == 5
    assert bridge.movePage(0, 2)
    assert bridge.currentPage == 2
    bridge.rotatePage(0, True)
    assert bridge.deletePage(4)
    assert bridge.pageCount == 4
    bridge.undo()
    assert bridge.pageCount == 5


def test_metadata_signature_and_save(bridge: EditorBridge, tmp_path: Path) -> None:
    assert bridge.setMetadata("Renamed report", "QA", "Testing", "pdf, tools")
    assert bridge.metaTitle == "Renamed report"
    assert bridge.metaAuthor == "QA"

    assert bridge.placeTypedSignature(0, "Alex Morgan", "#101820", 90, 600, 160)
    assert bridge.placeInkSignature(
        0,
        json.dumps([[[100, 640], [140, 630], [180, 645]]]),
        420,
        160,
        "#101820",
        90,
        640,
        140,
        True,
    )

    signature_png = tmp_path / "signature.png"
    data, _, _ = render_signature_image("Alex Morgan")
    signature_png.write_bytes(data)
    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    assert bridge.exportPageImage(str(before), 96)
    assert bridge.placeImageSignature(0, str(signature_png), 100, 700, 120)
    assert bridge.exportPageImage(str(after), 96)
    assert before.read_bytes() != after.read_bytes()

    target = tmp_path / "from-bridge.pdf"
    assert bridge.saveDocumentAs(str(target))
    assert target.exists()
    assert not bridge.dirty


def test_save_over_opened_file(bridge: EditorBridge, sample_pdf: Path) -> None:
    assert bridge.addNote(0, 320, 240, "First bridge save")
    assert bridge.saveDocument()
    assert not bridge.dirty

    assert bridge.addNote(0, 280, 240, "Second bridge save")
    assert bridge.saveDocument()
    assert not bridge.dirty

    reopened = PdfDocument.open(sample_pdf)
    try:
        notes = [item.content for item in list_annotations(reopened)]
        assert "First bridge save" in notes
        assert "Second bridge save" in notes
    finally:
        reopened.close()


def test_update_starts_idle(bridge: EditorBridge) -> None:
    assert bridge.updateState == "idle"
    assert bridge.updateVersion == ""
    assert bridge.updateProgress == 0.0


def test_print_renders_the_page_range(
    bridge: EditorBridge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import pymupdf

    import pdftools.bridge as bridge_module
    from PySide6.QtPrintSupport import QPrinter

    output = tmp_path / "printed.pdf"
    real_printer = QPrinter

    class PdfPrinter(real_printer):
        def __init__(self, mode: object = real_printer.PrinterMode.HighResolution) -> None:
            super().__init__(mode)
            self.setOutputFormat(real_printer.OutputFormat.PdfFormat)
            self.setOutputFileName(str(output))

    monkeypatch.setattr(bridge_module, "QPrinter", PdfPrinter)
    assert bridge.printDocument("PDF", 2, 3, 1)
    printed = pymupdf.open(output)
    try:
        assert printed.page_count == 2
    finally:
        printed.close()


def test_qml_interface_boots() -> None:
    code = (
        "from pdftools.app import build_application\n"
        "app, engine, bridge, environment = build_application(['pdftools'], persist_settings=False)\n"
        "assert engine.rootObjects(), 'main.qml did not load'\n"
        "original = bridge.darkMode\n"
        "bridge.setDarkMode(not original)\n"
        "app.processEvents()\n"
        "assert engine.rootObjects(), 'main.qml unloaded after the theme change'\n"
        "bridge.setDarkMode(original)\n"
        "print('qml-ok')\n"
    )
    environment = dict(os.environ)
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["QT_QUICK_BACKEND"] = "software"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "qml-ok" in result.stdout


def test_qml_word_drop_and_pointer_text_selection(tmp_path: Path) -> None:
    docx = pytest.importorskip("docx")
    source = tmp_path / "dropped-notes.docx"
    document = docx.Document()
    document.add_paragraph("Dropped Word text should be selectable with the cursor.")
    document.save(source)

    code = (
        "import json\n"
        "from PySide6.QtCore import QCoreApplication, QEvent, QObject, QPointF, Qt\n"
        "from PySide6.QtQml import QQmlExpression\n"
        "from PySide6.QtQuick import QQuickItem\n"
        "from PySide6.QtTest import QTest\n"
        "from pdftools.app import build_application\n"
        "from pdftools.core.text import page_words\n"
        "app, engine, bridge, environment = build_application(['pdftools'], persist_settings=False)\n"
        "window = engine.rootObjects()[0]\n"
        "window.resize(1400, 900)\n"
        "window.show()\n"
        "QTest.qWait(300)\n"
        "url = " + repr(source.as_uri()) + "\n"
        "QQmlExpression(engine.rootContext(), window, 'handleDrop([' + json.dumps(url) + '])').evaluate()\n"
        "QTest.qWait(900)\n"
        "assert bridge.hasDocument\n"
        "assert bridge.isConvertedDocument\n"
        "assert bridge.docTitle == 'dropped-notes'\n"
        "assert window.property('mode') == 'editor'\n"
        "area = window.findChild(QQuickItem, 'pageArea')\n"
        "words = page_words(bridge.session.doc, 0)\n"
        "scale = area.width() / bridge.pageWidth\n"
        "first, last = words[0].box, words[-1].box\n"
        "start = area.mapToItem(None, QPointF((first.x + first.width / 2) * scale, (first.y + first.height / 2) * scale))\n"
        "end = area.mapToItem(None, QPointF((last.x + last.width / 2) * scale, (last.y + last.height / 2) * scale))\n"
        "QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start.toPoint())\n"
        "QTest.qWait(60)\n"
        "QTest.mouseMove(window, end.toPoint(), 50)\n"
        "QTest.qWait(60)\n"
        "QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end.toPoint())\n"
        "QTest.qWait(400)\n"
        "assert bridge.hasTextSelection, bridge.selectedText\n"
        "assert 'Dropped Word text' in bridge.selectedText, bridge.selectedText\n"
        "bar = window.findChild(QObject, 'selectionBar')\n"
        "assert bar.property('visible') and bar.property('opacity') > 0.9\n"
        "engine.deleteLater()\n"
        "QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)\n"
        "print('word-drop-ok')\n"
    )
    environment = dict(os.environ)
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["QT_QUICK_BACKEND"] = "software"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "word-drop-ok" in result.stdout


def test_qml_command_bar_hides_outside_editor(sample_pdf: Path) -> None:
    code = (
        "import json\n"
        "from PySide6.QtCore import QCoreApplication, QEvent, QObject\n"
        "from PySide6.QtQml import QQmlExpression\n"
        "from PySide6.QtTest import QTest\n"
        "from pdftools.app import build_application\n"
        "app, engine, bridge, environment = build_application(['pdftools'], persist_settings=False)\n"
        "window = engine.rootObjects()[0]\n"
        "window.show()\n"
        "QTest.qWait(400)\n"
        "assert bridge.openDocument(" + repr(str(sample_pdf)) + ")\n"
        "QTest.qWait(600)\n"
        "host = window.findChild(QObject, 'commandHost')\n"
        "bar = window.findChild(QObject, 'commandBar')\n"
        "assert host.property('visible'), 'command bar was not shown in the editor'\n"
        "window.setProperty('mode', 'combine')\n"
        "QTest.qWait(700)\n"
        "assert not bar.property('visible'), 'command bar stayed visible in combine mode'\n"
        "assert host.property('height') < 1\n"
        "# Dropping the currently open PDF must not add it twice.\n"
        "url = " + repr(sample_pdf.as_uri()) + "\n"
        "QQmlExpression(engine.rootContext(), window, 'handleDrop([' + json.dumps(url) + '])').evaluate()\n"
        "QTest.qWait(400)\n"
        "assert bridge.combineCount == 1, bridge.combineCount\n"
        "engine.deleteLater()\n"
        "QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)\n"
        "print('command-bar-ok')\n"
    )
    environment = dict(os.environ)
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["QT_QUICK_BACKEND"] = "software"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "command-bar-ok" in result.stdout


def test_qml_maximized_drag_keeps_pointer_on_title_bar() -> None:
    code = (
        "from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QRect, Qt\n"
        "from PySide6.QtQml import QQmlExpression\n"
        "from PySide6.QtTest import QTest\n"
        "from pdftools.app import build_application\n"
        "app, engine, bridge, environment = build_application(['pdftools'], persist_settings=False)\n"
        "window = engine.rootObjects()[0]\n"
        "window.show()\n"
        "QTest.qWait(400)\n"
        "QMetaObject.invokeMethod(window, 'toggleMaximizeAnimated', Qt.DirectConnection)\n"
        "QTest.qWait(500)\n"
        "assert window.property('windowMaximized')\n"
        "restore = QRect(100, 100, 1400, 600)\n"
        "window.setProperty('restoreGeometry', restore)\n"
        "QQmlExpression(engine.rootContext(), window, 'prepareWindowDrag(400)').evaluate()\n"
        "QTest.qWait(300)\n"
        "assert not window.property('windowMaximized')\n"
        "assert window.property('width') == 1400, window.property('width')\n"
        "assert window.property('height') == 600, window.property('height')\n"
        "assert window.property('y') < 100, 'window jumped to the old restore top'\n"
        "engine.deleteLater()\n"
        "QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)\n"
        "print('drag-ok')\n"
    )
    environment = dict(os.environ)
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["QT_QUICK_BACKEND"] = "software"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "drag-ok" in result.stdout


def test_qml_titlebar_click_does_not_restore_maximized() -> None:
    code = (
        "from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QPoint, Qt\n"
        "from PySide6.QtTest import QTest\n"
        "from pdftools.app import build_application\n"
        "app, engine, bridge, environment = build_application(['pdftools'], persist_settings=False)\n"
        "window = engine.rootObjects()[0]\n"
        "window.show()\n"
        "QTest.qWait(400)\n"
        "QMetaObject.invokeMethod(window, 'toggleMaximizeAnimated', Qt.DirectConnection)\n"
        "QTest.qWait(500)\n"
        "assert window.property('windowMaximized')\n"
        "QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, QPoint(700, 20))\n"
        "QTest.qWait(350)\n"
        "assert window.property('windowMaximized'), 'a single title-bar click restored the window'\n"
        "QTest.mouseDClick(window, Qt.LeftButton, Qt.NoModifier, QPoint(700, 20))\n"
        "QTest.qWait(450)\n"
        "assert not window.property('windowMaximized'), 'double click did not restore the window'\n"
        "engine.deleteLater()\n"
        "QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)\n"
        "print('titlebar-ok')\n"
    )
    environment = dict(os.environ)
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["QT_QUICK_BACKEND"] = "software"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "titlebar-ok" in result.stdout


def test_microsoft_store_python_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    from pdftools import app as app_module

    assert not app_module._is_microsoft_store_python()

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(
        sys,
        "executable",
        r"C:\Users\pawel\AppData\Local\Microsoft\WindowsApps\python.exe",
    )
    monkeypatch.setattr(
        sys,
        "base_prefix",
        r"C:\Program Files\WindowsApps\PythonSoftwareFoundation.Python.3.12",
    )
    assert app_module._is_microsoft_store_python()

    monkeypatch.setattr(sys, "executable", r"C:\Python312\python.exe")
    monkeypatch.setattr(sys, "base_prefix", r"C:\Python312")
    assert not app_module._is_microsoft_store_python()


def test_owner_only_protection_is_visible_and_saved(
    bridge: EditorBridge, tmp_path: Path, sample_pdf: Path
) -> None:
    source = PdfDocument.open(sample_pdf)
    protected = tmp_path / "owner-only.pdf"
    save_protected(
        source,
        protected,
        ProtectOptions(user_password="", owner_password="owner", allow_copy=False),
    )
    source.close()

    assert bridge.openDocument(str(protected))
    assert bridge.encrypted
    assert bridge.addNote(0, 320, 240, "Owner-only bridge edit")
    assert bridge.saveDocument()
    assert bridge.encrypted

    reopened = PdfDocument.open(protected)
    try:
        assert reopened.encrypted
        assert any("Owner-only bridge edit" in item.content for item in list_annotations(reopened))
    finally:
        reopened.close()


def test_failed_open_keeps_unsaved_document(bridge: EditorBridge, tmp_path: Path, sample_pdf: Path) -> None:
    assert bridge.addNote(0, 300, 220, "Unsaved thought")
    count = len(bridge.pageAnnotations)
    assert bridge.dirty

    source = PdfDocument.open(sample_pdf)
    locked = tmp_path / "locked.pdf"
    save_protected(source, locked, ProtectOptions(user_password="secret", owner_password="owner"))
    source.close()

    prompts: list[str] = []
    bridge.passwordRequired.connect(prompts.append)
    assert not bridge.openDocument(str(locked))
    assert prompts
    assert bridge.pageCount == 3
    assert bridge.docPath == str(sample_pdf)
    assert len(bridge.pageAnnotations) == count
    assert bridge.dirty


def test_export_and_compress(bridge: EditorBridge, tmp_path: Path) -> None:
    page_png = tmp_path / "page.png"
    assert bridge.exportPageImage(str(page_png), 96)
    assert page_png.exists()

    text_file = tmp_path / "doc.txt"
    assert bridge.exportText(str(text_file))
    assert "alpha" in text_file.read_text(encoding="utf-8")

    all_pages = tmp_path / "all"
    assert bridge.exportAllImages(str(all_pages), 72)
    assert len(list(all_pages.glob("*.png"))) == bridge.pageCount

    compressed = tmp_path / "small.pdf"
    assert bridge.compressTo(str(compressed), 130, 70, True)
    assert compressed.exists()


def test_protect_and_split(bridge: EditorBridge, tmp_path: Path) -> None:
    protected = tmp_path / "protected.pdf"
    assert bridge.protectTo(str(protected), "secret", "owner", {"print": True, "copy": False})
    assert protected.exists()

    extracted = tmp_path / "extract.pdf"
    assert bridge.extractPagesTo("1-2", str(extracted))
    assert extracted.exists()

    folder = tmp_path / "split"
    assert bridge.splitEveryTo(1, str(folder))
    assert len(list(folder.glob("*.pdf"))) == bridge.pageCount

    ranges = tmp_path / "ranges"
    assert bridge.splitRangesTo("1-2; 3", str(ranges))
    assert len(list(ranges.glob("*.pdf"))) == 2


def test_new_document_clears_old_state(bridge: EditorBridge) -> None:
    assert bridge.addNote(0, 300, 220, "Old note")
    assert bridge.search("alpha") == 3
    assert bridge.pageAnnotations
    assert bridge.newDocument("letter", 2)
    assert bridge.pageCount == 2
    assert bridge.currentPage == 0
    assert bridge.pageAnnotations == []
    assert bridge.searchResults == []
    assert bridge.dirty


def test_dark_mode_toggle(bridge: EditorBridge) -> None:
    original = bridge.darkMode
    changes: list[bool] = []
    bridge.darkModeChanged.connect(lambda: changes.append(True))

    bridge.toggleDarkMode()
    assert bridge.darkMode is not original
    assert changes

    bridge.setDarkMode(original)
    assert bridge.darkMode is original


def test_cursor_text_selection_mark_and_copy(bridge: EditorBridge) -> None:
    assert bridge.selectText(0, 50, 74, 520, 102) == 4
    assert bridge.hasTextSelection
    assert "alpha" in bridge.selectedText
    assert len(bridge.textSelectionRects) == 1

    assert bridge.copyTextSelection()
    assert "alpha" in QGuiApplication.clipboard().text()

    assert bridge.highlightTextSelection("#FFD84D", "highlight")
    assert not bridge.hasTextSelection
    assert any(item["kind"] == "Highlight" for item in bridge.pageAnnotations)

    assert bridge.selectText(0, 50, 74, 520, 102) == 4
    bridge.setCurrentPage(1)
    assert not bridge.hasTextSelection


def test_marker_snaps_to_text_and_falls_back(bridge: EditorBridge) -> None:
    before = len([item for item in bridge.pageAnnotations if item["kind"] == "Highlight"])
    assert bridge.markText(0, 50, 74, 520, 102, "highlight", "#B5F0B5")
    highlights = [item for item in bridge.pageAnnotations if item["kind"] == "Highlight"]
    assert len(highlights) == before + 1
    assert highlights[-1]["height"] < 40
    assert highlights[-1]["width"] > 100

    # Nothing beneath this drag: a rectangular highlight is still useful.
    assert bridge.markText(0, 60, 400, 300, 450, "highlight", "#B5F0B5")
    assert len([item for item in bridge.pageAnnotations if item["kind"] == "Highlight"]) == before + 2


def test_eraser_slot_removes_ink(bridge: EditorBridge) -> None:
    assert bridge.addInk(
        0,
        json.dumps([[[100, 300], [160, 320], [220, 300]]]),
        "#005FB8",
        3.0,
    )
    assert any(item["kind"] == "Ink" for item in bridge.pageAnnotations)
    assert bridge.eraseInk(0, json.dumps([[110, 305], [150, 312]]), 24) == 1
    assert not any(item["kind"] == "Ink" for item in bridge.pageAnnotations)


def test_eraser_miss_keeps_document_clean(bridge: EditorBridge) -> None:
    revision = bridge.revision
    assert not bridge.dirty
    assert bridge.eraseInk(0, json.dumps([[500, 700]]), 5) == 0
    assert bridge.revision == revision
    assert not bridge.dirty


def test_new_and_combine_flow(bridge: EditorBridge, tmp_path: Path, sample_pdf: Path) -> None:
    assert bridge.newDocument("a4", 2)
    assert bridge.pageCount == 2
    assert bridge.dirty

    assert bridge.combineAddFiles([str(sample_pdf), str(sample_pdf)]) == 2
    assert bridge.combineCount == 2
    assert all(item["pageCount"] == 3 for item in bridge.combineItems)
    bridge.combineSetPages(0, "1-2")
    bridge.combineMove(0, 1)
    bridge.combineRemove(0)
    assert bridge.combineCount == 1

    combined = tmp_path / "combined.pdf"
    assert bridge.combineCreate(str(combined))
    assert combined.exists()
    assert bridge.pageCount == 2
    assert bridge.combineCount == 0


def test_open_word_document_converts_text_layer(tmp_path: Path) -> None:
    docx = pytest.importorskip("docx")
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

    source = tmp_path / "meeting-notes.docx"
    document = docx.Document()
    document.add_heading("Meeting notes", level=1)
    document.add_paragraph("The budget was approved by the whole team.")
    document.add_paragraph("Next review is scheduled for Friday afternoon.")
    boxed = document.add_paragraph()
    boxed._p.append(
        parse_xml(
            f'<w:txbxContent {nsdecls("w")}><w:p><w:r><w:t>Word text box</w:t></w:r></w:p></w:txbxContent>'
        )
    )
    section = document.sections[0]
    header = section.header.paragraphs[0]
    header.text = "Word header"
    header._p.append(
        parse_xml(
            f'<w:txbxContent {nsdecls("w")}><w:p><w:r><w:t>Header text box</w:t></w:r></w:p></w:txbxContent>'
        )
    )
    section.footer.paragraphs[0].text = "Word footer"
    document.save(source)
    original_bytes = source.read_bytes()

    view = EditorBridge(persist_settings=False)
    assert view.canOpenDocument(str(source))
    assert view.openDocument(str(source))
    assert view.hasDocument
    assert view.docTitle == "meeting-notes"
    assert view.isConvertedDocument
    assert view.docPath == ""

    page_text = view.session.doc.page(0).get_text()
    assert "Word header" in page_text
    assert "Word footer" in page_text
    assert "Word text box" in page_text
    assert "Header text box" in page_text
    words = page_words(view.session.doc, 0)
    assert words
    left = min(word.box.x for word in words)
    top = min(word.box.y for word in words)
    right = max(word.box.x1 for word in words)
    bottom = max(word.box.y1 for word in words)
    assert view.selectText(0, left, top, right, bottom) == len(words)
    assert "approved by the whole team" in view.selectedText
    assert view.highlightTextSelection("#FFD84D")
    assert view.dirty
    assert not view.saveDocument()  # converted documents must be saved as a PDF

    saved = tmp_path / "meeting-notes.pdf"
    assert view.saveDocumentAs(str(saved))
    assert saved.exists()
    assert source.read_bytes() == original_bytes
    assert not view.isConvertedDocument
    assert Path(view.docPath).resolve() == saved.resolve()

    reopened = PdfDocument.open(saved)
    try:
        assert "approved by the whole team" in reopened.page(0).get_text()
    finally:
        reopened.close()


def test_open_other_text_bearing_documents(tmp_path: Path) -> None:
    from openpyxl import Workbook
    from pptx import Presentation
    from pptx.util import Inches

    markdown = tmp_path / "notes.md"
    markdown.write_text("# Notes\n\nMarkdown text is selectable.", encoding="utf-8")
    web = tmp_path / "page.html"
    web.write_text("<p>HTML text is selectable.</p>", encoding="utf-8")
    table = tmp_path / "table.csv"
    table.write_text("Name,Value\nAlpha,One\n", encoding="utf-8")

    slides = tmp_path / "slides.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    slide.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(1)).text_frame.text = (
        "Slide text is selectable."
    )
    presentation.save(slides)

    sheet = tmp_path / "sheet.xlsx"
    workbook = Workbook()
    workbook.active["A1"] = "Spreadsheet text is selectable"
    workbook.save(sheet)

    for source in (markdown, web, table, slides, sheet):
        view = EditorBridge(persist_settings=False)
        assert view.canOpenDocument(str(source)), source.name
        assert view.openDocument(str(source)), source.name
        assert view.isConvertedDocument, source.name
        assert page_words(view.session.doc, 0), source.name
        view.closeDocument()


def test_legacy_office_requires_libreoffice(tmp_path: Path) -> None:
    from pdftools.core.convert import find_soffice

    if find_soffice() is not None:
        pytest.skip("LibreOffice is installed, so legacy formats are openable")
    source = tmp_path / "old.doc"
    source.write_bytes(b"legacy placeholder")
    view = EditorBridge(persist_settings=False)
    assert view.isOpenableDocument(str(source))
    assert not view.canOpenDocument(str(source))
    assert not view.openDocument(str(source))
    assert not view.hasDocument


def test_word_footnote_text_is_included(tmp_path: Path) -> None:
    docx = pytest.importorskip("docx")
    from zipfile import ZIP_DEFLATED, ZipFile
    import xml.etree.ElementTree as ET

    source = tmp_path / "footnotes.docx"
    document = docx.Document()
    document.add_paragraph("Body paragraph with a footnote reference.")
    document.save(source)

    word_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    package_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    types_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    files["word/footnotes.xml"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:footnotes xmlns:w="{word_ns}">'
        '<w:footnote w:type="separator" w:id="-1"><w:p/></w:footnote>'
        '<w:footnote w:id="1"><w:p><w:r><w:t>Footnote text is selectable.</w:t>'
        "</w:r></w:p></w:footnote></w:footnotes>"
    ).encode("utf-8")

    root = ET.fromstring(files["[Content_Types].xml"])
    override = ET.SubElement(root, f"{{{types_ns}}}Override")
    override.set("PartName", "/word/footnotes.xml")
    override.set(
        "ContentType",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
    )
    files["[Content_Types].xml"] = ET.tostring(root, encoding="utf-8", xml_declaration=True)

    root = ET.fromstring(files["word/_rels/document.xml.rels"])
    relationship = ET.SubElement(root, f"{{{package_ns}}}Relationship")
    relationship.set("Id", "rIdFootnotes")
    relationship.set(
        "Type",
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes",
    )
    relationship.set("Target", "footnotes.xml")
    files["word/_rels/document.xml.rels"] = ET.tostring(
        root, encoding="utf-8", xml_declaration=True
    )

    with ZipFile(source, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)

    view = EditorBridge(persist_settings=False)
    assert view.openDocument(str(source))
    assert "Footnote text is selectable" in view.session.doc.page(0).get_text()


def test_open_plain_text_document_converts_to_untitled_pdf(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("Plain text with selectable wording for the cursor.", encoding="utf-8")

    view = EditorBridge(persist_settings=False)
    assert view.canOpenDocument(str(source))
    assert view.openDocument(str(source))
    assert view.isConvertedDocument
    assert view.docPath == ""
    assert view.pageCount == 1
    assert view.search("selectable") == 1
    assert view.selectedText == ""
