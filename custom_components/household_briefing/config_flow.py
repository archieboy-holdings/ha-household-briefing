"""Config and options flow for Household Briefing."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_BATTERY_THRESHOLD,
    CONF_INCLUDE_ATTENTION,
    CONF_INCLUDE_CALENDAR,
    CONF_INCLUDE_HOUSE,
    CONF_INCLUDE_PEOPLE,
    CONF_INCLUDE_WEATHER,
    CONF_NOTIFY,
    DEFAULT_OPTIONS,
    DOMAIN,
)


class HouseholdBriefingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Zero-question setup: confirm, done."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title="Household Briefing", data={}, options=dict(DEFAULT_OPTIONS)
            )
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HouseholdBriefingOptionsFlow()


class HouseholdBriefingOptionsFlow(OptionsFlow):
    """Tune sections, the battery bar, and notification behavior."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        options = {**DEFAULT_OPTIONS, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_INCLUDE_WEATHER, default=options[CONF_INCLUDE_WEATHER]
                ): bool,
                vol.Required(
                    CONF_INCLUDE_CALENDAR, default=options[CONF_INCLUDE_CALENDAR]
                ): bool,
                vol.Required(
                    CONF_INCLUDE_PEOPLE, default=options[CONF_INCLUDE_PEOPLE]
                ): bool,
                vol.Required(
                    CONF_INCLUDE_HOUSE, default=options[CONF_INCLUDE_HOUSE]
                ): bool,
                vol.Required(
                    CONF_INCLUDE_ATTENTION, default=options[CONF_INCLUDE_ATTENTION]
                ): bool,
                vol.Required(
                    CONF_BATTERY_THRESHOLD,
                    default=options[CONF_BATTERY_THRESHOLD],
                ): vol.All(vol.Coerce(int), vol.Range(min=5, max=50)),
                vol.Required(CONF_NOTIFY, default=options[CONF_NOTIFY]): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
