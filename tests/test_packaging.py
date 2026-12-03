"""Consistency checks for the Windows packaging inputs.

Windows CI builds, installs, launches and uninstalls the installer. Version
drift, a missing icon or a renamed build script should still fail here instead
of during a release.
"""

from __future__ import annotations

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
WORKFLOW = ROOT / ".github" / "workflows" / "windows-installer.yml"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_installer_version_comes_only_from_the_app() -> None:
    iss = _read(PACKAGING / "windows" / "PDFTools.iss")
    assert "#ifndef AppVersion" in iss
    assert "#error" in iss
    assert "#define AppVersion" not in iss
    assert "OutputBaseFilename=PDFTools-Setup-{#AppVersion}" in iss

    spec = _read(PACKAGING / "PDFTools.spec")
    assert '__version__ = "([^"]+)"' in spec
    assert "def version_resource()" in spec
    assert "StringStruct('ProductVersion', '{VERSION}')" in spec
    assert "version=str(version_resource()) if IS_WINDOWS else None" in spec

    script = _read(PACKAGING / "windows" / "build-installer.ps1")
    assert '"/DAppVersion=$version"' in script

    # A REG_NONE (ValueType: none) entry only creates the key, so the value
    # must be an explicit string for the Open with list to see it.
    assert (
        'Subkey: "Software\\Classes\\.pdf\\OpenWithProgids"; ValueType: string; '
        'ValueName: "PDFTools.Document"; ValueData: ""' in iss
    )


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


def test_the_workflow_builds_installs_and_publishes_the_installer() -> None:
    spec = _read(PACKAGING / "PDFTools.spec")
    assert "run.py" in spec
    assert 'collect_data_files("pdftools")' in spec
    assert "app_icon.ico" in spec

    workflow = _read(WORKFLOW)
    assert "packaging\\windows\\build-installer.ps1" in workflow
    # The build script owns the build so the pipeline is not duplicated.
    assert "packaging/PDFTools.spec" not in workflow
    assert "requirements-build.txt" not in workflow
    assert "Test the installer" in workflow
    assert "/VERYSILENT" in workflow
    assert "unins000.exe" in workflow
    assert "actions/upload-artifact" in workflow
    assert '"release", "create"' in workflow
    assert "gh release edit" in workflow
    assert "git/refs/tags/latest" in workflow
    assert "Windows protected your PC" in workflow
    # Tests must pass before the build is published.
    assert workflow.index("python -m pytest") < workflow.index("- name: Publish the installer")


def test_license_texts_ship_with_the_installer() -> None:
    licenses = ROOT / "licenses"
    expected = (
        "AGPL-3.0.txt",
        "LGPL-3.0.txt",
        "Pillow.txt",
        "MIT-python-docx.txt",
        "MIT-python-pptx.txt",
        "MIT-openpyxl.txt",
        "MIT-et_xmlfile.txt",
        "BSD-3-Clause-lxml.txt",
        "LGPL-2.1.txt",
        "OFL-1.1-Inter.txt",
        "PSF-2.0-Python.txt",
        "PyInstaller-bootloader.txt",
    )
    for name in expected:
        path = licenses / name
        assert path.is_file(), f"missing license text: {name}"
        assert path.stat().st_size > 500, f"suspiciously short license text: {name}"

    notices = _read(ROOT / "THIRD_PARTY_NOTICES.md")
    assert "licenses/LGPL-3.0.txt" in notices
    assert "licenses/AGPL-3.0.txt" in notices
    assert "licenses/LGPL-2.1.txt" in notices
    for path in licenses.glob("*.txt"):
        assert path.name in notices, f"{path.name} is not referenced in THIRD_PARTY_NOTICES.md"

    iss = _read(PACKAGING / "windows" / "PDFTools.iss")
    assert 'Source: "..\\..\\LICENSE"' in iss
    assert 'Source: "..\\..\\licenses\\*"' in iss
    assert 'DestDir: "{app}\\licenses"' in iss


def test_pyproject_takes_the_version_from_the_package() -> None:
    pyproject = _read(ROOT / "pyproject.toml")
    assert 'dynamic = ["version"]' in pyproject
    assert 'version = {attr = "pdftools.__version__"}' in pyproject
    assert '\nversion = "' not in pyproject


def test_the_build_records_its_commit_for_the_updater() -> None:
    script = _read(PACKAGING / "windows" / "build-installer.ps1")
    assert "PDFTOOLS_BUILD_SHA" in script
    assert "pdftools\\_build.py" in script

    workflow = _read(WORKFLOW)
    assert "PDFTOOLS_BUILD_SHA: ${{ github.sha }}" in workflow


def test_the_build_script_checks_the_frozen_bundle() -> None:
    script = _read(PACKAGING / "windows" / "build-installer.ps1")
    assert "packaging\\PDFTools.spec" in script
    assert "FluentWinUI3" in script
    assert "Inter.ttf" in script
    assert "default.docx" in script
    assert "default.pptx" in script
    assert "PyInstaller" in script
    assert "ISCC.exe" in script
