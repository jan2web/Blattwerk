"""Tests for the plants: storage, readings, devices."""

from datetime import UTC, datetime, timedelta
from types import MappingProxyType

import pytest

from custom_components.blattwerk.catalog import load_catalog
from custom_components.blattwerk.const import DOMAIN
from custom_components.blattwerk.plants import PlantError, PlantManager
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util import dt as dt_util

START = datetime(2026, 12, 30, 9, tzinfo=UTC)
SENSOR, OTHER = "sensor.topf_1", "sensor.topf_2"
ATTRS = {"device_class": "moisture", "unit_of_measurement": "%"}


class Clock:
    """The time of the test. Moves only when told to."""

    now = START

    def forward(self, **kwargs):
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(dt_util, "utcnow", lambda: clock.now)
    monkeypatch.setattr(
        dt_util, "now", lambda tz=None: clock.now.astimezone(tz or UTC)
    )
    return clock


def new_entry(hass):
    entry = ConfigEntry(
        data={},
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        entry_id="blattwerk_entry",
        minor_version=1,
        options={},
        source="user",
        subentries_data=None,
        title="Blattwerk",
        unique_id=None,
        version=1,
    )
    hass.config_entries._entries[entry.entry_id] = entry
    return entry


@pytest.fixture
def entry(hass):
    return new_entry(hass)


@pytest.fixture
async def manager(hass, clock, entry):
    manager = PlantManager(hass, entry, load_catalog())
    await manager.async_start()
    hass.data[DOMAIN] = manager
    measure(hass, clock, SENSOR, 40)
    measure(hass, clock, OTHER, 40)
    yield manager
    await manager.async_stop()


def measure(hass, clock, sensor, value):
    hass.states.async_set(
        sensor, str(value), ATTRS, timestamp=clock.now.timestamp()
    )


async def every_hour(hass, clock, sensor, values):
    for value in values:
        clock.forward(hours=1)
        measure(hass, clock, sensor, value)
        await hass.async_block_till_done()
        # Values that stay the same raise no event, only the tick sees them.
        hass.data[DOMAIN]._async_tick(clock.now)


async def refused(awaitable):
    with pytest.raises(PlantError) as err:
        await awaitable
    return err.value.reason


async def calibrated(hass, clock, manager, species="monstera_deliciosa", sensor=SENSOR):
    key = await manager.async_add("Topf", species=species, sensor=sensor, watered=True)
    await every_hour(hass, clock, sensor, [85, 83, 82, 81, 80, 80])
    assert manager.moisture(key) == 100
    return key


