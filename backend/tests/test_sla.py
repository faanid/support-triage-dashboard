from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from app.sla import HOLIDAYS, TEHRAN, business_hours_between, remaining_business_minutes
from app.urgency import is_urgent


def _utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def test_business_hours_within_one_day() -> None:
    # Monday 2026-10-26, 10:00 -> 13:30
    assert business_hours_between(_utc(2026, 10, 26, 10, 0), _utc(2026, 10, 26, 13, 30)) == 3.5


def test_business_hours_skip_weekend() -> None:
    # Wednesday 16:00 to Saturday 10:00 Tehran, across the Thu/Fri weekend.
    start = datetime(2026, 10, 21, 16, tzinfo=TEHRAN)
    end = datetime(2026, 10, 24, 10, tzinfo=TEHRAN)
    assert business_hours_between(start, end) == 2.0


def test_business_hours_empty_interval() -> None:
    t = _utc(2026, 10, 26, 10, 0)
    assert business_hours_between(t, t) == 0.0


@pytest.mark.parametrize(("start", "end", "hours"), [
    ((26, 5, 29), (26, 5, 30), 0),
    ((26, 5, 30), (26, 6, 30), 1),
    ((26, 12, 30), (26, 13, 30), 1),
    ((26, 13, 30), (26, 16, 30), 0),
    ((26, 12, 30), (27, 6, 30), 2),
    ((22, 5, 30), (24, 5, 30), 0),
])
def test_tehran_business_intervals(start, end, hours) -> None:
    assert business_hours_between(_utc(2026, 10, *start), _utc(2026, 10, *end)) == hours


@pytest.mark.parametrize("holiday", [
    "2026-03-21", "2026-03-22", "2026-03-23", "2026-03-24", "2026-04-01", "2026-04-02",
    "2026-04-14", "2026-05-28", "2026-06-04", "2026-06-05", "2026-06-26", "2026-06-27",
    "2026-08-06", "2026-08-14", "2026-08-16", "2026-08-23", "2026-09-01", "2026-11-15",
    "2026-12-24", "2027-01-07", "2027-01-25", "2027-02-11", "2027-03-01", "2027-03-11",
    "2027-03-12", "2027-03-20",
])
def test_readme_holidays_are_closed(holiday: str) -> None:
    day = date.fromisoformat(holiday)
    assert day in HOLIDAYS
    assert len(HOLIDAYS) == 26
    opens = datetime(day.year, day.month, day.day, 9, tzinfo=TEHRAN)
    assert business_hours_between(opens, opens + timedelta(hours=8)) == 0


@pytest.mark.parametrize(("seconds", "remaining", "urgent"), [
    (-60, 120, False),
    (119 * 60, 1, False),
    (119 * 60 + 59, 1, False),
    (120 * 60 - 0.000001, 1, False),
    (120 * 60, 0, True),
    (120 * 60 + 59, 0, True),
    (121 * 60, -1, True),
])
def test_countdown_and_urgency_agree_at_boundaries(seconds, remaining, urgent) -> None:
    received = _utc(2026, 10, 26, 5, 30)
    now = received + timedelta(seconds=seconds)
    assert remaining_business_minutes(received, now, 2) == remaining
    assert is_urgent("high", received.astimezone(TEHRAN), None, now, 2) is urgent


def test_configured_threshold_and_answered_late() -> None:
    received = _utc(2026, 10, 26, 5, 30)
    answer = received + timedelta(hours=3)
    now = received + timedelta(hours=2)
    assert remaining_business_minutes(received, now, 2.5) == 30
    assert not is_urgent("high", received, None, now, 2.5)
    assert not is_urgent("high", received, answer, now, 2)
    assert not is_urgent("high", received, answer, answer, 2)
