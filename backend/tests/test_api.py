from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.analysis import analyze, parse_now
from app.api import app
from app.ingest import COLUMNS
from app.llm import LLMClient

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_upload(sample_csv: Path) -> None:
    with sample_csv.open("rb") as fh:
        response = client.post(
            "/api/analyze",
            params={"now": "2026-10-26T12:00:00Z"},
            files={"file": ("export.csv", fh, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["total_unique_messages"] == 3
    assert body["messages"][0]["received_at"] == "2026-10-26T08:00:00Z"


def test_analysis_and_upload_do_not_call_llm_with_configured_provider(
    sample_csv: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_BASE_URL", "https://provider.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    forbidden = Mock(side_effect=AssertionError("analysis invoked the LLM"))
    monkeypatch.setattr(LLMClient, "__init__", forbidden)
    now = "2026-10-26T12:00:00Z"
    expected = analyze(sample_csv, now=parse_now(now))
    with sample_csv.open("rb") as stream:
        response = client.post("/api/analyze", params={"now": now},
                               files={"file": ("export.csv", stream, "text/csv")})
    forbidden.assert_not_called()
    assert response.status_code == 200
    assert response.json()["urgent_message_ids"] == expected["urgent_message_ids"] == ["M002"]


def test_upload_countdown_and_invalid_received_diagnostic() -> None:
    csv = ",".join(COLUMNS) + "\n" + (
        "A,C,app,invalid,,Password,Reset my password,,high\n"
        "B,C,app,2026-10-26T05:30:00Z,invalid,Payment,Charged twice,, HIGH \n"
        "C,C,app,2026-10-26T05:30:00Z,,Delivery,Parcel missing,,critical\n"
        "D,C,app,2026-10-26T06:30:00Z,,Payment,Charged twice,,high\n"
    )
    response = client.post("/api/analyze", params={"now": "2026-10-26T07:30:00Z"},
                           files={"file": ("export.csv", csv, "text/csv")})
    assert response.status_code == 200
    bad, overdue, unknown, resend = response.json()["messages"]
    assert bad["received_at"] is None
    assert bad["received_at_error"] == "missing_or_invalid_received_at"
    assert bad["business_minutes_left"] is None
    assert not bad["is_urgent"]
    assert overdue["received_at_error"] is None
    assert overdue["answered_at"] is None
    assert overdue["business_minutes_left"] == 0
    assert overdue["is_urgent"]
    assert unknown["severity_hint"] == "critical"
    assert unknown["business_minutes_left"] is None
    assert not unknown["is_urgent"]
    assert resend["duplicate_of"] == "B"
    assert resend["business_minutes_left"] is None
    assert not resend["is_urgent"]
