"""The calculation behind Blattwerk. No Home Assistant in here, times are unix seconds.

A sensor delivers a raw value. For every pot it is translated to the pot's own scale:
100 % is freshly watered and drained, 0 % is dry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite

HOUR = 3600
DAY = 24 * HOUR

# Watering types: thirsty below this percentage (None: cannot be measured),
# and the days between waterings for plants without a sensor.
WATERING: dict[str, tuple[int | None, int]] = {
    "dry_out": (10, 14),
    "dry_well": (30, 10),
    "light": (50, 7),
    "moist": (65, 4),
    "calendar": (None, 8),
}

THIRSTY_AFTER = 6 * HOUR
# Has to be this much above the threshold again, so that noise does not flicker.
THIRSTY_CLEAR = 5
SILENT_AFTER = DAY
MUTE_FOR = DAY

CALIBRATE_FOR = 6 * HOUR
CALIBRATE_LATEST = DAY
# The smallest usable distance between dry and wet, in raw points.
MIN_SPAN = 10

# In the air the raw value drops to almost nothing from one reading to the next.
PULLED_BELOW = 5
PULLED_FROM = 10
PULLED_CLEAR = 8

PLATEAU_BELOW = 40
PLATEAU_FALL = 1
PLATEAU_TIME = 3 * DAY
PLATEAU_MIN_SAMPLES = 3

# The forecast: how fast the pot dried in the last days, in percent a day.
RATE_OVER = 4 * DAY
RATE_MIN_TIME = DAY
RATE_MIN = 0.5
WATERED_RISE = 8
FORECAST_MAX = 60

# Somebody watered: the moisture rises by so much of the scale and in raw points within
# some hours, and stays there. Smaller sips are not noticed.
RISE = 15
RISE_RAW = 4
RISE_OVER = 6 * HOUR
RISE_HOLDS = 20 * 60
# A second can belongs to the same watering.
RISE_QUIET = 12 * HOUR

# Nearly as wet as freshly watered for so many days in a normal room: the water does not
# get away. A cautious choice of Blattwerk, not measured values.
SOAKED_ABOVE = 85
SOAKED_CLEAR = 80
SOAKED_DAYS = {"dry_out": 7, "dry_well": 7, "light": 10, "moist": 14}
# In a cool, dark room it may take longer, but not for ever: roots rot there first.
SOAKED_SLOWEST = 0.7

SAMPLE_EVERY = HOUR
SAMPLE_KEEP = 35 * DAY


@dataclass
class Pot:
    """What Blattwerk knows about one pot with a sensor. Stored as it is."""

    # The last valid reading. A new pot starts with the time it was created.
    last_seen: float
    last_raw: float | None = None
    # The highest reading of about the last hour.
    peak_ts: float = 0
    peak_raw: float = 0
    pulled: bool = False
    # The scale in raw values. `wet` is None until the pot is calibrated.
    wet: float | None = None
    dry: float = 0
    calibrating_since: float | None = None
    calibration_failed: bool = False
    below_since: float | None = None
    thirsty: bool = False
    muted_until: float = 0
    # A rise that has to hold for a while: since when, and from which raw value.
    rise_since: float | None = None
    rise_from: float = 0
    # Only readings after that count for the next rise.
    rise_after: float = 0
    # When Blattwerk noticed the last watering by itself.
    watered_at: float | None = None
    soaked_since: float | None = None
    # One [time, raw] per hour.
    samples: list[list[float]] = field(default_factory=list)


def _scaled(pot: Pot, raw: float) -> float:
    """Translate a raw value to the pot's scale, may leave 0 to 100."""
    assert pot.wet is not None
    return (raw - pot.dry) / (pot.wet - pot.dry) * 100


def _clamped(pot: Pot, raw: float) -> float:
    return min(100.0, max(0.0, _scaled(pot, raw)))


def percent(pot: Pot) -> float | None:
    """Return the moisture of the pot, or None while it is not known."""
    if pot.wet is None or pot.last_raw is None or pot.pulled:
        return None
    return _clamped(pot, pot.last_raw)


def history(pot: Pot) -> list[list[float]]:
    """Return the stored samples in percent."""
    if pot.wet is None:
        return []
    return [[ts, round(_clamped(pot, raw), 1)] for ts, raw in pot.samples]


def trouble(pot: Pot, now: float) -> str | None:
    """Return what is wrong with the sensor."""
    if now - pot.last_seen > SILENT_AFTER:
        return "silent"
    return "pulled" if pot.pulled else None


def pot_state(pot: Pot, now: float) -> str:
    """Return learning, good, thirsty or check. Trouble always wins."""
    if trouble(pot, now):
        return "check"
    if pot.wet is None:
        return "learning"
    return "thirsty" if pot.thirsty and now >= pot.muted_until else "good"


def start_calibration(pot: Pot, now: float) -> None:
    """The plant was just watered well. In six hours the reading is 100 %."""
    pot.calibrating_since = now
    pot.calibration_failed = False


def mute(pot: Pot, now: float) -> None:
    """The plant was watered: do not ask again for a day."""
    pot.muted_until = now + MUTE_FOR


def threshold_changed(pot: Pot, threshold: float) -> None:
    """Apply a new threshold to what is known already."""
    value = percent(pot)
    if value is not None and value >= threshold:
        pot.thirsty = False
        pot.below_since = None


