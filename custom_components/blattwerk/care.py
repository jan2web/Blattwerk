"""What a plant needs besides water, and when. No Home Assistant in here.

All seasons are written for the north. In the south every date is moved by half a year
first. Where the rules come from: docs/pflanzendaten.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

HALF_A_YEAR = timedelta(days=182)

# First month and number of months.
FEEDING = (3, 7)
REPOTTING = (3, 2)
# Shrubs before they sprout, climbers when they start to grow.
CUTTING = {"spring": (3, 2), "vine": (4, 2)}
PINCHING = (4, 5)
DUSTING = (11, 4)
RESTING = (11, 2)

PINCH_EVERY = timedelta(weeks=4)
DUST_EVERY = timedelta(days=60)
# Fresh soil feeds a plant for a while, and a new plant is left alone at first.
AFTER_REPOTTING = timedelta(weeks=6)
FIRST_FEED = timedelta(weeks=4)
SETTLING = timedelta(weeks=2)

TASKS = ("feed", "prune", "repot", "dust", "rest")
# How a plant is cut. "old" and "never" are no tasks, the care guide explains them.
PRUNING = ("spring", "vine", "pinch", "bloom", "spent", "old", "never")


@dataclass(frozen=True)
class Needs:
    """What the catalogue or a person says about the care of a plant."""

    # Weeks between two feeds, 0 for never.
    feed: int = 0
    prune: str = "old"
    # When it has flowered, for "bloom" and "spent".
    prune_month: int = 0
    # Years between two pots, 0 for never.
    repot: int = 0
    dust: bool = False
    rest: bool = False


def _season(today: date, months: tuple[int, int]) -> date | None:
    """Return the first day of a season if it is now."""
    first, length = months
    for year in (today.year, today.year - 1):
        start = date(year, first, 1)
        after = first - 1 + length
        end = date(year + after // 12, after % 12 + 1, 1)
        if start <= today < end:
            return start
    return None


def _once(
    today: date, months: tuple[int, int], last: date | None, added: date | None
) -> date | None:
    """Return since when something is due that is done once in a season."""
    start = _season(today, months)
    if start is None or (last and last >= start - SETTLING):
        return None
    since = max(start, added + SETTLING) if added else start
    return since if since <= today else None


def _repeated(
    today: date,
    months: tuple[int, int],
    last: date | None,
    added: date | None,
    every: timedelta,
    first: timedelta,
) -> date | None:
    """Return since when something is due that comes again within a season."""
    if (start := _season(today, months)) is None:
        return None
    if last:
        since = max(start, last + every)
    else:
        since = max(start, added + first) if added else start
    return since if since <= today else None


def due(
    needs: Needs,
    today: date,
    done: Mapping[str, str],
    added: str | None,
    latitude: float,
) -> list[dict[str, Any]]:
    """Return what is to do now. `done` has the last day of every task."""
    move = HALF_A_YEAR if latitude < 0 else timedelta()

    def moved(day: str | None) -> date | None:
        return date.fromisoformat(day) + move if day else None

    today += move
    new = moved(added)
    last = {task: moved(day) for task, day in done.items()}
    found: list[dict[str, Any]] = []

    def add(task: str, since: date | None, **more: Any) -> None:
        if since is not None:
            found.append({"task": task, "since": (since - move).isoformat(), **more})

    if needs.feed:
        every = timedelta(weeks=needs.feed)
        since = _repeated(
            today, FEEDING, last.get("feed"), new, every, FIRST_FEED
        )
        potted = last.get("repot")
        if since and potted:
            since = max(since, potted + AFTER_REPOTTING)
        if since and since <= today:
            # After this one the season is over.
            final = _season(today + every, FEEDING) is None
            add("feed", since, final=final)

    if needs.prune in CUTTING:
        since = _once(today, CUTTING[needs.prune], last.get("prune"), new)
        add("prune", since, how=needs.prune)
    elif needs.prune in ("bloom", "spent"):
        since = _once(today, (needs.prune_month, 2), last.get("prune"), new)
        add("prune", since, how=needs.prune)
    elif needs.prune == "pinch":
        since = _repeated(
            today, PINCHING, last.get("prune"), new, PINCH_EVERY, PINCH_EVERY
        )
        add("prune", since, how=needs.prune)

    if needs.repot:
        potted = last.get("repot")
        enough = timedelta(days=365 * needs.repot - 180)
        if potted is None or today - potted >= enough:
            add("repot", _once(today, REPOTTING, potted, new))
    if needs.dust:
        add(
            "dust",
            _repeated(today, DUSTING, last.get("dust"), new, DUST_EVERY, SETTLING),
        )
    if needs.rest:
        add("rest", _once(today, RESTING, last.get("rest"), None))
    return found
