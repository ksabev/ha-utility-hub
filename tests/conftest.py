"""Shared fixtures: a canned /api/ha payload and an aiohttp mock for it."""
import copy

import pytest

URL = "http://hub.test:8090"
TOKEN = "uh_test"

PAYLOAD = {
    "api_version": 2, "app_version": "0.6.0", "updated": "2026-12-01T07:00:12", "ok": True,
    "year": "2026", "year_eur": 3190.0,
    "prices": {
        "electricity": {"period": "2026-11", "day_eur_kwh": 0.15425, "night_eur_kwh": 0.09192,
                        "avg_eur_kwh": 0.11924, "day_eur_mwh": 154.25, "night_eur_mwh": 91.92,
                        "avg_eur_mwh": 119.24, "day_price": 0.09297, "night_price": 0.04103,
                        "network_price": 0.03557},
        "gas": {"period": "2026-10", "eur_mwh": 80.03, "avg_eur_mwh": 78.05, "gas_price": 44.97,
                "dist_price": 18.71, "supply_price": 3.01, "calorific": 10.8},
        "water": {"period": "2026-11", "eur_m3": 1.2612, "avg_eur_m3": 1.246, "price": 1.051},
    },
    "meters": [
        {"id": "1:300000000001", "source": 1, "source_name": "Къща", "provider": "electrohold",
         "meter": "300000000001", "alias": "Основен", "kind": "electricity", "unit": "kWh",
         "consumption_period": "2026-11", "consumption": 1275.0, "day_kwh": 883.0, "night_kwh": 392.0,
         "bill_period": "2026-11", "bill_eur": 158.53, "year_consumption": 12925.0, "year_eur": 1541.0},
        {"id": "2:main", "source": 2, "source_name": "Газ", "provider": "overgas", "meter": "main",
         "alias": "Газ", "kind": "gas", "unit": "MWh", "consumption_period": "2026-10", "consumption": 2.54,
         "day_kwh": None, "night_kwh": None, "bill_period": "2026-10", "bill_eur": 204.71,
         "year_consumption": 20.69, "year_eur": 1625.0},
        {"id": "3:2000000001", "source": 3, "source_name": "Вода", "provider": "sofiyskavoda",
         "meter": "2000000001", "alias": "Вода", "kind": "water", "unit": "m³",
         "consumption_period": "2026-11", "consumption": 14.0, "day_kwh": None, "night_kwh": None,
         "bill_period": "2026-11", "bill_eur": 17.10, "year_consumption": 139.0, "year_eur": 175.0},
    ],
    "self_reading": [{"id": "3:2000000001", "alias": "Вода", "kind": "water", "start": "2026-12-22",
                      "end": "2026-12-31", "state": "open", "url": "https://portal.test"}],
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def payload():
    return copy.deepcopy(PAYLOAD)


@pytest.fixture
def hub(aioclient_mock, payload):
    """Mocks GET /api/ha with the canned payload (serialised at registration:
    to vary it, register your own mock from `payload` instead)."""
    aioclient_mock.get(f"{URL}/api/ha", json=payload)
    return payload
