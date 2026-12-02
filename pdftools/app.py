"""Application bootstrap for PDF Tools.

The UI is Qt Quick with the official FluentWinUI3 style, custom Fluent
surfaces and a real Windows 11 Mica backdrop where the host supports it.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QCoreApplication,
    QEvent,
    QObject,
    QPoint,
    QRect,
    Qt,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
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

    @Slot(int, int, bool, result=QRect)
    def screenRect(self, x: int, y: int, full: bool) -> QRect:
        """Geometry (or work area) of the screen under a window point.

        Window.screen in QML exposes sizes but not a geometry object, and the
        work-area origin matters when the Windows taskbar is on the left or top.
        """

        screen = QGuiApplication.screenAt(QPoint(int(x), int(y)))
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            return QRect(int(x), int(y), 1400, 900)
        return screen.geometry() if full else screen.availableGeometry()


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


def _palette(dark: bool = False) -> QPalette:
    """The application palette, used by native menus, pickers and popups."""

    palette = QPalette()
    if dark:
        palette.setColor(QPalette.ColorRole.Window, QColor("#202020"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#2C2C2C"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#262626"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#2C2C2C"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.BrightText, QColor("#FF99A4"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#4CC2FF"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#08131C"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#2C2C2C"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#9A9A9A"))
        palette.setColor(QPalette.ColorRole.Link, QColor("#4CC2FF"))
        return palette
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


def _apply_color_scheme(application: QGuiApplication, dark: bool) -> None:
    """Tell Qt about the scheme so controls and native dialogs match it."""

    try:
        hints = application.styleHints()
        if hasattr(hints, "setColorScheme"):
            hints.setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    except Exception:
        pass


_DLL_HANDLES: list[object] = []

_STORE_PYTHON_REMEDY = (
    "Install Python 3.12 from https://www.python.org/downloads/windows/ (or run: "
    "winget install -e --id Python.Python.3.12), close and reopen PowerShell, "
    "delete .venv, recreate it with the new py -3.12, and install "
    "requirements.txt again."
)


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
    try:
        _DLL_HANDLES.append(os.add_dll_directory(str(package)))
    except (AttributeError, OSError):
        pass


def build_application(
    argv: list[str],
    *,
    persist_settings: bool = True,
) -> tuple[QGuiApplication, QQmlApplicationEngine, EditorBridge, AppEnvironment]:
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
    icon = icon_path()
    if icon.exists():
        application.setWindowIcon(QIcon(str(icon)))

    # Parenting both to the application keeps the bridge alive while the QML
    # engine tears its scene down at shutdown; otherwise bindings can evaluate
    # against a deleted bridge and flood the console with null warnings.
    engine = QQmlApplicationEngine(application)
    engine.setOutputWarningsToStandardError(True)

    bridge = EditorBridge(parent=application, persist_settings=persist_settings)
    application.setPalette(_palette(bridge.darkMode))
    _apply_color_scheme(application, bridge.darkMode)

    def sync_theme() -> None:
        application.setPalette(_palette(bridge.darkMode))
        _apply_color_scheme(application, bridge.darkMode)

    bridge.darkModeChanged.connect(sync_theme)

    provider = PageImageProvider(bridge)
    engine.addImageProvider("pdftools", provider)

    environment = AppEnvironment(family, parent=application)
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
                + _STORE_PYTHON_REMEDY
            )
        raise RuntimeError("PDF Tools could not load its interface. See the QML warnings above.")
    return application, engine, bridge, environment


def _apply_windows_backdrop(window: QQuickWindow, dark: bool = False) -> bool:
    """Enable the Windows 11 Mica backdrop, corners and matching title bar."""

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

        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        immersive = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(immersive), ctypes.sizeof(immersive)
        )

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
    parser.add_argument("file", nargs="?", help="PDF or text-based document to open")
    parser.add_argument("--version", action="version", version=f"PDF Tools {__version__}")
    args, extra = parser.parse_known_args(raw)

    if _is_microsoft_store_python():
        print(
            "Warning: the Microsoft Store build of Python is not supported by "
            "PySide6. " + _STORE_PYTHON_REMEDY,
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
        if _apply_windows_backdrop(window, bridge.darkMode):
            environment.set_mica(True)
            window.setColor(QColor(0, 0, 0, 0))

        def sync_backdrop() -> None:
            if _apply_windows_backdrop(window, bridge.darkMode):
                environment.set_mica(True)
                window.setColor(QColor(0, 0, 0, 0))

        bridge.darkModeChanged.connect(sync_backdrop)

    if args.file:
        target = Path(args.file).expanduser()
        QTimer.singleShot(80, lambda: bridge.openDocument(str(target)))

    exit_code = application.exec()
    # Tear the QML scene down while the application is still alive. Popup
    # windows and scene-graph animations otherwise outlive it and Qt warns or
    # crashes while Python releases the last wrappers at interpreter shutdown.
    engine.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return exit_code


__all__ = ["AppEnvironment", "build_application", "main"]
