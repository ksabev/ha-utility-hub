"""Which electricity tariff zone applies at a given moment."""
from __future__ import annotations

from datetime import datetime, time

from .const import (
    CONF_NIGHT_SUMMER_END,
    CONF_NIGHT_SUMMER_START,
    CONF_NIGHT_WINTER_END,
    CONF_NIGHT_WINTER_START,
    DEFAULT_NIGHT,
)


def _t(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def zone(now: datetime, options: dict) -> str:
    """'night' or 'day' for an aware local datetime. Summer hours apply while
    daylight saving time is in effect."""
    o = {**DEFAULT_NIGHT, **options}
    summer = bool(now.dst())
    start = _t(o[CONF_NIGHT_SUMMER_START if summer else CONF_NIGHT_WINTER_START])
    end = _t(o[CONF_NIGHT_SUMMER_END if summer else CONF_NIGHT_WINTER_END])
    t = now.time()
    if start <= end:                       # e.g. 01:00–05:00
        night = start <= t < end
    else:                                  # wraps midnight, e.g. 22:00–06:00
        night = t >= start or t < end
    return "night" if night else "day"
