"""Config flow: one question, how the home is heated."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import CONF_HEATING, DOMAIN
from .room_logic import HEATINGS

_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HEATING): SelectSelector(
            SelectSelectorConfig(
                options=list(HEATINGS),
                translation_key=CONF_HEATING,
                mode=SelectSelectorMode.LIST,
            )
        )
    }
)


class BlattwerkConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Blattwerk."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the heating. Every room can differ, that is asked on the page."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=_SCHEMA)
        return self.async_create_entry(title="Blattwerk", data={}, options=user_input)
