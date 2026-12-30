"""Measuring the light next to a plant for three days, with a sensor that is there."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.automation import (
    DOMAIN as AUTOMATION_DOMAIN,
    automations_with_device,
    automations_with_entity,
)
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_ENTITY_ID,
    LIGHT_LUX,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from . import light, plan
from .const import DOMAIN
from .rooms import number

if TYPE_CHECKING:
    from .plants import PlantManager

DAYS = 3
# Some sensors are silent for hours. Then it takes longer, but not for ever.
AT_MOST = timedelta(days=6)
# An older value says nothing about the light now.
FRESH = timedelta(minutes=45)
# Lux that belong to one watt per square metre of daylight.
LUX_PER_WATT = light.EFFICACY
# A value that comes again and again at the top is the limit of the sensor.
AT_LIMIT = 6
LIMIT_ABOVE = 300
MOTION = ("motion", "occupancy", "presence")


def _lux(state: State | None) -> float | None:
    """Return the brightness a sensor shows."""
    if state is None or (value := number(state.state)) is None or value < 0:
        return None
    kind = state.attributes.get(ATTR_DEVICE_CLASS)
    if kind == SensorDeviceClass.IRRADIANCE:
        return value * LUX_PER_WATT
    if kind != SensorDeviceClass.ILLUMINANCE:
        return None
    return value if state.attributes.get("unit_of_measurement") == LIGHT_LUX else None


def _clouds(hass: HomeAssistant) -> float | None:
    """Return the clouds in eighths, if a weather entity tells them."""
    for state in hass.states.async_all("weather"):
        cover = number(state.attributes.get("cloud_coverage"))
        if cover is not None and 0 <= cover <= 100:
            return cover / 12.5
    return None


def sensors(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Return all sensors that measure light."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    found = []
    for state in hass.states.async_all("sensor"):
        kind = state.attributes.get(ATTR_DEVICE_CLASS)
        if kind not in (SensorDeviceClass.ILLUMINANCE, SensorDeviceClass.IRRADIANCE):
            continue
        entry = entities.async_get(state.entity_id)
        if entry and entry.platform == DOMAIN:
            continue
        device = (
            devices.async_get(entry.device_id) if entry and entry.device_id else None
        )
        found.append(
            {
                "entity_id": state.entity_id,
                "name": state.name,
                "value": _lux(state),
                "lux": kind == SensorDeviceClass.ILLUMINANCE,
                "area_id": (entry and entry.area_id) or (device and device.area_id),
                "motion": device is not None
                and any(
                    (other := hass.states.get(entity.entity_id))
                    and other.attributes.get(ATTR_DEVICE_CLASS) in MOTION
                    for entity in er.async_entries_for_device(entities, device.id)
                ),
            }
        )
    return sorted(found, key=lambda sensor: sensor["name"].casefold())


def automations(hass: HomeAssistant, sensor: str) -> list[dict[str, Any]]:
    """Return the automations that use a sensor or anything else of its device."""
    entities = er.async_get(hass)
    entry = entities.async_get(sensor)
    used = {sensor}
    found: set[str] = set()
    if entry and entry.device_id:
        used |= {
            other.entity_id
            for other in er.async_entries_for_device(entities, entry.device_id)
        }
        found |= set(automations_with_device(hass, entry.device_id))
    for entity_id in used:
        found |= set(automations_with_entity(hass, entity_id))
    return sorted(
        (
            {
                "entity_id": state.entity_id,
                "name": state.name,
                "on": state.state == STATE_ON,
            }
            for entity_id in found
            if (state := hass.states.get(entity_id))
        ),
        key=lambda automation: (not automation["on"], automation["name"].casefold()),
    )


async def async_resume(hass: HomeAssistant, paused: Iterable[str]) -> None:
    """Switch on again what was paused."""
    off = [
        entity_id
        for entity_id in paused
        if (state := hass.states.get(entity_id)) and state.state == STATE_OFF
    ]
    if off:
        await hass.services.async_call(
            AUTOMATION_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: off}, blocking=True
        )


class Measuring:
    """The one measurement that runs, or its result until somebody has seen it."""

    def __init__(self, manager: PlantManager, stored: dict[str, Any] | None) -> None:
        """Go on with a stored measurement."""
        self.manager = manager
        self.hass = manager.hass
        # plant, area_id, cell, sensor, outdoors, started, samples, share,
        # state: running, done or failed, paused: the automations, and whether they
        # are on again.
        self.data = stored
        self.preview: float | None = None
        if self.running:
            self._look()

    @property
    def running(self) -> bool:
        """Return whether the sensor is needed now."""
        return self.data is not None and self.data["state"] == "running"

    def as_dict(self) -> dict[str, Any] | None:
        """Return the measurement as the page shows it."""
        if self.data is None:
            return None
        gone = dt_util.utcnow().timestamp() - self.data["started"]
        return {
            **{
                key: self.data[key]
                for key in ("plant", "area_id", "sensor", "started", "state", "share")
            },
            "day": min(DAYS, int(gone // 86400) + 1),
            "part": round(min(1.0, gone / (DAYS * 86400)), 2),
            "preview": self.preview,
            "paused": [
                state.name if (state := self.hass.states.get(entity_id)) else entity_id
                for entity_id in self.data["paused"]
            ],
        }

    async def async_start(
        self,
        plant: str,
        area_id: str,
        cell: int,
        sensor: str,
        outdoors: str | None,
        pause: list[str],
    ) -> None:
        """Begin. First remember what gets paused, then pause it."""
        known = {a["entity_id"] for a in automations(self.hass, sensor) if a["on"]}
        paused = [entity_id for entity_id in pause if entity_id in known]
        self.data = {
            "plant": plant,
            "area_id": area_id,
            "cell": cell,
            "sensor": sensor,
            "outdoors": outdoors,
            "started": dt_util.utcnow().timestamp(),
            "samples": [],
            "paused": paused,
            "state": "running",
            "resumed": False,
            "share": None,
        }
        self.preview = None
        await self.manager.async_save()
        if paused:
            await self.hass.services.async_call(
                AUTOMATION_DOMAIN,
                SERVICE_TURN_OFF,
                {ATTR_ENTITY_ID: paused},
                blocking=True,
            )

    async def async_tidy(self, *, stop: bool = False) -> None:
        """Switch the paused automations on again, once and only when it is over."""
        if self.data is None or self.data["resumed"] or (self.running and not stop):
            return
        await async_resume(self.hass, self.data["paused"])
        self.data["resumed"] = True

    async def async_stop(self) -> None:
        """Cancel the measurement, or put its result away."""
        if self.data is None:
            return
        await self.async_tidy(stop=True)
        self.data = None
        self.preview = None

    @callback
    def renamed(self, old: str, new: str) -> None:
        """Follow an entity that got another ID."""
        if self.data is None:
            return
        for key in ("sensor", "outdoors"):
            if self.data[key] == old:
                self.data[key] = new
        self.data["paused"] = [new if e == old else e for e in self.data["paused"]]

    def _take(self, now: datetime) -> None:
        """Remember what the sensor shows, unless a lamp is on."""
        assert self.data
        state = self.hass.states.get(self.data["sensor"])
        lux = _lux(state)
        if state is None or lux is None or now - state.last_reported > FRESH:
            return
        when = state.last_reported.timestamp()
        samples = self.data["samples"]
        if samples and samples[-1][0] >= when:
            return
        if self.manager.lamp_on(self.data["area_id"]):
            return
        outdoors = _lux(self.hass.states.get(self.data["outdoors"] or ""))
        samples.append([when, lux, outdoors, _clouds(self.hass)])

    def _look(self) -> light.Correction | None:
        """Return what is known so far."""
        assert self.data
        room = self.manager.rooms.get(self.data["area_id"])
        if room is None or not room["windows"]:
            return None
        samples = [
            light.Sample(dt_util.utc_from_timestamp(when), lux, outdoors, clouds)
            for when, lux, outdoors, clouds in self.data["samples"]
        ]
        highest = max((sample.lux for sample in samples), default=0)
        at_top = sum(sample.lux == highest for sample in samples)
        windows = plan.place(room["windows"], self.data["cell"])
        latitude = self.hass.config.latitude
        found = light.measure(
            samples,
            windows,
            latitude,
            self.hass.config.longitude,
            limit=highest if at_top >= AT_LIMIT and highest > LIMIT_ABOVE else None,
        )
        if found is None:
            return None
        plain = sum(lux for lux, _, _ in light.year(windows, latitude))
        real = sum(lux for lux, _, _ in light.year(windows, latitude, found))
        self.preview = round(real / plain, 2)
        return found

    async def async_tick(self, now: datetime) -> str | None:
        """Take a sample. Returns done or failed when it is over."""
        if not self.running:
            return None
        assert self.data
        self._take(now)
        found = self._look()
        gone = timedelta(seconds=now.timestamp() - self.data["started"])
        if gone < timedelta(days=DAYS) or (found is None and gone < AT_MOST):
            return None
        room = self.manager.rooms.get(self.data["area_id"])
        self.data["samples"] = []
        self.data["state"] = "failed"
        if found and room:
            self.data["state"] = "done"
            self.data["share"] = self.preview
            room["light"] = {
                "sky": found.sky,
                "sun": found.sun,
                "spread": found.spread,
                "days": found.days,
                "turned": found.turned,
                "share": self.preview,
                "at": dt_util.as_local(now).date().isoformat(),
            }
        # The result is remembered first, so a crash here cannot lose it.
        await self.manager.async_save()
        await self.async_tidy()
        return str(self.data["state"])
