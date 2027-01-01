"""Water on the grass and recent frost (spec section 7)."""

import math
from datetime import UTC, datetime, timedelta
from typing import Final

from ..models import TemperatureReading
from .growth import Conditions, saturation_vapour_pressure

MAX_WATER_MM: Final = 1.2
DEW_LIMIT_MM: Final = 0.5
FULL_SCORE_MM: Final = 0.6
FROST_MEMORY: Final = timedelta(hours=3)


def wetness_score(water_mm: float) -> float:
    """Return the wetness from 0 to 100."""
    return 100 * min(1.0, water_mm / FULL_SCORE_MM)


def dew_point(temperature_c: float, humidity: float) -> float:
    """Return the temperature at which the air's water vapour condenses."""
    vapour = saturation_vapour_pressure(temperature_c) * max(humidity, 1.0) / 100
    log = math.log(vapour / 0.6108)
    return 237.3 * log / (17.27 - log)


def surface_temperature(conditions: Conditions, *, daylight: bool) -> float:
    """Return ``Tsurface``: grass cools below the air on clear, calm nights."""
    if daylight:
        return conditions.temperature_c
    calm = max(0.0, min(1.0, 1 - conditions.wind_ms / 4))
    return conditions.temperature_c - 3 * (1 - conditions.cloud) * calm


def dew_rate(conditions: Conditions, *, daylight: bool) -> float:
    """Return ``dew_add`` in mm per hour."""
    excess = dew_point(
        conditions.temperature_c, conditions.humidity
    ) - surface_temperature(conditions, daylight=daylight)
    return 0.07 * max(0.0, min(1.0, excess / 2))


def dry_rate(
    conditions: Conditions, *, exposure_factor: float, drying_scale: float
) -> float:
    """Return the drying in mm per hour."""
    vpd = saturation_vapour_pressure(conditions.temperature_c) * (
        1 - conditions.humidity / 100
    )
    return (
        0.15 * vpd * (1 + 0.3 * conditions.wind_ms)
        + 0.0006 * conditions.solar_w * exposure_factor
    ) * drying_scale


def step_water(
    water_mm: float,
    conditions: Conditions,
    *,
    hours: float,
    rain_mm: float,
    daylight: bool,
    exposure_factor: float,
    drying_scale: float,
) -> float:
    """Return ``W`` after one step of rain, then dew, then drying."""
    water = min(MAX_WATER_MM, water_mm + rain_mm)
    if water < DEW_LIMIT_MM:
        dew = dew_rate(conditions, daylight=daylight) * hours
        water = min(DEW_LIMIT_MM, water + dew)
    drying = dry_rate(
        conditions, exposure_factor=exposure_factor, drying_scale=drying_scale
    )
    return max(0.0, water - drying * hours)


def record_temperature(
    lows: list[TemperatureReading], at: datetime, temperature_c: float
) -> None:
    """Remember a temperature for the frost check.

    Only readings that can still be the lowest of the past 3 h are kept: a reading is
    dropped once a later one is as low. The first in the list is therefore the lowest.
    """
    at = at.astimezone(UTC)
    while lows and lows[-1].temperature_c >= temperature_c:
        lows.pop()
    lows.append(TemperatureReading(at=at, temperature_c=temperature_c))
    while lows[0].at < at - FROST_MEMORY:
        lows.pop(0)


def had_frost(lows: list[TemperatureReading], now: datetime, limit_c: float) -> bool:
    """Return whether it was at or below the limit now or in the past 3 h."""
    oldest = now.astimezone(UTC) - FROST_MEMORY
    return any(low.at >= oldest and low.temperature_c <= limit_c for low in lows)
