"""Blattwerk: tells for every plant when it needs water."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType

from . import websocket
from .catalog import load_catalog
from .const import DOMAIN, PANEL_ELEMENT, PANEL_URL, STATIC_URL
from .plants import PlantManager

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]
_FRONTEND = Path(__file__).parent / "frontend"


def _panel_version() -> str:
    """Return a value that changes whenever the panel file changes."""
    return sha256((_FRONTEND / "panel.js").read_bytes()).hexdigest()[:12]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register what can only be registered once."""
    websocket.async_register(hass)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(_FRONTEND), True)]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load the plants and show the panel."""
    catalog = await hass.async_add_executor_job(load_catalog)
    version = await hass.async_add_executor_job(_panel_version)
    manager = PlantManager(hass, entry, catalog)
    await manager.async_start()
    hass.data[DOMAIN] = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=entry.title,
        sidebar_icon="mdi:sprout",
        module_url=f"{STATIC_URL}/panel.js?v={version}",
        require_admin=False,
        config_panel_domain=DOMAIN,
    )
    manager.async_notify()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Hide the panel. The plants stay stored, also when the entry is removed."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL)
    await hass.data.pop(DOMAIN).async_stop()
    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Deleting the device in Home Assistant deletes the plant."""
    manager: PlantManager = hass.data[DOMAIN]
    for domain, key in device.identifiers:
        if domain == DOMAIN and key in manager.plants:
            await manager.async_delete(key)
    return True
