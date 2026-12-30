# Blattwerk 0.1 Implementation Plan

**Goal:** A Home Assistant integration that tells for every plant when it needs water, with its own page.

**Architecture:** `logic.py` is pure calculation on unix timestamps. `plants.py` (`PlantManager`) owns storage, sensor listening, devices and a 10 minute tick. Entity platforms and websocket commands only read from and call the manager. The page is one Lit element fed by one subscription.

**Tech stack:** Home Assistant 2026.12, Python 3.14, Lit 3, esbuild, pytest, node --test.

## Global constraints

- Domain `blattwerk`; no requirements, no cloud; German and English.
- Selectable sensors: domain `sensor`, `device_class: moisture`, unit `%`, not from Blattwerk, not used by another plant.
- Everybody may view and press "Gegossen". Only admins add, change, delete, calibrate.
- Thresholds 10 / 30 / 50 / 65 %, calendar every 8 days. Thirsty after 6 h below the threshold. Silent after 24 h. "Gegossen" mutes a sensor plant for 24 h.
- Calibration: value 6 h after watering = 100 %. Plateau: fall < 1 point in 3 days and below 40 % = new 0 %. (Moved from 0.2 to 0.1: without it a cactus is never reported.)
- Not in 0.1: forecast, watering detection, notification, "too wet", averaging the upper end.

## Decisions the spec leaves open

- Plants without a sensor run by calendar. Default days by type: 14 / 10 / 7 / 4 / 8.
- "Pulled out": raw value <= 5 while the highest value of the last hour or the previous value was >= 10. Ends at raw >= 8, on "Gegossen" and on new calibration.
- "Thirsty" ends at threshold + 5 points, so that noise does not make it flicker.
- Calibration fails, with a hint to water again, when the first value comes more than 24 h after watering or is not at least 10 above dry.
- One sample per hour is stored, for 35 days, raw, in the integration's own storage.
- Name and room live in the device registry, so changes made in Home Assistant show up on the page.
- Species missing in the catalogue: choose the watering type and a name by hand.

## Review focus

1. Sensor goes `unavailable`/`unknown`/`nan` while below the threshold: must never become thirsty.
2. Sensor reports the same value for days (no state change): must not count as silent.
3. Home Assistant restarts during the six hours of calibration: calibration must finish.
4. The sensor entity is renamed, or the plant's device is deleted on the device page: the plant follows or goes away.
5. Two people edit at once, or a sensor is taken meanwhile: clear refusal, no half-made plant.

## Tasks

1. **`logic.py`** (`tests/test_logic.py`): `Pot` dataclass; `add_sample(pot, threshold, ts, raw)`, `percent(pot, raw=None)`, `pot_state(pot, now)`, `start_calibration(pot, ts)`, `mute(pot, ts)`, `threshold_changed(pot, threshold)`, `calendar_due(last, interval)`, `calendar_state(last, interval, today)`.
2. **`catalog.json`, `catalog.py`** (`tests/test_catalog.py`): about 150 entries `{id, de, en, bot, water, alt?}`; ids and names unique, known watering types only.
3. **`plants.py`** (`tests/test_plants.py`): `PlantManager` with `async_load/add/update/delete/water/recalibrate`, `sensors()`, `as_dict(plant)`, `history(id)`.
4. **Entities, `websocket.py`, `config_flow.py`, `__init__.py`, translations.**
5. **`frontend-src/`**: overview, plant page, add flow, edit sheets; pure helpers in `model.js` with tests.
6. **Try it in a throwaway Home Assistant** with made-up sensors, as admin and as guest, on phone and desktop width, including restart.
7. **README**, read the whole code once more against the spec.

## Added after beta 1

- Catalogue with care data, see `pflanzendaten.md`. The page builds the care guide from the fields and one tip per plant.
- `room_logic.py` (pure) and `rooms.py` (registries, states): the climate around a plant. It scales how fast the interval is used up; a day that is due stays due.
- A forecast for plants with a sensor, from their own drying curve and the climate now.
- Plants stored by beta 1 get the new keys on start.
- The heating of the home is an option of the config entry, asked at setup and changeable on the page. Every plant can have a spot. On a heated floor (+3 °C) or above a radiator (+2 °C) the pot counts as warmer than the room. These two numbers are guesses: sources agree on the effect but give no measurements. A soil temperature sensor replaces them.
- Heated means: a thermostat of the room is heating, or it is October to April (north) and not all thermostats are off.
