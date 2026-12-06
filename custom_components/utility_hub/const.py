"""Constants for the Utility Hub integration."""
from datetime import timedelta

DOMAIN = "utility_hub"
MANUFACTURER = "Utility Hub"
CURRENCY = "EUR"  # Utility Hub keeps all money in EUR

CONF_TOKEN = "token"
# Night tariff hours. Bulgarian distributors switch with daylight saving time
# (Electrohold: 22–06 in winter time, 23–07 in summer time).
CONF_NIGHT_WINTER_START = "night_winter_start"
CONF_NIGHT_WINTER_END = "night_winter_end"
CONF_NIGHT_SUMMER_START = "night_summer_start"
CONF_NIGHT_SUMMER_END = "night_summer_end"
DEFAULT_NIGHT = {
    CONF_NIGHT_WINTER_START: "22:00",
    CONF_NIGHT_WINTER_END: "06:00",
    CONF_NIGHT_SUMMER_START: "23:00",
    CONF_NIGHT_SUMMER_END: "07:00",
}

# Bills change monthly and the hub refreshes weekly; hourly polling is plenty.
UPDATE_INTERVAL = timedelta(hours=1)
API_VERSION = 2
