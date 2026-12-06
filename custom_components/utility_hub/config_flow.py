"""Config flow: Utility Hub URL + API token; options: night tariff hours."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_URL
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .api import UtilityHubAuthError, UtilityHubClient, UtilityHubError
from .const import CONF_TOKEN, DEFAULT_NIGHT, DOMAIN

HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


async def _validate(hass, url: str, token: str) -> tuple[dict[str, str], dict | None]:
    client = UtilityHubClient(async_get_clientsession(hass), url, token)
    try:
        return {}, await client.summary()
    except UtilityHubAuthError:
        return {"base": "invalid_auth"}, None
    except UtilityHubError:
        return {"base": "cannot_connect"}, None


EXAMPLE_URL = "https://utilities.example.lan"


class UtilityHubConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._discovered: dict[str, str] = {}

    async def async_step_hassio(self, discovery_info: HassioServiceInfo) -> ConfigFlowResult:
        """The Utility Hub app announced itself (address + API token)."""
        cfg = discovery_info.config
        url = f"http://{cfg['host']}:{cfg['port']}"
        await self.async_set_unique_id(url.lower())
        self._abort_if_unique_id_configured(updates={CONF_URL: url, CONF_TOKEN: cfg["token"]})
        self._discovered = {CONF_URL: url, CONF_TOKEN: cfg["token"], "name": discovery_info.name}
        return await self.async_step_hassio_confirm()

    async def async_step_hassio_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, _ = await _validate(self.hass, self._discovered[CONF_URL], self._discovered[CONF_TOKEN])
            if not errors:
                return self.async_create_entry(title="Utility Hub", data={
                    CONF_URL: self._discovered[CONF_URL], CONF_TOKEN: self._discovered[CONF_TOKEN]})
        self._set_confirm_only()
        return self.async_show_form(step_id="hassio_confirm", errors=errors,
                                    description_placeholders={"addon": self._discovered["name"]})

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            await self.async_set_unique_id(url.lower())
            self._abort_if_unique_id_configured()
            errors, _ = await _validate(self.hass, url, user_input[CONF_TOKEN].strip())
            if not errors:
                return self.async_create_entry(
                    title="Utility Hub", data={CONF_URL: url, CONF_TOKEN: user_input[CONF_TOKEN].strip()})
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_URL): str, vol.Required(CONF_TOKEN): str}), user_input),
            errors=errors,
            description_placeholders={"example_url": EXAMPLE_URL},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change the URL and/or token of an existing entry (entities are kept)."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            token = user_input[CONF_TOKEN].strip()
            errors, _ = await _validate(self.hass, url, token)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, unique_id=url.lower(), data_updates={CONF_URL: url, CONF_TOKEN: token})
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_URL): str, vol.Required(CONF_TOKEN): str}),
                user_input or dict(entry.data)),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, _ = await _validate(self.hass, entry.data[CONF_URL], user_input[CONF_TOKEN].strip())
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: user_input[CONF_TOKEN].strip()})
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_TOKEN): str}),
            errors=errors, description_placeholders={"url": entry.data[CONF_URL]})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return UtilityHubOptionsFlow()


class UtilityHubOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            bad = [k for k, v in user_input.items() if not HHMM.match(v.strip())]
            if bad:
                errors = {k: "invalid_time" for k in bad}
            else:
                return self.async_create_entry(data={k: v.strip() for k, v in user_input.items()})
        current = {**DEFAULT_NIGHT, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(k, default=current[k]): str for k in DEFAULT_NIGHT}),
            errors=errors,
        )
