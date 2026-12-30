"""The plant catalogue that comes with Blattwerk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NotRequired, TypedDict


class Species(TypedDict):
    """One plant of the catalogue. Where the values come from: docs/pflanzendaten.md."""

    id: str
    de: str
    en: str
    bot: str
    water: str
    alt: NotRequired[list[str]]
    # sun, bright, half or shade: the least light the plant is content with.
    light: str
    # humid, normal or dry.
    air: str
    # The soil in °C: lowest, and the ideal range.
    soil: list[int]
    # A cool and drier winter in °C, if the plant wants one.
    rest: NotRequired[list[int]]
    # Weeks between two feeds from spring to autumn, 0 for never.
    feed: int
    # The kind of soil, a key of the texts on the page.
    mix: str
    # Whether it is poisonous for cats and dogs. Missing: nothing reliable was found.
    pets: NotRequired[str]
    # How it is cut, one of care.PRUNING, and the month after its flowers if that counts.
    prune: str
    prune_month: NotRequired[int]
    # Years between two pots, 0 for never.
    repot: int
    # Large leaves that should be wiped in winter.
    dust: NotRequired[bool]
    # What only applies to this plant.
    tip_de: str
    tip_en: str


def load_catalog() -> dict[str, Species]:
    """Read the catalogue. Blocking."""
    path = Path(__file__).with_name("catalog.json")
    return {entry["id"]: entry for entry in json.loads(path.read_text("utf-8"))}
