from __future__ import annotations

import json
from io import StringIO
from pathlib import Path

import pytest

from app.analysis import analyze, parse_now
from app.cli import main
from app.config import CATEGORIES
from app.ingest import COLUMNS


def test_category_counts_use_unique_messages(sample_csv: Path) -> None:
    report = analyze(sample_csv, now=parse_now("2026-10-26T10:00:00Z"))
    assert report["total_unique_messages"] == 3
    assert sum(report["category_counts"].values()) == 3
    assert report["category_counts"]["delivery"] == 1
    assert report["category_counts"]["account"] == 1


def test_cli_writes_output_schema(sample_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "out.json"
    assert main(["analyze", "--input", str(sample_csv), "--output", str(out),
                 "--now", "2026-10-26T12:00:00Z"]) == 0

    report = json.loads(out.read_text(encoding="utf-8"))
    assert set(report) == {"total_unique_messages", "category_counts",
                           "urgent_message_ids", "messages"}
    assert len(report["messages"]) == 4
    assert [row["message_id"] for row in report["messages"]] == ["M001", "M002", "M003", "M004"]
    assert report["category_counts"] == {
        "delivery": 1, "payment": 1, "refund": 0, "product_quality": 0, "account": 1, "other": 0,
    }
    first = report["messages"][0]
    assert set(first) == {"message_id", "category", "is_urgent", "order_ref", "duplicate_of"}
    assert first["order_ref"] == "BZ-10234"
    assert report["messages"][2]["duplicate_of"] == "M001"
    assert report["urgent_message_ids"] == ["M002"]


@pytest.mark.parametrize(("canonical_answer", "resend_answer", "urgent"), [
    ("", "2026-10-26T09:30:00Z", True),
    ("2026-10-26T09:30:00Z", "", False),
])
def test_canonical_answer_and_category_control_the_group(canonical_answer, resend_answer, urgent) -> None:
    source = StringIO(",".join(COLUMNS) + "\n" + (
        f"Resend,C,app,2026-10-26T06:00:00Z,{resend_answer},Please issue a refund,Same body,,high\n"
        f"First,C,email,2026-10-26T05:30:00Z,{canonical_answer},Charged twice,same body,,high\n"
    ))
    report = analyze(source, now=parse_now("2026-10-26T10:00:00Z"))
    assert report["total_unique_messages"] == 1
    resend, first = report["messages"]
    assert resend == {"message_id": "Resend", "category": "payment", "is_urgent": False,
                      "order_ref": None, "duplicate_of": "First"}
    assert first["is_urgent"] is urgent
    assert report["urgent_message_ids"] == (["First"] if urgent else [])


def test_cli_preserves_invalid_timestamp_row(tmp_path: Path) -> None:
    source = tmp_path / "input.csv"
    source.write_text(",".join(COLUMNS) + "\nA,C,web,invalid,,Tracking,Where is my order?,,high\n",
                      encoding="utf-8")
    output = tmp_path / "out.json"
    assert main(["analyze", "--input", str(source), "--output", str(output),
                 "--now", "2026-10-26T12:00:00Z"]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["messages"] == [{"message_id": "A", "category": "delivery", "is_urgent": False,
                                   "order_ref": None, "duplicate_of": None}]
    assert report["urgent_message_ids"] == []


def test_header_only_export_returns_zero_counts() -> None:
    report = analyze(StringIO(",".join(COLUMNS) + "\n"))
    assert report == {"total_unique_messages": 0, "category_counts": dict.fromkeys(CATEGORIES, 0),
                      "urgent_message_ids": [], "messages": []}
