"""Sensor holding the latest household briefing."""
from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_BRIEFING,
    ATTR_GENERATED_AT,
    ATTR_WORD_COUNT,
    DOMAIN,
    SIGNAL_BRIEFING_UPDATED,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([BriefingSensor(entry)])


class BriefingSensor(RestoreEntity, SensorEntity):
    """Timestamp of the latest briefing; the text rides in attributes."""

    _attr_has_entity_name = False
    _attr_name = "Household Briefing"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:newspaper-variant-outline"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}"
        self._attr_native_value: datetime | None = None
        self._attr_extra_state_attributes = {
            ATTR_BRIEFING: "",
            ATTR_GENERATED_AT: None,
            ATTR_WORD_COUNT: 0,
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            restored = dt_util.parse_datetime(last.state)
            if restored is not None:
                self._attr_native_value = restored
            self._attr_extra_state_attributes = {
                ATTR_BRIEFING: last.attributes.get(ATTR_BRIEFING, ""),
                ATTR_GENERATED_AT: last.attributes.get(ATTR_GENERATED_AT),
                ATTR_WORD_COUNT: last.attributes.get(ATTR_WORD_COUNT, 0),
            }
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_BRIEFING_UPDATED, self._handle_update
            )
        )

    @callback
    def _handle_update(self, text: str, generated_at: datetime) -> None:
        self._attr_native_value = generated_at
        self._attr_extra_state_attributes = {
            ATTR_BRIEFING: text,
            ATTR_GENERATED_AT: generated_at.isoformat(),
            ATTR_WORD_COUNT: len(text.split()),
        }
        self.async_write_ha_state()
