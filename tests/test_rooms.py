"""Tests for the sensors of a room, with a made-up home."""

from datetime import timedelta

import pytest

from homeassistant.const import EntityCategory
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from custom_components.blattwerk.plants import PlantManager
from tests.test_plants import (  # noqa: F401
    SENSOR,
    calibrated,
    clock,
    entry,
    every_hour,
    manager,
    measure,
    refused,
)

UNITS = {"temperature": "°C", "humidity": "%", "illuminance": "lx", "moisture": "%"}


@pytest.fixture
def kitchen(hass):
    return ar.async_get(hass).async_create("Küche").id


def add(hass, name, kind, value, area=None, device=None, unit=None, **options):
    """Add an entity to the made-up home."""
    entry = er.async_get(hass).async_get_or_create(
        "sensor", "test", name, suggested_object_id=name, device_id=device, **options
    )
    if area:
        er.async_get(hass).async_update_entity(entry.entity_id, area_id=area)
    hass.states.async_set(
        entry.entity_id,
        str(value),
        {"device_class": kind, "unit_of_measurement": unit or UNITS[kind]},
    )
    return entry.entity_id


def new_device(hass, name, area=None):
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id="blattwerk_entry", identifiers={("test", name)}
    )
    return dr.async_get(hass).async_update_device(device.id, area_id=area).id


async def room_of(manager, key):
    manager._read_rooms()
    return manager.as_dict(key)["room"]


async def test_all_sensors_of_the_room(hass, manager, kitchen):
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    assert (await room_of(manager, key))["temperature"] is None
    add(hass, "t1", "temperature", 20, kitchen)
    add(hass, "t2", "temperature", 21, kitchen)
    add(hass, "t3", "temperature", 28, kitchen)
    add(hass, "h", "humidity", 40, kitchen)
    add(hass, "l", "illuminance", 500, kitchen)
    room = await room_of(manager, key)
    # One sensor in the sun does not decide alone.
    assert (room["temperature"], room["humidity"], room["light"]) == (21, 40, 500)
    assert len(room["sources"]["temperature"]) == 3


async def test_what_does_not_count(hass, manager, kitchen):
    other = ar.async_get(hass).async_create("Bad").id
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    add(hass, "bath", "temperature", 25, other)
    add(hass, "none", "temperature", 25)
    add(hass, "chip", "temperature", 45, kitchen, entity_category=EntityCategory.DIAGNOSTIC)
    add(hass, "hidden", "temperature", 30, kitchen, hidden_by=er.RegistryEntryHider.USER)
    add(hass, "broken", "temperature", "unavailable", kitchen)
    add(hass, "nan", "temperature", "nan", kitchen)
    add(hass, "crazy", "temperature", 900, kitchen)
    add(hass, "odd", "humidity", 9, kitchen, unit="g/m³")
    room = await room_of(manager, key)
    assert room["temperature"] is None
    assert room["sources"] == {}


async def test_thermostat_and_devices(hass, manager, kitchen):
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    nas = new_device(hass, "nas", kitchen)
    disk = add(hass, "disk", "temperature", 34, device=nas)
    thermostat = er.async_get(hass).async_get_or_create("climate", "test", "floor")
    er.async_get(hass).async_update_entity(thermostat.entity_id, area_id=kitchen)
    hass.states.async_set(
        thermostat.entity_id, "heat", {"current_temperature": 20.5, "temperature": 24}
    )
    room = await room_of(manager, key)
    assert room["temperature"] == 20.5
    assert disk not in room["sources"]["temperature"]


async def test_the_chosen_sensor_wins(hass, manager, kitchen):
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    add(hass, "t1", "temperature", 20, kitchen)
    chosen = add(hass, "t2", "temperature", 77, kitchen, unit="°F")
    ar.async_get(hass).async_update(kitchen, temperature_entity_id=chosen)
    room = await room_of(manager, key)
    assert room["temperature"] == 25
    assert room["sources"]["temperature"] == [chosen]
    hass.states.async_set(chosen, "unavailable", {"device_class": "temperature"})
    assert (await room_of(manager, key))["temperature"] == 20


