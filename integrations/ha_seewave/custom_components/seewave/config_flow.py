from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SeeWaveApi, SeeWaveError
from .const import (CONF_TOKEN, CONF_ZNIFFER_DEVICE, CONF_ZWAVE_JS_URL, DEFAULT_HOST, DEFAULT_PORT,
                    DEFAULT_ZNIFFER_DEVICE, DEFAULT_ZWAVE_JS_URL, DOMAIN)


class SeeWaveConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}")
            self._abort_if_unique_id_configured()
            api = SeeWaveApi(async_get_clientsession(self.hass), user_input[CONF_HOST], user_input[CONF_PORT],
                             user_input.get(CONF_TOKEN))
            try:
                await api.version()
                await api.analysis()  # also proves the token, if one is needed
            except SeeWaveError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title="SeeWave", data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
            vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
            vol.Optional(CONF_TOKEN, default=""): str,
            vol.Required(CONF_ZWAVE_JS_URL, default=DEFAULT_ZWAVE_JS_URL): str,
            vol.Required(CONF_ZNIFFER_DEVICE, default=DEFAULT_ZNIFFER_DEVICE): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