def add_sample(pot: Pot, threshold: float, ts: float, raw: float) -> None:
    """Take in one reading."""
    if not isfinite(raw) or (pot.last_raw is not None and ts <= pot.last_seen):
        return
    if ts - pot.last_seen > SILENT_AFTER:
        pot.below_since = pot.soaked_since = None
    if ts - pot.peak_ts >= HOUR or raw >= pot.peak_raw:
        pot.peak_ts = ts
        pot.peak_raw = raw if pot.last_raw is None else max(raw, pot.last_raw)
    pot.last_seen = ts
    pot.last_raw = raw

    if pot.pulled:
        pot.pulled = raw < PULLED_CLEAR
    elif raw <= PULLED_BELOW and pot.peak_raw >= PULLED_FROM:
        pot.pulled = True
    if pot.pulled:
        pot.below_since = pot.soaked_since = pot.rise_since = None
        # Put back it sits at another depth and reads something else.
        pot.rise_after = ts
        pot.thirsty = False
        return

    if pot.calibrating_since is not None:
        _calibrate(pot, ts, raw)
    if pot.wet is not None:
        _find_rise(pot, threshold, ts, raw)
    if not pot.samples or ts - pot.samples[-1][0] >= SAMPLE_EVERY * 0.95:
        pot.samples.append([ts, raw])
        while pot.samples[0][0] < ts - SAMPLE_KEEP:
            pot.samples.pop(0)
        if pot.wet is not None:
            _find_plateau(pot, ts)
    if pot.wet is None:
        return

    value = _clamped(pot, raw)
    if value < SOAKED_CLEAR:
        pot.soaked_since = None
    elif value >= SOAKED_ABOVE and pot.soaked_since is None:
        pot.soaked_since = ts
    if value >= threshold:
        pot.below_since = None
        if enough_water(pot, threshold):
            pot.thirsty = False
    elif pot.below_since is None:
        pot.below_since = ts
    elif ts - pot.below_since >= THIRSTY_AFTER:
        pot.thirsty = True


def enough_water(pot: Pot, threshold: float) -> bool:
    """Return whether the pot is clearly above its threshold."""
    value = percent(pot)
    return value is not None and value >= min(threshold + THIRSTY_CLEAR, 100)


def _find_rise(pot: Pot, threshold: float, ts: float, raw: float) -> None:
    """Notice that somebody watered the plant."""
    assert pot.wet is not None
    enough = max(RISE_RAW, RISE / 100 * (pot.wet - pot.dry))
    if pot.rise_since is None:
        start = max(ts - RISE_OVER, pot.rise_after)
        lowest = min((was for when, was in pot.samples if when > start), default=raw)
        if raw - lowest >= enough:
            pot.rise_since, pot.rise_from = ts, lowest
    elif raw - pot.rise_from < enough:
        pot.rise_since = None
    elif ts - pot.rise_since >= RISE_HOLDS:
        pot.watered_at, pot.rise_since = pot.rise_since, None
        # After a sip the real watering can still come.
        pot.rise_after = ts + (RISE_QUIET if enough_water(pot, threshold) else 0)


def soaked(pot: Pot, now: float, days: float) -> int | None:
    """Return for how many days a pot does not dry, or None if all is well."""
    if pot.soaked_since is None or trouble(pot, now):
        return None
    gone = (now - pot.soaked_since) / DAY
    return int(gone) if gone >= days else None


def _calibrate(pot: Pot, ts: float, raw: float) -> None:
    """Set the upper end once the water has drained."""
    assert pot.calibrating_since is not None
    waited = ts - pot.calibrating_since
    if waited < CALIBRATE_FOR:
        return
    pot.calibrating_since = None
    if waited > CALIBRATE_LATEST or raw - pot.dry < MIN_SPAN:
        pot.calibration_failed = True
    else:
        pot.wet = raw


def _find_plateau(pot: Pot, now: float) -> None:
    """Dry soil still reads more than air. When nothing falls any more, it is dry."""
    assert pot.wet is not None

    def day_mean(end: float) -> float | None:
        values = [raw for ts, raw in pot.samples if end - DAY < ts <= end]
        if len(values) < PLATEAU_MIN_SAMPLES:
            return None
        return sum(values) / len(values)

    after, before = day_mean(now), day_mean(now - PLATEAU_TIME)
    if after is None or before is None or pot.wet - after < MIN_SPAN:
        return
    if (
        _scaled(pot, after) < PLATEAU_BELOW
        and abs(_scaled(pot, before) - _scaled(pot, after)) < PLATEAU_FALL
    ):
        pot.dry = after


def days_left(pot: Pot, threshold: float, now: float, faster: float = 1) -> float | None:
    """Return the days until the pot reaches the threshold, as fast as it dried so far.

    `faster` is how much faster than in these days the room dries the pot now.
    """
    value = percent(pot)
    if value is None or trouble(pot, now) or value <= threshold:
        return None
    window = [(ts, _scaled(pot, raw)) for ts, raw in pot.samples if ts > now - RATE_OVER]
    # Only what came after the last watering.
    for index in range(len(window) - 1, 0, -1):
        if window[index][1] - window[index - 1][1] > WATERED_RISE:
            window = window[index:]
            break
    if not window or window[-1][0] - window[0][0] < RATE_MIN_TIME:
        return None
    first, last = window[0], window[-1]
    rate = (first[1] - last[1]) / (last[0] - first[0]) * DAY
    if rate < RATE_MIN:
        return None
    days = (value - threshold) / (rate * faster)
    return days if days <= FORECAST_MAX else None


def calendar_due(counted_at: float, used: float, interval: int, demand: float) -> float:
    """Return when a plant without a sensor needs water.

    `used` are the days of the interval that are used up at `counted_at`. In dry, warm
    air a day counts more than one, in a cool or dark room less.
    """
    return counted_at + max(0.0, interval - used) / demand * DAY
