"""SeeWave: control a SeeWave Z-Wave analyzer from Home Assistant."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SeeWaveApi, SeeWaveError
from .const import CONF_TOKEN, CONF_ZNIFFER_DEVICE, CONF_ZWAVE_JS_URL, DOMAIN, SCAN_SECONDS, SOURCE_ZNIFFER

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SELECT, Platform.SENSOR, Platform.SWITCH]


class SeeWaveCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: SeeWaveApi):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=SCAN_SECONDS),
                         config_entry=entry)
        self.api = api
        self.source: str | None = None  # set by the select entity; None = infer from the running capture

    async def _async_update_data(self) -> dict:
        try:
            a = await self.api.analysis()
        except SeeWaveError as exc:
            raise UpdateFailed(str(exc)) from exc
        net = a.get("network") or {}
        return {"live": a.get("live"), "nodes": net.get("nodes"), "msgs_per_min": net.get("msgs_per_min"),
                "node_frames": net.get("node_frames", net.get("frames")), "noise_samples": net.get("noise_samples"),
                "noise_floor": net.get("noise_floor"),
                "home": net.get("home"), "version": a.get("app_version")}

    def url_for(self, source: str) -> str:
        e = self.config_entry.data
        return e[CONF_ZNIFFER_DEVICE] if source == SOURCE_ZNIFFER else e[CONF_ZWAVE_JS_URL]

    @property
    def capturing(self) -> bool:
        live = (self.data or {}).get("live")
        return bool(live) and live.get("state") not in ("stopped", None)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = SeeWaveApi(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT],
                     entry.data.get(CONF_TOKEN))
    coordinator = SeeWaveCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
