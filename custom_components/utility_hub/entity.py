"""Base entities and device layout.

One "Utility Hub" device carries the tariffs and status; every meter
(Electrohold metering point, gas meter, water account) is its own device
linked to it, named after the meter's alias in Utility Hub."""
from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_URL
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import DOMAIN, MANUFACTURER
from .coordinator import UtilityHubCoordinator

KIND_MODEL = {"electricity": "Electricity", "gas": "Natural gas", "water": "Water"}


def hub_device(coordinator: UtilityHubCoordinator) -> DeviceInfo:
    entry = coordinator.config_entry
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Utility Hub",
        manufacturer=MANUFACTURER,
        sw_version=(coordinator.data or {}).get("app_version"),
        configuration_url=entry.data[CONF_URL],
    )


def meter_device(coordinator: UtilityHubCoordinator, meter: dict[str, Any]) -> DeviceInfo:
    entry = coordinator.config_entry
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{meter['id']}")},
        name=meter["alias"],
        manufacturer=meter.get("source_name") or meter.get("provider"),
        model=KIND_MODEL.get(meter["kind"], meter["kind"]),
        serial_number=meter["meter"],
        via_device=(DOMAIN, entry.entry_id),
        configuration_url=entry.data[CONF_URL],
    )


# Entity ids are set explicitly so they stay English and stable whatever the
# HA language is (names are still translated): sensor.utility_hub_gas_price,
# sensor.<meter alias>_last_bill.


class HubEntity(CoordinatorEntity[UtilityHubCoordinator]):
    _attr_has_entity_name = True
    _domain = "sensor"

    def __init__(self, coordinator: UtilityHubCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self.entity_id = f"{self._domain}.utility_hub_{key}"
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_device_info = hub_device(coordinator)


class MeterEntity(CoordinatorEntity[UtilityHubCoordinator]):
    _attr_has_entity_name = True
    _domain = "sensor"

    def __init__(self, coordinator: UtilityHubCoordinator, meter: dict[str, Any], key: str) -> None:
        super().__init__(coordinator)
        self.meter_id = meter["id"]
        self.entity_id = f"{self._domain}.{slugify(meter['alias']) or slugify(meter['meter'])}_{key}"
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{meter['id']}_{key}"
        self._attr_device_info = meter_device(coordinator, meter)

    @property
    def meter(self) -> dict[str, Any] | None:
        return self.coordinator.meter(self.meter_id)

    @property
    def available(self) -> bool:
        return super().available and self.meter is not None
