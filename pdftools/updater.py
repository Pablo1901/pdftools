"""Find, download and start the newest PDF Tools build from GitHub.

The updater talks only to the public GitHub API and the rolling ``latest``
release it points at, so a per-user installation can update itself without a
separate update service. It is deliberately Qt-free, which keeps it testable
without a running application.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

REPOSITORY = "Pablo1901/pdftools"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/latest"
RELEASES_PAGE_URL = f"https://github.com/{REPOSITORY}/releases/latest"
USER_AGENT = "PDFTools-Updater"

ProgressCallback = Callable[[int, int], None]
CancelCallback = Callable[[], bool]

_VERSION_PATTERN = re.compile(r"(\d+)\.(\d+)\.(\d+)")
_INSTALLER_PATTERN = re.compile(r"^PDFTools-Setup-(\d+\.\d+\.\d+)\.exe$", re.IGNORECASE)
_COMMIT_PATTERN = re.compile(r"^[0-9a-f]{7,64}$")


class UpdaterError(RuntimeError):
    """A message that the update dialog can show to the user."""


class UpdateCancelled(UpdaterError):
    """The user closed the dialog while the installer was downloading."""


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    asset_name: str
    download_url: str
    size: int
    published_at: str
    notes: str
    digest: str = ""
    commit: str = ""

    @property
    def size_label(self) -> str:
        return _size_label(self.size)


def _size_label(size: int) -> str:
    if size <= 0:
        return ""
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return ""


def _timestamp(value: str) -> float | None:
    """Parse a GitHub ISO-8601 timestamp into a POSIX timestamp."""

    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.timestamp()


def installed_mtime() -> float | None:
    """When the running copy was installed (or checked out), if known."""

    try:
        if getattr(sys, "frozen", False):
            target = Path(sys.executable)
        else:
            target = Path(__file__).resolve()
        return target.stat().st_mtime
    except OSError:
        return None


def parse_version(value: str) -> tuple[int, int, int] | None:
    """Return the first numeric ``major.minor.patch`` in a version string."""

    match = _VERSION_PATTERN.search(str(value or ""))
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def latest_release_info(payload: dict[str, object]) -> UpdateInfo:
    """Pick the Windows installer out of a GitHub ``latest`` release payload."""

    assets = payload.get("assets")
    if not isinstance(assets, list):
        assets = []
    installer: dict[str, object] | None = None
    version = ""
    best: tuple[tuple[int, int, int], float] | None = None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        match = _INSTALLER_PATTERN.match(name)
        if match is None:
            continue
        parsed = parse_version(match.group(1))
        if parsed is None:
            continue
        updated = _timestamp(str(asset.get("updated_at") or "")) or 0.0
        key = (parsed, updated)
        if best is None or key > best:
            best = key
            installer = asset
            version = match.group(1)
    if installer is None:
        raise UpdaterError("The newest GitHub release has no Windows installer yet.")

    name = str(installer.get("name") or "")
    if not name or "/" in name or "\\" in name:
        raise UpdaterError("GitHub returned an installer with an unsafe file name.")
    if parse_version(version) is None:
        raise UpdaterError("GitHub returned an installer with an unreadable version.")

    url = str(installer.get("browser_download_url") or "")
    if not url.startswith("https://"):
        raise UpdaterError("GitHub returned an unsafe download address.")

    size = int(installer.get("size") or 0)
    published_at = str(
        installer.get("updated_at")
        or installer.get("created_at")
        or payload.get("published_at")
        or ""
    )
    notes = str(payload.get("body") or "").strip()
    if len(notes) > 4000:
        notes = notes[:4000].rstrip() + "…"
    digest = str(installer.get("digest") or "")
    return UpdateInfo(
        version=version,
        asset_name=name,
        download_url=url,
        size=max(0, size),
        published_at=published_at,
        notes=notes,
        digest=digest,
        commit=str(payload.get("target_commitish") or "").strip(),
    )


def fetch_latest(timeout: float = 10.0) -> UpdateInfo:
    """Read the rolling GitHub ``latest`` release over HTTPS."""

    request = urllib.request.Request(
        LATEST_RELEASE_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise UpdaterError(f"GitHub rejected the update check (HTTP {exc.code}).") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdaterError("GitHub could not be reached. Check your connection and try again.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdaterError("GitHub returned an unreadable update response.") from exc
    if not isinstance(payload, dict):
        raise UpdaterError("GitHub returned an unreadable update response.")
    return latest_release_info(payload)


def is_newer(
    info: UpdateInfo,
    current_version: str,
    local_mtime: float | None,
    local_build: str = "",
) -> bool:
    """Whether a release is newer than this copy.

    Rolling builds keep the same version, so the build commit is compared next.
    Local source checkouts have no build commit; for those, the installer's
    upload time is compared with the copy on disk.
    """

    remote = parse_version(info.version)
    local = parse_version(current_version)
    if remote is None or local is None:
        return False
    if remote != local:
        return remote > local
    remote_build = info.commit.strip().lower()
    local_build = local_build.strip().lower()
    if (
        _COMMIT_PATTERN.match(remote_build)
        and _COMMIT_PATTERN.match(local_build)
    ):
        return remote_build != local_build
    if local_mtime is None:
        return False
    published = _timestamp(info.published_at)
    if published is None:
        return False
    return published > local_mtime


def download(
    info: UpdateInfo,
    folder: str | Path,
    progress: ProgressCallback | None = None,
    cancelled: CancelCallback | None = None,
) -> Path:
    """Download the installer into ``folder`` and verify it when possible."""

    if not info.download_url.startswith("https://"):
        raise UpdaterError("The installer is not served over HTTPS.")
    target = Path(folder) / info.asset_name
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")

    digest = hashlib.sha256()
    received = 0
    total = info.size
    request = urllib.request.Request(
        info.download_url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"},
    )
    try:
        try:
            response = urllib.request.urlopen(request, timeout=30)
        except urllib.error.HTTPError as exc:
            raise UpdaterError(f"GitHub refused the download (HTTP {exc.code}).") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise UpdaterError("The installer could not be downloaded.") from exc

        with response, partial.open("wb") as handle:
            header = response.headers.get("Content-Length") if response.headers else None
            if not total and header:
                total = int(header)
            while True:
                if cancelled is not None and cancelled():
                    raise UpdateCancelled("The update download was cancelled.")
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                digest.update(chunk)
                received += len(chunk)
                if progress is not None:
                    progress(received, total)

        if info.size and received != info.size:
            raise UpdaterError("The installer download was incomplete.")
        if info.digest.lower().startswith("sha256:"):
            expected = info.digest.split(":", 1)[1].strip().lower()
            if digest.hexdigest() != expected:
                raise UpdaterError("The installer did not match its GitHub checksum.")

        os.replace(partial, target)
        return target
    except BaseException:
        try:
            partial.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def launch_installer(path: str | Path) -> None:
    """Start the per-user Inno Setup installer without asking again."""

    if sys.platform != "win32":
        raise UpdaterError("Installing an update is only supported on Windows.")
    target = Path(path)
    if not target.is_file():
        raise UpdaterError("The downloaded installer is missing.")
    try:
        subprocess.Popen(
            [
                str(target),
                "/SILENT",
                "/SUPPRESSMSGBOXES",
                "/CLOSEAPPLICATIONS",
                "/NORESTART",
            ],
            close_fds=True,
        )
    except OSError as exc:
        raise UpdaterError(f"The installer could not be started: {exc}") from exc


__all__ = [
    "LATEST_RELEASE_URL",
    "RELEASES_PAGE_URL",
    "REPOSITORY",
    "UpdateCancelled",
    "UpdateInfo",
    "UpdaterError",
    "download",
    "fetch_latest",
    "installed_mtime",
    "is_newer",
    "latest_release_info",
    "launch_installer",
    "parse_version",
]
