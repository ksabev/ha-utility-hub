"""Self-reading window (on while it is open) and hub health."""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import UtilityHubConfigEntry
from .entity import HubEntity, MeterEntity


async def async_setup_entry(hass: HomeAssistant, entry: UtilityHubConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    with_windows = {w["id"] for w in data["self_reading"]}
    entities: list[BinarySensorEntity] = [HubProblem(coordinator)]
    # Water accounts always get one, so the entity exists between windows too
    entities += [SelfReadingWindow(coordinator, m) for m in data["meters"]
                 if m["kind"] == "water" or m["id"] in with_windows]
    async_add_entities(entities)


class SelfReadingWindow(MeterEntity, BinarySensorEntity):
    """On while the provider accepts a self-reading and none is on record yet."""
    _domain = "binary_sensor"

    def __init__(self, coordinator, meter) -> None:
        super().__init__(coordinator, meter, "self_reading")

    @property
    def _window(self) -> dict[str, Any] | None:
        return self.coordinator.data["windows_by_id"].get(self.meter_id)

    @property
    def is_on(self) -> bool:
        return bool(self._window and self._window["state"] == "open")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        w = self._window
        if not w:
            return {"state": "none"}
        today = date.today()
        return {"state": w["state"], "start": w["start"], "end": w["end"], "url": w["url"],
                "days_left": (date.fromisoformat(w["end"]) - today).days + 1,
                "days_to_start": max((date.fromisoformat(w["start"]) - today).days, 0)}


class HubProblem(HubEntity, BinarySensorEntity):
    """On when Utility Hub's last bill fetch failed."""
    _domain = "binary_sensor"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "fetch_problem")

    @property
    def is_on(self) -> bool:
        return not self.coordinator.data.get("ok", False)
