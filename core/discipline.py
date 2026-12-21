"""DISCIPLINE — Routine window awareness and contextual focus evaluation."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from .config import ItachiConfig


def _parse_hhmm(value: str) -> int:
    h, m = value.strip().split(":")
    return int(h) * 60 + int(m)


def evaluate_routine_window(config: ItachiConfig, now: datetime | None = None) -> dict[str, Any]:
    tz = ZoneInfo(config.owner_timezone)
    current = now.astimezone(tz) if now else datetime.now(tz)
    minutes = current.hour * 60 + current.minute

    p_start_str, p_end_str = config.personal_time.split("-")
    p_start, p_end = _parse_hhmm(p_start_str), _parse_hhmm(p_end_str)
    prep = _parse_hhmm(config.work_preparation_time)
    work_start = _parse_hhmm(config.work_start)
    focus_review = _parse_hhmm(config.focus_review_time)

    if config.recording_mode:
        window = "RECORDING_PROTECTED"
        allow_interrupt = False
    elif config.quiet_mode:
        window = "QUIET_MODE"
        allow_interrupt = False
    elif prep <= minutes < work_start:
        window = "WORK_PREPARATION"
        allow_interrupt = True
    elif p_start <= minutes < p_end:
        window = "PERSONAL_TIME"
        allow_interrupt = False
    elif work_start <= minutes < focus_review:
        window = "WORK_BRIEFING"
        allow_interrupt = True
    elif minutes >= focus_review:
        window = "ACTIVE_WORK"
        allow_interrupt = config.discipline_mode != "Disabled"
    else:
        window = "OFF_HOURS"
        allow_interrupt = False

    return {
        "local_time": current.strftime("%H:%M"),
        "date": current.strftime("%A, %d %b %Y"),
        "timezone": config.owner_timezone,
        "window": window,
        "discipline_mode": config.discipline_mode,
        "allow_proactive_interrupt": allow_interrupt,
    }
