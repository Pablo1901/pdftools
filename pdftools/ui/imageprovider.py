"""Image provider that turns ``image://pdftools/page/...`` into page renders."""

from __future__ import annotations

import threading
from collections import OrderedDict

from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from pdftools.bridge import EditorBridge


class PageImageProvider(QQuickImageProvider):
    def __init__(self, bridge: EditorBridge) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._bridge = bridge
        self._cache: OrderedDict[str, QImage] = OrderedDict()
        self._lock = threading.Lock()
        self._limit = 24

    def requestImage(self, image_id, size, requested_size):  # noqa: N802 - Qt API
        key = str(image_id)
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None and not cached.isNull():
                self._cache.move_to_end(key)
                return cached

        data = b""
        try:
            parts = key.split("/")
            if len(parts) >= 5 and parts[0] == "page":
                index = int(parts[2])
                zoom = float(parts[3])
                dpr = float(parts[4])
                data = self._bridge.render_page_png(index, zoom, dpr)
        except Exception:
            data = b""

        image = QImage()
        if data:
            image.loadFromData(data, "PNG")
        if image.isNull():
            # Never cache a fallback: the URL may be requested before the document
            # is ready, and the same revision/zoom key must be able to render later.
            fallback = QImage(8, 8, QImage.Format.Format_RGB32)
            fallback.fill(0xFFFFFFFF)
            return fallback

        with self._lock:
            self._cache[key] = image
            self._cache.move_to_end(key)
            while len(self._cache) > self._limit:
                self._cache.popitem(last=False)
        return image
