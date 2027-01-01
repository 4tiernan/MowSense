"""Base weather from Open-Meteo. It receives the home coordinates, rounded."""

import logging
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..engine.growth import hour_range
from ..models import WeatherHour
from . import HOUR, ForecastHour, WeatherSnapshot, as_number
from .resolver import RAIN_CONDITIONS, RAIN_WITHOUT_AMOUNT_MM_H, cloud_fraction

_LOGGER = logging.getLogger(__name__)

URL: Final = "https://api.open-meteo.com/v1/forecast"
TIMEOUT: Final = aiohttp.ClientTimeout(total=30)
REFRESH: Final = timedelta(minutes=15)  # how often the source has new values
RETRY: Final = timedelta(minutes=5)
FORECAST_HOURS: Final = 6

CURRENT: Final = (
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "cloud_cover",
    "weather_code",
    "shortwave_radiation",
)
# These describe the hour before their timestamp; the other values are for that moment.
PAST_HOUR: Final = (
    "shortwave_radiation",
    "precipitation",
    "precipitation_probability",
    "et0_fao_evapotranspiration",
)
HOURLY: Final = (*CURRENT[:5], *PAST_HOUR)

# WMO weather codes, as the same conditions that weather entities use.
_CODES: Final[dict[str, tuple[int, ...]]] = {
    "sunny": (0, 1),
    "partlycloudy": (2,),
    "cloudy": (3,),
    "fog": (45, 48),
    "rainy": (51, 53, 55, 61, 63, 80, 81),
    "pouring": (65, 82),
    "snowy-rainy": (56, 57, 66, 67),
    "snowy": (71, 73, 75, 77, 85, 86),
    "lightning-rainy": (95, 96, 99),
}
CONDITIONS: Final = {code: name for name, codes in _CODES.items() for code in codes}


def _condition(code: Any) -> str | None:
    number = as_number(code)
    return None if number is None else CONDITIONS.get(int(number))


def _parse_hours(hourly: Mapping[str, list[Any]]) -> dict[datetime, dict[str, Any]]:
    """Return the values of each hour, keyed by its start."""
    hours: dict[datetime, dict[str, Any]] = {}
    for i, timestamp in enumerate(hourly["time"]):
        at = datetime.fromtimestamp(timestamp, UTC)
        for name in HOURLY:
            start = at - HOUR if name in PAST_HOUR else at
            hours.setdefault(start, {})[name] = hourly[name][i]
    return hours


class OpenMeteoProvider:
    """Reads the forecast API and keeps the answer until it is out of date."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Start without weather."""
        self._hass = hass
        self._snapshot: WeatherSnapshot | None = None
        self._next_request: datetime | None = None

    async def _async_request(self, params: dict[str, str]) -> dict[str, Any] | None:
        """Call the API. Errors can contain the URL, so only their type is logged."""
        config = self._hass.config
        try:
            async with async_get_clientsession(self._hass).get(
                URL,
                params={
                    "latitude": f"{config.latitude:.2f}",
                    "longitude": f"{config.longitude:.2f}",
                    "timeformat": "unixtime",
                    "wind_speed_unit": "ms",
                    "hourly": ",".join(HOURLY),
                    **params,
                },
                timeout=TIMEOUT,
            ) as response:
                response.raise_for_status()
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("Open-Meteo request failed: %s", type(err).__name__)
            return None

    async def async_get_snapshot(self) -> WeatherSnapshot | None:
        """Return the latest answer, refreshed every 15 minutes."""
        now = dt_util.utcnow()
        if self._next_request is None or now >= self._next_request:
            data = await self._async_request(
                {
                    "current": ",".join(CURRENT),
                    "forecast_hours": str(FORECAST_HOURS),
                }
            )
            snapshot = self._parse(_parse_snapshot, data)
            self._next_request = now + (REFRESH if snapshot else RETRY)
            self._snapshot = snapshot or self._snapshot
        return self._snapshot

    async def async_get_history(
        self, start: datetime, end: datetime
    ) -> list[WeatherHour]:
        """Return past hours, which the API keeps for about three months."""
        data = await self._async_request(
            {
                "start_hour": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M"),
                "end_hour": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M"),
            }
        )
        wanted = set(hour_range(start, end))
        hours = self._parse(_parse_history, data) or []
        return [hour for hour in hours if hour.start in wanted]

    @staticmethod
    def _parse[T](parser: Any, data: dict[str, Any] | None) -> T | None:
        if data is None:
            return None
        try:
            return parser(data)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as err:
            _LOGGER.debug("Unexpected Open-Meteo answer: %s", type(err).__name__)
            return None


def _parse_snapshot(data: dict[str, Any]) -> WeatherSnapshot:
    current = data["current"]
    observed_at = datetime.fromtimestamp(current["time"], UTC)
    hours = _parse_hours(data["hourly"])
    this_hour = hours.get(observed_at.replace(minute=0, second=0), {})
    return WeatherSnapshot(
        observed_at=observed_at,
        temperature_c=as_number(current["temperature_2m"]),
        humidity=as_number(current["relative_humidity_2m"]),
        wind_ms=as_number(current.get("wind_speed_10m")),
        cloud_coverage=as_number(current.get("cloud_cover")),
        condition=_condition(current.get("weather_code")),
        solar_w=as_number(current.get("shortwave_radiation")),
        et_mm=as_number(this_hour.get("et0_fao_evapotranspiration")),
        forecast=tuple(
            ForecastHour(
                start=start,
                condition=_condition(values.get("weather_code")),
                precipitation_probability=as_number(
                    values.get("precipitation_probability")
                ),
                precipitation_mm=as_number(values.get("precipitation")),
            )
            for start, values in sorted(hours.items())
            if "weather_code" in values and "precipitation" in values
        ),
    )


def _parse_history(data: dict[str, Any]) -> list[WeatherHour]:
    found = []
    for start, values in sorted(_parse_hours(data["hourly"]).items()):
        number = {name: as_number(values.get(name)) for name in HOURLY}
        needed = ("temperature_2m", "relative_humidity_2m", "shortwave_radiation")
        if any(number[name] is None for name in needed):
            continue
        condition = _condition(values.get("weather_code"))
        rain = number["precipitation"]
        if rain is None:
            rain = RAIN_WITHOUT_AMOUNT_MM_H if condition in RAIN_CONDITIONS else 0.0
        found.append(
            WeatherHour.from_dict(
                {
                    "start": start.isoformat(),
                    "covered_s": 3600,
                    "temperature_c": number["temperature_2m"],
                    "humidity": number["relative_humidity_2m"],
                    "wind_ms": number["wind_speed_10m"] or 0.0,
                    "cloud": cloud_fraction(number["cloud_cover"], condition),
                    "solar_w": number["shortwave_radiation"],
                    "rain_mm": rain,
                    "et_mm": number["et0_fao_evapotranspiration"],
                }
            )
        )
    return found
