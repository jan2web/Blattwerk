"""Whether a plant needs water, for automations."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    DOMAIN as BINARY_SENSOR_DOMAIN,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import PlantEntity, async_add_plant_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_plant_entities(
        hass, entry, async_add_entities, BINARY_SENSOR_DOMAIN, [NeedsWater]
    )


class NeedsWater(PlantEntity, BinarySensorEntity):
    """On while the plant needs water, unknown while nobody can tell."""

    _attr_translation_key = "needs_water"

    @property
    def is_on(self) -> bool | None:
        """Return whether the plant needs water."""
        return {"thirsty": True, "good": False}.get(self.manager.state(self.key))
