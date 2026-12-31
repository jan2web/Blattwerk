"""Websocket commands of the panel."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Coroutine
from copy import deepcopy
from functools import wraps
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from . import care, logic, measuring, phone, plan, reminders, room_logic
from .const import DOMAIN, LOOKS, SIGNAL_CHANGED
from .photo import LARGEST, PhotoError
from .plantbook import PlantbookError
from .plants import PlantError, PlantManager

type _Handler = Callable[[PlantManager, dict[str, Any]], Awaitable[Any]]

_NAME = vol.All(str, vol.Length(max=80))
_WATERING = vol.In(logic.WATERING)
_SPOT = vol.Any(None, vol.In(room_logic.SPOTS))
_CELL = vol.Any(None, vol.All(int, vol.Range(min=0, max=plan.CELLS - 1)))
# Spot and direction of every window, no spot twice.
_WINDOWS = vol.All(
    [vol.ExactSequence([vol.In(range(plan.WINDOWS)), vol.In(plan.FACES)])],
    lambda windows: [list(window) for window in dict(windows).items()],
)
_THRESHOLD = vol.Any(None, vol.All(int, vol.Range(min=5, max=90)))
_INTERVAL = vol.Any(None, vol.All(int, vol.Range(min=1, max=60)))


def _own(value: Any) -> Any:
    """Check the values of an own plant."""
    value = vol.Schema(
        {
            vol.Required("picture"): vol.All(str, vol.Length(max=20)),
            vol.Required("light"): vol.In(room_logic.LIGHT_NEEDED),
            vol.Required("feed"): vol.All(int, vol.Range(min=0, max=26)),
            vol.Required("min"): vol.All(int, vol.Range(min=0, max=35)),
            vol.Required("max"): vol.All(int, vol.Range(min=10, max=45)),
            vol.Optional("air"): vol.In(room_logic.AIR_NEEDED),
            vol.Optional("book"): vol.All(str, vol.Length(max=100)),
        }
    )(value)
    if value["max"] - value["min"] < 10:
        raise vol.Invalid("at least 10 degrees between min and max")
    return value


def _time(value: Any) -> str:
    """Check a time like 18:30."""
    return vol.Match(r"^([01]\d|2[0-3]):[0-5]\d$")(value)


def _day(value: Any) -> str:
    """Check a date like 2027-01-31."""
    return vol.Date()(value)


_OWN = vol.Any(None, _own)


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all commands."""
    for command in (
        ws_subscribe,
        ws_catalog,
        ws_history,
        ws_water,
        ws_not_watered,
        ws_soaked_seen,
        ws_sensors,
        ws_add,
        ws_update,
        ws_delete,
        ws_recalibrate,
        ws_room,
        ws_look,
        ws_light,
        ws_care,
        ws_phones,
        ws_house,
        ws_test_message,
        ws_remind,
        ws_reminder_done,
        ws_reminder_delete,
        ws_light_sensors,
        ws_automations,
        ws_measure,
        ws_measure_stop,
        ws_book_connect,
        ws_book_disconnect,
        ws_book_search,
        ws_book_plant,
        ws_photo_options,
        ws_photo_choose,
        ws_photo_look,
    ):
        websocket_api.async_register_command(hass, command)


def _command(
    name: str, schema: dict[Any, Any], *, admin: bool = True
) -> Callable[[_Handler], Any]:
    """Make a command. Refusals become error codes, never log lines."""

    def decorate(func: _Handler) -> Callable[..., Coroutine[Any, Any, None]]:
        @websocket_api.async_response
        @wraps(func)
        async def handler(
            hass: HomeAssistant,
            connection: websocket_api.ActiveConnection,
            msg: dict[str, Any],
        ) -> None:
            if (manager := hass.data.get(DOMAIN)) is None:
                connection.send_error(msg["id"], "not_loaded", "")
                return
            try:
                result = await func(manager, msg)
            except (PlantError, PlantbookError, PhotoError) as err:
                connection.send_error(msg["id"], err.reason, "")
            else:
                connection.send_result(msg["id"], result)

        return websocket_api.websocket_command(
            {vol.Required("type"): f"{DOMAIN}/{name}", **schema}
        )(websocket_api.require_admin(handler) if admin else handler)

    return decorate


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send all plants now and after every change."""
    last: dict[str, Any] | None = None

    @callback
    def send() -> None:
        nonlocal last
        # Looked up every time, so that open panels survive a reload.
        if (manager := hass.data.get(DOMAIN)) is None:
            return
        data = {
            "plants": [manager.as_dict(key) for key in manager.plants],
            "rooms": manager.rooms,
            "heating": manager.heating,
            "house": manager.house
            and {key: manager.house[key] for key in ("time", "phones")},
            "reminders": [dict(item) for item in manager.reminders.values()],
            "measuring": manager.measuring.as_dict(),
            "book": manager.book.connected,
            "photo": manager.photo.as_dict(),
            "look": manager.look,
        }
        if data != last:
            last = deepcopy(data)
            connection.send_event(msg["id"], data)

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_CHANGED, send
    )
    connection.send_result(msg["id"])
    send()


@_command("catalog", {}, admin=False)
async def ws_catalog(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the catalogue and the defaults of the watering types."""
    return {
        "species": list(manager.catalog.values()),
        "watering": {
            key: {"threshold": threshold, "interval": interval}
            for key, (threshold, interval) in logic.WATERING.items()
        },
    }


