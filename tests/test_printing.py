from __future__ import annotations

import pytest

from pdftools.printing import resolve_page_range


def test_the_default_range_is_the_whole_document() -> None:
    assert resolve_page_range(3, 1, 0) == (1, 3)
    assert resolve_page_range(3) == (1, 3)


def test_the_range_is_clamped_to_the_document() -> None:
    assert resolve_page_range(3, 2, 9) == (2, 3)
    assert resolve_page_range(3, 0, 2) == (1, 2)


def test_single_pages_and_reversed_ranges() -> None:
    assert resolve_page_range(3, 3, 0) == (3, 3)
    assert resolve_page_range(3, 3, 3) == (3, 3)
    with pytest.raises(ValueError):
        resolve_page_range(3, 3, 1)


def test_a_document_needs_at_least_one_page() -> None:
    with pytest.raises(ValueError):
        resolve_page_range(0)
    with pytest.raises(ValueError):
        resolve_page_range(3, 4, 0)