async def test_from_new_to_thirsty_and_back(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    assert manager.state(key) == "good"
    await every_hour(hass, clock, SENSOR, [20] * 7)
    assert manager.state(key) == "thirsty"
    assert manager.as_dict(key)["moisture"] == 25
    await every_hour(hass, clock, SENSOR, [78])
    assert manager.state(key) == "good"


async def test_same_reading_different_plants(hass, clock, manager):
    monstera = await calibrated(hass, clock, manager)
    aloe = await calibrated(hass, clock, manager, "aloe_vera", OTHER)
    for _ in range(8):
        clock.forward(hours=1)
        measure(hass, clock, SENSOR, 18)
        measure(hass, clock, OTHER, 18)
        manager._async_tick(clock.now)
    assert (manager.state(monstera), manager.state(aloe)) == ("thirsty", "good")


@pytest.mark.parametrize("broken", ["unavailable", "unknown", "nan", "inf"])
async def test_broken_sensor_never_thirsty(hass, clock, manager, broken):
    key = await calibrated(hass, clock, manager)
    await every_hour(hass, clock, SENSOR, [20, 20])
    seen = set()
    for _ in range(60):
        clock.forward(hours=1)
        measure(hass, clock, SENSOR, broken)
        await hass.async_block_till_done()
        manager._async_tick(clock.now)
        seen.add(manager.state(key))
    assert seen == {"good", "check"}
    assert manager.as_dict(key)["trouble"] == "silent"
    assert manager.moisture(key) is None


async def test_unchanged_value_is_not_silence(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    for _ in range(40):
        clock.forward(hours=1)
        measure(hass, clock, SENSOR, 60)
        manager._async_tick(clock.now)
    assert manager.state(key) == "good"


async def test_unchanged_value_below_becomes_thirsty(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    for _ in range(8):
        clock.forward(hours=1)
        measure(hass, clock, SENSOR, 20)
        manager._async_tick(clock.now)
    assert manager.state(key) == "thirsty"


async def test_restart_during_calibration(hass, clock, entry, manager):
    key = await manager.async_add(
        "Topf", species="monstera_deliciosa", sensor=SENSOR, watered=True
    )
    await every_hour(hass, clock, SENSOR, [90, 85])
    await manager.async_stop()
    clock.forward(hours=2)
    again = PlantManager(hass, entry, load_catalog())
    await again.async_start()
    hass.data[DOMAIN] = again
    assert again.state(key) == "learning"
    await every_hour(hass, clock, SENSOR, [82, 80])
    assert again.moisture(key) == 100
    await again.async_stop()


async def test_restart_forgets_nothing(hass, clock, entry, manager):
    key = await calibrated(hass, clock, manager)
    await manager.async_update(key, {"threshold": 45, "name": "Moni"})
    await every_hour(hass, clock, SENSOR, [20] * 7)
    before, history = manager.as_dict(key), manager.history(key)
    await manager.async_stop()
    again = PlantManager(hass, entry, load_catalog())
    await again.async_start()
    hass.data[DOMAIN] = again
    assert again.as_dict(key) == before
    assert again.as_dict(key)["state"] == "thirsty"
    assert again.history(key) == history
    await again.async_stop()


async def test_frequent_readings_do_not_postpone_saving(hass, clock, manager):
    planned = []
    manager._store.async_delay_save = lambda data, delay: planned.append(data)
    await manager.async_add("Topf", watering="dry_well", sensor=SENSOR)
    for value in range(50, 60):
        clock.forward(seconds=10)
        measure(hass, clock, SENSOR, value)
        await hass.async_block_till_done()
    assert len(planned) == 1
    assert planned[0]()["plants"][0]["pot"]["last_raw"] == 59
    clock.forward(seconds=10)
    measure(hass, clock, SENSOR, 70)
    await hass.async_block_till_done()
    assert len(planned) == 2


async def test_calendar(hass, clock, manager):
    key = await manager.async_add("Orchi", species="phalaenopsis", watered=True)
    plant = manager.as_dict(key)
    assert (plant["state"], plant["interval"], plant["next"]) == (
        "good",
        8,
        "2027-01-07",
    )
    clock.forward(days=7)
    assert manager.state(key) == "good"
    clock.forward(days=1)
    assert manager.state(key) == "thirsty"
    await manager.async_water(key)
    assert manager.state(key) == "good"
    await manager.async_update(key, {"interval": 3})
    clock.forward(days=3)
    assert manager.state(key) == "thirsty"


async def test_never_watered_without_sensor(manager):
    key = await manager.async_add("Orchi", species="phalaenopsis")
    assert manager.state(key) == "thirsty"
    assert manager.next_watering(key) is None


async def test_own_species(manager):
    key = await manager.async_add("Unbekannt", watering="moist", sensor=SENSOR)
    assert manager.as_dict(key)["threshold"] == 65
    assert manager.as_dict(key)["species"] is None


async def test_watered_starts_calibration_or_mutes(hass, clock, manager):
    key = await manager.async_add("Topf", watering="dry_well", sensor=SENSOR)
    assert manager.as_dict(key)["calibrating_since"] is None
    await manager.async_water(key)
    assert manager.as_dict(key)["calibrating_since"] == clock.now.timestamp()
    await every_hour(hass, clock, SENSOR, [80] * 6 + [10] * 7)
    assert manager.state(key) == "thirsty"
    await manager.async_water(key)
    assert manager.state(key) == "good"
    assert manager.as_dict(key)["calibrated"]


async def test_refusals_leave_nothing_behind(hass, clock, manager):
    key = await manager.async_add("A", watering="dry_well", sensor=SENSOR)
    add = manager.async_add
    assert await refused(add("B", watering="dry_well", sensor=SENSOR)) == "sensor_used"
    assert await refused(add("B", watering="dry_well", sensor="sensor.x")) == "no_sensor"
    assert await refused(add("  ", watering="dry_well")) == "no_name"
    assert await refused(add("B", species="nope")) == "no_species"
    assert await refused(add("B")) == "no_species"
    assert await refused(add("B", watering="moist", area_id="nope")) == "no_area"
    assert list(manager.plants) == [key]
    other = await add("B", watering="dry_well", sensor=OTHER)
    before = manager.as_dict(other)
    bad = {"name": "C", "sensor": SENSOR}
    assert await refused(manager.async_update(other, bad)) == "sensor_used"
    assert manager.as_dict(other) == before
    assert await refused(manager.async_delete("nope")) == "not_found"
    assert await refused(manager.async_water("nope")) == "not_found"


async def test_sensors(hass, clock, manager):
    hass.states.async_set("sensor.temp", "20", {"device_class": "temperature"})
    own = er.async_get(hass).async_get_or_create("sensor", DOMAIN, "x")
    hass.states.async_set(own.entity_id, "50", ATTRS)
    key = await manager.async_add("A", watering="dry_well", sensor=SENSOR)
    measure(hass, clock, OTHER, "unavailable")
    found = {s["entity_id"]: (s["value"], s["used_by"]) for s in manager.sensors()}
    assert found == {SENSOR: (40, key), OTHER: (None, None)}
    await manager.async_delete(key)
    assert all(s["used_by"] is None for s in manager.sensors())


async def test_change_species_sensor_and_back_to_calendar(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    await manager.async_update(key, {"threshold": 40})
    await manager.async_update(key, {"species": "aloe_vera"})
    assert manager.as_dict(key)["threshold"] == 10
    assert manager.as_dict(key)["calibrated"]
    await manager.async_update(key, {"sensor": OTHER})
    assert manager.state(key) == "learning"
    await manager.async_update(key, {"species": "phalaenopsis"})
    plant = manager.as_dict(key)
    assert (plant["sensor"], plant["interval"], plant["threshold"]) == (None, 8, None)
    assert manager.history(key) == []


async def test_recalibrate(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    await manager.async_recalibrate(key)
    assert manager.state(key) == "learning"
    assert manager.history(key) == []


async def test_name_and_room_follow_home_assistant(hass, clock, manager):
    areas, devices = ar.async_get(hass), dr.async_get(hass)
    kitchen, hall = areas.async_create("Küche"), areas.async_create("Flur")
    key = await manager.async_add("Basil", watering="moist", area_id=kitchen.id)
    device = devices.async_get_device_by_identifier((DOMAIN, key), "blattwerk_entry")
    assert (device.name, device.area_id) == ("Basil", kitchen.id)
    devices.async_update_device(device.id, name_by_user="Bodo", area_id=hall.id)
    plant = manager.as_dict(key)
    assert (plant["name"], plant["area_id"]) == ("Bodo", hall.id)
    await manager.async_update(key, {"name": "Berta", "area_id": None})
    plant = manager.as_dict(key)
    assert (plant["name"], plant["area_id"]) == ("Berta", None)
    await manager.async_delete(key)
    assert devices.async_get_device_by_identifier((DOMAIN, key), "blattwerk_entry") is None


async def test_devices_without_plant_are_removed(hass, clock, entry, manager):
    devices = dr.async_get(hass)
    key = await manager.async_add("A", watering="moist")
    devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "gone")}
    )
    await manager.async_stop()
    again = PlantManager(hass, entry, load_catalog())
    await again.async_start()
    left = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert [device.identifiers for device in left] == [{(DOMAIN, key)}]
    await again.async_stop()


async def test_renamed_sensor_is_followed(hass, clock, manager):
    entities = er.async_get(hass)
    real = entities.async_get_or_create("sensor", "esphome", "p", suggested_object_id="p")
    measure(hass, clock, real.entity_id, 50)
    key = await manager.async_add("A", watering="dry_well", sensor=real.entity_id)
    entities.async_update_entity(real.entity_id, new_entity_id="sensor.balkon")
    await hass.async_block_till_done()
    assert manager.as_dict(key)["sensor"] == "sensor.balkon"
    clock.forward(hours=1)
    measure(hass, clock, "sensor.balkon", 33)
    await hass.async_block_till_done()
    assert manager._pots[key].last_raw == 33


async def thirsty(hass, clock, manager):
    """A plant that was watered once and is thirsty now."""
    key = await calibrated(hass, clock, manager)
    await every_hour(hass, clock, SENSOR, [15] * 8)
    assert manager.state(key) == "thirsty"
    return key


async def rise(hass, clock, value):
    for _ in range(4):
        clock.forward(minutes=10)
        measure(hass, clock, SENSOR, value)
        await hass.async_block_till_done()
        # The same value again raises no event, only the tick sees it.
        hass.data[DOMAIN]._async_tick(clock.now)


async def test_watering_is_ticked_off_by_itself(hass, clock, manager, entry):
    key = await thirsty(hass, clock, manager)
    before = manager.as_dict(key)["last_watered"]
    await rise(hass, clock, 78)
    plant = manager.as_dict(key)
    assert (plant["state"], plant["noticed"]["enough"]) == ("good", True)
    assert plant["last_watered"] == plant["noticed"]["at"] != before
    # It is still known after a restart.
    await manager.async_save()
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert again.as_dict(key)["noticed"] == plant["noticed"]
    await again.async_stop()
    await manager.async_not_watered(key)
    assert manager.as_dict(key)["last_watered"] == before
    assert manager.as_dict(key)["noticed"] is None


async def test_noticed_is_shown_for_a_day(hass, clock, manager):
    key = await thirsty(hass, clock, manager)
    await rise(hass, clock, 78)
    clock.forward(hours=19)
    assert manager.as_dict(key)["noticed"] is None


async def test_a_tap_is_not_noticed_again(hass, clock, manager):
    key = await thirsty(hass, clock, manager)
    await manager.async_water(key)
    tapped = manager.as_dict(key)["last_watered"]
    await rise(hass, clock, 78)
    assert manager.as_dict(key)["noticed"] is None
    assert manager.as_dict(key)["last_watered"] == tapped


async def test_too_little_water(hass, clock, manager):
    key = await thirsty(hass, clock, manager)
    before = manager.as_dict(key)["last_watered"]
    await every_hour(hass, clock, SENSOR, [7] * 7)
    await rise(hass, clock, 20)
    plant = manager.as_dict(key)
    assert (plant["state"], plant["noticed"]["enough"]) == ("thirsty", False)
    assert plant["last_watered"] == before


async def test_wet_soil(hass, clock, manager):
    key = await calibrated(hass, clock, manager)
    manager.house = {"time": "18:00", "phones": [], "sent": None, "asked": {}, "told": []}
    await every_hour(hass, clock, SENSOR, [78] * 24 * 6)
    assert manager.as_dict(key)["soaked"] is None
    await every_hour(hass, clock, SENSOR, [78] * 24 * 7)
    assert manager.as_dict(key)["soaked"] >= 7
    message = manager._message_of_the_day()[0]
    assert "Topf" in message
    # Said once, and silent after somebody has read it.
    assert "wet" not in str(manager._message_of_the_day())
    await manager.async_soaked_seen(key)
    assert manager.as_dict(key)["soaked"] is None
    await every_hour(hass, clock, SENSOR, [78] * 24 * 5)
    assert manager.as_dict(key)["soaked"] is not None
    await every_hour(hass, clock, SENSOR, [50])
    assert manager.as_dict(key)["soaked"] is None


async def test_data_of_beta_3(hass, entry, manager):
    """What an older version stored is still understood."""
    area = ar.async_get(hass).async_create("Zimmer").id
    key = await manager.async_add("A", species="monstera_deliciosa", sensor=SENSOR)
    data = manager._data()
    for field in ("noticed", "soaked_until"):
        del data["plants"][0][field]
    for field in ("rise_since", "rise_from", "rise_after", "watered_at", "soaked_since"):
        del data["plants"][0]["pot"][field]
    data["rooms"] = {area: {"windows": ["e", "s"], "heating": "floor"}}
    await manager._store.async_save(data)
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert again.rooms[area]["windows"] == [[4, 90], [7, 180]]
    assert again.as_dict(key)["noticed"] is None
    await again.async_stop()


async def test_door_and_look(hass, entry, manager):
    area = ar.async_get(hass).async_create("Zimmer").id
    await manager.async_set_room(area, [[7, 180]], "floor", 10)
    manager.rooms[area]["light"] = {"share": 0.8}
    # The door moves, the windows stay: what was measured is still true.
    await manager.async_set_room(area, [[7, 180]], "floor", 1)
    assert (manager.rooms[area]["door"], manager.rooms[area]["light"]) == (1, {"share": 0.8})
    await manager.async_set_look("pop")
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert (again.rooms[area]["door"], again.look) == (1, "pop")
    await again.async_stop()
    # Not in the middle of a window.
    await manager.async_set_room(area, [[7, 180]], "floor", 7)
    assert manager.rooms[area]["door"] is None


async def test_wet_soil_in_winter_is_not_told_too_late(hass, clock, manager, monkeypatch):
    key = await calibrated(hass, clock, manager, "aloe_vera")
    monkeypatch.setattr(manager, "demand", lambda key: 0.3)
    await every_hour(hass, clock, SENSOR, [78] * 24 * 9)
    assert manager.as_dict(key)["soaked"] is None
    await every_hour(hass, clock, SENSOR, [78] * 24 * 2)
    assert manager.as_dict(key)["soaked"] >= 10
