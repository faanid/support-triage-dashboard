"""Loading the support-system CSV export into a DataFrame."""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import IO

import jdatetime
import pandas as pd

from .orders import DIGIT_TRANSLATION
from .sla import TEHRAN

COLUMNS: list[str] = [
    "message_id",
    "customer_id",
    "channel",
    "received_at",
    "answered_at",
    "subject",
    "body",
    "order_ref",
    "severity_hint",
]


_JALALI_TIMESTAMP = re.compile(r"([0-9]{4})/([0-9]{2})/([0-9]{2}) ([0-9]{2}):([0-9]{2})")


def _parse_timestamp(value: str) -> datetime | None:
    value = value.strip().translate(DIGIT_TRANSLATION)
    match = _JALALI_TIMESTAMP.fullmatch(value)
    try:
        if match:
            year, month, day, hour, minute = map(int, match.groups())
            local = jdatetime.date(year, month, day).togregorian()
            timestamp = datetime(local.year, local.month, local.day, hour, minute)
        elif "T" in value or "t" in value or " " in value:
            timestamp = datetime.fromisoformat(value)
        else:
            return None
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=TEHRAN)
            # A local wall time during a historical DST gap did not occur.
            if timestamp.astimezone(timezone.utc).astimezone(TEHRAN) != timestamp:
                return None
        return timestamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def parse_timestamps(values: pd.Series) -> pd.Series:
    """Parse export timestamps and keep missing or invalid values as NaT."""
    return pd.Series(
        [_parse_timestamp(value) for value in values],
        index=values.index,
        dtype="datetime64[us, UTC]",
    )


def _read_rows(source: IO[str]) -> pd.DataFrame:
    reader = csv.reader(source, strict=True)
    try:
        header = next(reader, [])
        if header:
            header[0] = header[0].removeprefix("\ufeff")
        missing = [column for column in COLUMNS if column not in header]
        if missing:
            raise ValueError(f"export is missing columns: {', '.join(missing)}")
        if len(set(header)) != len(header):
            raise ValueError("export has duplicate column names")

        id_index = header.index("message_id")
        rows = []
        for row in reader:
            if not any(value.strip() for value in row):
                continue
            if id_index >= len(row) or not row[id_index].strip():
                raise ValueError(f"export row ending at line {reader.line_num} is missing message_id")
            if len(row) > len(header):
                raise ValueError(f"export row ending at line {reader.line_num} has too many columns")
            rows.append(row + [""] * (len(header) - len(row)))
    except csv.Error as exc:
        raise ValueError(f"malformed CSV near line {reader.line_num}: {exc}") from exc
    return pd.DataFrame(rows, columns=header)[COLUMNS]


def load_messages(source: str | Path | IO[bytes] | IO[str]) -> pd.DataFrame:
    """Read a support export and return one row per message, in file order."""
    if isinstance(source, (str, Path)):
        with open(source, encoding="utf-8-sig", newline="") as stream:
            df = _read_rows(stream)
    elif isinstance(source.read(0), bytes):
        stream = io.TextIOWrapper(source, encoding="utf-8-sig", newline="")
        try:
            df = _read_rows(stream)
        finally:
            stream.detach()
    else:
        df = _read_rows(source)
    for col in ("message_id", "customer_id", "channel", "order_ref", "severity_hint"):
        df[col] = df[col].str.strip()
    df["severity_hint"] = df["severity_hint"].str.lower()

    df["received_at"] = parse_timestamps(df["received_at"])
    df["answered_at"] = parse_timestamps(df["answered_at"])
    return df
