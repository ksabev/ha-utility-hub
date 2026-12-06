"""Tariff, bill and consumption sensors.

Prices are incl. VAT and come from the latest invoice, so they lag reality by
up to a month (that is how utilities bill). Units are chosen so they plug into
the Energy dashboard without conversion: electricity and gas in EUR/MWh,
water in EUR/m³. Every EUR/MWh price also has a EUR/kWh twin (`*_kwh`), the
unit people actually talk in and the one charger/cost cards multiply by."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from . import tariff
from .const import CURRENCY
from .coordinator import UtilityHubConfigEntry, UtilityHubCoordinator
from .entity import HubEntity, MeterEntity

EUR_MWH = f"{CURRENCY}/{UnitOfEnergy.MEGA_WATT_HOUR}"
EUR_KWH = f"{CURRENCY}/{UnitOfEnergy.KILO_WATT_HOUR}"
EUR_M3 = f"{CURRENCY}/{UnitOfVolume.CUBIC_METERS}"


def _per_kwh(eur_mwh: float | None) -> float | None:
    return None if eur_mwh is None else round(eur_mwh / 1000, 5)


@dataclass(frozen=True, kw_only=True)
class PriceDescription(SensorEntityDescription):
    kind: str
    value: Callable[[dict[str, Any]], float | None]
    attrs: Callable[[dict[str, Any]], dict[str, Any]] = lambda p: {}


PRICES: tuple[PriceDescription, ...] = (
    PriceDescription(key="electricity_price_day", kind="electricity", native_unit_of_measurement=EUR_MWH,
                     value=lambda p: p.get("day_eur_mwh"),
                     attrs=lambda p: {"eur_per_kwh": p.get("day_eur_kwh"), "energy_price": p.get("day_price"),
                                      "network_price": p.get("network_price")}),
    PriceDescription(key="electricity_price_night", kind="electricity", native_unit_of_measurement=EUR_MWH,
                     value=lambda p: p.get("night_eur_mwh"),
                     attrs=lambda p: {"eur_per_kwh": p.get("night_eur_kwh"), "energy_price": p.get("night_price"),
                                      "network_price": p.get("network_price")}),
    PriceDescription(key="electricity_price_average", kind="electricity", native_unit_of_measurement=EUR_MWH,
                     value=lambda p: p.get("avg_eur_mwh"),
                     attrs=lambda p: {"eur_per_kwh": p.get("avg_eur_kwh"), "basis": "12 months of invoices"}),
    PriceDescription(key="gas_price", kind="gas", native_unit_of_measurement=EUR_MWH,
                     value=lambda p: p.get("eur_mwh"),
                     attrs=lambda p: {k: p.get(k) for k in ("gas_price", "dist_price", "supply_price", "calorific")}),
    PriceDescription(key="gas_price_average", kind="gas", native_unit_of_measurement=EUR_MWH,
                     value=lambda p: p.get("avg_eur_mwh"), attrs=lambda p: {"basis": "12 months of invoices"}),
    PriceDescription(key="water_price", kind="water", native_unit_of_measurement=EUR_M3,
                     value=lambda p: p.get("eur_m3"), attrs=lambda p: {"price_excl_vat": p.get("price")}),
    PriceDescription(key="water_price_average", kind="water", native_unit_of_measurement=EUR_M3,
                     value=lambda p: p.get("avg_eur_m3"), attrs=lambda p: {"basis": "12 months of invoices"}),
)

# EUR/kWh twins of the EUR/MWh prices
PRICES += tuple(
    PriceDescription(key=f"{d.key}_kwh", kind=d.kind, native_unit_of_measurement=EUR_KWH,
                     value=lambda p, v=d.value: _per_kwh(v(p)), attrs=d.attrs)
    for d in PRICES if d.native_unit_of_measurement == EUR_MWH)

CONSUMPTION_CLASS = {"electricity": SensorDeviceClass.ENERGY, "gas": SensorDeviceClass.ENERGY,
                     "water": SensorDeviceClass.WATER}
UNIT = {"kWh": UnitOfEnergy.KILO_WATT_HOUR, "MWh": UnitOfEnergy.MEGA_WATT_HOUR, "m³": UnitOfVolume.CUBIC_METERS}


async def async_setup_entry(hass: HomeAssistant, entry: UtilityHubConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    entities: list[SensorEntity] = [
        PriceSensor(coordinator, d) for d in PRICES if data["prices"].get(d.kind)]
    if data["prices"].get("electricity"):
        entities += [CurrentPriceSensor(coordinator), CurrentPriceKwhSensor(coordinator),
                     TariffZoneSensor(coordinator)]
    entities += [YearCostSensor(coordinator), LastUpdateSensor(coordinator)]
    for meter in data["meters"]:
        entities += [BillSensor(coordinator, meter), ConsumptionSensor(coordinator, meter),
                     YearMeterCostSensor(coordinator, meter), YearConsumptionSensor(coordinator, meter)]
    async_add_entities(entities)


class PriceSensor(HubEntity, SensorEntity):
    entity_description: PriceDescription
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: UtilityHubCoordinator, description: PriceDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        if description.native_unit_of_measurement == EUR_KWH:
            self._attr_suggested_display_precision = 4
        elif description.kind == "water":
            self._attr_suggested_display_precision = 3

    @property
    def _prices(self) -> dict[str, Any]:
        return self.coordinator.data["prices"].get(self.entity_description.kind) or {}

    @property
    def native_value(self) -> float | None:
        return self.entity_description.value(self._prices)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"period": self._prices.get("period"), **self.entity_description.attrs(self._prices)}


class _TariffClock(HubEntity, SensorEntity):
    """Re-evaluates the tariff zone every minute; writes state only on change."""

    def __init__(self, coordinator: UtilityHubCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._zone: str | None = None

    def _current_zone(self) -> str:
        return tariff.zone(dt_util.now(), dict(self.coordinator.config_entry.options))

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._zone = self._current_zone()
        self.async_on_remove(async_track_time_change(self.hass, self._tick, second=0))

    @callback
    def _tick(self, now: datetime) -> None:
        zone = self._current_zone()
        if zone != self._zone:
            self._zone = zone
            self.async_write_ha_state()


class CurrentPriceSensor(_TariffClock):
    """Day or night price, whichever applies right now. Point the Energy
    dashboard here so each hour is costed at its own tariff (EV charging at
    night included, manual daytime charging too)."""
    _attr_native_unit_of_measurement = EUR_MWH
    _attr_suggested_display_precision = 2
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: UtilityHubCoordinator, key: str = "electricity_price_current") -> None:
        super().__init__(coordinator, key)

    @property
    def native_value(self) -> float | None:
        p = self.coordinator.data["prices"].get("electricity") or {}
        return p.get(f"{self._zone or self._current_zone()}_eur_mwh")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        p = self.coordinator.data["prices"].get("electricity") or {}
        zone = self._zone or self._current_zone()
        return {"tariff": zone, "eur_per_kwh": p.get(f"{zone}_eur_kwh"), "period": p.get("period")}


class CurrentPriceKwhSensor(CurrentPriceSensor):
    """The same, in EUR/kWh."""
    _attr_native_unit_of_measurement = EUR_KWH
    _attr_suggested_display_precision = 4

    def __init__(self, coordinator: UtilityHubCoordinator) -> None:
        super().__init__(coordinator, "electricity_price_current_kwh")

    @property
    def native_value(self) -> float | None:
        return _per_kwh(super().native_value)


class TariffZoneSensor(_TariffClock):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["day", "night"]

    def __init__(self, coordinator: UtilityHubCoordinator) -> None:
        super().__init__(coordinator, "electricity_tariff")

    @property
    def native_value(self) -> str:
        return self._zone or self._current_zone()


class YearCostSensor(HubEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = CURRENCY
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: UtilityHubCoordinator) -> None:
        super().__init__(coordinator, "year_cost")

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.get("year_eur")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"year": self.coordinator.data.get("year")}


class LastUpdateSensor(HubEntity, SensorEntity):
    """When Utility Hub last fetched bills successfully (it does so weekly)."""
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: UtilityHubCoordinator) -> None:
        super().__init__(coordinator, "last_update")

    @property
    def native_value(self) -> datetime | None:
        ts = self.coordinator.data.get("updated")
        parsed = dt_util.parse_datetime(ts) if ts else None
        if parsed and parsed.tzinfo is None:   # the hub stores naive local time
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        return parsed


class BillSensor(MeterEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = CURRENCY
    _attr_suggested_display_precision = 2

    def __init__(self, coordinator, meter) -> None:
        super().__init__(coordinator, meter, "last_bill")

    @property
    def native_value(self) -> float | None:
        return self.meter and self.meter.get("bill_eur")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"period": self.meter and self.meter.get("bill_period")}


class ConsumptionSensor(MeterEntity, SensorEntity):
    """Consumption of the latest billed month (not a running meter total)."""

    def __init__(self, coordinator, meter) -> None:
        super().__init__(coordinator, meter, "last_consumption")
        self._attr_device_class = CONSUMPTION_CLASS.get(meter["kind"])
        self._attr_native_unit_of_measurement = UNIT.get(meter["unit"], meter["unit"])
        self._attr_suggested_display_precision = 3 if meter["unit"] == "MWh" else 0

    @property
    def native_value(self) -> float | None:
        return self.meter and self.meter.get("consumption")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        m = self.meter or {}
        attrs = {"period": m.get("consumption_period")}
        if m.get("kind") == "electricity":
            attrs |= {"day_kwh": m.get("day_kwh"), "night_kwh": m.get("night_kwh")}
        return attrs


class YearMeterCostSensor(MeterEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = CURRENCY
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, meter) -> None:
        super().__init__(coordinator, meter, "year_cost")

    @property
    def native_value(self) -> float | None:
        return self.meter and self.meter.get("year_eur")


class YearConsumptionSensor(MeterEntity, SensorEntity):
    def __init__(self, coordinator, meter) -> None:
        super().__init__(coordinator, meter, "year_consumption")
        self._attr_device_class = CONSUMPTION_CLASS.get(meter["kind"])
        self._attr_native_unit_of_measurement = UNIT.get(meter["unit"], meter["unit"])
        self._attr_suggested_display_precision = 3 if meter["unit"] == "MWh" else 0

    @property
    def native_value(self) -> float | None:
        return self.meter and self.meter.get("year_consumption")
