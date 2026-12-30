"""Tests for the light at a place, with and without a light sensor."""

import json
from datetime import UTC, datetime, timedelta
from itertools import combinations
from math import exp, log
from pathlib import Path
from random import Random

import pytest

from custom_components.blattwerk import light
from custom_components.blattwerk.light import Sample, Window

AZIMUTH = {"n": 0, "e": 90, "s": 180, "w": 270}

SPECIES = json.loads(
    Path(light.__file__).with_name("catalog.json").read_text(encoding="utf-8")
)
FOOT = 0.3048
# University of Illinois Extension, "Houseplants: Lighting": direction, feet, lux.
TABLE = [
    ("n", 1, 807 * 2), ("n", 3, 807), ("e", 1, 3229), ("w", 1, 3229),
    ("e", 3, 1614), ("w", 3, 1614), ("e", 6.5, 807), ("w", 6.5, 807),
    ("s", 1, 16146), ("s", 5, 3229), ("s", 6.5, 1614), ("s", 17, 807),
]
DISTANCES = (0.25, 0.6, 1, 1.5, 2, 3, 4)


def window(direction, distance, aside=0):
    return Window(AZIMUTH[direction], distance, aside)


def places(directions):
    return [[window(d, x)] for d in directions for x in DISTANCES]


@pytest.mark.parametrize(
    ("latitude", "when", "height", "direction"),
    [
        (49, datetime(2025, 6, 21, 12, 2, tzinfo=UTC), 64.4, 180),
        (49, datetime(2025, 12, 21, 11, 58, tzinfo=UTC), 17.6, 180),
        (0, datetime(2025, 3, 20, 6, 8, tzinfo=UTC), 0, 90),
        (-35, datetime(2025, 12, 21, 11, 58, tzinfo=UTC), 78.4, 0),
    ],
)
def test_sun_position(latitude, when, height, direction):
    found = light.sun_position(latitude, 0, when)
    assert found[0] == pytest.approx(height, abs=1)
    assert abs((found[1] - direction + 180) % 360 - 180) < 3


def test_sky():
    sun, diffuse = light.sky(60, 0)
    assert 80_000 < sun + diffuse < 110_000
    assert light.sky(60, 8)[0] == pytest.approx(0)
    assert light.sky(60, 8)[1] == pytest.approx((sun + diffuse) / 4)
    assert light.sky(-1, 0) == (0, 0)


def test_the_published_table():
    errors = []
    for direction, feet, lux in TABLE:
        months = light.year([window(direction, feet * FOOT)], 40)
        errors.append(log(sum(month[0] for month in months) / 12 / lux))
    # "General guidelines" in steps of two: within one step on average.
    assert exp(sum(map(abs, errors)) / len(errors)) < 1.7


def test_the_sun_reaches_a_place_only_through_the_window():
    south = window("s", 1)
    assert light.hit(south, 30, 180)
    assert not light.hit(south, 64, 180), "in summer it stands too high"
    assert not light.hit(south, 30, 0)
    assert not light.hit(south, 30, 240)
    # In the afternoon the sun is in the south-west and shines to the east of the window.
    assert light.hit(window("s", 2, aside=-2), 20, 225)
    assert not light.hit(window("s", 2, aside=2), 20, 225)


@pytest.mark.parametrize("direction", "nesw")
@pytest.mark.parametrize("latitude", [-52, -35, 0, 35, 49, 60])
def test_less_light_from_the_sky_further_away(direction, latitude):
    amounts = [
        light.indoors([window(direction, x)], 30, 100, 8)[1] for x in DISTANCES
    ]
    assert amounts == sorted(amounts, reverse=True)
    for x in DISTANCES:
        for lux, hours, strong in light.year([window(direction, x)], latitude):
            assert 0 <= lux < 60_000
            assert 0 <= strong <= hours <= 16


def test_the_south_mirrors_the_north():
    north = light.year([window("s", 1)], 45)
    south = light.year([window("n", 1)], -45)
    assert north[0][0] == pytest.approx(south[6][0], rel=0.1)
    assert north[6][0] == pytest.approx(south[0][0], rel=0.1)


