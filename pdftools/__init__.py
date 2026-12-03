"""PDF Tools - a modern Windows 11 styled PDF workspace."""

__version__ = "1.1.0"
__app_name__ = "PDF Tools"

# Written by the Windows build so the updater can tell which commit this copy
# came from, even when a rolling build keeps the same version number.
__build_sha__ = ""
try:
    from pdftools._build import BUILD_SHA as __build_sha__
except Exception:
    pass
