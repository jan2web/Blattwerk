"""Moisture, state and next watering of the plants."""

from __future__ import annotations

from datetime import date

from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import PlantEntity, async_add_plant_entities
from .plants import Plant


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_plant_entities(
        hass,
        entry,
        async_add_entities,
        SENSOR_DOMAIN,
        [MoistureSensor, StateSensor, NextWateringSensor],
    )


class MoistureSensor(PlantEntity, SensorEntity):
    """The moisture on the pot's own scale."""

    _attr_translation_key = "moisture"
    _attr_device_class = SensorDeviceClass.MOISTURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_suggested_display_precision = 0

    @staticmethod
    def applies(plant: Plant) -> bool:
        """Only with a sensor in the pot."""
        return plant["sensor"] is not None

    @property
    def native_value(self) -> float | None:
        """Return the moisture."""
        value = self.manager.moisture(self.key)
        return None if value is None else round(value, 1)


class StateSensor(PlantEntity, SensorEntity):
    """How the plant is doing."""

    _attr_translation_key = "state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["learning", "good", "thirsty", "check"]

    @property
    def native_value(self) -> str:
        """Return the state."""
        return self.manager.state(self.key)


class NextWateringSensor(PlantEntity, SensorEntity):
    """The day of the next watering, for plants that run by calendar."""

    _attr_translation_key = "next_watering"
    _attr_device_class = SensorDeviceClass.DATE

    @staticmethod
    def applies(plant: Plant) -> bool:
        """Only without a sensor. With one it takes the forecast of a later version."""
        return plant["sensor"] is None

    @property
    def native_value(self) -> date | None:
        """Return the day."""
        return self.manager.next_watering(self.key)
