from __future__ import annotations

from homeassistant.components.switch import SwitchEntity

from .const import SOURCE_ZWAVE_JS
from .entity import SeeWaveEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SeeWaveCapture(entry.runtime_data)])


class SeeWaveCapture(SeeWaveEntity, SwitchEntity):
    _attr_translation_key = "capture"
    _attr_icon = "mdi:radio-tower"

    def __init__(self, coordinator):
        super().__init__(coordinator, "capture")

    @property
    def is_on(self) -> bool:
        return self.coordinator.capturing

    async def async_turn_on(self, **kwargs) -> None:
        c = self.coordinator
        await c.api.start(c.url_for(c.source or SOURCE_ZWAVE_JS))
        await c.async_request_refresh()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.api.stop()
        await self.coordinator.async_request_refresh()
