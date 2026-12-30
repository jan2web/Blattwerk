"""Tests for what air, light and season mean for watering."""

import pytest

from custom_components.blattwerk import room_logic as room
from custom_components.blattwerk.room_logic import Climate

SPRING = 12
FERN = {"soil": [13, 18, 24], "light": "half", "air": "humid", "resting": False}


def test_deficit():
    # Known values: air at 20 °C holds 2.34 kPa, at 25 °C 3.17 kPa.
    assert room.deficit(20, 0) == pytest.approx(2.34, abs=0.01)
    assert room.deficit(25, 50) == pytest.approx(1.58, abs=0.01)
    assert room.deficit(25, 100) == 0


@pytest.mark.parametrize(
    ("latitude", "day", "hours"),
    [(0, 1, 12), (52, 172, 16.5), (52, 355, 7.5), (-52, 355, 16.5), (52, 80, 12)],
)
def test_day_length(latitude, day, hours):
    assert room.day_length(latitude, day) == pytest.approx(hours, abs=0.3)


def test_without_sensors_only_the_season_counts():
    assert room.demand(Climate(), SPRING) == 1
    assert room.demand(Climate(), 8) == pytest.approx(0.90, abs=0.01)
    assert room.demand(Climate(), 16) == pytest.approx(1.07, abs=0.01)


def test_normal_room_is_normal():
    assert room.demand(Climate(21, 50), SPRING) == pytest.approx(1, abs=0.01)
    assert room.demand(Climate(21, 50, 1400), 8) == pytest.approx(1, abs=0.01)


def test_dry_warm_and_bright_air_needs_more_water():
    cool, normal = Climate(17, 65), Climate(21, 50)
    dry, warm = Climate(21, 25), Climate(27, 50)
    demands = [room.demand(c, SPRING) for c in (cool, normal, dry)]
    assert demands == sorted(demands)
    assert room.demand(warm, SPRING) > room.demand(normal, SPRING)
    dark, bright = Climate(21, 50, 200), Climate(21, 50, 5000)
    assert room.demand(dark, SPRING) < 1 < room.demand(bright, SPRING)


def test_demand_stays_in_bounds():
    assert room.demand(Climate(45, 1, 100_000), 16) == 1.6
    assert room.demand(Climate(10, 100, 0), 8) == 0.6
    assert room.demand(Climate(-20, 100, 0), 8) == 0.6


def test_temperature_alone_is_enough():
    assert room.demand(Climate(18), SPRING) < 1 < room.demand(Climate(26), SPRING)


def test_rest():
    rest = [5, 12]
    warm, cool = Climate(22), Climate(12)
    assert room.is_resting(rest, "dry_out", warm, 8)
    assert not room.is_resting(rest, "dry_well", warm, 8)
    assert not room.is_resting(rest, "dry_well", Climate(), 8)
    assert room.is_resting(rest, "dry_well", cool, 8)
    assert not room.is_resting(rest, "dry_out", cool, 14)
    assert not room.is_resting(None, "dry_out", cool, 8)
    assert room.demand(Climate(21, 50), SPRING, resting=True) == pytest.approx(0.5, 0.01)


@pytest.mark.parametrize(
    ("climate", "expected"),
    [
        (Climate(), []),
        (Climate(21, 55, 1000), []),
        (Climate(11, 55), ["cold"]),
        (Climate(15, 55), ["cool"]),
        (Climate(31, 55), ["hot"]),
        (Climate(21, 30), ["dry_air"]),
        (Climate(21, 55, 300), ["dark"]),
        # The soil is what counts, when it is measured.
        (Climate(21, 55, None, 12), ["cold"]),
        (Climate(12, 55, None, 20), []),
    ],
)
def test_hints(climate, expected):
    assert room.hints(climate, **FERN) == expected


def test_a_resting_plant_may_be_cool():
    assert room.hints(Climate(14, 55), **{**FERN, "resting": True}) == []


def test_brightest_needs_a_whole_day():
    day = [(h * 600, 3000 if 48 <= h % 144 < 96 else 0) for h in range(150)]
    now = 149 * 600
    assert room.brightest(day, now) == 3000
    assert room.brightest(day[-100:], now) is None
    assert room.brightest([], now) is None


def test_a_warm_spot_dries_faster():
    normal = Climate(21, 50, 1400)
    floor = room.spot_warmth("floor_heated", normal, heated=True)
    sill = room.spot_warmth("sill_radiator", normal, heated=True)
    assert floor > sill > 0
    assert room.demand(normal, SPRING, extra=floor) == pytest.approx(1.18, abs=0.02)
    # Also when no sensor is in the room.
    assert room.demand(Climate(), SPRING, extra=floor) == pytest.approx(1.18, abs=0.02)
    for spot in ("floor", "sill", "raised", None):
        assert room.spot_warmth(spot, normal, heated=True) == 0
    assert room.spot_warmth("floor_heated", normal, heated=False) == 0


@pytest.mark.parametrize(("soil", "extra"), [(25.5, 4.5), (19, 0), (40, 6)])
def test_a_sensor_in_the_soil_beats_the_guess(soil, extra):
    climate = Climate(temperature=21, soil_temperature=soil)
    assert room.spot_warmth("floor_heated", climate, heated=True) == extra


def test_too_warm_only_on_the_heated_floor():
    cyclamen = {"soil": [5, 10, 18], "light": "half", "air": "normal", "resting": False}
    assert room.hints(Climate(temperature=22), **cyclamen) == []
    assert room.hints(Climate(temperature=22), **cyclamen, extra=3) == ["hot"]


@pytest.mark.parametrize(
    ("month", "latitude", "heated"),
    [(1, 52, True), (10, 52, True), (4, 52, True), (7, 52, False), (7, -35, True), (1, -35, False)],
)
def test_heating_season(month, latitude, heated):
    assert room.heating_season(month, latitude) is heated


def test_every_heating_and_spot_is_known():
    assert set(room.SPOT_AFTER) == set(room.HEATINGS)
    for changes in room.SPOT_AFTER.values():
        assert {*changes, *changes.values()} <= set(room.SPOTS)


@pytest.mark.parametrize(
    ("windows", "north", "south"),
    [
        (None, None, None), ([], 0, 0), ([0], 1, 3), ([180, 0], 3, 3), ([90], 2, 2), ([180], 3, 1),
        ([225], 3, 1), ([315], 1, 3),
    ],
)
def test_window_light(windows, north, south):
    assert room.window_light(windows, 52) == north
    assert room.window_light(windows, -35) == south
