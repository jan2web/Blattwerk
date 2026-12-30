"""Tests for the plan of a room."""

import pytest

from custom_components.blattwerk import plan
from custom_components.blattwerk.light import Correction


SIDES = {"n": (1, 0), "e": (4, 90), "s": (7, 180), "w": (10, 270)}


def grid(windows, need="bright", latitude=51, correction=Correction()):
    """Return the plan of a room. A letter is a window in the middle of that wall."""
    windows = [SIDES.get(window, window) for window in windows]
    return plan.grid(windows, need, latitude, correction)


@pytest.mark.parametrize("side", list("nesw"))
def test_the_windows_are_where_they_belong(side):
    near = {"n": 3, "e": 31, "s": 60, "w": 24}[side]
    away = {"n": 60, "e": 24, "s": 3, "w": 31}[side]
    cells = grid([side], "shade")["cells"]
    assert sum(cells[near]["months"]) > 4 * sum(cells[away]["months"])
    (window,) = plan.place([SIDES[side]], near)
    assert (window.distance, abs(window.aside)) == (0.25, 0.25)


@pytest.mark.parametrize("windows", [["s"], ["e", "s"], ["w"], ["n", "w"]])
@pytest.mark.parametrize("need", ["shade", "half", "bright"])
def test_the_best_place_fits(windows, need):
    room = grid(windows, need)
    assert room["cells"][room["best"]]["fits"]


@pytest.mark.parametrize(
    "windows", [["s"], ["e", "s"], [(4, 135), (6, 225), (7, 225)], [(6, 180), (7, 180), (8, 180)]]
)
def test_the_best_place_is_not_right_beside_the_burning_sun(windows):
    room = grid(windows, "shade")
    beside = [room["cells"][cell]["kind"] for cell in plan._beside(room["best"])]
    assert "burning" not in beside and "much_sun" not in beside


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


def test_a_turned_room_is_the_same_room():
    """Every spot a quarter further and every place with it: nothing changes."""
    for faces in range(0, 360, 45):
        windows = [(0, faces), (5, (faces + 90) % 360)]
        turned = [((spot + 3) % 12, direction) for spot, direction in windows]
        first, second = grid(windows)["cells"], grid(turned)["cells"]
        for cell in range(plan.CELLS):
            x, y = cell % 8, cell // 8
            assert first[cell] == second[x * 8 + 7 - y]


def test_a_diagonal_window_gets_sun_from_its_side():
    southeast, southwest = (grid([(7, faces)])["cells"] for faces in (135, 225))
    # Seen from inside the morning sun comes from the left and falls to the right.
    left, right = 41, 46
    assert sum(southeast[left]["months"]) != sum(southeast[right]["months"])
    for month in range(12):
        assert southeast[left]["months"][month] == pytest.approx(
            southwest[right]["months"][month], rel=0.15, abs=40
        )


def test_windows_side_by_side_are_one_wide_window():
    one, wide = grid([(7, 180)], "shade"), grid([(6, 180), (7, 180), (8, 180)], "shade")
    middle = 35
    assert sum(wide["cells"][middle]["months"]) > 1.5 * sum(one["cells"][middle]["months"])
    # In front of the outer part it is as bright as in front of the middle.
    outer, inner = (sum(wide["cells"][cell]["months"]) for cell in (57, 59))
    assert outer > 0.7 * inner


def test_a_slanted_wall_has_its_own_direction():
    straight, slanted = grid([(1, 0), (4, 90)]), grid([(1, 0), (4, 135)])
    assert straight["cells"] != slanted["cells"]


def test_a_room_of_beta_3():
    room = {"windows": ["n", "w"], "heating": "floor", "light": {"sky": 0.5}}
    plan.upgrade(room)
    new = {"windows": [[1, 0], [10, 270]], "heating": "floor", "light": {"sky": 0.5}}
    assert room == new
    plan.upgrade(room)
    assert room == new
