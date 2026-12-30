"""The room from above: which place gets how much light. No Home Assistant in here.

The plan is a square room of 4 x 4 m with 8 x 8 places. A window can be at twelve
spots, three on every wall, counted clockwise from the top left. Windows side by side
are one wide window. Rooms are not like that, but distance and direction count most, and
a light sensor corrects the rest. So every window has its own direction: walls can be
slanted, although the plan does not show it.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from math import hypot
from typing import Any

from .light import NEEDED, Correction, Verdict, Window, judge, score, year

SIDE = 8
CELLS = SIDE * SIDE
STEP = 0.5
WINDOWS = 12
# So far the outer spots of a wall are away from its middle, in metres.
APART = 1.25
FACES = range(0, 360, 45)
# What a place loses for every place beside it that gets too much sun.
SUN_BESIDE = 0.2
# Beta 3 knew one window in the middle of a wall, and north was always at the top.
_BEFORE = {"n": (1, 0), "e": (4, 90), "s": (7, 180), "w": (10, 270)}

# Spot and direction in degrees of every window.
type Windows = Iterable[Sequence[int]]


def upgrade(room: dict[str, Any]) -> None:
    """Bring a room that was stored by an older version up to date."""
    room["windows"] = [
        list(_BEFORE[window]) if isinstance(window, str) else window
        for window in room["windows"]
    ]


def place(windows: Windows, cell: int) -> tuple[Window, ...]:
    """Return how the windows look from a place."""
    middle = SIDE * STEP / 2
    # To the right and down from the middle of the room.
    x = (cell % SIDE + 0.5) * STEP - middle
    y = (cell // SIDE + 0.5) * STEP - middle
    # For every wall: how far it is, and how far to the right of its middle.
    walls = ((middle + y, x), (middle - x, y), (middle - y, -x), (middle + x, -y))
    found = []
    for spot, faces in windows:
        distance, aside = walls[spot // 3]
        found.append(Window(faces, distance, aside - (spot % 3 - 1) * APART))
    return tuple(found)


def _beside(cell: int) -> list[int]:
    """Return the places left, right, above and below."""
    column = cell % SIDE
    found = [cell - 1] if column else []
    if column < SIDE - 1:
        found.append(cell + 1)
    return found + [other for other in (cell - SIDE, cell + SIDE) if 0 <= other < CELLS]


def light_at(
    windows: Windows,
    cell: int,
    latitude: float,
    correction: Correction,
) -> list[tuple[float, float, float]]:
    """Return the year of light at a place."""
    return year(place(windows, cell), latitude, correction)


def grid(
    windows: Windows,
    need: str,
    latitude: float,
    correction: Correction,
) -> dict[str, Any]:
    """Return light and verdict for every place, and the best place. Takes a moment."""
    windows = tuple(windows)
    cells = []
    points: list[float] = []
    for cell in range(CELLS):
        months = light_at(windows, cell, latitude, correction)
        verdict: Verdict = judge(need, months, latitude)
        near = min(
            (hypot(w.distance, w.aside) for w in place(windows, cell)), default=0
        )
        # Of two equal places the one nearer to the window wins.
        points.append(score(verdict) - near * 0.01)
        cells.append(
            {
                "kind": verdict.kind,
                "fits": verdict.fits,
                "winter": verdict.dark_winter,
                "months": [round(lux) for lux, _, _ in months],
            }
        )
    # Half a metre is quickly missed, so the best place does not border on burnt leaves.
    for cell in range(CELLS):
        sunny = sum(cells[n]["kind"] in ("much_sun", "burning") for n in _beside(cell))
        points[cell] -= SUN_BESIDE * sunny
    best = max(range(CELLS), key=points.__getitem__) if windows else None
    return {"need": NEEDED[need], "cells": cells, "best": best}
