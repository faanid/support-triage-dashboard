"""Order reference extraction."""
from __future__ import annotations

import re

DIGIT_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
ORDER_REF_PATTERN = re.compile(r"(?<![\\w-])BZ-([0-9]+)(?![\\w-]|[./][0-9])", re.IGNORECASE)


def find_order_ref(text: str | None) -> str | None:
    """Return the first ``BZ-<digits>`` reference in ``text`` (upper-cased prefix)."""
    if not text:
        return None
    match = ORDER_REF_PATTERN.search(text.translate(DIGIT_TRANSLATION))
    if match is None:
        return None
    return f"BZ-{match.group(1)}"


def extract_order_ref(
    order_ref: str | None, body: str | None, *, subject: str | None = None
) -> str | None:
    """Use a valid explicit order ID, then search the subject and body."""
    explicit = ORDER_REF_PATTERN.fullmatch((order_ref or "").strip().translate(DIGIT_TRANSLATION))
    if explicit:
        return f"BZ-{explicit.group(1)}"
    return find_order_ref(subject) or find_order_ref(body)
