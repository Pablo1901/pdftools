"""Consistency checks for the Windows packaging inputs.

The installer itself is built on Windows, but version drift, a missing icon or
a renamed build script should fail here instead of during a release.
"""

from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(
    r'__version__ = "([^"]+)"',
    (ROOT / "pdftools" / "__init__.py").read_text(encoding="utf-8"),
).group(1)


def test_installer_metadata_matches_the_app_version() -> None:
    iss = (ROOT / "packaging" / "windows" / "PDFTools.iss").read_text(encoding="utf-8")
    assert f'#define AppVersion "{VERSION}"' in iss
    assert "OutputBaseFilename=PDFTools-Setup-{#AppVersion}" in iss
    assert 'SetupIconFile=..\\..\\pdftools\\assets\\app_icon.ico' in iss

    version_info = (ROOT / "packaging" / "windows" / "version_info.txt").read_text(
        encoding="utf-8"
    )
    major, minor, patch = VERSION.split(".")
    assert f"filevers=({major}, {minor}, {patch}, 0)" in version_info
    assert f"StringStruct('ProductVersion', '{VERSION}')" in version_info


def test_windows_icon_is_a_multi_size_ico() -> None:
    data = (ROOT / "pdftools" / "assets" / "app_icon.ico").read_bytes()
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1)
    assert len(data) > 6 + count * 16

    sizes = set()
    for index in range(count):
        width = data[6 + index * 16] or 256
        height = data[7 + index * 16] or 256
        sizes.add((width, height))
    assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= sizes
    assert len(sizes) >= 5


def test_packaging_scripts_target_the_real_entry_point() -> None:
    spec = (ROOT / "packaging" / "PDFTools.spec").read_text(encoding="utf-8")
    assert "run.py" in spec
    assert 'collect_data_files("pdftools")' in spec
    assert "app_icon.ico" in spec

    workflow = (ROOT / ".github" / "workflows" / "windows-installer.yml").read_text(
        encoding="utf-8"
    )
    assert "packaging/PDFTools.spec" in workflow
    assert "packaging\\windows\\PDFTools.iss" in workflow
    assert "requirements-build.txt" in workflow

    script = (ROOT / "packaging" / "windows" / "build-installer.ps1").read_text(
        encoding="utf-8"
    )
    assert "packaging\\PDFTools.spec" in script
    assert "packaging\\windows\\PDFTools.iss" in script
