"""HTTP API used by the dashboard frontend."""
from __future__ import annotations

import io
import math
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field
from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile

from .analysis import analyze, parse_now
from .drafts import draft_language, generate
from .config import get_settings
from .sla import remaining_business_minutes

app = FastAPI(title="Support Triage Dashboard", version="0.3.0")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze_upload(
    file: UploadFile = File(...),
    now: str | None = Query(default=None, description="ISO-8601 UTC timestamp"),
) -> dict[str, Any]:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="uploaded file is empty")
    try:
        reference_time = parse_now(now)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"invalid 'now': {exc}") from exc
    try:
        report = analyze(io.BytesIO(content), now=reference_time, include_details=True)
        for row in report["messages"]:
            row["draft_language"] = draft_language(row["subject"], row["body"])
        return report
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class CountdownMessage(BaseModel):
    message_id: str = Field(min_length=1, max_length=128, pattern=r"^\S(?:.*\S)?$")
    received_at: str = Field(max_length=64)


class CountdownRequest(BaseModel):
    now: str = Field(max_length=64)
    messages: list[CountdownMessage] = Field(max_length=1000)


def _aware_timestamp(value: str) -> datetime:
    try:
        stamp = datetime.fromisoformat(value)
        if stamp.tzinfo is None:
            raise ValueError
        return stamp
    except ValueError:
        raise HTTPException(422, "Expected a timezone-aware ISO timestamp") from None


@app.post("/api/countdown")
def countdown(req: CountdownRequest) -> dict[str, dict[str, int]]:
    now = _aware_timestamp(req.now)
    if len({m.message_id for m in req.messages}) != len(req.messages):
        raise HTTPException(422, "Duplicate message ID")
    try:
        hours = get_settings().urgent_sla_business_hours
        if not math.isfinite(hours * 3600) or hours <= 0:
            raise ValueError
    except (ValueError, OverflowError):
        raise HTTPException(503, "Countdown configuration unavailable") from None
    minutes = {}
    workdays = 0
    for msg in req.messages:
        start = _aware_timestamp(msg.received_at)
        workdays += max(0, (now.date() - start.date()).days + 1)
        if workdays > 1_000_000:
            raise HTTPException(422, "Countdown interval too large")
        try:
            minutes[msg.message_id] = remaining_business_minutes(start, now, hours)
        except OverflowError:
            raise HTTPException(422, "Timestamp outside supported range") from None
    return {"minutes_left": minutes}


class DraftRequest(BaseModel):
    message_id: str = Field(min_length=1, max_length=128, pattern=r"\S")
    customer_id: str | None = Field(default=None, max_length=128)
    subject: str = Field(default="", max_length=1024)
    body: str = Field(default="", max_length=12000)


@app.post("/api/draft")
def draft_reply(req: DraftRequest, request: Request) -> dict[str, Any]:
    if request.headers.get("sec-fetch-site", "").lower() in {"same-site", "cross-site"}:
        raise HTTPException(403, "Cross-origin draft request denied")
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "Expected application/json")
    return generate(req.message_id, req.subject, req.body)
