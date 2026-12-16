"""Urgency rule for the support dashboard."""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from .sla import remaining_business_minutes


def minutes_until_urgent(
    severity_hint: str,
    received_at: datetime | None,
    answered_at: datetime | None,
    now: datetime,
    sla_hours: float,
) -> int | None:
    """Calculate the countdown for an unanswered high-severity message with a valid start."""
    if severity_hint != "high" or pd.notna(answered_at) or pd.isna(received_at):
        return None
    return remaining_business_minutes(received_at, now, sla_hours)


def is_urgent(
    severity_hint: str,
    received_at: datetime | None,
    answered_at: datetime | None,
    now: datetime,
    sla_hours: float,
) -> bool:
    remaining = minutes_until_urgent(severity_hint, received_at, answered_at, now, sla_hours)
    return remaining is not None and remaining <= 0
