from datetime import datetime
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_URL
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.utility_hub import tariff
from custom_components.utility_hub.const import CONF_TOKEN, DOMAIN

from .conftest import TOKEN, URL

SOFIA = ZoneInfo("Europe/Sofia")


async def _setup(hass):
    await hass.config.async_set_time_zone("Europe/Sofia")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL.lower(), data={CONF_URL: URL, CONF_TOKEN: TOKEN})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _by_key(hass, entry, suffix):
    reg = er.async_get(hass)
    ids = [e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id)
           if e.unique_id.endswith(suffix)]
    assert len(ids) == 1, (suffix, ids)
    return hass.states.get(ids[0])


async def test_prices(hass, hub):
    entry = await _setup(hass)
    day = _by_key(hass, entry, "_electricity_price_day")
    assert float(day.state) == 154.25
    assert day.attributes["unit_of_measurement"] == "EUR/MWh"
    assert day.attributes["eur_per_kwh"] == 0.15425
    assert float(_by_key(hass, entry, "_electricity_price_night").state) == 91.92
    assert float(_by_key(hass, entry, "_gas_price").state) == 80.03
    day_kwh = _by_key(hass, entry, "_electricity_price_day_kwh")
    assert float(day_kwh.state) == 0.15425 and day_kwh.attributes["unit_of_measurement"] == "EUR/kWh"
    assert float(_by_key(hass, entry, "_gas_price_kwh").state) == 0.08003
    assert float(_by_key(hass, entry, "_electricity_price_average_kwh").state) == 0.11924
    water = _by_key(hass, entry, "_water_price")
    assert float(water.state) == 1.2612 and water.attributes["unit_of_measurement"] == "EUR/m³"


async def test_meter_entities(hass, hub):
    entry = await _setup(hass)
    bill = _by_key(hass, entry, "_1:300000000001_last_bill")
    assert float(bill.state) == 158.53 and bill.attributes["period"] == "2026-11"
    cons = _by_key(hass, entry, "_1:300000000001_last_consumption")
    assert float(cons.state) == 1275.0 and cons.attributes["night_kwh"] == 392.0
    gas = _by_key(hass, entry, "_2:main_last_consumption")
    assert gas.attributes["unit_of_measurement"] == "MWh"
    window = _by_key(hass, entry, "_3:2000000001_self_reading")
    assert window.state == "on" and window.attributes["end"] == "2026-12-31"
    assert _by_key(hass, entry, "_fetch_problem").state == "off"


async def test_window_closed_and_missing(hass, aioclient_mock, payload):
    payload["self_reading"] = []
    aioclient_mock.get(f"{URL}/api/ha", json=payload)
    entry = await _setup(hass)
    window = _by_key(hass, entry, "_3:2000000001_self_reading")
    assert window.state == "off" and window.attributes["state"] == "none"


async def test_current_price_follows_tariff(hass, hub, freezer):
    freezer.move_to(datetime(2026, 12, 10, 21, 59, 30, tzinfo=SOFIA))
    entry = await _setup(hass)
    now = _by_key(hass, entry, "_electricity_price_current")
    assert float(now.state) == 154.25 and now.attributes["tariff"] == "day"
    freezer.move_to(datetime(2026, 12, 10, 22, 0, 0, tzinfo=SOFIA))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    now = _by_key(hass, entry, "_electricity_price_current")
    assert float(now.state) == 91.92 and now.attributes["tariff"] == "night"
    assert float(_by_key(hass, entry, "_electricity_price_current_kwh").state) == 0.09192
    assert _by_key(hass, entry, "_electricity_tariff").state == "night"


async def test_auth_failure_starts_reauth(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/ha", status=401)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL.lower(), data={CONF_URL: URL, CONF_TOKEN: TOKEN})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress())


def test_tariff_zones_follow_dst():
    winter = datetime(2026, 1, 15, 22, 30, tzinfo=SOFIA)
    summer = datetime(2026, 7, 15, 22, 30, tzinfo=SOFIA)
    assert tariff.zone(winter, {}) == "night"
    assert tariff.zone(summer, {}) == "day"          # summer night starts at 23:00
    assert tariff.zone(datetime(2026, 7, 15, 6, 30, tzinfo=SOFIA), {}) == "night"
    assert tariff.zone(datetime(2026, 1, 15, 6, 30, tzinfo=SOFIA), {}) == "day"
    assert tariff.zone(datetime(2026, 1, 15, 3, 0, tzinfo=SOFIA), {"night_winter_start": "01:00",
                                                                    "night_winter_end": "05:00"}) == "night"


async def test_entity_ids_are_stable_english(hass, hub):
    await hass.config.async_set_time_zone("Europe/Sofia")
    hass.config.language = "bg"
    await _setup(hass)
    assert hass.states.get("sensor.utility_hub_electricity_price_current") is not None
    assert hass.states.get("sensor.utility_hub_water_price") is not None
    assert hass.states.get("sensor.osnoven_last_bill") is not None
    assert hass.states.get("binary_sensor.voda_self_reading").state == "on"
    assert hass.states.get("binary_sensor.utility_hub_fetch_problem").state == "off"
