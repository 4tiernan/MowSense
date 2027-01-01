"""Combines base weather with local sensors and fills in missing values (section 7)."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Final

from homeassistant.const import (
    PERCENTAGE,
    STATE_OFF,
    STATE_ON,
    UnitOfIrradiance,
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfVolumetricFlux,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.unit_conversion import (
    DistanceConverter,
    SpeedConverter,
    TemperatureConverter,
)

from ..engine.growth import UNKNOWN_CLOUD_FRACTION, Conditions
from ..models import RainfallKind, WeatherOverrides, WeatherSettings
from . import (
    HOUR,
    MAX_AGE,
    ForecastHour,
    SolarEstimate,
    WeatherSnapshot,
    as_number,
)

RAIN_LOOKAHEAD: Final = 3 * HOUR
RAIN_WITHOUT_AMOUNT_MM_H: Final = 1.0
# A total that falls below this share of the last reading was reset. A smaller drop is
# noise. Home Assistant uses the same rule for its own increasing totals.
RESET_RATIO: Final = 0.9
W_PER_BTU_H_FT2: Final = 3.15459

RAIN_CONDITIONS: Final = frozenset(
    {"rainy", "pouring", "lightning-rainy", "snowy", "snowy-rainy", "hail"}
)
CLOUD_FRACTIONS: Final[Mapping[str, float]] = {
    "sunny": 0.0,
    "clear-night": 0.0,
    "windy": 0.2,
    "partlycloudy": 0.4,
    "windy-variant": 0.6,
    "cloudy": 0.9,
    "lightning": 0.9,
    "fog": 1.0,
    **dict.fromkeys(RAIN_CONDITIONS, 1.0),
}


def cloud_fraction(coverage: float | None, condition: str | None) -> float:
    """Return ``n`` from cloud coverage in percent, or else from the condition."""
    if coverage is not None:
        return max(0.0, min(1.0, coverage / 100))
    return CLOUD_FRACTIONS.get(condition or "", UNKNOWN_CLOUD_FRACTION)


def _upcoming(
    forecast: Sequence[ForecastHour], now: datetime
) -> list[tuple[ForecastHour, float]]:
    """Return the forecast hours in the next 3 h and how much of each is in it."""
    end = now + RAIN_LOOKAHEAD
    found = []
    for hour in forecast:
        overlap = min(end, hour.start + HOUR) - max(now, hour.start)
        if (share := overlap / HOUR) > 0:
            found.append((hour, share))
    return found


def is_rain_expected(
    forecast: Sequence[ForecastHour],
    now: datetime,
    *,
    probability_limit: float,
    amount_limit_mm: float,
) -> bool:
    """Apply the forecast rule, using the best data that each hour has."""
    amounts = []
    for hour, share in _upcoming(forecast, now):
        probability, amount = hour.precipitation_probability, hour.precipitation_mm
        if probability is not None and probability >= probability_limit:
            return True
        if amount is not None:
            amounts.append(amount * share)
        elif probability is None and hour.condition in RAIN_CONDITIONS:
            return True
    return bool(amounts) and sum(amounts) >= amount_limit_mm


@dataclass(frozen=True, slots=True, kw_only=True)
class ResolvedWeather:
    """The weather that the checks and models use."""

    # Base weather is missing or too old, which blocks scheduled mowing.
    stale: bool
    # Input of the growth and wetness models, or None without fresh base weather.
    conditions: Conditions | None
    temperature_c: float | None  # may come from a local sensor alone
    raining: bool
    rain_sensor_on: bool
    rain_expected: bool
    rain_mm_per_h: float  # used when there is no rainfall sensor
    # Value name -> entity ID of local sensors that could not be used.
    fallbacks: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _SensorKind:
    """How to convert a local sensor to MowSense's own unit."""

    unit: str
    convert: Callable[[float, str], float]


def _with(converter: type, unit: str) -> _SensorKind:
    return _SensorKind(unit, lambda value, old: converter.convert(value, old, unit))