async def test_soil_temperature_of_a_sensor_with_one_pot(hass, manager, kitchen):
    probe = new_device(hass, "probe", kitchen)
    moisture = add(hass, "m", "moisture", 40, device=probe)
    add(hass, "soil", "temperature", 12, device=probe)
    add(hass, "leaf", "illuminance", 900, device=probe)
    add(hass, "t", "temperature", 21, kitchen)
    key = await manager.async_add(
        "A", species="monstera_deliciosa", sensor=moisture, area_id=kitchen
    )
    room = await room_of(manager, key)
    assert (room["temperature"], room["soil_temperature"]) == (21, 12)
    assert room["light"] == 900
    assert room["hints"] == ["cold"]
    # With a second pot on the same board nobody knows whose soil it is.
    add(hass, "m2", "moisture", 40, device=probe)
    room = await room_of(manager, key)
    assert (room["temperature"], room["soil_temperature"]) == (21, None)


async def days_until_thirsty(hass, clock, manager, key):  # noqa: F811
    await manager.async_water(key)
    for ticks in range(1, 60 * 144):
        clock.now += timedelta(minutes=10)
        manager._async_tick(clock.now)
        if manager.state(key) == "thirsty":
            return ticks / 144
    return None


async def test_the_room_moves_the_calendar(hass, clock, manager, kitchen):  # noqa: F811
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    assert await days_until_thirsty(hass, clock, manager, key) == pytest.approx(10, abs=1)
    add(hass, "t", "temperature", 26, kitchen)
    add(hass, "h", "humidity", 25, kitchen)
    manager._read_rooms()
    assert manager.as_dict(key)["room"]["demand"] == 145
    assert await days_until_thirsty(hass, clock, manager, key) == pytest.approx(7, abs=1)
    add(hass, "t", "temperature", 17, kitchen)
    add(hass, "h", "humidity", 75, kitchen)
    manager._read_rooms()
    assert await days_until_thirsty(hass, clock, manager, key) == pytest.approx(15, abs=1.5)


async def test_a_due_day_stays(hass, clock, manager, kitchen):  # noqa: F811
    add(hass, "t", "temperature", 30, kitchen)
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    await days_until_thirsty(hass, clock, manager, key)
    due = manager.as_dict(key)["next"]
    add(hass, "t", "temperature", 12, kitchen)
    for _ in range(144 * 3):
        clock.now += timedelta(minutes=10)
        manager._async_tick(clock.now)
        assert manager.as_dict(key)["next"] == due
        assert manager.state(key) == "thirsty"
    await manager.async_update(key, {"interval": 60})
    assert manager.state(key) == "good"


async def test_the_light_of_a_whole_day(hass, clock, manager, kitchen):  # noqa: F811
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    for tick in range(150):
        add(hass, "l", "illuminance", 100 if 48 <= tick < 96 else 0, kitchen)
        clock.now += timedelta(minutes=10)
        manager._async_tick(clock.now)
        if tick == 100:
            # At night it is always dark, that alone is no reason to complain.
            assert manager.as_dict(key)["room"]["hints"] == []
    assert manager.as_dict(key)["room"]["hints"] == ["dark"]
    assert manager.as_dict(key)["room"]["demand"] == 80


async def test_forecast_with_a_sensor(hass, clock, manager, kitchen):  # noqa: F811
    key = await calibrated(hass, clock, manager)
    await manager.async_update(key, {"area_id": kitchen})
    add(hass, "t", "temperature", 21, kitchen)
    add(hass, "h", "humidity", 50, kitchen)
    manager._usual.clear()
    manager._read_rooms()
    assert manager.next_watering(key) is None
    # From 100 % down by 10 % a day, limit 30 %.
    await every_hour(hass, clock, SENSOR, [80 - hour / 3 for hour in range(48)])
    normal = manager.next_watering(key)
    assert (normal - clock.now.date()).days in (4, 5, 6)
    # Now the air gets dry: the same pot will be thirsty sooner.
    add(hass, "h", "humidity", 5, kitchen)
    manager._read_rooms()
    assert manager.next_watering(key) < normal
    assert manager.state(key) == "good"


async def test_plants_of_the_first_beta(hass, clock, entry, manager):  # noqa: F811
    key = await manager.async_add("A", species="phalaenopsis", watered=True)
    clock.forward(days=3)
    stored = manager._data()
    for field in ("used", "counted_at", "due", "spot"):
        del stored["plants"][0][field]
    manager.plants.clear()
    await manager._store.async_save(stored)
    await manager.async_start()
    assert manager.as_dict(key)["next"] == "2027-01-07"
    assert manager.as_dict(key)["spot"] is None


