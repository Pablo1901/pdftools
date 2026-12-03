"""Page-range helpers shared by the print dialog and the bridge."""

from __future__ import annotations


def resolve_page_range(page_count: int, first: int = 1, last: int = 0) -> tuple[int, int]:
    """Clamp a one-based, inclusive page range to the document.

    ``last`` of zero means "the last page". A reversed or empty range is an
    error rather than a silent substitution, so the print dialog can explain it.
    """

    count = int(page_count)
    if count <= 0:
        raise ValueError("There are no pages to print.")
    start = int(first)
    if start < 1:
        start = 1
    if start > count:
        raise ValueError(f"Start at a page between 1 and {count}.")
    end = int(last)
    if end <= 0:
        end = count
    end = min(end, count)
    if end < start:
        raise ValueError("The last page must not come before the first page.")
    return start, end


__all__ = ["resolve_page_range"]
