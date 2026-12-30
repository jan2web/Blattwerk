"""When a reminder of a person is due next. No Home Assistant in here."""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, TypedDict

KINDS = ("once", "daily", "weekly", "monthly")


class Reminder(TypedDict):
    """One reminder as it is stored."""

    id: str
    plant: str
    text: str
    kind: str
    # Only weekly: 0 is Monday.
    days: list[int]
    # The day of "once" and the first day of "monthly".
    date: str
    time: str
    # Shown on the page until somebody ticks it.
    due: bool
    next: str | None


def _days(reminder: dict[str, Any], start: date) -> Iterator[date]:
    """Return the days of a reminder from a day on."""
    first = date.fromisoformat(reminder["date"])
    if reminder["kind"] == "once":
        if first >= start:
            yield first
    elif reminder["kind"] == "monthly":
        month = max(first, start).replace(day=1)
        while True:
            # The 31st becomes the last day of a short month.
            length = monthrange(month.year, month.month)[1]
            day = month.replace(day=min(first.day, length))
            if day >= max(first, start):
                yield day
            month += timedelta(days=length)
    else:
        for number in range(8):
            day = start + timedelta(days=number)
            if reminder["kind"] == "daily" or day.weekday() in reminder["days"]:
                yield day


def next_at(reminder: dict[str, Any], after: datetime) -> datetime | None:
    """Return the next moment later than `after`, which has the local time zone."""
    at = time.fromisoformat(reminder["time"])
    for day in _days(reminder, after.date()):
        moment = datetime.combine(day, at, after.tzinfo)
        if moment.astimezone(UTC) > after.astimezone(UTC):
            return moment
    return None
