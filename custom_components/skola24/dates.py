"""Stockholm dates and ISO weeks."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

_STOCKHOLM = ZoneInfo("Europe/Stockholm")


def today_stockholm(now: datetime | None = None) -> str:
    """Return today in Stockholm as YYYY-MM-DD."""
    moment = now.astimezone(_STOCKHOLM) if now else datetime.now(_STOCKHOLM)
    return moment.strftime("%Y-%m-%d")


def iso_week_from_ymd(ymd: str) -> tuple[int, int]:
    """Return (ISO week, ISO year) for a YYYY-MM-DD date."""
    year_s, month_s, day_s = ymd.split("-")
    year, week, _ = date(int(year_s), int(month_s), int(day_s)).isocalendar()
    return week, year


def service_date(raw: object) -> str | None:
    """
    Return a service call's date as YYYY-MM-DD, or None for today.

    Empty means today. A date object or YYYY-MM-DD is that day.
    """
    if raw in (None, ""):
        return None
    text = raw.isoformat()[:10] if hasattr(raw, "isoformat") else str(raw).strip()
    assert_ymd(text)
    return text


def assert_ymd(ymd: str) -> None:
    """Raise ValueError unless the text is a real YYYY-MM-DD date."""
    if len(ymd) != 10 or ymd[4] != "-" or ymd[7] != "-":
        raise ValueError("date must be YYYY-MM-DD")
    date.fromisoformat(ymd)
