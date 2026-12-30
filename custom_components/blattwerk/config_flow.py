"""Config flow: one click, nothing to fill in."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN


class BlattwerkConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Blattwerk."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for confirmation only."""
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Blattwerk", data={})
