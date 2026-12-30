"""Tests for messages and reminders, with a phone that does not exist."""

from datetime import timedelta
from types import MappingProxyType, SimpleNamespace

import pytest

from custom_components.blattwerk import phone
from custom_components.blattwerk.plants import PlantManager
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from tests.test_plants import clock, entry, manager, refused  # noqa: F401

# The clock of the tests starts at 9:00 on a Wednesday.


@pytest.fixture
def sent(hass, manager):  # noqa: F811
    """A made-up phone. Returns what it has got."""
    hass.config.language = "de"
    messages = []

    async def notify(call):
        messages.append(call.data)

    entry = ConfigEntry(  # noqa: F811
        data={"webhook_id": "hook", "user_id": "anna"},
        discovery_keys=MappingProxyType({}),
        domain="mobile_app",
        entry_id="handy",
        minor_version=1,
        options={},
        source="user",
        subentries_data=None,
        title="Annas Handy",
        unique_id=None,
        version=1,
    )
    hass.config_entries._entries[entry.entry_id] = entry
    hass.data["mobile_app"] = {
        "notify": SimpleNamespace(registered_targets={"mobile_app_handy": "hook"})
    }
    hass.services.async_register("notify", "mobile_app_handy", notify)
    return messages


async def wait_until(clock, manager, **time):  # noqa: F811
    """Let the minutes pass."""
    end = clock.now + timedelta(**time)
    while clock.now < end:
        clock.forward(minutes=1)
        await manager.async_minute(clock.now)


async def test_who_can_get_messages(hass, manager, sent):  # noqa: F811
    assert phone.phones(hass) == [
        {"id": "handy", "name": "Annas Handy", "user_id": "anna", "reachable": True}
    ]
    assert await manager.async_test_message(["handy", "gone"]) == 1
    assert sent[0]["message"] == "So meldet sich Blattwerk bei dir."


async def test_the_message_at_the_chosen_time(hass, clock, manager, sent):  # noqa: F811
    await manager.async_add("Basilikum", species="ocimum_basilicum")
    await manager.async_set_house("17:45", ["handy"])
    await wait_until(clock, manager, hours=8, minutes=44)
    assert sent == []
    await wait_until(clock, manager, minutes=1)
    assert len(sent) == 1
    assert sent[0]["message"] == "Basilikum braucht Wasser."
    assert sent[0]["data"]["url"] == sent[0]["data"]["clickAction"] == "/blattwerk"
    # Once a day is enough.
    await wait_until(clock, manager, hours=20)
    assert len(sent) == 1
    await wait_until(clock, manager, hours=5)
    assert len(sent) == 2


async def test_the_button_waters_the_plants_of_the_message(hass, clock, manager, sent):  # noqa: F811
    keys = [
        await manager.async_add(name, species="ocimum_basilicum")
        for name in ("Basilikum", "Minze")
    ]
    await manager.async_set_house("10:00", ["handy"])
    await wait_until(clock, manager, hours=1)
    assert sent[0]["message"] == "Basilikum und Minze brauchen Wasser."
    [button] = sent[0]["data"]["actions"]
    assert button["title"] == "Alle gegossen"
    later = await manager.async_add("Salbei", species="ocimum_basilicum")
    hass.bus.async_fire(phone.EVENT_ACTION, {"action": "SOMETHING_ELSE"})
    hass.bus.async_fire(phone.EVENT_ACTION, {})
    await hass.async_block_till_done()
    assert {manager.state(key) for key in keys} == {"thirsty"}
    hass.bus.async_fire(phone.EVENT_ACTION, {"action": button["action"]})
    await hass.async_block_till_done()
    assert {manager.state(key) for key in keys} == {"good"}
    assert manager.state(later) == "thirsty"


async def test_silent_when_nothing_is_to_do(hass, clock, manager, sent):  # noqa: F811
    await manager.async_add("Monstera", species="monstera_deliciosa", watered=True)
    await manager.async_set_house("10:00", ["handy"])
    await wait_until(clock, manager, days=2)
    assert sent == []


async def test_care_is_said_once(hass, clock, manager, sent):  # noqa: F811
    key = await manager.async_add("Monstera", species="monstera_deliciosa", watered=True)
    manager.plants[key]["added"] = None
    await manager.async_set_house("10:00", ["handy"])
    await wait_until(clock, manager, days=3)
    assert [message["message"] for message in sent] == ["Blätter abwischen: Monstera."]
    await manager.async_care([(key, "dust")])
    assert manager.as_dict(key)["care"] == []


