from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.restore_state import RestoreEntity

from .const import SOURCE_ZNIFFER, SOURCE_ZWAVE_JS, SOURCES
from .entity import SeeWaveEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SeeWaveSource(entry.runtime_data)])


class SeeWaveSource(SeeWaveEntity, SelectEntity, RestoreEntity):
    """Which source the capture uses. Changing it while capturing restarts the capture there."""

    _attr_translation_key = "source"
    _attr_icon = "mdi:swap-horizontal"
    _attr_options = SOURCES

    def __init__(self, coordinator):
        super().__init__(coordinator, "source")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.coordinator.source is None:
            live = (self.coordinator.data or {}).get("live") or {}
            if live.get("kind") == "zniffer":
                self.coordinator.source = SOURCE_ZNIFFER
            elif live.get("kind") == "live":
                self.coordinator.source = SOURCE_ZWAVE_JS
            elif (last := await self.async_get_last_state()) and last.state in SOURCES:
                self.coordinator.source = last.state
            else:
                self.coordinator.source = SOURCE_ZWAVE_JS

    @property
    def current_option(self) -> str | None:
        return self.coordinator.source

    async def async_select_option(self, option: str) -> None:
        c = self.coordinator
        c.source = option
        if c.capturing:
            await c.api.start(c.url_for(option))  # start_live stops the old capture first
        self.async_write_ha_state()
        await c.async_request_refresh()