def _convert_solar(value: float, unit: str) -> float:
    factors = {
        UnitOfIrradiance.WATTS_PER_SQUARE_METER: 1.0,
        UnitOfIrradiance.BTUS_PER_HOUR_SQUARE_FOOT: W_PER_BTU_H_FT2,
    }
    return value * factors[unit]


def _convert_humidity(value: float, unit: str) -> float:
    return value * {PERCENTAGE: 1.0}[unit]


_SENSORS: Final[dict[str, _SensorKind]] = {
    "temperature": _with(TemperatureConverter, UnitOfTemperature.CELSIUS),
    "humidity": _SensorKind(PERCENTAGE, _convert_humidity),
    "wind": _with(SpeedConverter, UnitOfSpeed.METERS_PER_SECOND),
    "solar": _SensorKind(UnitOfIrradiance.WATTS_PER_SQUARE_METER, _convert_solar),
}
_RAIN_RATES: Final = frozenset(UnitOfVolumetricFlux)
# How long rain can stay in a 24-hour total. The extra hour is for sensors that
# remove old rain late.
_RAIN_MEMORY: Final = timedelta(hours=25)


class WeatherResolver:
    """Reads local override sensors and remembers the last rainfall total."""

    def __init__(self, hass: HomeAssistant, estimate_solar: SolarEstimate) -> None:
        """Start without a rainfall total or known rain."""
        self._hass = hass
        self._estimate_solar = estimate_solar
        # Entity ID, kind and mm of the last total.
        self._rain_total: tuple[str, RainfallKind, float] | None = None
        # When the rain in a 24-hour total was first seen, and mm.
        self._rain_seen: list[tuple[datetime, float]] = []

    def _read(self, name: str, entity_id: str) -> float | None:
        """Return a local sensor's value in metric units, or None if unusable."""
        if (state := self._hass.states.get(entity_id)) is None:
            return None
        if (value := as_number(state.state)) is None:
            return None
        kind = _SENSORS[name]
        unit = state.attributes.get("unit_of_measurement") or kind.unit
        try:
            return kind.convert(value, unit)
        except (KeyError, HomeAssistantError):  # not a unit for this kind of value
            return None

    def resolve(
        self, snapshot: WeatherSnapshot | None, settings: WeatherSettings, now: datetime
    ) -> ResolvedWeather:
        """Combine base weather and local sensors."""
        if snapshot is not None and now - snapshot.observed_at > MAX_AGE:
            snapshot = None
        base = snapshot or WeatherSnapshot(observed_at=now)
        overrides = settings.overrides
        fallbacks: dict[str, str] = {}

        def value(name: str, fallback: float | None) -> float | None:
            entity_id = getattr(overrides, name)
            if entity_id is None:
                return fallback
            if (local := self._read(name, entity_id)) is None:
                fallbacks[name] = entity_id
                return fallback
            return local

        temperature = value("temperature", base.temperature_c)
        humidity = value("humidity", base.humidity)
        wind = value("wind", base.wind_ms) or 0.0  # missing wind dries slowest
        cloud = cloud_fraction(base.cloud_coverage, base.condition)
        solar = value("solar", base.solar_w)
        if solar is None:
            solar = self._estimate_solar(now, cloud)
        if overrides.rainfall and self._read_rainfall(overrides.rainfall) is None:
            fallbacks["rainfall"] = overrides.rainfall

        rain_sensor = self._read_rain_state(overrides, fallbacks)
        source_rains = base.condition in RAIN_CONDITIONS

        # Base temperature and humidity are required even if local sensors work.
        complete = base.temperature_c is not None and base.humidity is not None
        conditions = None
        if complete and temperature is not None and humidity is not None:
            conditions = Conditions(
                temperature_c=temperature,
                humidity=max(0.0, min(100.0, humidity)),
                wind_ms=max(0.0, wind),
                cloud=cloud,
                solar_w=max(0.0, solar),
                et_mm=base.et_mm,
            )
        return ResolvedWeather(
            stale=not complete or not _upcoming(base.forecast, now),
            conditions=conditions,
            temperature_c=temperature,
            raining=rain_sensor is True or source_rains,
            rain_sensor_on=rain_sensor is True,
            rain_expected=is_rain_expected(
                base.forecast,
                now,
                probability_limit=settings.rain_probability_limit,
                amount_limit_mm=settings.rain_amount_limit_mm,
            ),
            rain_mm_per_h=_rain_without_sensor(
                base.forecast, now, source_rains if rain_sensor is None else rain_sensor
            ),
            fallbacks=fallbacks,
        )

    def _read_rain_state(
        self, overrides: WeatherOverrides, fallbacks: dict[str, str]
    ) -> bool | None:
        if (entity_id := overrides.rain_state) is None:
            return None
        state = self._hass.states.get(entity_id)
        if state is None or state.state not in (STATE_ON, STATE_OFF):
            fallbacks["rain_state"] = entity_id
            return None
        return state.state == STATE_ON

    def _read_rainfall(self, entity_id: str) -> tuple[float, bool] | None:
        """Return mm or mm/h and whether it is a rate, or None if unusable."""
        if (state := self._hass.states.get(entity_id)) is None:
            return None
        value = as_number(state.state)
        if value is None or value < 0:
            return None
        unit = state.attributes.get("unit_of_measurement")
        unit = unit or UnitOfPrecipitationDepth.MILLIMETERS
        try:
            if unit in _RAIN_RATES:
                rate = SpeedConverter.convert(
                    value, unit, UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR
                )
                return rate, True
            depth = DistanceConverter.convert(
                value, unit, UnitOfPrecipitationDepth.MILLIMETERS
            )
        except HomeAssistantError:
            return None
        return depth, False

    def take_rain(
        self,
        weather: ResolvedWeather,
        settings: WeatherSettings,
        hours: float,
        now: datetime,
    ) -> float:
        """Return the rain in mm since the last call, ``hours`` ago.

        A rainfall sensor in mm/h is read as a rate. One in mm is a total, of the
        kind that the settings name.
        """
        fallback = weather.rain_mm_per_h * hours
        entity_id = settings.overrides.rainfall
        reading = self._read_rainfall(entity_id) if entity_id else None
        if entity_id is None or reading is None:
            self._rain_total = None
            return fallback
        value, is_rate = reading
        if is_rate:
            self._rain_total = None
            return value * hours
        kind = settings.overrides.rainfall_kind
        last, self._rain_total = self._rain_total, (entity_id, kind, value)
        if last is None or last[:2] != (entity_id, kind):
            # The sensor was not followed during this period.
            self._rain_seen = [(now, value)]
            return fallback
        if kind is RainfallKind.LAST_24H:
            return self._new_rain_in_24h_total(last[2], value, now)
        if value >= last[2]:
            return value - last[2]
        return value if value < RESET_RATIO * last[2] else 0.0

    def _new_rain_in_24h_total(self, last: float, value: float, now: datetime) -> float:
        """Return the new rain in a total that also loses the rain of a day ago.

        A rise is new rain. In long rain the total can stay level or fall, because old
        rain leaves as new rain arrives. Then the new rain is what the total has above
        all rain that could still be in it.
        """
        self._rain_seen = [
            (at, mm) for at, mm in self._rain_seen if now - at < _RAIN_MEMORY
        ]
        known = sum(mm for _, mm in self._rain_seen)
        new = max(0.0, value - last, value - known)
        if new > 0:
            self._rain_seen.append((now, new))
        return new


def _rain_without_sensor(
    forecast: Sequence[ForecastHour], now: datetime, rain_condition: bool
) -> float:
    """Return mm/h from the current forecast hour, or else from the condition."""
    for hour in forecast:
        if hour.start <= now < hour.start + HOUR and hour.precipitation_mm is not None:
            return max(0.0, hour.precipitation_mm)
    return RAIN_WITHOUT_AMOUNT_MM_H if rain_condition else 0.0