async def test_no_messages_wanted(hass, clock, manager, sent):  # noqa: F811
    await manager.async_add("Basilikum", species="ocimum_basilicum")
    await wait_until(clock, manager, hours=15)
    await manager.async_set_house(None, [])
    await wait_until(clock, manager, days=1)
    assert sent == []


async def test_a_time_that_is_over_counts_from_tomorrow(hass, clock, manager, sent):  # noqa: F811
    await manager.async_add("Basilikum", species="ocimum_basilicum")
    await manager.async_set_house("08:30", ["handy"])
    await wait_until(clock, manager, hours=2)
    assert sent == []
    await wait_until(clock, manager, hours=22)
    assert len(sent) == 1


async def test_after_a_restart(hass, clock, entry, manager, sent):  # noqa: F811
    await manager.async_add("Basilikum", species="ocimum_basilicum")
    await manager.async_set_house("10:00", ["handy"])
    for hours, expected in ((2, 1), (24 + 5, 1)):
        clock.forward(hours=hours)
        again = PlantManager(hass, entry, manager.catalog)
        await again.async_start()
        await again.async_minute(clock.now)
        await again.async_stop()
        # Two hours late is fine, seven hours late helps nobody.
        assert len(sent) == expected


async def test_a_phone_that_refuses(hass, clock, manager, sent):  # noqa: F811
    async def fail(call):
        raise HomeAssistantError("not connected")

    hass.services.async_register("notify", "mobile_app_handy", fail)
    assert await manager.async_test_message(["handy"]) == 0


def reminder(key, **values):
    return {
        "plant": key, "text": "Topf drehen", "kind": "weekly", "days": [2],
        "date": "2026-12-30", "time": "17:30", **values,
    }


async def test_a_reminder_comes_and_is_ticked(hass, clock, manager, sent):  # noqa: F811
    plant = await manager.async_add("Monstera", species="monstera_deliciosa", watered=True)
    await manager.async_set_house(None, ["handy"])
    key = await manager.async_set_reminder(None, reminder(plant))
    assert manager.reminders[key]["due"] is False
    await wait_until(clock, manager, hours=9)
    assert manager.reminders[key]["due"] is True
    assert manager.reminders[key]["next"].startswith("2027-01-06T17:30")
    assert (sent[0]["title"], sent[0]["message"]) == ("Monstera", "Topf drehen")
    assert sent[0]["data"]["url"] == f"/blattwerk/plant/{plant}"
    hass.bus.async_fire(
        phone.EVENT_ACTION, {"action": sent[0]["data"]["actions"][0]["action"]}
    )
    await hass.async_block_till_done()
    assert manager.reminders[key]["due"] is False
    assert len(sent) == 1


async def test_a_single_reminder_goes_away(hass, clock, manager, sent):  # noqa: F811
    plant = await manager.async_add("Monstera", species="monstera_deliciosa", watered=True)
    key = await manager.async_set_reminder(None, reminder(plant, kind="once"))
    await wait_until(clock, manager, hours=9)
    # Nobody chose a phone, but the page shows it.
    assert sent == []
    assert manager.reminders[key]["due"] is True
    await manager.async_tick_reminder(key)
    assert manager.reminders == {}


async def test_reminders_that_make_no_sense(hass, clock, entry, manager, sent):  # noqa: F811
    plant = await manager.async_add("Monstera", species="monstera_deliciosa")
    for wrong, reason in (
        ({"text": "  "}, "no_text"),
        ({"kind": "once", "time": "08:00"}, "past"),
        ({"days": []}, "past"),
        ({"plant": "gone"}, "not_found"),
    ):
        values = reminder(plant, **wrong)
        assert await refused(manager.async_set_reminder(None, values)) == reason
    assert await refused(manager.async_set_reminder("x", reminder(plant))) == "no_reminder"
    assert await refused(manager.async_tick_reminder("x")) == "no_reminder"
    key = await manager.async_set_reminder(None, reminder(plant))
    again = PlantManager(hass, entry, manager.catalog)
    await again.async_start()
    assert again.reminders == manager.reminders
    await again.async_stop()
    await manager.async_delete(plant)
    assert key not in manager.reminders


async def test_too_cold_is_said(hass, clock, manager, sent):  # noqa: F811
    from tests.test_rooms import add

    kitchen = ar.async_get(hass).async_create("Küche").id
    add(hass, "t", "temperature", 9, kitchen)
    await manager.async_add(
        "Monstera", species="monstera_deliciosa", watered=True, area_id=kitchen
    )
    await manager.async_set_house("10:00", ["handy"])
    await wait_until(clock, manager, days=2)
    assert [message["message"] for message in sent] == ["Zu kalt: Monstera."]
