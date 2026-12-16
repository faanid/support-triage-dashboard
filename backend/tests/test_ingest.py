from __future__ import annotations

from io import BytesIO, StringIO
from pathlib import Path

import pandas as pd
import pytest

from app.ingest import COLUMNS, load_messages


def test_loads_all_clean_rows(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert list(df["message_id"]) == ["M001", "M002", "M003", "M004"]
    assert "does not work" in df.loc[3, "body"]


def test_iso_timestamps_are_utc(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert df.loc[0, "received_at"] == pd.Timestamp("2026-10-26T08:00:00Z")
    assert str(df["received_at"].dt.tz) == "UTC"
    assert pd.isna(df.loc[1, "answered_at"])


def test_mixed_calendar_timestamps_and_blank_rows() -> None:
    csv = ",".join(COLUMNS) + "\n" + (
        "A,C,app,۱۴۰۵/۰۱/۲۶ 09:00,١٤٠٥/٠١/٢٦ 10:00,,body,, HIGH \n"
        ",,,,,,,,\n"
        "B,C,app,2026-04-15T09:00:00+03:30,2026-04-15 10:00:00,,body,,unknown\n"
        "C,C,app,1405/12/30 09:00,2026-02-30T10:00:00Z,,body,,high\n"
        "D,C,app,,,,body,,high\n"
        "E,C,app,2026-04-15,,,,,high\n"
        ", , , , , , , , \n"
    )
    source = BytesIO(csv.encode("utf-8-sig"))
    df = load_messages(source)
    assert not source.closed
    assert df.message_id.tolist() == ["A", "B", "C", "D", "E"]
    assert df.severity_hint.tolist()[:2] == ["high", "unknown"]
    assert df.received_at.iloc[:2].tolist() == [pd.Timestamp("2026-04-15T05:30:00Z")] * 2
    assert df.answered_at.iloc[:2].tolist() == [pd.Timestamp("2026-04-15T06:30:00Z")] * 2
    assert df.loc[2:, ["received_at", "answered_at"]].isna().all().all()


@pytest.mark.parametrize(("content", "error"), [
    ("message_id,body\n", "missing columns"),
    (",".join(COLUMNS + ["body"]) + "\n", "duplicate column"),
    (",".join(COLUMNS) + "\n,C,app,,,,text,,\n", "line 2 is missing message_id"),
    (",".join(COLUMNS) + "\nA,C,app,,,,text,,,extra\n", "line 2 has too many columns"),
])
def test_malformed_csv_is_reported(content: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        load_messages(StringIO(content))


def test_missing_trailing_fields_do_not_discard_a_message() -> None:
    df = load_messages(StringIO(",".join(COLUMNS) + "\nA,C,app\n"))
    assert df.message_id.tolist() == ["A"]
    assert pd.isna(df.received_at.iloc[0])
    assert pd.isna(df.answered_at.iloc[0])