@_command("history", {vol.Required("plant"): str}, admin=False)
async def ws_history(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the hourly moisture of a plant."""
    return manager.history(msg["plant"])


@_command("water", {vol.Required("plant"): str}, admin=False)
async def ws_water(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Somebody watered the plant."""
    await manager.async_water(msg["plant"])


@_command("not_watered", {vol.Required("plant"): str}, admin=False)
async def ws_not_watered(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Take back a watering that Blattwerk noticed by itself."""
    await manager.async_not_watered(msg["plant"])


@_command("soaked_seen", {vol.Required("plant"): str}, admin=False)
async def ws_soaked_seen(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Somebody read the warning about wet soil."""
    await manager.async_soaked_seen(msg["plant"])


@_command("sensors", {})
async def ws_sensors(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the sensors that can be put into a pot."""
    return manager.sensors()


@_command(
    "add",
    {
        vol.Required("name"): _NAME,
        vol.Optional("species"): vol.Any(str, None),
        vol.Optional("watering"): _WATERING,
        vol.Optional("sensor"): vol.Any(str, None),
        vol.Optional("area_id"): vol.Any(str, None),
        vol.Optional("spot"): _SPOT,
        vol.Optional("cell"): _CELL,
        vol.Optional("own"): _OWN,
        vol.Optional("threshold"): _THRESHOLD,
        vol.Optional("interval"): _INTERVAL,
        vol.Optional("watered", default=False): bool,
    },
)
async def ws_add(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Add a plant."""
    return {
        "id": await manager.async_add(
            msg["name"],
            species=msg.get("species"),
            watering=msg.get("watering"),
            sensor=msg.get("sensor"),
            area_id=msg.get("area_id"),
            spot=msg.get("spot"),
            cell=msg.get("cell"),
            own=msg.get("own"),
            threshold=msg.get("threshold"),
            interval=msg.get("interval"),
            watered=msg["watered"],
        )
    }


@_command(
    "update",
    {
        vol.Required("plant"): str,
        vol.Optional("name"): _NAME,
        vol.Optional("species"): vol.Any(str, None),
        vol.Optional("watering"): _WATERING,
        vol.Optional("sensor"): vol.Any(str, None),
        vol.Optional("area_id"): vol.Any(str, None),
        vol.Optional("spot"): _SPOT,
        vol.Optional("cell"): _CELL,
        vol.Optional("own"): _OWN,
        vol.Optional("threshold"): _THRESHOLD,
        vol.Optional("interval"): _INTERVAL,
    },
)
async def ws_update(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Change a plant."""
    changes = {k: v for k, v in msg.items() if k not in ("id", "type", "plant")}
    await manager.async_update(msg["plant"], changes)


@_command("delete", {vol.Required("plant"): str})
async def ws_delete(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Delete a plant."""
    await manager.async_delete(msg["plant"])


@_command("recalibrate", {vol.Required("plant"): str})
async def ws_recalibrate(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Learn a pot anew."""
    await manager.async_recalibrate(msg["plant"])


@_command(
    "room",
    {
        vol.Required("area_id"): str,
        vol.Required("windows"): _WINDOWS,
        vol.Required("heating"): vol.In(room_logic.HEATINGS),
        vol.Optional("door"): vol.Any(None, vol.In(range(plan.WINDOWS))),
    },
)
async def ws_room(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Set up a room: once, before its first plant."""
    await manager.async_set_room(
        msg["area_id"], msg["windows"], msg["heating"], msg.get("door")
    )


@_command("look", {vol.Required("look"): vol.Any(None, vol.In(LOOKS))})
async def ws_look(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Choose the look of the page for everybody."""
    await manager.async_set_look(msg["look"])


@_command(
    "light",
    {
        vol.Required("windows"): _WINDOWS,
        vol.Required("light"): vol.In(room_logic.LIGHT_NEEDED),
        vol.Optional("area_id"): vol.Any(str, None),
    },
    admin=False,
)
async def ws_light(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return how much light every place in a room gets, all year round."""
    return await manager.async_light(msg["windows"], msg["light"], msg.get("area_id"))


@_command(
    "care",
    {
        vol.Required("items"): [
            {vol.Required("plant"): str, vol.Required("task"): vol.In(care.TASKS)}
        ]
    },
    admin=False,
)
async def ws_care(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Somebody fed, cut or wiped plants."""
    await manager.async_care([(item["plant"], item["task"]) for item in msg["items"]])


@_command("phones", {})
async def ws_phones(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the phones that can get messages."""
    return phone.phones(manager.hass)


@_command(
    "house",
    {vol.Required("time"): vol.Any(None, _time), vol.Required("phones"): [str]},
)
async def ws_house(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Choose when which phones get a message."""
    await manager.async_set_house(msg["time"], msg["phones"])


@_command("test_message", {vol.Required("phones"): [str]})
async def ws_test_message(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Send a message to try it out."""
    return {"sent": await manager.async_test_message(msg["phones"])}


@_command(
    "remind",
    {
        vol.Optional("reminder"): vol.Any(None, str),
        vol.Required("plant"): str,
        vol.Required("text"): vol.All(str, vol.Length(max=40)),
        vol.Required("kind"): vol.In(reminders.KINDS),
        vol.Required("days"): [vol.All(int, vol.Range(min=0, max=6))],
        vol.Required("date"): _day,
        vol.Required("time"): _time,
    },
)
async def ws_remind(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Add or change a reminder."""
    fields = ("plant", "text", "kind", "days", "date", "time")
    return {
        "id": await manager.async_set_reminder(
            msg.get("reminder"), {key: msg[key] for key in fields}
        )
    }


@_command("reminder_done", {vol.Required("reminder"): str}, admin=False)
async def ws_reminder_done(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Somebody did what the reminder said."""
    await manager.async_tick_reminder(msg["reminder"])


@_command("reminder_delete", {vol.Required("reminder"): str})
async def ws_reminder_delete(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Delete a reminder."""
    await manager.async_delete_reminder(msg["reminder"])


@_command("light_sensors", {})
async def ws_light_sensors(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the sensors that measure light."""
    return measuring.sensors(manager.hass)


@_command("automations", {vol.Required("sensor"): str})
async def ws_automations(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the automations that depend on a sensor."""
    return measuring.automations(manager.hass, msg["sensor"])


@_command(
    "measure",
    {
        vol.Required("plant"): str,
        vol.Required("sensor"): str,
        vol.Optional("outdoors"): vol.Any(None, str),
        vol.Required("pause"): [str],
    },
)
async def ws_measure(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Start measuring the light next to a plant."""
    await manager.async_start_measuring(
        msg["plant"], msg["sensor"], msg.get("outdoors"), msg["pause"]
    )


@_command("measure_stop", {})
async def ws_measure_stop(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Cancel measuring or put the result away."""
    await manager.async_stop_measuring()


@_command(
    "book_connect",
    {
        vol.Required("client_id"): vol.All(str, vol.Length(min=1, max=200)),
        vol.Required("client_secret"): vol.All(str, vol.Length(min=1, max=300)),
    },
)
async def ws_book_connect(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Connect the Open Plantbook with an account."""
    await manager.book.async_connect(msg["client_id"], msg["client_secret"])
    manager.async_notify()


@_command("book_disconnect", {})
async def ws_book_disconnect(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Forget the account."""
    await manager.book.async_disconnect()
    manager.async_notify()


@_command("book_search", {vol.Required("text"): vol.All(str, vol.Length(min=3, max=80))})
async def ws_book_search(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Search a plant in the Open Plantbook."""
    return await manager.book.async_search(msg["text"])


@_command("book_plant", {vol.Required("pid"): vol.All(str, vol.Length(min=1, max=100))})
async def ws_book_plant(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return a plant of the Open Plantbook."""
    return await manager.book.async_plant(msg["pid"])


@_command("photo_options", {})
async def ws_photo_options(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Return the AIs that can look at photos."""
    return manager.photo.options()


@_command(
    "photo_choose",
    {
        vol.Required("by"): vol.In(("ai", "plantnet", "off")),
        vol.Optional("entity"): vol.All(str, vol.Length(max=255)),
        vol.Optional("key"): vol.All(str, vol.Length(min=1, max=200)),
    },
)
async def ws_photo_choose(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Choose who looks at the photos."""
    await manager.photo.async_choose(msg["by"], msg.get("entity"), msg.get("key"))
    manager.async_notify()


@_command(
    "photo_look",
    {vol.Required("photo"): vol.All(str, vol.Length(min=1, max=LARGEST))},
)
async def ws_photo_look(manager: PlantManager, msg: dict[str, Any]) -> Any:
    """Tell which plant is in a photo."""
    return await manager.photo.async_look(msg["photo"])
