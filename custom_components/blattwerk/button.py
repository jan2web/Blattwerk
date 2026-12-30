"""The button for a plant that was watered."""

from __future__ import annotations

from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import PlantEntity, async_add_plant_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_plant_entities(
        hass, entry, async_add_entities, BUTTON_DOMAIN, [WateredButton]
    )


class WateredButton(PlantEntity, ButtonEntity):
    """Pressed after watering."""

    _attr_translation_key = "watered"

    async def async_press(self) -> None:
        """Remember the watering."""
        await self.manager.async_water(self.key)
