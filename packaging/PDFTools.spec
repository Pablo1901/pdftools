# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for the Windows desktop build.

Build from the repository root:

    python -m PyInstaller --noconfirm --clean packaging/PDFTools.spec

The result is a one-folder application in ``dist/PDF Tools``. The Inno Setup
script in ``packaging/windows`` packages that folder into the installer.

Qt's QML modules are collected by PyInstaller's PySide6.QtQml hook, which is
why the app imports QtQml at start-up. ``pdftools`` package data (the QML
views, Inter font and Mica artwork) is added explicitly. The Windows version
resource is generated from ``pdftools.__version__`` so the version has one
source.
"""

import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent
APP_ICON = ROOT / "pdftools" / "assets" / "app_icon.ico"
IS_WINDOWS = sys.platform == "win32"

VERSION = re.search(
    r'__version__ = "([^"]+)"',
    (ROOT / "pdftools" / "__init__.py").read_text(encoding="utf-8"),
).group(1)

datas = collect_data_files("pdftools")

# PyMuPDF's optional layout engine bundles ONNX models (~49 MB) and pulls in
# numpy; the app only reads text, pages and images, so keep it out of the
# installer. The modules stay importable-on-demand in source checkouts.
UNUSED_PYMUPDF_DATA = ("pymupdf/layout/", "pymupdf/mupdf-devel/")


def version_resource() -> Path:
    """Write the Windows version resource for the app's single version."""

    major, minor, patch = (int(part) for part in VERSION.split("."))
    target = Path(workpath) / "version_info.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, 0),
    prodvers=({major}, {minor}, {patch}, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'PDF Tools contributors'),
        StringStruct('FileDescription', 'PDF Tools - a Fluent PDF editor'),
        StringStruct('FileVersion', '{VERSION}'),
        StringStruct('InternalName', 'PDF Tools'),
        StringStruct('LegalCopyright', 'MIT licensed; bundled components keep their own licenses'),
        StringStruct('OriginalFilename', 'PDF Tools.exe'),
        StringStruct('ProductName', 'PDF Tools'),
        StringStruct('ProductVersion', '{VERSION}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""",
        encoding="utf-8",
    )
    return target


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
    version=str(version_resource()) if IS_WINDOWS else None,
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
