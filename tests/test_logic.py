"""Tests for the calculation. Times are hours, so that they are easy to read."""

import math

import pytest

from custom_components.blattwerk import logic
from custom_components.blattwerk.logic import Pot

H = 3600


def feed(pot, threshold, start, values, step=1.0):
    """Feed one value per `step` hours. Returns the hour of the last one."""
    hour = start
    for index, raw in enumerate(values):
        hour = start + index * step
        logic.add_sample(pot, threshold, hour * H, raw)
    return hour


def calibrated(wet=80.0, dry=0.0):
    pot = Pot(last_seen=0)
    pot.wet, pot.dry = wet, dry
    return pot


# --- Scale


def test_new_pot_is_learning():
    pot = Pot(last_seen=0)
    assert logic.pot_state(pot, 0) == "learning"
    assert logic.percent(pot) is None


def test_calibration_takes_the_value_after_six_hours():
    pot = Pot(last_seen=0)
    logic.start_calibration(pot, 0)
    feed(pot, 30, 0, [95, 90, 86, 84, 82, 81])
    assert logic.pot_state(pot, 5 * H) == "learning"
    logic.add_sample(pot, 30, 6 * H, 80)
    assert pot.wet == 80
    assert pot.calibrating_since is None
    assert logic.percent(pot) == 100
    assert logic.pot_state(pot, 6 * H) == "good"


def test_percent_is_clamped():
    pot = calibrated(wet=80)
    feed(pot, 30, 0, [90])
    assert logic.percent(pot) == 100
    pot = calibrated(wet=80, dry=30)
    feed(pot, 30, 0, [28])
    assert logic.percent(pot) == 0


def test_same_reading_different_plants():
    """The acceptance example: Monstera needs water, Aloe vera does not."""
    monstera, aloe = calibrated(), calibrated()
    values = [18] * 8  # 22.5 % of this pot
    feed(monstera, 30, 0, values)
    feed(aloe, 10, 0, values)
    assert logic.pot_state(monstera, 7 * H) == "thirsty"
    assert logic.pot_state(aloe, 7 * H) == "good"


def test_calibration_missed_when_sensor_was_away():
    pot = Pot(last_seen=0)
    logic.start_calibration(pot, 0)
    logic.add_sample(pot, 30, 1 * H, 90)
    logic.add_sample(pot, 30, 40 * H, 55)
    assert pot.wet is None
    assert pot.calibrating_since is None
    assert pot.calibration_failed
    logic.start_calibration(pot, 41 * H)
    assert not pot.calibration_failed


def test_calibration_fails_without_water():
    pot = Pot(last_seen=0)
    logic.start_calibration(pot, 0)
    feed(pot, 30, 0, [2] * 8)
    assert pot.wet is None
    assert pot.calibration_failed


# --- Thirsty


def test_thirsty_only_after_six_hours():
    pot = calibrated()
    feed(pot, 30, 0, [20] * 6)
    assert logic.pot_state(pot, 5.9 * H) == "good"
    logic.add_sample(pot, 30, 6 * H, 20)
    assert logic.pot_state(pot, 6 * H) == "thirsty"


def test_short_dip_starts_over():
    pot = calibrated()
    feed(pot, 30, 0, [20, 20, 20, 20, 30, 20, 20, 20, 20, 20])
    assert logic.pot_state(pot, 9 * H) == "good"


def test_watering_clears_and_noise_does_not():
    pot = calibrated(wet=100)
    end = feed(pot, 30, 0, [28] * 7)
    assert logic.pot_state(pot, end * H) == "thirsty"
    logic.add_sample(pot, 30, (end + 1) * H, 32)
    assert logic.pot_state(pot, (end + 1) * H) == "thirsty"
    logic.add_sample(pot, 30, (end + 2) * H, 70)
    assert logic.pot_state(pot, (end + 2) * H) == "good"


def test_mute_lasts_a_day():
    pot = calibrated()
    end = feed(pot, 30, 0, [10] * 8)
    logic.mute(pot, end * H)
    assert logic.pot_state(pot, (end + 1) * H) == "good"
    feed(pot, 30, end + 1, [10] * 25)
    assert logic.pot_state(pot, (end + 25) * H) == "thirsty"


def test_threshold_change_applies_at_once():
    pot = calibrated(wet=100)
    end = feed(pot, 30, 0, [22] * 8)
    logic.threshold_changed(pot, 20)
    assert logic.pot_state(pot, end * H) == "good"


# --- Sensor trouble


