"""Polls Utility Hub's /api/ha."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UtilityHubAuthError, UtilityHubClient, UtilityHubError
from .const import API_VERSION, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type UtilityHubConfigEntry = ConfigEntry[UtilityHubCoordinator]


class UtilityHubCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    config_entry: UtilityHubConfigEntry

    def __init__(self, hass: HomeAssistant, entry: UtilityHubConfigEntry, client: UtilityHubClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.client.summary()
        except UtilityHubAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except UtilityHubError as err:
            raise UpdateFailed(f"Utility Hub: {err}") from err
        if data.get("api_version", 0) < API_VERSION:
            raise UpdateFailed(f"Utility Hub API v{data.get('api_version')} is too old, need v{API_VERSION}")
        data["meters_by_id"] = {m["id"]: m for m in data["meters"]}
        data["windows_by_id"] = {w["id"]: w for w in data["self_reading"]}
        return data

    def meter(self, meter_id: str) -> dict[str, Any] | None:
        return self.data["meters_by_id"].get(meter_id) if self.data else None
