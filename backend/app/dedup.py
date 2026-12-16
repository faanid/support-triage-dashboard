"""Duplicate detection: the same customer resending the same text."""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

_WHITESPACE = re.compile(r"\s+")
PERSIAN_LETTER_VARIANTS = str.maketrans("يك", "یک")


def normalize_body(text: str) -> str:
    """Canonical form of a message body used for duplicate comparison.

    Applies Unicode NFC composition, collapses runs of whitespace (spaces,
    tabs, newlines) to a single space, trims, and lower-cases. Arabic
    Yeh and Kaf are treated as their Persian keyboard equivalents.
    """
    text = unicodedata.normalize("NFC", text or "")
    text = _WHITESPACE.sub(" ", text)
    return text.strip().lower().translate(PERSIAN_LETTER_VARIANTS)


def dedup_key(customer_id: str, body: str) -> tuple[str, str] | None:
    customer = (customer_id or "").strip()
    normalized = normalize_body(body)
    return (customer, normalized) if customer and normalized else None


def mark_duplicates(df: pd.DataFrame) -> pd.Series:
    """Return a Series (aligned to ``df``) with the canonical message_id for
    duplicates and ``None`` for canonical messages.

    The earliest valid received timestamp wins. Ties and groups with no valid
    timestamps use file order.
    """
    keys = [dedup_key(c, b) for c, b in zip(df["customer_id"], df["body"])]
    order = df.assign(_key=keys, _pos=range(len(df))).sort_values(
        ["received_at", "_pos"], na_position="last"
    )

    canonical_for_key: dict[tuple[str, str], str] = {}
    duplicate_of = [None] * len(df)
    for pos, key, message_id in zip(order["_pos"], order["_key"], order["message_id"]):
        if key is not None:
            duplicate_of[pos] = canonical_for_key.get(key)
            canonical_for_key.setdefault(key, message_id)
    return pd.Series(duplicate_of, index=df.index, dtype=object)
