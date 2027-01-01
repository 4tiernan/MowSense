"""Base weather from a Home Assistant weather entity."""

import asyncio
import logging
from collections.abc import Mapping, Sequence
from datetime import datetime
from statistics import fmean
from typing import Any, Final

from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.const import (
    ATTR_SUPPORTED_FEATURES,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import (
    DistanceConverter,
    SpeedConverter,
    TemperatureConverter,
)

from ..engine.growth import hour_range
from ..models import WeatherHour
from . import (
    HOUR,
    MAX_AGE,
    ForecastHour,
    SolarEstimate,
    WeatherSnapshot,
    as_number,
)
from .resolver import RAIN_CONDITIONS, RAIN_WITHOUT_AMOUNT_MM_H, cloud_fraction

_LOGGER = logging.getLogger(__name__)

FORECAST_TIMEOUT_S: Final = 30


def _convert(
    converter: type, value: Any, old: str | None, new: str
) -> float | None:
    number = as_number(value)
    return None if number is None else converter.convert(number, old or new, new)


def _current_values(attributes: Mapping[str, Any]) -> dict[str, float | None]:
    return {
        "temperature_c": _convert(
            TemperatureConverter,
            attributes.get("temperature"),
            attributes.get("temperature_unit"),
            UnitOfTemperature.CELSIUS,
        ),
        "humidity": as_number(attributes.get("humidity")),
        "wind_ms": _convert(
            SpeedConverter,
            attributes.get("wind_speed"),
            attributes.get("wind_speed_unit"),
            UnitOfSpeed.METERS_PER_SECOND,
        ),
        "cloud_coverage": as_number(attributes.get("cloud_coverage")),
    }


def _is_known(state: State | None) -> bool:
    return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


def find_entity_problem(hass: HomeAssistant, entity_id: str) -> str | None:
    """Return why a weather entity cannot be used, as the name of a setup error."""
    if (state := hass.states.get(entity_id)) is None:
        return "entity_not_found"
    features = state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)
    if not features & WeatherEntityFeature.FORECAST_HOURLY:
        return "no_hourly_forecast"
    return None


class HaWeatherProvider:
    """Reads a ``weather.*`` entity and its hourly forecast."""

    def __init__(
        self, hass: HomeAssistant, entity_id: str, estimate_solar: SolarEstimate
    ) -> None:
        """Start without a forecast."""
        self._hass = hass
        self._entity_id = entity_id
        self._estimate_solar = estimate_solar
        self._forecast: tuple[ForecastHour, ...] = ()
        self._forecast_at: datetime | None = None

    async def async_get_snapshot(self) -> WeatherSnapshot | None:
        """Return the entity's current state and forecast."""
        state = self._hass.states.get(self._entity_id)
        if state is None or not _is_known(state):
            return None
        return WeatherSnapshot(
            observed_at=state.last_reported,
            condition=state.state,
            forecast=await self._async_get_forecast(state),
            **_current_values(state.attributes),
        )

    async def _async_get_forecast(self, state: State) -> tuple[ForecastHour, ...]:
        """Return the forecast. If that fails, the last one is used for up to 2 h."""
        now = dt_util.utcnow()
        try:
            async with asyncio.timeout(FORECAST_TIMEOUT_S):
                response = await self._hass.services.async_call(
                    "weather",
                    "get_forecasts",
                    {"entity_id": self._entity_id, "type": "hourly"},
                    blocking=True,
                    return_response=True,
                )
            entries = response[self._entity_id]["forecast"]  # type: ignore[index, call-overload]
            forecast = _parse_forecast(entries, state.attributes)
        except Exception as err:  # the entity belongs to another integration
            # Its error text could contain URLs or coordinates, so log only the type.
            _LOGGER.debug("No forecast from the weather entity: %s", type(err).__name__)
            forecast = ()
        if forecast:
            self._forecast, self._forecast_at = forecast, now
        elif self._forecast_at is None or now - self._forecast_at > MAX_AGE:
            self._forecast = ()
        return self._forecast

    async def async_get_history(
        self, start: datetime, end: datetime
    ) -> list[WeatherHour]:
        """Return hourly averages of the states kept by the recorder."""
        if "recorder" not in self._hass.config.components:
            return []
        # Loads the database library, so only import it when it is in use.
        from homeassistant.components.recorder import (  # noqa: PLC0415
            get_instance,
            history,
        )

        def read() -> dict[str, list[Any]]:
            return history.get_significant_states(
                self._hass,
                start,
                end,
                [self._entity_id],
                significant_changes_only=False,
            )

        found = await get_instance(self._hass).async_add_executor_job(read)
        return self._average_hours(found.get(self._entity_id, []), start, end)

    def _average_hours(
        self, states: Sequence[State], start: datetime, end: datetime
    ) -> list[WeatherHour]:
        hours = []
        for hour in hour_range(start, end):
            within = [s for s in states if hour <= s.last_updated < hour + HOUR]
            before = [s for s in states if hour - MAX_AGE <= s.last_updated < hour]
            used = [s for s in [*before[-1:], *within] if _is_known(s)]
            values = [(s.state, _current_values(s.attributes)) for s in used]

            def mean(name: str, values: list[Any] = values) -> float | None:
                known = [v[name] for _, v in values if v[name] is not None]
                return fmean(known) if known else None

            temperature, humidity = mean("temperature_c"), mean("humidity")
            if temperature is None or humidity is None:
                continue
            cloud = fmean(cloud_fraction(v["cloud_coverage"], c) for c, v in values)
            hours.append(
                WeatherHour(
                    start=hour,
                    covered_s=3600.0,
                    temperature_c=temperature,
                    humidity=max(0.0, min(100.0, humidity)),
                    wind_ms=max(0.0, mean("wind_ms") or 0.0),
                    cloud=cloud,
                    solar_w=self._estimate_solar(hour + HOUR / 2, cloud),
                    rain_mm=RAIN_WITHOUT_AMOUNT_MM_H
                    * fmean(c in RAIN_CONDITIONS for c, _ in values),
                )
            )
        return hours


def _parse_forecast(
    entries: Sequence[Mapping[str, Any]], attributes: Mapping[str, Any]
) -> tuple[ForecastHour, ...]:
    hours = []
    for entry in entries:
        if (start := dt_util.parse_datetime(str(entry.get("datetime")))) is None:
            continue
        hours.append(
            ForecastHour(
                start=dt_util.as_utc(start),
                condition=entry.get("condition"),
                precipitation_probability=as_number(
                    entry.get("precipitation_probability")
                ),
                precipitation_mm=_convert(
                    DistanceConverter,
                    entry.get("precipitation"),
                    attributes.get("precipitation_unit"),
                    UnitOfPrecipitationDepth.MILLIMETERS,
                ),
            )
        )
    return tuple(hours)
