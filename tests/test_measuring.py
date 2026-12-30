"""Tests for measuring the light, with a made-up sensor and made-up automations."""

from datetime import timedelta

import pytest

from custom_components.blattwerk import async_remove_entry, light, measuring, plan
from custom_components.blattwerk.plants import PlantManager
from homeassistant.core import CoreState
from homeassistant.helpers import area_registry as ar, entity_registry as er
from tests.test_plants import clock, entry, manager, refused  # noqa: F401

PAUSED, RUNNING, OFF = (f"automation.{name}" for name in ("flur", "nacht", "urlaub"))
EYE = "sensor.eye"
CELL = 58
LUX = {"device_class": "illuminance", "unit_of_measurement": "lx"}


@pytest.fixture
async def room(hass, manager, monkeypatch):  # noqa: F811
    """A room to the south, a motion sensor and three automations."""
    hass.set_state(CoreState.running)
    hass.config.latitude, hass.config.longitude = 51.3, 9.5
    area = ar.async_get(hass).async_create("Zimmer").id
    await manager.async_set_room(area, [[7, 180]], "radiators")
    for entity_id, state in ((PAUSED, "on"), (RUNNING, "on"), (OFF, "off")):
        hass.states.async_set(entity_id, state)
    monkeypatch.setattr(
        measuring,
        "automations_with_entity",
        lambda hass, entity_id: [PAUSED, RUNNING, OFF] if entity_id == EYE else [],
    )

    def switch(state):
        async def handle(call):
            for entity_id in call.data["entity_id"]:
                hass.states.async_set(entity_id, state)

        return handle

    hass.services.async_register("automation", "turn_on", switch("on"))
    hass.services.async_register("automation", "turn_off", switch("off"))
    hass.states.async_set(EYE, "0", LUX)
    return area


def states(hass):
    return [hass.states.get(entity_id).state for entity_id in (PAUSED, RUNNING, OFF)]


async def start(manager, area, cell=CELL, **more):  # noqa: F811
    key = await manager.async_add(
        "Monstera", species="monstera_deliciosa", area_id=area, cell=cell, watered=True
    )
    values = {"outdoors": None, "pause": [PAUSED, OFF, "light.lamp"], **more}
    await manager.async_start_measuring(key, EYE, values["outdoors"], values["pause"])
    return key


async def live(hass, clock, manager, *, real=0.2, clouds=4, hours=73, dark=None):  # noqa: F811
    """Let the sun shine on the sensor, with a part of the calculated light."""
    windows = plan.place([[7, 180]], CELL)
    hass.states.async_set("weather.home", "cloudy", {"cloud_coverage": clouds * 12.5})
    for step in range(hours * 6):
        clock.forward(minutes=10)
        place = light.sun_position(51.3, 9.5, clock.now)
        lux = sum(light.indoors(windows, *place, clouds)) * real
        if dark is None or not dark(step):
            hass.states.async_set(EYE, f"{lux:.0f}", LUX, timestamp=clock.now.timestamp())
        await manager.async_measure(clock.now)


async def test_three_days(hass, clock, manager, room):  # noqa: F811
    key = await start(manager, room)
    # What was off before stays off, what was not chosen goes on.
    assert states(hass) == ["off", "on", "off"]
    await live(hass, clock, manager, hours=30)
    now = manager.measuring.as_dict()
    assert (now["state"], now["day"], now["paused"]) == ("running", 2, ["flur"])
    assert 0.2 < now["preview"] < 0.8
    assert "light" not in manager.rooms[room]
    await live(hass, clock, manager, hours=43)
    assert states(hass) == ["on", "on", "off"]
    assert manager.measuring.as_dict()["state"] == "done"
    assert manager.rooms[room]["light"]["sky"] == pytest.approx(0.2, abs=0.05)
    dark = await manager.async_light([[7, 180]], "bright", room)
    plain = await manager.async_light([[7, 180]], "bright", None)
    # The page shows less light by exactly the part it tells.
    real, calculated = (sum(g["cells"][CELL]["months"]) for g in (dark, plain))
    share = manager.rooms[room]["light"]["share"]
    assert real / calculated == pytest.approx(share, abs=0.01)
    assert share < 0.8
    await manager.async_stop_measuring()
    assert manager.measuring.as_dict() is None
    assert manager.as_dict(key)["cell"] == CELL
    # Other windows make the result worthless.
    await manager.async_set_room(room, [[7, 180]], "floor")
    assert "light" in manager.rooms[room]
    measured = manager.rooms[room]["light"]
    for other in ([[7, 225]], [[1, 0]], [[7, 180], [8, 180]]):
        manager.rooms[room] |= {"windows": [[7, 180]], "light": measured}
        await manager.async_set_room(room, other, "floor")
        assert "light" not in manager.rooms[room]
    await manager.async_set_room(room, [[1, 0]], "floor")
    assert "light" not in manager.rooms[room]


