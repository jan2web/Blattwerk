"""Websocket commands of the panel."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from . import logic, room_logic
from .const import DOMAIN, SIGNAL_CHANGED
from .plants import PlantError, PlantManager

type _Handler = Callable[[PlantManager, dict[str, Any]], Awaitable[Any]]

_NAME = vol.All(str, vol.Length(max=80))
_WATERING = vol.In(logic.WATERING)
_SPOT = vol.Any(None, vol.In(room_logic.SPOTS))


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all commands."""
    for command in (
        ws_subscribe,
        ws_catalog,
        ws_history,
        ws_water,
        ws_sensors,
        ws_add,
        ws_update,
        ws_delete,
        ws_recalibrate,
        ws_heating,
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
            except PlantError as err:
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
            "heating": manager.heating,
        }
        if data != last:
            last = data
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
        vol.Optional("threshold"): vol.Any(
            None, vol.All(int, vol.Range(min=5, max=90))
        ),
        vol.Optional("interval"): vol.Any(None, vol.All(int, vol.Range(min=1, max=60))),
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


@_command("heating", {vol.Required("heating"): vol.In(room_logic.HEATINGS)})
async def ws_heating(manager: PlantManager, msg: dict[str, Any]) -> None:
    """Choose how the home is heated."""
    await manager.async_set_heating(msg["heating"])
