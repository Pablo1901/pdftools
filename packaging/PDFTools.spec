# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for the Windows desktop build.

Build from the repository root:

    python -m PyInstaller --noconfirm --clean packaging/PDFTools.spec

The result is a one-folder application in ``dist/PDF Tools``. The Inno Setup
script in ``packaging/windows`` packages that folder into the installer.

Qt's QML modules are collected by PyInstaller's PySide6.QtQml hook, which is
why the app imports QtQml at start-up. ``pdftools`` package data (the QML
views, Inter font and Mica artwork) is added explicitly.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent
APP_ICON = ROOT / "pdftools" / "assets" / "app_icon.ico"
VERSION_FILE = ROOT / "packaging" / "windows" / "version_info.txt"
IS_WINDOWS = sys.platform == "win32"

datas = collect_data_files("pdftools")

# PyMuPDF's optional layout engine bundles ONNX models (~49 MB) and pulls in
# numpy; the app only reads text, pages and images, so keep it out of the
# installer. The modules stay importable-on-demand in source checkouts.
UNUSED_PYMUPDF_DATA = ("pymupdf/layout/", "pymupdf/mupdf-devel/")

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=["PySide6.QtSvg"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "numpy", "pandas", "yaml"],
    noarchive=False,
    optimize=0,
)


def _unused_data(entry: tuple[str, str, str]) -> bool:
    destination = entry[0].replace("\\", "/")
    return any(part in destination for part in UNUSED_PYMUPDF_DATA)


a.datas = [entry for entry in a.datas if not _unused_data(entry)]
a.binaries = [entry for entry in a.binaries if not _unused_data(entry)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PDF Tools",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(APP_ICON) if IS_WINDOWS else None,
    version=str(VERSION_FILE) if IS_WINDOWS else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PDF Tools",
)
