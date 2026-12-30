"""The Open Plantbook: a free collection of plants on the internet.

Asked only when somebody taps on it. It needs an account of its own, and only the search
text and the chosen plant are sent. https://open.plantbook.io/api/docs/
"""

from __future__ import annotations

from math import log
from time import monotonic
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_PLANTBOOK
from .light import NEEDED

URL = "https://open.plantbook.io/api/v1/"
TIMEOUT = 15
MOST = 30
# Its soil moisture belongs to one kind of sensor and not to the scale of a pot. From how
# dry the soil may get there, Blattwerk only guesses the watering type.
WATER_UP_TO = ((10, "dry_out"), (15, "dry_well"), (25, "light"))
AIR_FROM = ((50, "humid"), (35, "normal"))


class PlantbookError(Exception):
    """The Open Plantbook gave no answer. The reason is shown on the page."""

    def __init__(self, reason: str) -> None:
        """Remember the reason."""
        super().__init__(reason)
        self.reason = reason


def _number(value: Any) -> float | None:
    """Return a number above zero. Zero and nothing mean: not known."""
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        return None
    return float(value)


def values(plant: dict[str, Any]) -> dict[str, Any]:
    """Translate a plant to what Blattwerk knows. None: the book does not tell."""
    lux = _number(plant.get("min_light_lux"))
    light = lux and min(NEEDED, key=lambda need: abs(log(NEEDED[need] / lux)))
    soil = _number(plant.get("min_soil_moist"))
    water = soil and next((k for upto, k in WATER_UP_TO if soil <= upto), "moist")
    humid = _number(plant.get("min_env_humid"))
    air = humid and next((k for start, k in AIR_FROM if humid >= start), "dry")
    low, high = plant.get("min_temp"), plant.get("max_temp")
    warmth = None
    if all(isinstance(t, int) and not isinstance(t, bool) for t in (low, high)):
        low, high = min(35, max(0, low)), min(45, max(10, high))
        warmth = [low, high] if high - low >= 10 else None
    return {"light": light, "water": water, "air": air, "warmth": warmth}


def _entry(plant: dict[str, Any]) -> dict[str, str]:
    """Return how a plant is called."""
    botanical = str(plant.get("display_pid") or plant["pid"])
    return {
        "pid": str(plant["pid"]),
        "bot": botanical[:100],
        "name": str(plant.get("alias") or botanical)[:80],
    }


class Plantbook:
    """The connection to the Open Plantbook."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Start without a token."""
        self.hass = hass
        self.entry = entry
        self._token: str | None = None
        self._until = 0.0

    @property
    def connected(self) -> bool:
        """Return whether somebody entered the access data."""
        return CONF_PLANTBOOK in self.entry.data

    async def async_connect(self, client_id: str, client_secret: str) -> None:
        """Try the access data and remember them if they work."""
        access = {"client_id": client_id.strip(), "client_secret": client_secret.strip()}
        await self._async_login(access)
        self.hass.config_entries.async_update_entry(
            self.entry, data={**self.entry.data, CONF_PLANTBOOK: access}
        )

    async def async_disconnect(self) -> None:
        """Forget the access data."""
        self._token = None
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={k: v for k, v in self.entry.data.items() if k != CONF_PLANTBOOK},
        )

    async def async_search(self, text: str) -> list[dict[str, str]]:
        """Return the plants with this text in one of their names."""
        found = await self._async_get(
            "plant/search",
            {"alias": text.strip(), "limit": str(MOST), "userplant": "false"},
        )
        return [_entry(plant) for plant in found.get("results", []) if plant.get("pid")]

    async def async_plant(self, pid: str) -> dict[str, Any]:
        """Return one plant with its values."""
        plant = await self._async_get(
            f"plant/detail/{quote(pid, safe='')}/", {"lang": self.hass.config.language[:2]}
        )
        return {**_entry({"pid": pid, **plant}), **values(plant)}

    async def _async_login(self, access: dict[str, str]) -> None:
        status, answer = await self._async_ask(
            "post", "token/", data={"grant_type": "client_credentials", **access}
        )
        if status in (400, 401, 403):
            raise PlantbookError("book_login")
        if status != 200 or not answer.get("access_token"):
            raise PlantbookError("book_busy" if status == 429 else "book_offline")
        self._token = answer["access_token"]
        self._until = monotonic() + float(answer.get("expires_in") or 3600) - 60

    async def _async_get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        if not self.connected:
            raise PlantbookError("book_login")
        for _ in range(2):
            if self._token is None or monotonic() >= self._until:
                await self._async_login(self.entry.data[CONF_PLANTBOOK])
            status, answer = await self._async_ask(
                "get",
                path,
                params=params,
                headers={"Authorization": f"Bearer {self._token}"},
            )
            if status != 401:
                break
            # The token was taken back early. One new one, then it is a real refusal.
            self._token = None
        if status == 200:
            return answer
        raise PlantbookError(
            {400: "book_text", 401: "book_login", 403: "book_login", 404: "book_gone"}
            .get(status, "book_busy" if status == 429 else "book_offline")
        )

    async def _async_ask(
        self, method: str, path: str, **more: Any
    ) -> tuple[int, dict[str, Any]]:
        session = async_get_clientsession(self.hass)
        try:
            async with session.request(
                method, URL + path, timeout=TIMEOUT, **more
            ) as response:
                if response.status != 200:
                    return response.status, {}
                answer = await response.json()
        except (ClientError, TimeoutError, ValueError) as err:
            raise PlantbookError("book_offline") from err
        if not isinstance(answer, dict):
            raise PlantbookError("book_offline")
        return 200, answer