def test_every_plant_has_a_place():
    """In each room with a window to the east, south or west every plant finds one."""
    for count in (1, 2, 3, 4):
        for directions in combinations("nesw", count):
            years = [light.year(place, 49) for place in places(directions)]
            for plant in SPECIES:
                best = max(
                    (light.judge(plant["light"], year, 49) for year in years),
                    key=light.score,
                )
                if directions == ("n",) and plant["light"] == "sun":
                    assert not best.fits, plant["id"]
                else:
                    assert best.fits, (plant["id"], directions)
    for plant in SPECIES:
        assert light.judge(plant["light"], light.year([], 49), 49).kind == "too_dark"


def simulate(rng, windows, *, sky=1, sun=1, limit=None, days=3, outdoors=True):
    """Return what a sensor would show in a room that lets in more or less light."""
    start = datetime(2025, rng.randint(1, 12), 3, tzinfo=UTC)
    samples = []
    for day in range(days):
        clouds = rng.uniform(1, 8)
        for step in range(48):
            when = start + timedelta(days=day, minutes=30 * step)
            now = min(8, max(0, clouds + rng.gauss(0, 1)))
            height, direction = light.sun_position(49, 9, when)
            direct, diffuse = light.indoors(windows, height, direction, now)
            lux = (direct * sun + diffuse * sky) * rng.gauss(1, 0.1)
            samples.append(
                Sample(
                    when,
                    min(lux, limit or lux),
                    outdoors=sum(light.sky(height, now)) if outdoors else None,
                    clouds=None if outdoors else round(now),
                )
            )
    return samples


@pytest.mark.parametrize("limit", [None, 1365])
@pytest.mark.parametrize("outdoors", [True, False])
def test_a_sensor_finds_what_is_in_the_way(limit, outdoors):
    rng = Random(7)
    errors = []
    for _ in range(40):
        windows = [window(rng.choice("nesw"), rng.choice((0.6, 1, 2)))]
        sky = rng.uniform(0.2, 1.5)
        samples = simulate(rng, windows, sky=sky, limit=limit, outdoors=outdoors)
        found = light.measure(samples, windows, 49, 9, limit=limit)
        if found is None:
            # Right at the window a motion sensor is at its limit nearly all day.
            assert sum(sample.lux == limit for sample in samples) > 20
            continue
        errors.append(abs(log(found.sky / sky)))
    assert len(errors) > 30
    errors.sort()
    assert exp(errors[len(errors) // 2]) < 1.15
    assert exp(errors[int(len(errors) * 0.9)]) < 1.5


def test_a_sensor_finds_the_real_direction():
    rng = Random(3)
    samples = simulate(rng, [Window(210, 1)], days=6)
    assert light.measure(samples, [window("s", 1)], 49, 9).turned in (15, 30, 45)
    samples = simulate(rng, [window("s", 1)], days=6)
    assert light.measure(samples, [window("s", 1)], 49, 9).turned == 0


def test_nights_and_lamps_do_not_count():
    samples = simulate(Random(1), [window("e", 1)])
    night = [
        sample
        for sample in samples
        if light.sun_position(49, 9, sample.when)[0] < light.LOWEST_SUN
    ]
    assert light.measure(night, [window("e", 1)], 49, 9) is None
    assert light.measure([], [window("e", 1)], 49, 9) is None
    # A lamp in the evening, but the sensor of the room says that it is on.
    lit = [
        Sample(s.when, s.lux + 800 * (s.when.hour >= 14), s.outdoors) for s in samples
    ]
    plain = light.measure(samples, [window("e", 1)], 49, 9)
    found = light.measure(
        lit, [window("e", 1)], 49, 9, lamps=lambda when: when.hour >= 14
    )
    assert found.sky == pytest.approx(plain.sky, rel=0.15)


def test_a_measurement_changes_the_verdict():
    place = [window("e", 1)]
    assert light.judge("bright", light.year(place, 49), 49).fits
    shaded = light.Correction(sky=0.2, sun=0.0, days=3)
    assert light.judge("bright", light.year(place, 49, shaded), 49).kind == "too_dark"
