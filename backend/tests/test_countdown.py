from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api import app
from app.llm import LLMClient

client = TestClient(app)


@pytest.mark.parametrize(("start", "now", "expected"), [
    ("2026-10-26T05:30:00Z", "2026-10-26T07:29:59Z", 1),
    ("2026-10-26T05:30:00Z", "2026-10-26T07:30:00Z", 0),
    ("2026-10-26T17:00:00+03:30", "2026-10-27T09:00:00+03:30", 120),
    ("2026-10-22T09:00:00+03:30", "2026-10-24T09:00:00+03:30", 120),
    ("2026-10-21T16:00:00+03:30", "2026-10-24T10:00:00+03:30", 0),
    ("2026-03-21T09:00:00+03:30", "2026-03-21T17:00:00+03:30", 120),
    ("2026-10-26T06:30:00Z", "2026-10-26T05:30:00Z", 120),
])
def test_calendar(start, now, expected, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://provider.invalid")
    monkeypatch.setattr(LLMClient, "__init__", Mock(side_effect=AssertionError))
    response = client.post("/api/countdown", json={"now": now, "messages": [{"message_id": "M", "received_at": start}]})
    assert response.status_code == 200
    assert response.json() == {"minutes_left": {"M": expected}}


def test_config_empty_and_invalid(monkeypatch):
    now = "2026-10-26T07:30:00Z"
    payload = {"now": now, "messages": []}
    assert client.post("/api/countdown", json=payload).json() == {"minutes_left": {}}
    payload["messages"].append({"message_id": "M", "received_at": now})
    monkeypatch.setenv("URGENT_SLA_BUSINESS_HOURS", "3")
    assert client.post("/api/countdown", json=payload).json() == {"minutes_left": {"M": 180}}
    monkeypatch.setenv("URGENT_SLA_BUSINESS_HOURS", "private-invalid-value")
    response = client.post("/api/countdown", json=payload)
    assert response.status_code == 503
    assert "private-invalid-value" not in response.text


NOW = "2026-10-26T07:30:00Z"
ROW = {"message_id": "M", "received_at": NOW}


@pytest.mark.parametrize(("now", "messages"), [
    (NOW, [ROW, ROW]), (NOW, [ROW] * 1001), ("invalid", []), ("2026-10-26T07:30:00", []),
    (NOW, [dict(ROW, received_at="2026-10-26")]), (NOW, [dict(ROW, message_id=" ")]),
    (NOW, [dict(ROW, received_at=123)]),
])
def test_invalid_countdown(now, messages):
    assert client.post("/api/countdown", json={"now": now, "messages": messages}).status_code == 422


def test_browser_draft_boundary(monkeypatch):
    generate = Mock(return_value={"message_id": "M", "language": "en", "draft": "", "blocked": True, "warnings": ["Unavailable"]})
    monkeypatch.setattr("app.api.generate", generate)
    response = client.options("/api/draft", headers={"Origin": "https://other.invalid",
                              "Access-Control-Request-Method": "POST"})
    assert response.status_code >= 400 and "access-control-allow-origin" not in response.headers
    for site in ("same-site", "cross-site"):
        assert client.post("/api/draft", json={"message_id": "M"}, headers={"Sec-Fetch-Site": site}).status_code == 403
    response = client.post("/api/draft", content='{"message_id":"M"}', headers={"Content-Type": "application/vnd.test+json"})
    assert response.status_code == 415
    generate.assert_not_called()
    assert client.post("/api/draft", json={"message_id": "M"}, headers={"Sec-Fetch-Site": "same-origin",
                       "Content-Type": "application/json; charset=utf-8"}).status_code == 200
    generate.assert_called_once()
