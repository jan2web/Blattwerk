"""The catalogue must be usable: complete, unique, with known watering types."""

from collections import Counter
import importlib.util
import json
from pathlib import Path

import pytest

from custom_components.blattwerk import care, logic, room_logic
from custom_components.blattwerk.catalog import load_catalog

ENTRIES = json.loads(
    (Path(logic.__file__).with_name("catalog.json")).read_text("utf-8")
)


def test_size_and_ids():
    assert len(ENTRIES) >= 280
    assert len(load_catalog()) == len(ENTRIES)


@pytest.mark.parametrize("field", ["id", "de", "en", "bot"])
def test_unique(field):
    counted = Counter(entry[field].lower() for entry in ENTRIES)
    assert [name for name, count in counted.items() if count > 1] == []


def test_complete():
    optional = {"alt", "rest", "pets", "prune_month", "dust"}
    for entry in ENTRIES:
        assert set(entry) - optional == {
            *("id", "de", "en", "bot", "water", "light", "air", "soil"),
            *("feed", "mix", "prune", "repot", "tip_de", "tip_en"),
        }, entry
        assert all(value or key in ("feed", "repot") for key, value in entry.items()), entry
        assert entry["water"] in logic.WATERING, entry
        assert entry["light"] in room_logic.LIGHT_NEEDED, entry
        assert entry["air"] in room_logic.AIR_NEEDED, entry
        assert entry.get("pets", "safe") in ("toxic", "safe"), entry
        assert entry["feed"] in (0, 2, 4, 8), entry
        assert entry["prune"] in care.PRUNING, entry
        assert ("prune_month" in entry) == (entry["prune"] in ("bloom", "spent")), entry
        assert entry.get("prune_month", 1) in range(1, 13), entry
        assert entry["repot"] in range(5), entry
        assert entry.get("dust", True) is True, entry


def test_temperatures():
    for entry in ENTRIES:
        lowest, low, high = entry["soil"]
        assert -25 <= lowest < low < high <= 30, entry
        if "rest" in entry:
            assert lowest <= entry["rest"][0] < entry["rest"][1] < high, entry


def test_every_tip_is_its_own():
    for field in ("tip_de", "tip_en"):
        assert len({entry[field] for entry in ENTRIES}) == len(ENTRIES)
        assert max(len(entry[field]) for entry in ENTRIES) <= 220


def test_examples_from_the_design():
    water = {entry["de"]: entry["water"] for entry in ENTRIES}
    assert water["Aloe vera"] == "dry_out"
    assert water["Monstera"] == "dry_well"
    assert water["Einblatt"] == "light"
    assert water["Basilikum"] == "moist"
    assert water["Orchidee"] == "calendar"


def test_the_list_of_plants_is_up_to_date():
    docs = Path(__file__).parents[1] / "docs"
    spec = importlib.util.spec_from_file_location("liste", docs / "pflanzenliste.py")
    liste = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(liste)
    for language, text in liste.TEXT.items():
        assert (docs / text["file"]).read_text("utf-8") == liste.write(language)
