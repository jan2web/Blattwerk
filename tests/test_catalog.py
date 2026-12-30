"""The catalogue must be usable: complete, unique, with known watering types."""

from collections import Counter
import json
from pathlib import Path

import pytest

from custom_components.blattwerk import logic
from custom_components.blattwerk.catalog import load_catalog

ENTRIES = json.loads(
    (Path(logic.__file__).with_name("catalog.json")).read_text("utf-8")
)


def test_size_and_ids():
    assert len(ENTRIES) >= 150
    assert len(load_catalog()) == len(ENTRIES)


@pytest.mark.parametrize("field", ["id", "de", "en", "bot"])
def test_unique(field):
    counted = Counter(entry[field].lower() for entry in ENTRIES)
    assert [name for name, count in counted.items() if count > 1] == []


def test_complete():
    for entry in ENTRIES:
        assert set(entry) - {"alt"} == {"id", "de", "en", "bot", "water"}
        assert all(entry.values()), entry
        assert entry["water"] in logic.WATERING, entry


def test_examples_from_the_design():
    water = {entry["de"]: entry["water"] for entry in ENTRIES}
    assert water["Aloe vera"] == "dry_out"
    assert water["Monstera"] == "dry_well"
    assert water["Einblatt"] == "light"
    assert water["Basilikum"] == "moist"
    assert water["Orchidee"] == "calendar"
