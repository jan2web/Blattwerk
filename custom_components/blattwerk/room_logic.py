"""What air, light and season mean for watering. No Home Assistant in here.

The sensor in the pot decides when a plant is thirsty. The room decides how fast it
gets there: this is used for the calendar, the forecast and the hints.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import acos, cos, exp, pi, radians, tan

# A normal room: 21 °C, 50 % humidity, medium light for eight hours a day.
NORMAL_HUMIDITY = 50.0
NORMAL_DEFICIT = 1.24
NORMAL_LIGHT = 1400.0

# Leaves close their pores in dry air, and a pot loses water in humid air, too.
# So the need grows more slowly than the dryness of the air. These powers are a
# cautious choice of Blattwerk, not measured values.
DEFICIT_POWER = 0.5
LIGHT_POWER = 0.2
SEASON_POWER = 0.25
LIGHT_RANGE = (0.8, 1.25)
RANGE = (0.6, 1.6)

WINTER_BELOW = 10.5
RESTING = 0.5

# Lux for eight hours a day that a plant needs at least.
LIGHT_NEEDED = {"shade": 270, "half": 800, "bright": 1600, "sun": 1600}
# Air drier than this is a problem.
AIR_NEEDED = {"humid": 45, "normal": 30, "dry": 0}
# So much above the ideal range of the soil it gets too hot.
HOT_ABOVE = 6
COOL_BELOW = 2
# From here on mould can grow, on the soil and on the walls.
DAMP_FROM = 70

# How a home is heated, and where a pot can stand.
HEATINGS = ("radiators", "floor", "both", "other")
SPOTS = ("floor_heated", "floor", "sill_radiator", "sill", "raised")
# So much warmer than the room a pot gets there while the heating is on. All sources
# agree that it gets warmer and dries faster, but none has numbers. These are a
# cautious choice of Blattwerk. A sensor in the soil always wins.
SPOT_WARMTH = {"floor_heated": 3.0, "sill_radiator": 2.0}
SPOT_WARMTH_RANGE = (0.0, 6.0)
# What a spot means in a room that is heated in another way.
SPOT_AFTER = {
    "radiators": {"floor_heated": "floor"},
    "floor": {"floor": "floor_heated", "sill_radiator": "sill"},
    "both": {},
    "other": {"floor_heated": "floor", "sill_radiator": "sill"},
}
NORMAL_TEMPERATURE = 21.0

# How much light they give: 3 sun at noon, 2 sun in the morning or evening,
# 1 no sun, 0 no window. Used only without a light sensor. The factors for the
# water a plant needs are a cautious choice of Blattwerk, not measured values.
SUN_AT_NOON, SUN_LOW, NO_SUN, NO_WINDOW = 3, 2, 1, 0
WINDOW_DEMAND = {SUN_AT_NOON: 1.1, SUN_LOW: 1.0, NO_SUN: 0.9, NO_WINDOW: 0.8}


@dataclass(frozen=True)
class Climate:
    """The values around a plant. None means: no sensor for it."""

    temperature: float | None = None
    humidity: float | None = None
    # The mean of the brightest eight hours of the last day.
    light: float | None = None
    soil_temperature: float | None = None


def _within(value: float, limits: tuple[float, float]) -> float:
    return min(limits[1], max(limits[0], value))


def _full(temperature: float) -> float:
    """Return how much water air can hold, in kPa (Tetens)."""
    return 0.6108 * exp(17.27 * temperature / (temperature + 237.3))


def deficit(temperature: float, humidity: float, extra: float = 0) -> float:
    """Return how much water the air can still take up, in kPa.

    `extra` is how much warmer the pot is than the air around it.
    """
    held = _full(temperature) * _within(humidity, (0, 100)) / 100
    return _full(temperature + extra) - held


def heating_season(month: int, latitude: float) -> bool:
    """Return whether homes are usually heated: October to April in the north."""
    return month >= 10 or month <= 4 if latitude >= 0 else 4 <= month <= 10


def window_light(directions: list[int] | None, latitude: float) -> int | None:
    """Return how much light the best window gives. None: the windows are unknown."""
    if directions is None:
        return None
    if not directions:
        return NO_WINDOW
    noon = 180 if latitude >= 0 else 0
    away = min(abs((facing - noon + 180) % 360 - 180) for facing in directions)
    if away <= 45:
        return SUN_AT_NOON
    return SUN_LOW if away <= 90 else NO_SUN


def spot_warmth(spot: str | None, climate: Climate, *, heated: bool) -> float:
    """Return how much warmer than the room a pot is because of the heating."""
    if not heated or spot not in SPOT_WARMTH:
        return 0.0
    if climate.soil_temperature is not None and climate.temperature is not None:
        return _within(
            climate.soil_temperature - climate.temperature, SPOT_WARMTH_RANGE
        )
    return SPOT_WARMTH[spot]


def day_length(latitude: float, day_of_year: int) -> float:
    """Return the hours from sunrise to sunset."""
    tilt = radians(-23.44) * cos(2 * pi * (day_of_year + 10) / 365)
    cosine = -tan(radians(_within(latitude, (-66, 66)))) * tan(tilt)
    return 24 / pi * acos(_within(cosine, (-1, 1)))


def demand(
    climate: Climate,
    daylight: float,
    *,
    resting: bool = False,
    extra: float = 0,
    window: int | None = None,
) -> float:
    """Return how fast a plant uses water. 1 is a normal room in spring."""
    result = 1.0
    if climate.temperature is not None or extra:
        temperature = (
            NORMAL_TEMPERATURE if climate.temperature is None else climate.temperature
        )
        # Without a humidity sensor the temperature alone still tells something.
        humidity = (
            NORMAL_HUMIDITY if climate.humidity is None else climate.humidity
        )
        dryness = deficit(temperature, humidity, extra) / NORMAL_DEFICIT
        result *= dryness**DEFICIT_POWER
    if climate.light is not None:
        brightness = (climate.light / NORMAL_LIGHT) ** LIGHT_POWER
        result *= _within(brightness, LIGHT_RANGE)
    else:
        result *= (daylight / 12) ** SEASON_POWER
        if window is not None:
            result *= WINDOW_DEMAND[window]
    result = _within(result, RANGE)
    return result * RESTING if resting else result


def is_resting(
    rest: list[float] | None, watering: str, climate: Climate, daylight: float
) -> bool:
    """Return whether a plant with a winter rest is resting now."""
    if rest is None or daylight >= WINTER_BELOW:
        return False
    if watering == "dry_out":
        return True
    return climate.temperature is not None and climate.temperature <= rest[1] + 2


def hints(
    climate: Climate,
    *,
    soil: list[float],
    light: str,
    air: str,
    resting: bool,
    extra: float = 0,
    window: int | None = None,
) -> list[str]:
    """Return what does not suit the plant."""
    lowest, low, high = soil
    found = []
    warmth = climate.soil_temperature
    if warmth is None and climate.temperature is not None:
        warmth = climate.temperature + extra
    if warmth is not None:
        if warmth < lowest:
            found.append("cold")
        elif warmth < low - COOL_BELOW and not resting:
            found.append("cool")
        elif warmth > high + HOT_ABOVE:
            found.append("hot")
    if climate.humidity is not None and climate.humidity < AIR_NEEDED[air]:
        found.append("dry_air")
    if climate.humidity is not None and climate.humidity >= DAMP_FROM:
        found.append("damp")
    if climate.light is not None and climate.light < LIGHT_NEEDED[light]:
        found.append("dark")
    if window == NO_WINDOW:
        found.append("no_window")
    elif window == NO_SUN and light == "sun":
        found.append("no_sun")
    return found


def brightest(samples: list[tuple[float, float]], now: float) -> float | None:
    """Return the mean of the brightest third of a day, once a whole day is known."""
    day = [lux for ts, lux in samples if now - 86400 < ts <= now]
    if len(day) < 48 or now - samples[0][0] < 0.95 * 86400:
        return None
    third = sorted(day, reverse=True)[: len(day) // 3]
    return sum(third) / len(third)