def test_silent_sensor_is_never_thirsty():
    pot = calibrated()
    feed(pot, 30, 0, [20, 20])
    assert logic.pot_state(pot, 20 * H) == "good"
    assert logic.pot_state(pot, 25.1 * H) == "check"
    assert logic.trouble(pot, 25.1 * H) == "silent"


def test_silent_beats_thirsty():
    pot = calibrated()
    feed(pot, 30, 0, [10] * 8)
    assert logic.pot_state(pot, 8 * H) == "thirsty"
    assert logic.pot_state(pot, 32 * H) == "check"


def test_gap_does_not_count_as_dry_time():
    """Below, then a day of silence, then below: the six hours start again."""
    pot = calibrated()
    logic.add_sample(pot, 30, 0, 20)
    logic.add_sample(pot, 30, 30 * H, 20)
    assert logic.pot_state(pot, 30 * H) == "good"


def test_pulled_out_beats_everything():
    pot = calibrated()
    end = feed(pot, 30, 0, [10] * 8)
    assert logic.pot_state(pot, end * H) == "thirsty"
    end = feed(pot, 30, end + 0.25, [1] * 60, 0.25)
    assert logic.pot_state(pot, end * H) == "check"
    assert logic.trouble(pot, end * H) == "pulled"
    assert logic.percent(pot) is None


def test_pulled_out_slowly_filtered():
    pot = calibrated()
    feed(pot, 30, 0, [40, 30, 18, 8, 2, 1], 0.1)
    assert logic.pot_state(pot, 0.5 * H) == "check"


def test_put_back():
    pot = calibrated()
    feed(pot, 30, 0, [40, 1, 1, 40])
    assert logic.pot_state(pot, 3 * H) == "good"
    assert logic.percent(pot) == 50


def test_dry_soil_near_zero_is_thirsty():
    """A pot that dries out slowly down to zero is dry, not unplugged."""
    pot = calibrated()
    values = [40 * math.exp(-0.02 * hour) for hour in range(200)]
    end = feed(pot, 30, 0, values)
    assert logic.pot_state(pot, end * H) == "thirsty"


@pytest.mark.parametrize("raw", [math.nan, math.inf, -math.inf])
def test_nonsense_is_ignored(raw):
    pot = calibrated()
    logic.add_sample(pot, 30, 0, 50)
    logic.add_sample(pot, 30, H, raw)
    assert pot.last_raw == 50
    assert pot.last_seen == 0


def test_old_or_repeated_value_is_ignored():
    pot = calibrated()
    logic.add_sample(pot, 30, 5 * H, 50)
    logic.add_sample(pot, 30, 5 * H, 10)
    logic.add_sample(pot, 30, 4 * H, 10)
    assert pot.last_raw == 50


# --- Really dry


def test_cactus_is_reported_when_nothing_changes_any_more():
    """Dry soil still reads 18. Without the plateau rule that is 22 % for ever."""
    pot = calibrated(wet=80)
    values = [18 + 62 * math.exp(-0.01 * hour) for hour in range(24 * 40)]
    end = feed(pot, 10, 0, values)
    assert 17 < pot.dry < 22
    assert logic.pot_state(pot, end * H) == "thirsty"


def test_no_plateau_while_drying():
    pot = calibrated(wet=80)
    values = [80 - 0.05 * hour for hour in range(24 * 55)]  # down to 14
    feed(pot, 10, 0, values)
    assert pot.dry == 0


def test_no_plateau_while_still_moist():
    pot = calibrated(wet=80)
    feed(pot, 10, 0, [40] * 24 * 6)
    assert pot.dry == 0


def test_daily_swing_does_not_hide_the_plateau():
    pot = calibrated(wet=80)
    values = [20 + 2 * math.sin(hour / 24 * 2 * math.pi) for hour in range(24 * 6)]
    feed(pot, 10, 0, values)
    assert pot.dry == pytest.approx(20, abs=0.5)


def test_no_plateau_across_a_gap():
    pot = calibrated(wet=80)
    logic.add_sample(pot, 10, 0, 20)
    logic.add_sample(pot, 10, 80 * H, 20)
    assert pot.dry == 0


# --- Samples


def test_one_sample_per_hour_and_not_for_ever():
    pot = calibrated()
    feed(pot, 30, 0, [50] * 4 * 24 * 40, 0.25)
    assert 24 * 34 <= len(pot.samples) <= 24 * 36
    assert logic.history(pot)[-1][1] == pytest.approx(62.5, abs=0.1)


# --- Calendar


