"""End-to-end analysis pipeline shared by the API and the CLI."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import IO, Any

import pandas as pd

from .classify import classify_messages
from .config import CATEGORIES, Settings, get_settings
from .dedup import dedup_key, mark_duplicates
from .ingest import load_messages
from .orders import extract_order_ref
from .urgency import minutes_until_urgent


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        raise ValueError("expected an ISO-8601 timestamp")
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return ts.tz_convert("UTC").to_pydatetime()


def _iso(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).isoformat().replace("+00:00", "Z")


def enrich(df: pd.DataFrame, now: datetime, settings: Settings) -> pd.DataFrame:
    """Classify canonical messages and calculate the attention countdown."""
    df = df.copy()
    df["order_ref"] = [
        extract_order_ref(order_ref, body, subject=subject)
        for order_ref, subject, body in zip(df["order_ref"], df["subject"], df["body"])
    ]
    df["duplicate_of"] = mark_duplicates(df)

    canonical = df["duplicate_of"].isna()
    originals = df.loc[canonical]
    categories = classify_messages(originals)
    by_key = {
        dedup_key(customer, body): category
        for customer, body, category in zip(originals["customer_id"], originals["body"], categories)
    }
    df["category"] = categories
    resends = df.loc[~canonical]
    df.loc[~canonical, "category"] = [
        by_key[dedup_key(customer, body)] for customer, body in zip(resends["customer_id"], resends["body"])
    ]

    countdown = [
        minutes_until_urgent(hint, received, answered, now, settings.urgent_sla_business_hours)
        if is_canonical else None
        for is_canonical, hint, received, answered in zip(
            canonical, df["severity_hint"], df["received_at"], df["answered_at"]
        )
    ]
    df["business_minutes_left"] = pd.Series(countdown, index=df.index, dtype=object)
    df["is_urgent"] = [minutes is not None and minutes <= 0 for minutes in countdown]
    return df


def build_report(df: pd.DataFrame, include_details: bool = False) -> dict[str, Any]:
    unique = df[df["duplicate_of"].isna()]
    counts = unique["category"].value_counts()

    messages: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        item: dict[str, Any] = {
            "message_id": row.message_id,
            "category": row.category,
            "is_urgent": bool(row.is_urgent),
            "order_ref": row.order_ref,
            "duplicate_of": row.duplicate_of,
        }
        if include_details:
            item.update(
                {
                    "customer_id": row.customer_id,
                    "channel": row.channel,
                    "received_at": _iso(row.received_at),
                    "received_at_error": "missing_or_invalid_received_at" if pd.isna(row.received_at) else None,
                    "answered_at": _iso(row.answered_at),
                    "subject": row.subject,
                    "body": row.body,
                    "severity": row.severity_hint,
                    "severity_hint": row.severity_hint,
                    "business_minutes_left": row.business_minutes_left,
                }
            )
        messages.append(item)

    return {
        "total_unique_messages": int(len(unique)),
        "category_counts": {category: int(counts.get(category, 0)) for category in CATEGORIES},
        "urgent_message_ids": sorted(unique.loc[unique["is_urgent"], "message_id"].tolist()),
        "messages": messages,
    }


def analyze(
    source: str | Path | IO[bytes] | IO[str],
    now: datetime | None = None,
    settings: Settings | None = None,
    include_details: bool = False,
) -> dict[str, Any]:
    settings = settings or get_settings()
    now = now or datetime.now(timezone.utc)
    df = load_messages(source)
    df = enrich(df, now, settings)
    return build_report(df, include_details=include_details)
