"""Weather sources. Every value is metric and every datetime is in UTC."""

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Final, Protocol

from ..models import WeatherHour

MAX_AGE: Final = timedelta(hours=2)
HOUR: Final = timedelta(hours=1)

# Returns estimated solar radiation in W/m² for a moment and a cloud fraction.
type SolarEstimate = Callable[[datetime, float], float]


@dataclass(frozen=True, slots=True, kw_only=True)
class ForecastHour:
    """One hour of the forecast. None means that the source gave no value."""

    start: datetime
    condition: str | None = None
    precipitation_probability: float | None = None
    precipitation_mm: float | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class WeatherSnapshot:
    """Current values and the hourly forecast of a weather source."""

    observed_at: datetime
    temperature_c: float | None = None
    humidity: float | None = None
    wind_ms: float | None = None
    cloud_coverage: float | None = None  # percent
    condition: str | None = None  # a Home Assistant weather condition
    solar_w: float | None = None
    et_mm: float | None = None  # the source's own evapotranspiration, per hour
    forecast: tuple[ForecastHour, ...] = ()


class WeatherProvider(Protocol):
    """A source of base weather."""

    async def async_get_snapshot(self) -> WeatherSnapshot | None:
        """Return the latest known weather, or None if there is none."""

    async def async_get_history(
        self, start: datetime, end: datetime
    ) -> list[WeatherHour]:
        """Return the hours between two full hours that the source still knows."""


def as_number(value: Any) -> float | None:
    """Convert a state or attribute to a finite number, or None if it is not one."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None
