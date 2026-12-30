"""The room from above: which place gets how much light. No Home Assistant in here.

The plan is a square room of 4 x 4 m with 8 x 8 places. North is at the top. Every
window sits in the middle of its wall. Rooms are not like that, but distance and
direction count most, and a light sensor corrects the rest.
"""

from __future__ import annotations

from collections.abc import Iterable
from math import hypot
from typing import Any

from .light import AZIMUTH, NEEDED, Correction, Verdict, Window, judge, score, year

SIDE = 8
CELLS = SIDE * SIDE
STEP = 0.5


def place(windows: Iterable[str], cell: int) -> tuple[Window, ...]:
    """Return how the windows look from a place."""
    x = (cell % SIDE + 0.5) * STEP
    y = (cell // SIDE + 0.5) * STEP
    size, middle = SIDE * STEP, SIDE * STEP / 2
    seen = {
        "n": (y, x - middle),
        "e": (size - x, y - middle),
        "s": (size - y, middle - x),
        "w": (x, middle - y),
    }
    return tuple(Window(AZIMUTH[side], *seen[side]) for side in windows)


def light_at(
    windows: Iterable[str], cell: int, latitude: float, correction: Correction
) -> list[tuple[float, float, float]]:
    """Return the year of light at a place."""
    return year(place(windows, cell), latitude, correction)


def grid(
    windows: Iterable[str], need: str, latitude: float, correction: Correction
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
    best = max(range(CELLS), key=points.__getitem__) if windows else None
    return {"need": NEEDED[need], "cells": cells, "best": best}