def test_calendar():
    now = 1000 * logic.DAY
    assert logic.calendar_due(now, 0, 8, 1) == now + 8 * logic.DAY
    # In dry air the same interval is over sooner, in a cool room later.
    assert logic.calendar_due(now, 0, 8, 1.6) == now + 5 * logic.DAY
    assert logic.calendar_due(now, 2, 8, 0.6) == pytest.approx(now + 10 * logic.DAY)
    assert logic.calendar_due(now, 9, 8, 1) == now


def dried(rate, hours, before=()):
    """Return a pot that loses `rate` percent a day."""
    pot = logic.Pot(last_seen=0, wet=100)
    values = [*before, *(100 - rate / 24 * h for h in range(hours + 1))]
    for hour, raw in enumerate(values):
        logic.add_sample(pot, 30, (hour + 1) * logic.HOUR, raw)
    return pot, len(values) * logic.HOUR


def test_days_left():
    pot, now = dried(10, 48)
    assert logic.days_left(pot, 30, now) == pytest.approx(5, abs=0.1)
    assert logic.days_left(pot, 30, now, 2) == pytest.approx(2.5, abs=0.1)
    # Watering in between: only what came after it counts.
    pot, now = dried(10, 30, before=[60, 58, 56, 54])
    assert logic.days_left(pot, 30, now) == pytest.approx(5.75, abs=0.1)


def test_no_forecast_without_a_reason():
    assert logic.days_left(*_args(dried(10, 12))) is None  # too short
    assert logic.days_left(*_args(dried(0.2, 60))) is None  # does not dry
    assert logic.days_left(*_args(dried(1, 60))) is None  # too far away
    assert logic.days_left(*_args(dried(40, 47))) is None  # below already
    pot, now = dried(10, 48)
    assert logic.days_left(pot, 30, now + 2 * logic.DAY) is None  # silent
    assert logic.days_left(logic.Pot(last_seen=now), 30, now) is None


def _args(dried_pot):
    return dried_pot[0], 30, dried_pot[1]


# --- Noticed watering


def level(pot, start, values, step=600):
    """Feed one reading every ten minutes. Returns the time of the last one."""
    for number, raw in enumerate(values):
        logic.add_sample(pot, 30, start + number * step, raw)
    return start + (len(values) - 1) * step


def test_watering_is_noticed():
    pot = logic.Pot(last_seen=0, wet=80)
    now = level(pot, 600, [20] * 12)
    assert pot.watered_at is None
    level(pot, now + 600, [70, 78])
    # One or two readings can be a mistake of the sensor.
    assert pot.watered_at is None
    level(pot, now + 1800, [77, 76])
    assert pot.watered_at == now + 600


def test_a_slow_rise_from_the_saucer_is_noticed():
    pot = logic.Pot(last_seen=0, wet=80)
    now = level(pot, 600, [20] * 12)
    level(pot, now + 600, [20 + n for n in range(20)])
    assert pot.watered_at is not None


@pytest.mark.parametrize(
    "values",
    [
        [20, 60, 20, 20, 20, 20],  # a single wrong value
        [20, 23, 26, 28, 26, 23, 20] * 4,  # warm and cold soil
        [40, 2, 2, 2, 60, 60, 60, 60, 60],  # pulled out and put back deeper
        [70, 60, 50, 45, 45, 45],  # drying
    ],
)
def test_what_is_no_watering(values):
    pot = logic.Pot(last_seen=0, wet=80)
    level(pot, 600, [values[0]] * 12 + values)
    assert pot.watered_at is None


def test_a_sip_does_not_hide_the_real_watering():
    pot = logic.Pot(last_seen=0, wet=80)
    now = level(pot, 600, [4] * 12)
    now = level(pot, now + 600, [18] * 12)
    sip = pot.watered_at
    assert sip is not None
    now = level(pot, now + 600, [75] * 4)
    assert pot.watered_at > sip
    # The second can an hour later belongs to the same watering.
    real = pot.watered_at
    now = level(pot, now + 600, [60] * 6)
    level(pot, now + 600, [79] * 6)
    assert pot.watered_at == real


# --- Too wet


def test_soaked():
    pot = calibrated(wet=80)
    now = feed(pot, 30, 0, [76] * 24 * 8, 1) or 24 * 8 * H
    now = pot.last_seen
    assert logic.soaked(pot, now, 7) == 7
    assert logic.soaked(pot, now, 10) is None
    # Silence and a reading below 80 % start over.
    assert logic.soaked(pot, now + 2 * logic.DAY, 7) is None
    logic.add_sample(pot, 30, now + H, 60)
    assert logic.soaked(pot, now + H, 7) is None
