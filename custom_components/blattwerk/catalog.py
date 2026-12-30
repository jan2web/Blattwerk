"""The plant catalogue that comes with Blattwerk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NotRequired, TypedDict


class Species(TypedDict):
    """One plant of the catalogue."""

    id: str
    de: str
    en: str
    bot: str
    water: str
    alt: NotRequired[list[str]]


def load_catalog() -> dict[str, Species]:
    """Read the catalogue. Blocking."""
    path = Path(__file__).with_name("catalog.json")
    return {entry["id"]: entry for entry in json.loads(path.read_text("utf-8"))}
