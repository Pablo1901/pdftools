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
