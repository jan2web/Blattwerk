"""Tests for the plan of a room."""

import pytest

from custom_components.blattwerk import plan
from custom_components.blattwerk.light import Correction


def grid(windows, need="bright", latitude=51, correction=Correction()):
    return plan.grid(windows, need, latitude, correction)


@pytest.mark.parametrize("side", list("nesw"))
def test_the_windows_are_where_they_belong(side):
    near = {"n": 3, "e": 31, "s": 60, "w": 24}[side]
    away = {"n": 60, "e": 24, "s": 3, "w": 31}[side]
    cells = grid([side], "shade")["cells"]
    assert sum(cells[near]["months"]) > 4 * sum(cells[away]["months"])
    (window,) = plan.place([side], near)
    assert (window.distance, abs(window.aside)) == (0.25, 0.25)


@pytest.mark.parametrize("windows", [["s"], ["e", "s"], ["w"], ["n", "w"]])
@pytest.mark.parametrize("need", ["shade", "half", "bright"])
def test_the_best_place_fits(windows, need):
    room = grid(windows, need)
    assert room["cells"][room["best"]]["fits"]


def test_an_echeveria_wants_the_sill_in_the_south():
    assert grid(["n", "s"], "sun")["best"] in (59, 60)


def test_a_dark_measurement_moves_the_plant():
    plain, dark = grid(["s"]), grid(["s"], correction=Correction(sky=0.2, days=3))
    assert sum(c["fits"] for c in dark["cells"]) < sum(c["fits"] for c in plain["cells"])


def test_a_room_without_windows():
    room = grid([])
    assert room["best"] is None
    assert {cell["kind"] for cell in room["cells"]} == {"too_dark"}


def test_the_south_of_the_world():
    north, south = (grid([side], latitude=-33)["cells"] for side in "ns")
    assert sum(north[3]["months"]) > sum(south[60]["months"])
