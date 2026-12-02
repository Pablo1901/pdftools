"""Locations of files shipped with PDF Tools."""

from __future__ import annotations

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
UI_DIR = PACKAGE_DIR / "ui" / "qml"


def font_path() -> Path:
    return ASSETS_DIR / "fonts" / "Inter.ttf"


def icon_path() -> Path:
    return ASSETS_DIR / "app_icon.svg"


__all__ = ["ASSETS_DIR", "PACKAGE_DIR", "UI_DIR", "font_path", "icon_path"]
