"""Tests for the care through the year."""

from datetime import date, timedelta

import pytest

from custom_components.blattwerk.care import Needs, due

NORTH, SOUTH = 51, -33


def tasks(needs, day, done=None, added=None, latitude=NORTH):
    found = due(needs, date.fromisoformat(day), done or {}, added, latitude)
    return [task["task"] for task in found]


def year_of(needs, latitude=NORTH, start="2027-01-01"):
    """Live a year and tick everything at once. Returns the days by task."""
    day, done, days = date.fromisoformat(start), {}, {}
    for _ in range(365):
        for task in due(needs, day, done, None, latitude):
            done[task["task"]] = day.isoformat()
            days.setdefault(task["task"], []).append(day)
        day += timedelta(days=1)
    return days


def test_feeding_rests_in_winter():
    days = year_of(Needs(feed=4))["feed"]
    assert days[0] == date(2027, 3, 1)
    assert days[-1].month == 9
    assert {(b - a).days for a, b in zip(days, days[1:], strict=False)} == {28}
    assert year_of(Needs()) == {}


def test_the_last_feed_is_announced():
    def final(day):
        return due(Needs(feed=4), date.fromisoformat(day), {}, None, NORTH)[0]["final"]

    assert (final("2027-05-01"), final("2027-09-10")) == (False, True)


def test_fresh_soil_feeds_for_a_while():
    assert tasks(Needs(feed=2), "2027-04-20", {"repot": "2027-03-20"}) == []
    assert tasks(Needs(feed=2), "2027-05-01", {"repot": "2027-03-20"}) == ["feed"]


@pytest.mark.parametrize(
    ("needs", "task", "first"),
    [
        (Needs(prune="spring"), "prune", date(2027, 3, 1)),
        (Needs(prune="vine"), "prune", date(2027, 4, 1)),
        (Needs(prune="bloom", prune_month=7), "prune", date(2027, 7, 1)),
        (Needs(prune="spent", prune_month=12), "prune", date(2027, 1, 1)),
        (Needs(rest=True), "rest", date(2027, 11, 1)),
    ],
)
def test_once_a_season(needs, task, first):
    days = year_of(needs)
    assert days[task][0] == first
    assert len(days[task]) == (2 if first.month == 1 else 1)


def test_repeated_through_the_season():
    assert len(year_of(Needs(prune="pinch"))["prune"]) == 6
    assert [d.month for d in year_of(Needs(dust=True))["dust"]] == [1, 11, 12]
    assert [d.month for d in year_of(Needs(dust=True), start="2027-06-01")["dust"]] == [11, 12, 2]


def test_no_tasks_for_leaves_that_just_get_old():
    assert year_of(Needs(prune="old")) == year_of(Needs(prune="never")) == {}


def test_repotting_after_years():
    needs = Needs(repot=2)
    assert tasks(needs, "2027-03-10") == ["repot"]
    assert tasks(needs, "2027-08-10") == []
    assert tasks(needs, "2028-03-10", {"repot": "2027-03-10"}) == []
    # A year earlier or later in spring does not matter.
    assert tasks(needs, "2029-03-01", {"repot": "2027-04-20"}) == ["repot"]


def test_a_new_plant_is_left_alone_at_first():
    needs = Needs(feed=4, prune="spring", repot=2, dust=True)
    assert tasks(needs, "2027-03-20", added="2027-03-18") == []
    assert tasks(needs, "2027-04-02", added="2027-03-18") == ["prune", "repot"]
    assert tasks(needs, "2027-04-16", added="2027-03-18") == ["feed", "prune", "repot"]


def test_seasons_of_the_south():
    days = year_of(Needs(feed=4, rest=True), SOUTH)
    assert {d.month for d in days["feed"]} <= {8, 9, 10, 11, 12, 1, 2, 3, 4}
    assert days["rest"][0].month in (4, 5)
    assert due(Needs(feed=4), date(2027, 10, 1), {}, None, SOUTH)[0]["since"] < "2027-10-01"
