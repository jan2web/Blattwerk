"""What all entities of a plant have in common."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, SIGNAL_CHANGED
from .plants import Plant, PlantManager


class PlantEntity(Entity):
    """An entity of one plant. The translation key is also its kind."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: PlantManager, key: str) -> None:
        """Attach to the device of the plant."""
        self.manager = manager
        self.key = key
        self._attr_unique_id = f"{key}_{self.translation_key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, key)})

    @staticmethod
    def applies(plant: Plant) -> bool:
        """Return whether this plant has such an entity."""
        return True

    async def async_added_to_hass(self) -> None:
        """Follow the plants."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_CHANGED, self._changed)
        )

    @callback
    def _changed(self) -> None:
        plant = self.manager.plants.get(self.key)
        if plant is not None and self.applies(plant):
            self.async_write_ha_state()


@callback
def async_add_plant_entities(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    platform: str,
    kinds: list[type[PlantEntity]],
) -> None:
    """Create the entities of all plants, now and whenever plants change."""
    manager: PlantManager = hass.data[DOMAIN]
    known: dict[tuple[str, type[PlantEntity]], PlantEntity] = {}

    @callback
    def sync() -> None:
        wanted = [
            (key, kind)
            for key, plant in manager.plants.items()
            for kind in kinds
            if kind.applies(plant)
        ]
        entities = er.async_get(hass)
        for item in known.keys() - set(wanted):
            unique_id = known.pop(item).unique_id
            if unique_id and (
                entity_id := entities.async_get_entity_id(platform, DOMAIN, unique_id)
            ):
                entities.async_remove(entity_id)
        new = {
            (key, kind): kind(manager, key)
            for key, kind in wanted
            if (key, kind) not in known
        }
        if new:
            known.update(new)
            async_add_entities(new.values())

    sync()
    unsubscribe: Callable[[], None] = async_dispatcher_connect(
        hass, SIGNAL_CHANGED, sync
    )
    entry.async_on_unload(unsubscribe)
