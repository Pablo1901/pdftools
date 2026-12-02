"""Application bootstrap for PDF Tools.

The UI is Qt Quick with the official FluentWinUI3 style, custom Fluent
surfaces and a real Windows 11 Mica backdrop where the host supports it.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QIcon, QPalette
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtQml import QQmlApplicationEngine

from pdftools import __version__
from pdftools.assets import ASSETS_DIR, UI_DIR, font_path, icon_path
from pdftools.bridge import EditorBridge
from pdftools.ui.imageprovider import PageImageProvider


class AppEnvironment(QObject):
    """Small, immutable facts the QML layer needs from the host."""

    micaChanged = Signal()

    def __init__(self, font_family: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._mica = False
        self._assets = QUrl.fromLocalFile(str(ASSETS_DIR)).toString()
        self._font_family = font_family

    @Property(bool, notify=micaChanged)
    def mica(self) -> bool:
        return self._mica

    def set_mica(self, value: bool) -> None:
        value = bool(value)
        if value != self._mica:
            self._mica = value
            self.micaChanged.emit()

    @Property(str, constant=True)
    def assets(self) -> str:
        return self._assets

    @Property(str, constant=True)
    def fontFamily(self) -> str:
        return self._font_family

    @Property(str, constant=True)
    def platform(self) -> str:
        return sys.platform


def _install_font() -> str:
    path = font_path()
    family = "Inter"
    if path.exists():
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id >= 0:
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families:
                family = families[0]
    return family


def _light_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#F3F4F7"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#1B1B1B"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F7F8FA"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#1B1B1B"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#FAFAFB"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#1B1B1B"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#C42B1C"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#005FB8"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#1B1B1B"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8A8A8A"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#005FB8"))
    return palette


_DLL_HANDLES: list[object] = []


def _is_microsoft_store_python() -> bool:
    """True for the Microsoft Store build, which Qt for Python does not support."""

    if sys.platform != "win32":
        return False
    candidates = [sys.executable, getattr(sys, "base_prefix", "")]
    for candidate in candidates:
        value = os.path.normpath(candidate).casefold()
        if "\\windowsapps\\" in value or "pythonsoftwarefoundation" in value:
            return True
    return False


def _prepare_windows_qt_dlls() -> None:
    """Register PySide6's Qt DLL directories for QML plugin loading.

    PySide6 adds its package directory to PATH, but Qt's plugin loader can
    use Python's DLL search path instead. On Windows that mismatch shows up
    as "The specified module could not be found" for a style plugin whose
    Qt DLL is present but not on the restricted search path.
    """

    if sys.platform != "win32":
        return
    import PySide6

    package = Path(PySide6.__file__).resolve().parent
    for directory in (package, package / "plugins"):
        if not directory.is_dir():
            continue
        try:
            _DLL_HANDLES.append(os.add_dll_directory(str(directory)))
        except (AttributeError, OSError):
            pass
    os.environ["PATH"] = os.pathsep.join([str(package), os.environ.get("PATH", "")])


def build_application(argv: list[str]) -> tuple[QGuiApplication, QQmlApplicationEngine, EditorBridge, AppEnvironment]:
    """Create the app, engine, bridge and loaded QML root (without showing it)."""

    _prepare_windows_qt_dlls()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        QGuiApplication.highDpiScaleFactorRoundingPolicy()
    )
    application = QGuiApplication(argv)
    application.setApplicationName("PDF Tools")
    application.setApplicationDisplayName("PDF Tools")
    application.setOrganizationName("PDF Tools")
    application.setApplicationVersion(__version__)
    try:
        application.setDesktopFileName("pdftools")
    except Exception:
        pass

    QQuickStyle.setFallbackStyle("Basic")
    try:
        QQuickStyle.setStyle("FluentWinUI3")
    except Exception:
        pass

    family = _install_font()
    application.setFont(QFont(family, 9))
    application.setPalette(_light_palette())
    icon = icon_path()
    if icon.exists():
        application.setWindowIcon(QIcon(str(icon)))

    try:
        hints = application.styleHints()
        if hasattr(hints, "setColorScheme"):
            hints.setColorScheme(application.styleHints().colorScheme())
    except Exception:
        pass

    engine = QQmlApplicationEngine()
    engine.setOutputWarningsToStandardError(True)

    bridge = EditorBridge()
    provider = PageImageProvider(bridge)
    engine.addImageProvider("pdftools", provider)

    environment = AppEnvironment(family)
    context = engine.rootContext()
    context.setContextProperty("bridge", bridge)
    context.setContextProperty("AppEnv", environment)
    engine.addImportPath(str(UI_DIR))

    engine.load(QUrl.fromLocalFile(str(UI_DIR / "main.qml")))
    if not engine.rootObjects():
        if _is_microsoft_store_python():
            raise RuntimeError(
                "PDF Tools cannot load its Qt interface with the Microsoft Store "
                "build of Python; Qt for Python does not support that build. "
                "Install Python 3.12 from python.org (or run "
                "'winget install -e --id Python.Python.3.12'), delete .venv, "
                "recreate it, and install requirements.txt again."
            )
        raise RuntimeError("PDF Tools could not load its interface. See the QML warnings above.")
    return application, engine, bridge, environment


def _apply_windows_backdrop(window: QQuickWindow) -> bool:
    """Enable the Windows 11 Mica system backdrop and rounded corners."""

    if sys.platform != "win32":
        return False
    try:
        import ctypes

        hwnd = ctypes.c_void_p(int(window.winId()))
        dwmapi = ctypes.windll.dwmapi

        class Margins(ctypes.Structure):
            _fields_ = [
                ("cxLeftWidth", ctypes.c_int),
                ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int),
                ("cyBottomHeight", ctypes.c_int),
            ]

        # DWMWA_SYSTEMBACKDROP_TYPE = 38, DWMSBT_MAINWINDOW (Mica) = 2
        backdrop = ctypes.c_int(2)
        result = dwmapi.DwmSetWindowAttribute(
            hwnd, 38, ctypes.byref(backdrop), ctypes.sizeof(backdrop)
        )
        if result != 0:
            return False

        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        corners = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corners), ctypes.sizeof(corners))

        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20, light mode
        dark = ctypes.c_int(0)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))

        margins = Margins(-1, -1, -1, -1)
        dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
        return True
    except Exception:
        return False


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="pdftools",
        description="PDF Tools — a Fluent PDF editor for Windows.",
    )
    parser.add_argument("file", nargs="?", help="PDF document to open")
    parser.add_argument("--version", action="version", version=f"PDF Tools {__version__}")
    args, extra = parser.parse_known_args(raw)

    if _is_microsoft_store_python():
        print(
            "Warning: the Microsoft Store build of Python is not supported by "
            "PySide6. If the window fails to load, install Python 3.12 from "
            "python.org and recreate .venv.",
            file=sys.stderr,
        )

    try:
        application, engine, bridge, environment = build_application([sys.argv[0], *extra])
    except Exception as exc:
        print(f"PDF Tools failed to start: {exc}", file=sys.stderr)
        return 1

    window = engine.rootObjects()[0]
    if isinstance(window, QQuickWindow):
        window.show()
        if _apply_windows_backdrop(window):
            environment.set_mica(True)
            window.setColor(QColor(0, 0, 0, 0))

    if args.file:
        target = Path(args.file).expanduser()
        QTimer.singleShot(80, lambda: bridge.openDocument(str(target)))

    return application.exec()


__all__ = ["AppEnvironment", "build_application", "main"]
