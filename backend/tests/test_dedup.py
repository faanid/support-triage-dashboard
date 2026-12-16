from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.dedup import mark_duplicates, normalize_body
from app.ingest import load_messages


def test_normalize_body_whitespace_and_case() -> None:
    assert normalize_body("  Hello   THERE\n friend ") == "hello there friend"


def test_resent_message_marked_as_duplicate(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    dups = mark_duplicates(df)
    assert dups.tolist() == [None, None, "M001", None]


def test_same_text_from_different_customers_is_not_duplicate() -> None:
    df = pd.DataFrame(
        {
            "message_id": ["A", "B"],
            "customer_id": ["C1", "C2"],
            "body": ["Where is my parcel?", "Where is my parcel?"],
            "received_at": pd.to_datetime(["2026-10-26T08:00:00Z", "2026-10-26T08:05:00Z"]),
        }
    )
    assert mark_duplicates(df).tolist() == [None, None]


def test_earliest_valid_timestamp_then_export_position_wins() -> None:
    df = pd.DataFrame({
        "message_id": ["invalid", "later", "earliest", "tie", "undated", "undated-resend"],
        "customer_id": ["C1"] * 4 + ["C2"] * 2,
        "body": ["Persian: يك Café", " persian: یک cafe\u0301 "] * 3,
        "received_at": pd.to_datetime(
            [None, "2026-10-26T08:05:00Z", "2026-10-26T08:00:00Z", "2026-10-26T08:00:00Z", None, None],
            utc=True,
        ),
    }, index=[9, 8, 7, 6, 5, 4])
    assert mark_duplicates(df).tolist() == ["earliest", "earliest", None, "earliest", None, "undated"]


def test_missing_identity_blank_body_and_key_delimiters_do_not_merge() -> None:
    df = pd.DataFrame({
        "message_id": list("ABCDEF"),
        "customer_id": ["", " ", "C", "C", "x|y", "x"],
        "body": ["hello", "hello", "", "  ", "z", "y|z"],
        "received_at": [pd.Timestamp("2026-10-26T08:00:00Z")] * 6,
    })
    assert mark_duplicates(df).tolist() == [None] * 6
