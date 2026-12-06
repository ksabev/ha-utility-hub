from homeassistant import config_entries
from homeassistant.const import CONF_URL
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.utility_hub.const import CONF_TOKEN, DOMAIN

from .conftest import TOKEN, URL


async def _start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def test_user_flow_creates_entry(hass, hub):
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL + "/", CONF_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_URL: URL, CONF_TOKEN: TOKEN}


async def test_invalid_auth(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/ha", status=401)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: "bad"})
    assert result["errors"] == {"base": "invalid_auth"}


async def test_cannot_connect(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/ha", status=500)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_not_a_utility_hub(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/ha", json={"hello": "world"})
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_duplicate_aborts(hass, hub):
    MockConfigEntry(domain=DOMAIN, unique_id=URL.lower(), data={CONF_URL: URL, CONF_TOKEN: TOKEN}).add_to_hass(hass)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_options_validate_time(hass, hub):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL.lower(), data={CONF_URL: URL, CONF_TOKEN: TOKEN})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    bad = {"night_winter_start": "25:00", "night_winter_end": "06:00",
           "night_summer_start": "23:00", "night_summer_end": "07:00"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], bad)
    assert result["errors"] == {"night_winter_start": "invalid_time"}
    good = {**bad, "night_winter_start": "21:30"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], good)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["night_winter_start"] == "21:30"


async def test_reconfigure_changes_url(hass, hub, aioclient_mock):
    old = "http://old.test"
    entry = MockConfigEntry(domain=DOMAIN, unique_id=old, data={CONF_URL: old, CONF_TOKEN: "x"})
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data == {CONF_URL: URL, CONF_TOKEN: TOKEN} and entry.unique_id == URL.lower()


async def test_discovered_from_app(hass, aioclient_mock, payload):
    from homeassistant.config_entries import SOURCE_HASSIO
    from homeassistant.helpers.service_info.hassio import HassioServiceInfo
    app_url = "http://abc123-utility-hub:8080"
    aioclient_mock.get(f"{app_url}/api/ha", json=payload)
    info = HassioServiceInfo(config={"host": "abc123-utility-hub", "port": 8080, "token": "uh_app"},
                             name="Utility Hub", slug="abc123_utility_hub", uuid="1234")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_HASSIO}, data=info)
    assert result["step_id"] == "hassio_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_URL: app_url, CONF_TOKEN: "uh_app"}

    # A restarted app with a new token updates the entry instead of asking again
    info.config["token"] = "uh_new"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_HASSIO}, data=info)
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
    assert hass.config_entries.async_entries(DOMAIN)[0].data[CONF_TOKEN] == "uh_new"