async def test_pot_on_the_heated_floor(hass, manager, kitchen):
    hass.config.latitude = 52
    await manager.async_set_room(kitchen, [[4, 90]], "floor")
    add(hass, "t", "temperature", 21, kitchen)
    add(hass, "h", "humidity", 50, kitchen)
    key = await manager.async_add("A", species="monstera_deliciosa", area_id=kitchen)
    before = await room_of(manager, key)
    assert (before["warm_spot"], before["soil_guess"]) == (False, None)
    await manager.async_update(key, {"spot": "floor_heated"})
    room = await room_of(manager, key)
    assert (room["warm_spot"], room["soil_guess"]) == (True, 24)
    assert room["demand"] > before["demand"]
    # The thermostat knows better than the calendar whether the floor is warm.
    entry = er.async_get(hass).async_get_or_create("climate", "test", "floor")
    er.async_get(hass).async_update_entity(entry.entity_id, area_id=kitchen)
    hass.states.async_set(entry.entity_id, "off", {"hvac_modes": ["off", "heat"]})
    assert (await room_of(manager, key))["warm_spot"] is False
    # An air conditioner that is off does not.
    hass.states.async_set(entry.entity_id, "off", {"hvac_modes": ["off", "cool"]})
    assert (await room_of(manager, key))["warm_spot"] is True


async def test_the_floor_is_cold_in_summer(hass, clock, manager, kitchen):  # noqa: F811
    hass.config.latitude = 52
    key = await manager.async_add("A", species="monstera_deliciosa", spot="floor_heated", area_id=kitchen)
    assert (await room_of(manager, key))["warm_spot"] is True
    clock.forward(days=190)
    assert (await room_of(manager, key))["warm_spot"] is False
    entry = er.async_get(hass).async_get_or_create("climate", "test", "floor")
    er.async_get(hass).async_update_entity(entry.entity_id, area_id=kitchen)
    hass.states.async_set(entry.entity_id, "heat", {"hvac_action": "heating"})
    assert (await room_of(manager, key))["warm_spot"] is True


async def test_another_heating_moves_the_spots(manager, kitchen):
    keys = [
        await manager.async_add(
            spot, species="monstera_deliciosa", spot=spot, area_id=kitchen
        )
        for spot in ("floor", "sill_radiator", "raised")
    ]

    def spots():
        return [manager.as_dict(key)["spot"] for key in keys]

    assert spots() == ["floor", "sill_radiator", "raised"]
    await manager.async_set_room(kitchen, [], "floor")
    assert spots() == ["floor_heated", "sill", "raised"]
    # A wrong tap can be corrected without losing anything.
    await manager.async_set_room(kitchen, [], "radiators")
    assert spots() == ["floor", "sill_radiator", "raised"]


async def test_rooms_are_remembered(hass, entry, manager, kitchen):  # noqa: F811
    await manager.async_set_room(kitchen, [[10, 270], [1, 0]], "radiators")
    assert manager.rooms == {kitchen: {"windows": [[1, 0], [10, 270]], "heating": "radiators", "door": None}}
    assert await refused(manager.async_set_room("gone", [], "floor")) == "no_area"
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert again.rooms == manager.rooms
    await again.async_stop()


async def test_windows_count_until_a_light_sensor_is_there(hass, manager, kitchen):
    hass.config.latitude = 52
    key = await manager.async_add("A", species="echeveria_elegans", area_id=kitchen)
    unknown = await room_of(manager, key)
    assert unknown["hints"] == []
    await manager.async_set_room(kitchen, [[1, 0]], "radiators")
    north = await room_of(manager, key)
    await manager.async_set_room(kitchen, [[1, 0], [7, 180]], "radiators")
    south = await room_of(manager, key)
    assert north["demand"] < unknown["demand"] < south["demand"]
    assert (north["hints"], south["hints"]) == (["no_sun"], [])
    await manager.async_set_room(kitchen, [], "radiators")
    assert (await room_of(manager, key))["hints"] == ["no_window"]
    add(hass, "l", "illuminance", 900, kitchen)
    measured = await room_of(manager, key)
    assert (measured["hints"], measured["demand"]) == ([], unknown["demand"])
