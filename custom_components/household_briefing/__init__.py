"""The Household Briefing integration."""
from __future__ import annotations

import logging

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .briefing import async_compose
from .const import (
    CONF_NOTIFY,
    DEFAULT_OPTIONS,
    DOMAIN,
    EVENT_BRIEFING_GENERATED,
    SERVICE_GENERATE,
    SIGNAL_BRIEFING_UPDATED,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS: list[str] = ["sensor"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the generate service once for the domain."""

    async def handle_generate(call: ServiceCall) -> ServiceResponse:
        entries = hass.config_entries.async_entries(DOMAIN)
        options = dict(entries[0].options) if entries else dict(DEFAULT_OPTIONS)
        text = await async_compose(hass, options)
        generated_at = dt_util.now()

        async_dispatcher_send(
            hass, SIGNAL_BRIEFING_UPDATED, text, generated_at
        )
        hass.bus.async_fire(
            EVENT_BRIEFING_GENERATED,
            {"briefing": text, "generated_at": generated_at.isoformat()},
        )

        notify = call.data.get("notify")
        if notify is None:
            notify = options.get(CONF_NOTIFY, False)
        if notify:
            persistent_notification.async_create(
                hass, text, title="Household Briefing"
            )

        if call.return_response:
            return {"briefing": text, "generated_at": generated_at.isoformat()}
        return None

    hass.services.async_register(
        DOMAIN,
        SERVICE_GENERATE,
        handle_generate,
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Options changed — nothing cached, next generate simply uses them."""


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