async def test_cancelled(hass, clock, manager, room):  # noqa: F811
    await start(manager, room)
    await live(hass, clock, manager, hours=5)
    await manager.async_stop_measuring()
    assert states(hass) == ["on", "on", "off"]
    assert "light" not in manager.rooms[room]


async def test_deleting_the_plant_ends_it(hass, manager, room):  # noqa: F811
    key = await start(manager, room)
    await manager.async_delete(key)
    assert states(hass) == ["on", "on", "off"]
    assert manager.measuring.as_dict() is None


async def test_a_restart_in_between(hass, clock, entry, manager, room):  # noqa: F811
    await start(manager, room)
    await live(hass, clock, manager, hours=40)
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert states(hass) == ["off", "on", "off"]
    await live(hass, clock, again, hours=33)
    assert states(hass) == ["on", "on", "off"]
    assert again.measuring.as_dict()["state"] == "done"
    await again.async_stop()


async def test_a_crash_before_switching_on(hass, entry, manager, room):  # noqa: F811
    await start(manager, room)
    manager.measuring.data["state"] = "done"
    await manager.async_save()
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    await again._async_started(hass)
    assert states(hass) == ["on", "on", "off"]
    await again.async_stop()


async def test_removing_blattwerk_switches_on(hass, entry, manager, room):  # noqa: F811
    await start(manager, room)
    await manager.async_stop()
    await async_remove_entry(hass, entry)
    assert states(hass) == ["on", "on", "off"]
    assert (await manager._store.async_load())["measuring"] is None


async def test_time_with_a_lamp_is_left_out(hass, clock, manager, room):  # noqa: F811
    lamp = er.async_get(hass).async_get_or_create("light", "test", "lamp")
    er.async_get(hass).async_update_entity(lamp.entity_id, area_id=room)
    await start(manager, room)
    hass.states.async_set(lamp.entity_id, "on")
    await live(hass, clock, manager, hours=2)
    assert manager.measuring.data["samples"] == []
    hass.states.async_set(lamp.entity_id, "off")
    await live(hass, clock, manager, hours=2)
    assert len(manager.measuring.data["samples"]) == 12


async def test_a_silent_sensor_fails_in_the_end(hass, clock, manager, room):  # noqa: F811
    await start(manager, room)
    await live(hass, clock, manager, hours=80, dark=lambda step: True)
    assert manager.measuring.as_dict()["state"] == "running"
    await live(hass, clock, manager, hours=70, dark=lambda step: True)
    assert manager.measuring.as_dict()["state"] == "failed"
    assert states(hass) == ["on", "on", "off"]
    assert "light" not in manager.rooms[room]


async def test_what_cannot_be_measured(hass, manager, room):  # noqa: F811
    assert await refused(start(manager, room, cell=None)) == "no_place"
    assert await refused(start(manager, None)) == "no_place"
    key = await start(manager, room)
    assert await refused(manager.async_start_measuring(key, EYE, None, [])) == "measuring"
    assert await refused(manager.async_update(key, {"cell": 3})) == "measuring"
    assert await refused(manager.async_set_room(room, [[1, 0]], "floor")) == "measuring"
    await manager.async_update(key, {"cell": CELL, "name": "Moni"})
    await manager.async_stop_measuring()
    await manager.async_update(key, {"cell": 3})
    assert await refused(manager.async_start_measuring(key, "sensor.x", None, [])) == "no_sensor"


async def test_a_place_belongs_to_its_room(hass, manager, room):  # noqa: F811
    other = ar.async_get(hass).async_create("Bad").id
    key = await manager.async_add(
        "A", species="monstera_deliciosa", area_id=room, cell=CELL
    )
    assert manager.as_dict(key)["cell"] == CELL
    await manager.async_update(key, {"area_id": other})
    assert manager.as_dict(key)["cell"] is None
    await manager.async_update(key, {"area_id": other, "cell": 5})
    assert manager.as_dict(key)["cell"] == 5


async def test_an_own_plant(hass, clock, manager, room):  # noqa: F811
    from tests.test_rooms import add

    own = {"picture": "eche", "light": "sun", "feed": 1, "min": 15, "max": 30}
    key = await manager.async_add(
        "Omas Kaktus", watering="dry_out", own=own, threshold=10, interval=20,
        area_id=room, watered=True,
    )
    shown = manager.as_dict(key)
    assert (shown["own"], shown["interval"], shown["species"]) == (own, 20, None)
    for warmth, hints in ((16, []), (14, ["cold"]), (31, ["hot"])):
        add(hass, "t", "temperature", warmth, room)
        manager._read_rooms()
        assert manager.as_dict(key)["room"]["hints"] == hints
    clock.now += timedelta(days=90)
    assert [task["task"] for task in manager.as_dict(key)["care"]] == ["feed"]
    await manager.async_update(key, {"own": {**own, "feed": 0}})
    assert manager.as_dict(key)["care"] == []
    await manager.async_update(key, {"species": "aloe_vera"})
    assert manager.as_dict(key)["own"] is None
