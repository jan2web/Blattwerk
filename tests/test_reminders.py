"""Tests for the next time of a reminder."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.blattwerk.reminders import next_at

ZONE = ZoneInfo("Europe/Berlin")


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=ZONE)


def after(moment, kind, time="18:00", days=(), date="2026-12-30"):
    found = next_at(
        {"kind": kind, "time": time, "days": list(days), "date": date}, at(moment)
    )
    return found and found.replace(tzinfo=None).isoformat(" ", "minutes")


def test_once():
    assert after("2026-12-30 09:00", "once") == "2026-12-30 18:00"
    assert after("2026-12-30 18:00", "once") is None
    assert after("2026-12-30 09:00", "once", date="2026-12-29") is None


def test_daily_and_weekly():
    assert after("2026-12-30 17:59", "daily") == "2026-12-30 18:00"
    assert after("2026-12-30 18:00", "daily") == "2026-12-31 18:00"
    # The 30th of December 2026 is a Wednesday.
    assert after("2026-12-30 09:00", "weekly", days=[2]) == "2026-12-30 18:00"
    assert after("2026-12-30 19:00", "weekly", days=[2]) == "2027-01-06 18:00"
    assert after("2026-12-30 19:00", "weekly", days=[0, 4]) == "2027-01-01 18:00"
    assert after("2026-12-30 19:00", "weekly", days=[]) is None


def test_monthly_in_short_months():
    def following(moment):
        return after(moment, "monthly", date="2027-01-31")

    assert following("2026-12-30 09:00") == "2027-01-31 18:00"
    assert following("2027-01-31 19:00") == "2027-02-28 18:00"
    assert following("2027-02-28 19:00") == "2027-03-31 18:00"
    assert following("2027-03-31 19:00") == "2027-04-30 18:00"


@pytest.mark.parametrize("day", ["2027-03-28", "2027-10-31"])
def test_every_day_once_when_the_clocks_change(day):
    moment, seen = at(f"{day} 00:00") - timedelta(days=1), []
    for _ in range(3):
        moment = next_at(
            {"kind": "daily", "time": "02:30", "days": [], "date": day}, moment
        )
        seen.append(moment.date())
    assert len(set(seen)) == 3
    assert (seen[-1] - seen[0]).days == 2
