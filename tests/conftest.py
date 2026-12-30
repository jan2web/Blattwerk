"""A small but real Home Assistant core with empty registries, and a plant manager."""

import pytest

from homeassistant.config_entries import ConfigEntries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)


@pytest.fixture
async def hass(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    hass.config_entries = ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    dr.async_setup(hass)
    await ar.async_load(hass, load_empty=True)
    await dr.async_load(hass, load_empty=True)
    await er.async_load(hass, load_empty=True)
    yield hass
    await hass.async_stop(force=True)
