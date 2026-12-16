"""Business-hours arithmetic for the support SLA."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from math import ceil
from zoneinfo import ZoneInfo

import jdatetime

TEHRAN = ZoneInfo("Asia/Tehran")
BUSINESS_START = time(9, 0)
BUSINESS_END = time(17, 0)
BUSINESS_WEEKDAYS = frozenset({5, 6, 0, 1, 2})

# The 1405 support closures supplied in the README.
HOLIDAYS = frozenset(
    jdatetime.date(1405, month, day).togregorian()
    for month, day in (
        (1, 1), (1, 2), (1, 3), (1, 4), (1, 12), (1, 13), (1, 25),
        (3, 7), (3, 14), (3, 15), (4, 5), (4, 6), (5, 15), (5, 23), (5, 25),
        (6, 1), (6, 10), (8, 24), (10, 3), (10, 17), (11, 5), (11, 22),
        (12, 10), (12, 20), (12, 21), (12, 29),
    )
)


def is_business_day(day: date) -> bool:
    if isinstance(day, datetime):
        day = day.date()
    return day.weekday() in BUSINESS_WEEKDAYS and day not in HOLIDAYS


def _business_seconds_between(start: datetime, end: datetime) -> float:
    start = start.astimezone(timezone.utc)
    end = end.astimezone(timezone.utc)
    if end <= start:
        return 0.0

    elapsed = timedelta()
    local_start = start.astimezone(TEHRAN).date()
    local_end = end.astimezone(TEHRAN).date()
    for ordinal in range(local_start.toordinal(), local_end.toordinal() + 1):
        day = date.fromordinal(ordinal)
        if is_business_day(day):
            opens = datetime.combine(day, BUSINESS_START, TEHRAN).astimezone(timezone.utc)
            closes = datetime.combine(day, BUSINESS_END, TEHRAN).astimezone(timezone.utc)
            elapsed += max(timedelta(), min(end, closes) - max(start, opens))
    return elapsed.total_seconds()


def business_hours_between(start: datetime, end: datetime) -> float:
    """Number of business hours in the half-open interval ``[start, end)``."""
    return _business_seconds_between(start, end) / 3600


def remaining_business_minutes(received_at: datetime, now: datetime, sla_hours: float) -> int:
    """Signed minutes remaining, rounded up so zero starts at the SLA threshold."""
    return ceil((sla_hours * 3600 - _business_seconds_between(received_at, now)) / 60)
