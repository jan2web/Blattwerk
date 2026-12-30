"""Messages to phones with the Home Assistant app."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN, PANEL_URL

_LOGGER = logging.getLogger(__name__)

MOBILE_APP = "mobile_app"
# The app sends this event when somebody taps a button of a message.
EVENT_ACTION = "mobile_app_notification_action"
WATERED = "BLATTWERK_WATER_"
TICKED = "BLATTWERK_DONE_"

_TEXTS = {
    "de": {
        "and": " und ",
        "thirsty_one": "{names} braucht Wasser.",
        "thirsty_many": "{names} brauchen Wasser.",
        "check": "Kein Wert mehr vom Sensor: {names}.",
        "feed": "Düngen: {names}.",
        "prune": "Schneiden: {names}.",
        "repot": "Umtopfen prüfen: {names}.",
        "dust": "Blätter abwischen: {names}.",
        "rest": "Winterruhe, kaum noch gießen: {names}.",
        "cold": "Zu kalt: {names}.",
        "hot": "Zu heiß: {names}.",
        "soaked": "Zu nass, nicht gießen: {names}.",
        "watered": "Gegossen",
        "watered_all": "Alle gegossen",
        "ticked": "Erledigt",
        "measured": "{names}: Die Lichtmessung ist fertig. Tippe für das Ergebnis.",
        "not_measured": "{names}: Die Lichtmessung hat nicht geklappt.",
        "test": "So meldet sich Blattwerk bei dir.",
    },
    "en": {
        "and": " and ",
        "thirsty_one": "{names} needs water.",
        "thirsty_many": "{names} need water.",
        "check": "No more values from the sensor: {names}.",
        "feed": "Feed: {names}.",
        "prune": "Cut back: {names}.",
        "repot": "Check for repotting: {names}.",
        "dust": "Wipe the leaves: {names}.",
        "rest": "Winter rest, hardly water: {names}.",
        "cold": "Too cold: {names}.",
        "hot": "Too hot: {names}.",
        "soaked": "Too wet, do not water: {names}.",
        "watered": "Watered",
        "watered_all": "All watered",
        "ticked": "Done",
        "measured": "{names}: The light is measured. Tap for the result.",
        "not_measured": "{names}: Measuring the light did not work.",
        "test": "This is how Blattwerk gets in touch.",
    },
}


def text(hass: HomeAssistant, key: str, names: list[str] | None = None) -> str:
    """Return a text in the language of Home Assistant."""
    texts = _TEXTS["de" if hass.config.language.startswith("de") else "en"]
    names = names or []
    listed = texts["and"].join(
        part for part in (", ".join(names[:-1]), names[-1] if names else "") if part
    )
    return texts[key].replace("{names}", listed)


@callback
def phones(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Return all phones and tablets with the app, and whose they are."""
    return [
        {
            "id": entry.entry_id,
            "name": entry.title,
            "user_id": entry.data.get("user_id"),
            "reachable": _service(hass, entry.entry_id) is not None,
        }
        for entry in hass.config_entries.async_entries(MOBILE_APP)
    ]


@callback
def _service(hass: HomeAssistant, entry_id: str) -> str | None:
    """Return the notify action of a phone. None: it takes no messages."""
    entry = hass.config_entries.async_get_entry(entry_id)
    service = hass.data.get(MOBILE_APP, {}).get("notify")
    if entry is None or service is None:
        return None
    for name, webhook in service.registered_targets.items():
        if webhook == entry.data.get("webhook_id"):
            return name
    return None


async def async_send(
    hass: HomeAssistant,
    targets: list[str],
    message: str,
    *,
    title: str = "Blattwerk",
    tag: str = "",
    path: str = "",
    actions: list[tuple[str, str]] | None = None,
) -> int:
    """Send a message. Returns how many phones got it."""
    link = f"/{PANEL_URL}{path}"
    data: dict[str, Any] = {
        # A newer message replaces the older one instead of piling up.
        "tag": f"{DOMAIN}{tag}",
        "group": DOMAIN,
        "channel": "Blattwerk",
        # Where a tap leads: iPhone and Android have different names for it.
        "url": link,
        "clickAction": link,
    }
    if actions:
        data["actions"] = [{"action": key, "title": name} for key, name in actions]
    sent = 0
    for target in targets:
        if (service := _service(hass, target)) is None:
            continue
        try:
            await hass.services.async_call(
                "notify",
                service,
                {"title": title, "message": message, "data": data},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Message to notify.%s failed: %s", service, err)
        else:
            sent += 1
    return sent
