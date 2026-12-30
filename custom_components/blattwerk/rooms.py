"""The sensors of a room: which of them say something about a plant, and what."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from statistics import median

from homeassistant.components.climate import (
    ATTR_CURRENT_HUMIDITY,
    ATTR_CURRENT_TEMPERATURE,
    ATTR_HVAC_ACTION,
    ATTR_HVAC_MODES,
    DOMAIN as CLIMATE_DOMAIN,
    HVACAction,
    HVACMode,
)
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    SensorDeviceClass,
)
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_UNIT_OF_MEASUREMENT,
    LIGHT_LUX,
    PERCENTAGE,
    STATE_ON,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util.unit_conversion import TemperatureConverter

from . import room_logic
from .const import DOMAIN

TEMPERATURE = SensorDeviceClass.TEMPERATURE
HUMIDITY = SensorDeviceClass.HUMIDITY
LIGHT = SensorDeviceClass.ILLUMINANCE
MOISTURE = SensorDeviceClass.MOISTURE

# What can be true around a plant. Anything else is a broken or a wrong sensor.
POSSIBLE = {TEMPERATURE: (-20, 50), HUMIDITY: (1, 100), LIGHT: (0, 200_000)}
# A sensor this far from the thermostat measures a device, a fridge or a pipe.
FAR_OFF = 6
DAY = 86400


@dataclass
class Reading:
    """The climate around one plant and where it comes from."""

    climate: room_logic.Climate = field(default_factory=room_logic.Climate)
    # Entity IDs by kind: temperature, humidity, light, soil_temperature.
    sources: dict[str, list[str]] = field(default_factory=dict)
    # The brightness right now. The climate has the one of the whole day.
    lux: float | None = None
    # Whether the room is heated these days. None: the thermostats do not tell.
    heated: bool | None = None


def number(value: object) -> float | None:
    """Return a finite number, or None."""
    try:
        result = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


class Rooms:
    """Reads the sensors around plants and remembers the light of the last day."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Start without memory."""
        self.hass = hass
        self._light: dict[str, list[tuple[float, float]]] = {}

    def _value(self, state: State | None, kind: SensorDeviceClass) -> float | None:
        """Return the value of a sensor in °C, % or lx."""
        if state is None or state.attributes.get(ATTR_DEVICE_CLASS) != kind:
            return None
        if (value := number(state.state)) is None:
            return None
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if kind == TEMPERATURE:
            if unit not in TemperatureConverter.VALID_UNITS:
                return None
            value = TemperatureConverter.convert(
                value, unit, UnitOfTemperature.CELSIUS
            )
        elif unit != (PERCENTAGE if kind == HUMIDITY else LIGHT_LUX):
            return None
        low, high = POSSIBLE[kind]
        return value if low <= value <= high else None

    def _entities(self, area_id: str) -> Iterable[er.RegistryEntry]:
        """Return what is visible in a room, without inner values of devices."""
        entities = er.async_get(self.hass)
        found = list(er.async_entries_for_area(entities, area_id))
        for device in dr.async_entries_for_area(dr.async_get(self.hass), area_id):
            found += [
                entry
                for entry in er.async_entries_for_device(entities, device.id)
                if entry.area_id is None
            ]
        return [
            entry
            for entry in found
            if entry.platform != DOMAIN
            and entry.entity_category is None
            and entry.hidden_by is None
            # What sits in a pot says nothing about the room.
            and not (entry.device_id and self._moisture_sensors(entry.device_id))
        ]

    def _moisture_sensors(self, device_id: str) -> list[str]:
        """Return the soil sensors of a device."""
        return [
            entry.entity_id
            for entry in er.async_entries_for_device(
                er.async_get(self.hass), device_id
            )
            if entry.domain == SENSOR_DOMAIN
            and (state := self.hass.states.get(entry.entity_id))
            and state.attributes.get(ATTR_DEVICE_CLASS) == MOISTURE
        ]

    def _room(self, area_id: str) -> dict[SensorDeviceClass, dict[str, float]]:
        """Return the usable values of a room by kind and entity."""
        found: dict[SensorDeviceClass, dict[str, float]] = {
            TEMPERATURE: {},
            HUMIDITY: {},
            LIGHT: {},
        }
        thermostats = {}
        for entry in self._entities(area_id):
            state = self.hass.states.get(entry.entity_id)
            if entry.domain == SENSOR_DOMAIN:
                for kind, values in found.items():
                    if (value := self._value(state, kind)) is not None:
                        values[entry.entity_id] = value
            elif entry.domain == CLIMATE_DOMAIN and state:
                warmth = number(state.attributes.get(ATTR_CURRENT_TEMPERATURE))
                if warmth is not None:
                    thermostats[entry.entity_id] = TemperatureConverter.convert(
                        warmth,
                        self.hass.config.units.temperature_unit,
                        UnitOfTemperature.CELSIUS,
                    )
                humidity = number(state.attributes.get(ATTR_CURRENT_HUMIDITY))
                if humidity is not None and 1 <= humidity <= 100:
                    found[HUMIDITY][entry.entity_id] = humidity

        if thermostats:
            middle = median(thermostats.values())
            near = {
                key: value
                for key, value in found[TEMPERATURE].items()
                if abs(value - middle) <= FAR_OFF
            }
            found[TEMPERATURE] = {**near, **thermostats}

        # A sensor that was chosen for the room in Home Assistant wins.
        area = ar.async_get(self.hass).async_get_area(area_id)
        for kind, chosen in (
            (TEMPERATURE, area and area.temperature_entity_id),
            (HUMIDITY, area and area.humidity_entity_id),
        ):
            if chosen:
                value = self._value(self.hass.states.get(chosen), kind)
                if value is not None:
                    found[kind] = {chosen: value}
        return found

    def _heated(self, area_id: str) -> bool | None:
        """Return what the thermostats say about the heating of a room."""
        states = [
            state
            for entry in self._entities(area_id)
            if entry.domain == CLIMATE_DOMAIN
            and (state := self.hass.states.get(entry.entity_id))
        ]
        if any(
            state.attributes.get(ATTR_HVAC_ACTION)
            in (HVACAction.HEATING, HVACAction.PREHEATING)
            for state in states
        ):
            return True
        # An air conditioner that is off says nothing about the heating.
        thermostats = [
            state
            for state in states
            if HVACMode.COOL not in (state.attributes.get(ATTR_HVAC_MODES) or [])
        ]
        if thermostats and all(state.state == HVACMode.OFF for state in thermostats):
            return False
        return None

    def lamp_on(self, area_id: str) -> bool:
        """Return whether a lamp in the room is on."""
        return any(
            entry.domain == LIGHT_DOMAIN
            and (state := self.hass.states.get(entry.entity_id)) is not None
            and state.state == STATE_ON
            for entry in self._entities(area_id)
        )

    def _pot(self, sensor: str) -> dict[SensorDeviceClass, dict[str, float]]:
        """Return what the device in the pot measures besides the moisture."""
        entities = er.async_get(self.hass)
        entry = entities.async_get(sensor)
        # A board with several pots does not tell which pot a value belongs to.
        if (
            entry is None
            or entry.device_id is None
            or len(self._moisture_sensors(entry.device_id)) != 1
        ):
            return {}
        found: dict[SensorDeviceClass, dict[str, float]] = {TEMPERATURE: {}, LIGHT: {}}
        for other in er.async_entries_for_device(entities, entry.device_id):
            if other.domain != SENSOR_DOMAIN or other.entity_category is not None:
                continue
            for kind, values in found.items():
                value = self._value(self.hass.states.get(other.entity_id), kind)
                if value is not None:
                    values[other.entity_id] = value
        return {kind: values for kind, values in found.items() if len(values) == 1}

    def read(
        self, area_id: str | None, sensor: str | None, now: datetime, *, remember: bool
    ) -> Reading:
        """Return the climate around a plant. `remember` once per tick: the light."""
        room = self._room(area_id) if area_id else {}
        pot = self._pot(sensor) if sensor else {}
        warmth = room.get(TEMPERATURE) or {}
        humidity = room.get(HUMIDITY) or {}
        light = pot.get(LIGHT) or room.get(LIGHT) or {}
        soil = pot.get(TEMPERATURE) or {}

        def middle(values: dict[str, float]) -> float | None:
            return median(values.values()) if values else None

        lux = middle(light)
        # Its own memory for every group of sensors, so that nothing is mixed.
        key = " ".join(sorted(light))
        stamp = now.timestamp()
        if light and remember:
            samples = self._light.setdefault(key, [])
            if not samples or samples[-1][0] < stamp:
                samples.append((stamp, lux or 0.0))
            while samples[0][0] < stamp - 1.1 * DAY:
                samples.pop(0)
        day = room_logic.brightest(self._light.get(key) or [], stamp) if light else None
        sources = {
            "temperature": warmth,
            "humidity": humidity,
            "light": light,
            "soil_temperature": soil,
        }
        return Reading(
            climate=room_logic.Climate(
                temperature=middle(warmth),
                humidity=middle(humidity),
                light=day,
                soil_temperature=middle(soil),
            ),
            sources={kind: sorted(values) for kind, values in sources.items() if values},
            lux=lux,
            heated=self._heated(area_id) if area_id else None,
        )
