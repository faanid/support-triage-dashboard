from __future__ import annotations

import pytest

from app.orders import extract_order_ref


def test_order_ref_from_field() -> None:
    assert extract_order_ref("BZ-48219", "") == "BZ-48219"


def test_order_ref_from_body_when_field_empty() -> None:
    assert extract_order_ref("", "my order bz-77310 is late") == "BZ-77310"
    assert extract_order_ref("", "no order mentioned") is None


def test_order_reference_priority_and_mixed_digits() -> None:
    assert extract_order_ref(" bz-۱۲٣4 ", "BZ-51", subject="Order BZ-٢۵.") == "BZ-1234"
    assert extract_order_ref("BZ-12abc", "BZ-51", subject="Order (BZ-٢۵).") == "BZ-25"
    assert extract_order_ref("see BZ-10", "Order BZ-٥۱.", subject="ABZ-12") == "BZ-51"


@pytest.mark.parametrize("text", ["ABZ-12", "BZ-123xyz", "BZ-12-34", "BZ-12.5",
                                 "BZ-12/34", "BZ--12", "BZ-12٣۴_", "BZ-"])
def test_malformed_order_ids_are_not_partially_matched(text: str) -> None:
    assert extract_order_ref(text, text, subject=text) is None
