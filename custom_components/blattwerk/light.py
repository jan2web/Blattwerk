"""How much light a plant gets at its place, all year round. No Home Assistant in here.

1. The position of the sun and the sky give the light on each window.
2. The geometry of the window gives how much of it reaches a place in the room.
3. A light sensor that stood there for some days corrects this for everything the
   geometry cannot know: trees, balconies, curtains, dirty glass and the sensor itself.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from math import (
    asin,
    atan,
    atan2,
    cos,
    degrees,
    exp,
    inf,
    log,
    pi,
    radians,
    sin,
    sqrt,
    tan,
)
from statistics import median

AZIMUTH = {"n": 0, "e": 90, "s": 180, "w": 270}

# Lumen per watt of daylight.
EFFICACY = 110
# A typical day: 40 % nearly clear, 60 % overcast. Cloud cover in eighths.
TYPICAL_SKY = ((2.0, 0.4), (7.5, 0.6))
GROUND = 0.2
# A common window in metres, and how high a pot stands above its lower edge.
WIDTH, HEIGHT = 1.3, 1.4
POT = 0.2
# What is left behind double glazing, frames and dirt.
GLASS = 0.55
# How much of the sky is left between houses, trees and balconies, and which part of
# the light comes back from walls and ceiling. These two are fitted: with them the
# model meets the table of the University of Illinois Extension (light by direction
# and distance) best. See tests/test_light.py.
OPEN_SKY = 0.3
WALLS = 0.08

# Mean lux of the brightest eight hours that a plant needs in its growing season.
NEEDED = {"shade": 270, "half": 800, "bright": 1600, "sun": 3200}
# Hours of sun on a clear day in the growing season: any sun, and strong sun, which
# stands higher than 35 degrees. A cautious choice of Blattwerk, not measured values.
SUN_LIMIT = {"shade": (2.5, 0.5), "half": (5, 1.5), "bright": (7, 3.5), "sun": (24, 24)}
STRONG_SUN = 35

LOWEST_SUN = 6
FEW_LUX = 300
# So far a window can face away from what the user said, in degrees.
TURNS = (0, -15, 15, -30, 30, -45, 45)
CLEARLY = 0.02


@dataclass(frozen=True)
class Window:
    """A window and a pot, in metres.

    `aside` is how far the pot stands to the right of the middle of the window, seen
    from inside.
    """

    direction: float
    distance: float
    aside: float = 0


@dataclass(frozen=True)
class Correction:
    """What a light sensor found out about a place."""

    # How much more light from the sky arrives than calculated.
    sky: float = 1
    # How much of the calculated sun really arrives. None: no sunny hour yet.
    sun: float | None = None
    # So far the values lie around the middle, for example 0.3 for 30 %.
    spread: float = 0
    days: int = 0
    # Windows rarely face exactly south. So many degrees fit better than what was said.
    turned: int = 0


def sun_position(
    latitude: float, longitude: float, when: datetime
) -> tuple[float, float]:
    """Return height and direction of the sun in degrees."""
    when = when.astimezone(UTC)
    day = when.timetuple().tm_yday
    hour = when.hour + when.minute / 60
    angle = 2 * pi * (day - 81) / 364
    equation = 9.87 * sin(2 * angle) - 7.53 * cos(angle) - 1.5 * sin(angle)
    tilt = radians(23.45) * sin(2 * pi * (284 + day) / 365)
    turn = radians(15 * (hour - 12) + longitude + equation / 4)
    here = radians(latitude)
    height = asin(sin(here) * sin(tilt) + cos(here) * cos(tilt) * cos(turn))
    direction = atan2(
        sin(turn), cos(turn) * sin(here) - tan(tilt) * cos(here)
    )
    return degrees(height), (degrees(direction) + 180) % 360


def sky(height: float, clouds: float) -> tuple[float, float]:
    """Return lux on open ground: from the sun and from the sky.

    Clear sky after Haurwitz, clouds (in eighths) after Kasten and Czeplak.
    """
    if height <= 0:
        return 0.0, 0.0
    up = sin(radians(height))
    clear = 1098 * up * exp(-0.059 / up) * EFFICACY
    total = clear * (1 - 0.75 * (clouds / 8) ** 3.4)
    diffuse = total * (0.3 + 0.7 * (clouds / 8) ** 2)
    return total - diffuse, diffuse


def seen(window: Window) -> float:
    """Return which part of its view a place has filled with the window, 0 to 1."""
    far = max(window.distance, 0.05)

    def corner(x: float, y: float) -> float:
        x, y = x / far, y / far
        a, b = sqrt(1 + x * x), sqrt(1 + y * y)
        return (x / a * atan(y / a) + y / b * atan(x / b)) / (2 * pi)

    left, right = -WIDTH / 2 - window.aside, WIDTH / 2 - window.aside
    low, high = -POT, HEIGHT - POT
    return corner(right, high) - corner(left, high) - corner(right, low) + corner(
        left, low
    )


def hit(window: Window, height: float, direction: float) -> bool:
    """Return whether the sun shines through the window onto the place."""
    turn = radians((direction - window.direction + 180) % 360 - 180)
    if height <= 0 or cos(turn) <= 0.05:
        return False
    far = max(window.distance, 0.05)
    # The sun comes in from the side it stands on.
    aside = far * tan(turn) + window.aside
    up = POT + far * tan(radians(height)) / cos(turn)
    return abs(aside) <= WIDTH / 2 and 0 <= up <= HEIGHT


def indoors(
    windows: Iterable[Window], height: float, direction: float, clouds: float
) -> tuple[float, float]:
    """Return lux at a place in the room: from the sun and from the sky."""
    sun, diffuse = sky(height, clouds)
    if height <= 0:
        return 0.0, 0.0
    beam = sun / max(sin(radians(height)), 0.05)
    from_sun = from_sky = 0.0
    for window in windows:
        turn = radians((direction - window.direction + 180) % 360 - 180)
        facing = max(0.0, cos(radians(height)) * cos(turn))
        glow = (diffuse / 2 + GROUND * (sun + diffuse) / 2) * GLASS * OPEN_SKY
        from_sky += glow * (seen(window) + WALLS)
        from_sky += beam * facing * GLASS * OPEN_SKY * WALLS
        if hit(window, height, direction):
            # The leaves turn to the light, so the angle does not matter.
            from_sun = beam * GLASS
    return from_sun, from_sky


def _brightest(lux: list[float]) -> float:
    """Return the mean of the brightest eight hours. Hours that are missing are dark."""
    return sum(sorted(lux, reverse=True)[:16]) / 16


@lru_cache(maxsize=1024)
def _outside(
    direction: float, latitude: float, month: int
) -> tuple[tuple[float, float, tuple[tuple[float, float, float], ...]], ...]:
    """Return what a window gets on a typical day, for every half hour with sun.

    Height and direction of the sun, and for every sky: the sun behind the glass, the
    light of the sky, and the part of the sun that comes back from the walls. The same
    for every place in every room, so a whole room is calculated quickly.
    """
    noon = datetime(2025, month, 15, tzinfo=UTC)
    result = []
    for step in range(48):
        height, azimuth = sun_position(
            latitude, 0, noon + timedelta(minutes=30 * step + 15)
        )
        if height <= 0:
            continue
        turn = radians((azimuth - direction + 180) % 360 - 180)
        facing = max(0.0, cos(radians(height)) * cos(turn))
        skies = []
        for clouds, _ in TYPICAL_SKY:
            sun, diffuse = sky(height, clouds)
            beam = sun / max(sin(radians(height)), 0.05)
            glow = (diffuse / 2 + GROUND * (sun + diffuse) / 2) * GLASS * OPEN_SKY
            skies.append((beam * GLASS, glow, beam * facing * GLASS * OPEN_SKY * WALLS))
        result.append((height, azimuth, tuple(skies)))
    return tuple(result)


@lru_cache(maxsize=4096)
def _day(
    windows: tuple[Window, ...], latitude: float, month: int
) -> tuple[tuple[tuple[tuple[float, float], ...], ...], float, float]:
    """Return sun and sky at a place for every sky, hours of sun and of strong sun."""
    if not windows:
        return tuple(() for _ in TYPICAL_SKY), 0.0, 0.0
    outside = [_outside(window.direction, latitude, month) for window in windows]
    parts = [seen(window) + WALLS for window in windows]
    lit = [
        any(hit(window, height, azimuth) for window in windows)
        for height, azimuth, _ in outside[0]
    ]
    skies = tuple(
        tuple(
            (
                outside[0][step][2][number][0] if sunny else 0.0,
                sum(
                    steps[step][2][number][1] * part + steps[step][2][number][2]
                    for steps, part in zip(outside, parts, strict=True)
                ),
            )
            for step, sunny in enumerate(lit)
        )
        for number in range(len(TYPICAL_SKY))
    )
    heights = [
        step[0] for step, sunny in zip(outside[0], lit, strict=True)
        if sunny and step[0] > 3
    ]
    return skies, len(heights) / 2, sum(h > STRONG_SUN for h in heights) / 2


def year(
    windows: Sequence[Window], latitude: float, correction: Correction = Correction()
) -> list[tuple[float, float, float]]:
    """Return for each month: lux, hours of sun and hours of strong sun.

    Lux is the mean of the brightest eight hours of a typical day. The hours count
    for a clear day.
    """
    # Without a sunny hour the sun is as shaded as the sky, but never stronger.
    arrives = min(1.0, correction.sky) if correction.sun is None else correction.sun
    if correction.turned:
        windows = [
            replace(window, direction=(window.direction + correction.turned) % 360)
            for window in windows
        ]
    # Unmeasured, buildings hide the sun as often as the sky.
    if not correction.days:
        arrives = OPEN_SKY
    result = []
    for month in range(1, 13):
        skies, hours, strong = _day(tuple(windows), latitude, month)
        lux = sum(
            share
            * _brightest([sun * arrives + sky * correction.sky for sun, sky in day])
            for (_, share), day in zip(TYPICAL_SKY, skies, strict=True)
        )
        share = arrives if correction.days else 1
        result.append((lux, hours * share, strong * share))
    return result


def growing(latitude: float) -> range | tuple[int, ...]:
    """Return the months in which plants grow: March to October in the north."""
    return range(3, 11) if latitude >= 0 else (1, 2, 3, 4, 9, 10, 11, 12)


@dataclass(frozen=True)
class Verdict:
    """How a place suits a plant."""

    # perfect, good, dark, too_dark, much_sun, burning
    kind: str
    # Light in the growing season as a part of what is needed.
    enough: float
    # In winter there is less than half of what is needed.
    dark_winter: bool

    @property
    def fits(self) -> bool:
        """Return whether the plant can stay there."""
        return self.kind in ("perfect", "good")


def judge(
    light: str, months: Sequence[tuple[float, float, float]], latitude: float
) -> Verdict:
    """Return how a plant with this need for light does with this year of light."""
    needed = NEEDED[light]
    warm = [months[month - 1] for month in growing(latitude)]
    cold = [m for number, m in enumerate(months, 1) if number not in growing(latitude)]
    enough = sum(lux for lux, _, _ in warm) / len(warm) / needed
    sun = max(hours for _, hours, _ in warm)
    strong = max(hours for _, _, hours in warm)
    most, most_strong = SUN_LIMIT[light]
    winter = min(lux for lux, _, _ in cold) < needed / 2
    if sun > 2 * most or strong > 2 * most_strong + 0.5:
        kind = "burning"
    elif sun > most or strong > most_strong:
        kind = "much_sun"
    elif enough < 0.5:
        kind = "too_dark"
    elif enough < 0.85:
        kind = "dark"
    else:
        kind = "perfect" if enough >= 1.2 else "good"
    return Verdict(kind, enough, winter)


def score(verdict: Verdict) -> float:
    """Return a number to sort places by. Higher is better."""
    base = {
        "perfect": 5, "good": 4, "much_sun": 2, "dark": 2, "burning": 0, "too_dark": 0
    }[verdict.kind]
    # Too much light is no gain, so everything above three times the need is equal.
    return base + min(verdict.enough, 3) / 4 - 0.3 * verdict.dark_winter


@dataclass(frozen=True)
class Sample:
    """What the sensor showed at a time, and what is known about the sky then."""

    when: datetime
    lux: float
    # Lux from a sensor outdoors, or else the cloud cover in eighths.
    outdoors: float | None = None
    clouds: float | None = None


def _clouds_from(outdoors: float, height: float) -> float:
    """Return the cloud cover that explains the light outdoors."""
    clear = sum(sky(height, 0))
    missing = min(0.75, max(0.0, 1 - outdoors / clear))
    return 8 * (missing / 0.75) ** (1 / 3.4)


def _known(
    samples: Iterable[Sample],
    latitude: float,
    longitude: float,
    lamps: Callable[[datetime], bool],
) -> list[tuple[Sample, float, float, float, float]]:
    """Return the samples by day with the sun, the clouds and how bright it really was."""
    result = []
    for sample in samples:
        height, direction = sun_position(latitude, longitude, sample.when)
        if height < LOWEST_SUN or lamps(sample.when):
            continue
        clouds, fit = 6.0 if sample.clouds is None else sample.clouds, 1.0
        if sample.outdoors is not None:
            if sample.outdoors < FEW_LUX:
                continue
            clouds = _clouds_from(sample.outdoors, height)
            fit = sample.outdoors / sum(sky(height, clouds))
        result.append((sample, height, direction, clouds, fit))
    return result


def _compare(
    known: list[tuple[Sample, float, float, float, float]],
    windows: Sequence[Window],
    limit: float,
) -> tuple[Correction, float] | None:
    """Return the correction for these windows and how badly it fits."""
    values = []
    for sample, height, direction, clouds, fit in known:
        sun, diffuse = indoors(windows, height, direction, clouds)
        values.append((sample.lux, sun * fit, diffuse * fit))
    # A value at the limit of the sensor means "at least".
    ratios = [
        lux / diffuse for lux, sun, diffuse in values if sun <= diffuse and lux < limit
    ]
    if len(ratios) < 5:
        return None
    middle = max(median(ratios), 0.02)
    sunny = [
        1.0 if lux >= limit else min(1.0, max(0.0, lux - diffuse * middle) / sun)
        for lux, sun, diffuse in values
        if sun > diffuse
    ]
    found = Correction(
        sky=middle,
        sun=sum(sunny) / len(sunny) if len(sunny) >= 3 else None,
        spread=median(abs(ratio - middle) for ratio in ratios) / middle,
        days=len({sample.when.date() for sample, *_ in known}),
    )
    arrives = min(1.0, middle) if found.sun is None else found.sun
    wrong = 0.0
    for lux, sun, diffuse in values:
        expected = min(limit, sun * arrives + diffuse * middle)
        wrong += abs(log((expected + 10) / (min(lux, limit) + 10)))
    return found, wrong / len(values)


def measure(
    samples: Iterable[Sample],
    windows: Sequence[Window],
    latitude: float,
    longitude: float,
    *,
    limit: float | None = None,
    lamps: Callable[[datetime], bool] = lambda when: False,
) -> Correction | None:
    """Compare a sensor with the calculation.

    None: not enough daylight yet, or it is too bright for this sensor nearly all day.

    `limit` is the highest value a sensor can show: many motion sensors stop early.
    Times with a lamp on are left out.
    """
    known = _known(samples, latitude, longitude, lamps)
    best = None
    for turned in TURNS:
        there = [
            replace(window, direction=(window.direction + turned) % 360)
            for window in windows
        ]
        result = _compare(known, there, inf if limit is None else 0.98 * limit)
        # Another direction must fit clearly better than the one the user gave.
        if result and (best is None or result[1] < best[1] - CLEARLY):
            best = replace(result[0], turned=turned), result[1]
    return None if best is None else best[0]
