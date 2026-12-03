from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pdftools import updater


def _asset(
    name: str = "PDFTools-Setup-1.2.3.exe",
    *,
    updated_at: str = "2026-12-03T12:00:00Z",
    payload: bytes = b"installer",
) -> dict[str, object]:
    return {
        "name": name,
        "size": len(payload),
        "updated_at": updated_at,
        "browser_download_url": "https://github.com/Pablo1901/pdftools/releases/download/latest/" + name,
        "digest": "sha256:" + hashlib.sha256(payload).hexdigest(),
    }


def _release(*assets: dict[str, object], body: str = "What is new") -> dict[str, object]:
    return {
        "tag_name": "latest",
        "target_commitish": "abc1234",
        "published_at": "2026-01-01T00:00:00Z",
        "body": body,
        "assets": list(assets),
    }


def test_version_parsing_and_ordering() -> None:
    assert updater.parse_version("PDF Tools 1.2.3") == (1, 2, 3)
    assert updater.parse_version("v2.10.0-beta") == (2, 10, 0)
    assert updater.parse_version("latest") is None


def test_latest_release_finds_the_windows_installer() -> None:
    info = updater.latest_release_info(
        _release(
            {"name": "source.tar.gz", "browser_download_url": "https://example.test/a"},
            _asset(name="PDFTools-Setup-1.0.0.exe", updated_at="2026-01-01T00:00:00Z"),
            _asset(),
            body="Fixes and polish",
        )
    )
    assert info.version == "1.2.3"
    assert info.asset_name == "PDFTools-Setup-1.2.3.exe"
    assert info.size_label == "9 B"
    assert info.notes == "Fixes and polish"


def test_release_without_an_installer_is_an_error() -> None:
    with pytest.raises(updater.UpdaterError):
        updater.latest_release_info(_release({"name": "notes.txt"}))


def test_newer_version_wins_without_a_local_timestamp() -> None:
    info = updater.latest_release_info(_release(_asset()))
    assert updater.is_newer(info, "1.0.0", None)
    assert not updater.is_newer(info, "1.2.3", None)
    assert not updater.is_newer(info, "1.3.0", None)


def test_rolling_build_is_detected_from_the_build_commit() -> None:
    info = updater.latest_release_info(_release(_asset()))
    assert info.commit == "abc1234"
    assert updater.is_newer(info, "1.2.3", None, "abc1234") is False
    assert updater.is_newer(info, "1.2.3", None, "def5678") is True


def test_source_checkout_uses_the_asset_time() -> None:
    info = updater.latest_release_info(_release(_asset()))
    before = datetime(2026, 12, 3, 11, tzinfo=timezone.utc).timestamp()
    after = datetime(2026, 12, 3, 13, tzinfo=timezone.utc).timestamp()
    assert updater.is_newer(info, "1.2.3", before)
    assert not updater.is_newer(info, "1.2.3", after)


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._data = payload
        self.headers = {"Content-Length": str(len(payload))}

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self._data)
        chunk = self._data[:size]
        self._data = self._data[size:]
        return chunk

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: object) -> bool:
        return False


def test_download_verifies_the_checksum(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"a real installer payload" * 100
    info = updater.latest_release_info(_release(_asset(payload=payload)))
    monkeypatch.setattr(
        updater.urllib.request,
        "urlopen",
        lambda request, timeout=30: _FakeResponse(payload),
    )
    seen: list[tuple[int, int]] = []
    target = updater.download(
        info, tmp_path / "updates", progress=lambda done, total: seen.append((done, total))
    )
    assert target == tmp_path / "updates" / info.asset_name
    assert target.read_bytes() == payload
    assert seen
    assert seen[-1] == (len(payload), len(payload))


def test_download_can_be_cancelled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"installer" * 200
    info = updater.latest_release_info(_release(_asset(payload=payload)))
    monkeypatch.setattr(
        updater.urllib.request,
        "urlopen",
        lambda request, timeout=30: _FakeResponse(payload),
    )
    with pytest.raises(updater.UpdateCancelled):
        updater.download(info, tmp_path, cancelled=lambda: True)
    assert not (tmp_path / info.asset_name).exists()
    assert not (tmp_path / (info.asset_name + ".part")).exists()


def test_a_bad_checksum_leaves_no_installer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"installer"
    info = updater.latest_release_info(_release(_asset(payload=payload)))
    broken = updater.UpdateInfo(
        version=info.version,
        asset_name=info.asset_name,
        download_url=info.download_url,
        size=info.size,
        published_at=info.published_at,
        notes=info.notes,
        digest="sha256:" + "0" * 64,
    )
    monkeypatch.setattr(
        updater.urllib.request,
        "urlopen",
        lambda request, timeout=30: _FakeResponse(payload),
    )
    with pytest.raises(updater.UpdaterError):
        updater.download(broken, tmp_path)
    assert not (tmp_path / broken.asset_name).exists()
