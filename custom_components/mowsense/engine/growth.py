"""Growth, light and soil water, and what a mow does to them (sections 6 and 9)."""

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from statistics import fmean, median
from typing import Final

from ..models import TurfSettings, WeatherHour, Zone, ZoneState
from .turf import EXPOSURE_FACTORS

HOUR: Final = timedelta(hours=1)
LIGHT_HOURS: Final = 24
MJ_PER_HOUR_PER_WATT: Final = 0.0036
GAMMA_KPA: Final = 0.066
SOIL_CAPACITY_MM: Final = 25.0
UNKNOWN_CLOUD_FRACTION: Final = 0.5
FULL_MOW_RATIO: Final = 0.7
DURATION_SAMPLES: Final = 5

# Returns the sun elevation in degrees at a moment.
type SunElevation = Callable[[datetime], float]


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def hour_start(at: datetime) -> datetime:
    """Return the start of the UTC hour that contains a moment."""
    return at.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def hour_range(start: datetime, end: datetime) -> list[datetime]:
    """Return the start of every full UTC hour from ``start`` up to ``end``."""
    first, last = hour_start(start), hour_start(end)
    return [first + i * HOUR for i in range(int((last - first) / HOUR))]


# --- Formulas ---------------------------------------------------------------------


def temperature_factor(temperature_c: float, turf: TurfSettings) -> float:
    """Return ``f_temp``."""
    base, opt, top = turf.t_base, turf.t_opt, turf.t_max
    if temperature_c <= base or temperature_c >= top:
        return 0.0
    exponent = (opt - base) / (top - opt)
    return ((top - temperature_c) / (top - opt)) * (
        (temperature_c - base) / (opt - base)
    ) ** exponent


def light_factor(energy_mj: float, exposure_factor: float) -> float:
    """Return ``f_light`` for the solar energy of the past 24 hours."""
    return _clamp(energy_mj * exposure_factor / 12, 0.1, 1.0)


def estimate_solar_w(sun_elevation: float, cloud: float) -> float:
    """Estimate solar radiation ``Rs`` in W/m² from sun elevation and cloud."""
    clear_sky = max(0.0, 910 * math.sin(math.radians(sun_elevation)) - 30)
    return clear_sky * (1 - 0.75 * cloud**3.4)


def saturation_vapour_pressure(temperature_c: float) -> float:
    """Return the saturation vapour pressure in kPa (FAO-56, equation 11)."""
    return 0.6108 * math.exp(17.27 * temperature_c / (temperature_c + 237.3))


def evapotranspiration_mm(temperature_c: float, solar_w: float) -> float:
    """Return ``ET_hour``."""
    delta = (
        4098 * saturation_vapour_pressure(temperature_c) / (temperature_c + 237.3) ** 2
    )
    energy = solar_w * MJ_PER_HOUR_PER_WATT
    return 0.65 * (delta / (delta + GAMMA_KPA)) * (energy / 2.45)


def soil_water(soil_mm: float, rain_mm: float, et_mm: float) -> float:
    """Return the soil bucket ``S`` after rain and evapotranspiration."""
    return _clamp(soil_mm + rain_mm - et_mm, 0.0, SOIL_CAPACITY_MM)


def water_factor(soil_mm: float, *, irrigated: bool) -> float:
    """Return ``f_water``."""
    return 1.0 if irrigated else _clamp(soil_mm / 12.5, 0.2, 1.0)


# --- Hourly weather ---------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class Conditions:
    """Weather values that the growth and wetness models need."""

    temperature_c: float
    humidity: float
    wind_ms: float
    cloud: float
    solar_w: float
    et_mm: float | None = None  # mm per hour, when the source supplies its own


def record_conditions(
    hours: list[WeatherHour],
    start: datetime,
    end: datetime,
    conditions: Conditions,
    rain_mm: float,
) -> None:
    """Add a period to the hourly records, splitting it at hour boundaries.

    Values are averaged by time, and rain is spread evenly over the period.
    """
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    total = (end - start).total_seconds()
    by_start = {item.start: item for item in hours}
    while start < end:
        hour = hour_start(start)
        stop = min(end, hour + HOUR)
        seconds = (stop - start).total_seconds()
        rain = rain_mm * seconds / total
        if record := by_start.get(hour):
            _merge(record, conditions, seconds, rain)
        else:
            hours.append(
                WeatherHour(
                    start=hour,
                    covered_s=seconds,
                    temperature_c=conditions.temperature_c,
                    humidity=conditions.humidity,
                    wind_ms=conditions.wind_ms,
                    cloud=conditions.cloud,
                    solar_w=conditions.solar_w,
                    et_mm=conditions.et_mm,
                    rain_mm=rain,
                )
            )
        start = stop
    hours.sort(key=lambda item: item.start)


def _merge(
    record: WeatherHour, conditions: Conditions, seconds: float, rain_mm: float
) -> None:
    covered = record.covered_s + seconds
    share = seconds / covered

    def mean(old: float, new: float) -> float:
        return old + (new - old) * share

    record.temperature_c = mean(record.temperature_c, conditions.temperature_c)
    record.humidity = mean(record.humidity, conditions.humidity)
    record.wind_ms = mean(record.wind_ms, conditions.wind_ms)
    record.cloud = mean(record.cloud, conditions.cloud)
    record.solar_w = mean(record.solar_w, conditions.solar_w)
    if record.et_mm is None or conditions.et_mm is None:
        record.et_mm = conditions.et_mm
    else:
        record.et_mm = mean(record.et_mm, conditions.et_mm)
    record.rain_mm += rain_mm
    record.covered_s = min(3600.0, covered)


def average_hour(hours: Sequence[WeatherHour], start: datetime) -> WeatherHour | None:
    """Return an hour with the average weather of the latest 24 known hours."""
    known = sorted(hours, key=lambda item: item.start)[-LIGHT_HOURS:]
    if not known:
        return None
    et = [item.et_mm for item in known if item.et_mm is not None]
    return WeatherHour(
        start=start,
        covered_s=3600.0,
        temperature_c=fmean(item.temperature_c for item in known),
        humidity=fmean(item.humidity for item in known),
        wind_ms=fmean(item.wind_ms for item in known),
        cloud=fmean(item.cloud for item in known),
        solar_w=fmean(item.solar_w for item in known),
        et_mm=fmean(et) if len(et) == len(known) else None,
        rain_mm=fmean(item.rain_mm for item in known),
    )


def fill_gaps(
    hours: list[WeatherHour],
    missing: Iterable[datetime],
    history: Iterable[WeatherHour],
) -> None:
    """Add missing hours from history, or else from the average of the last 24 h."""
    from_history = {item.start: item for item in history}
    known = list(hours)
    for start in missing:
        if record := from_history.get(start) or average_hour(known, start):
            hours.append(record)
    hours.sort(key=lambda item: item.start)


def solar_energy_24h(
    hours: Mapping[datetime, WeatherHour], end: datetime, sun_elevation: SunElevation
) -> float:
    """Return ``H24``, the MJ/m² in the 24 hours before ``end``.

    Hours without a record, as on a new install, are estimated from the sun.
    """
    watts = 0.0
    for i in range(1, LIGHT_HOURS + 1):
        start = end - i * HOUR
        if record := hours.get(start):
            watts += record.solar_w
        else:
            elevation = sun_elevation(start + HOUR / 2)
            watts += estimate_solar_w(elevation, UNKNOWN_CLOUD_FRACTION)
    return watts * MJ_PER_HOUR_PER_WATT


def _hourly_growth_mm(
    zone: Zone, temperature_c: float, energy_mj: float, soil_mm: float
) -> float:
    """Return the growth in one hour."""
    return (
        zone.turf.peak_mm_per_day
        / 24
        * temperature_factor(temperature_c, zone.turf)
        * light_factor(energy_mj, EXPOSURE_FACTORS[zone.turf.exposure])
        * water_factor(soil_mm, irrigated=zone.turf.irrigated)
        * zone.growth_scale
    )


def recent_growth_per_day(
    zone: Zone,
    state: ZoneState,
    hours: Sequence[WeatherHour],
    now: datetime,
    sun_elevation: SunElevation,
) -> float:
    """Return the daily growth in mm if the weather of the past 24 hours goes on."""
    end = hour_start(now)
    recent = {item.start: item for item in hours if item.start >= end - 24 * HOUR}
    if not recent:
        return 0.0
    energy = solar_energy_24h(recent, end, sun_elevation)
    return 24 * fmean(
        _hourly_growth_mm(zone, item.temperature_c, energy, state.soil_water_mm)
        for item in recent.values()
    )


def advance_growth(
    zone: Zone,
    state: ZoneState,
    hours: Sequence[WeatherHour],
    now: datetime,
    sun_elevation: SunElevation,
) -> None:
    """Add every full hour since the last update to growth and soil water."""
    end = hour_start(now)
    if state.updated_at is None:  # a new zone starts growing now
        state.updated_at = end
        return
    by_start = {item.start: item for item in hours}
    for start in hour_range(state.updated_at, end):
        if (record := by_start.get(start)) is None:
            continue
        et = record.et_mm
        if et is None:
            et = evapotranspiration_mm(record.temperature_c, record.solar_w)
        state.soil_water_mm = soil_water(state.soil_water_mm, record.rain_mm, et)
        energy = solar_energy_24h(by_start, start + HOUR, sun_elevation)
        growth = _hourly_growth_mm(
            zone, record.temperature_c, energy, state.soil_water_mm
        )
        state.predicted_growth_mm += growth
        if state.simulated_growth_mm is not None:
            state.simulated_growth_mm += growth
    state.updated_at = max(end, state.updated_at)


# --- Mow credit -------------------------------------------------------------------


def typical_duration_min(entered: float, recent: Sequence[float]) -> float:
    """Return the median of recent full mows, or the entered value without any."""
    return median(recent) if recent else entered


def add_duration(recent: Sequence[float], duration_min: float) -> list[float]:
    """Return the samples with a new one added, keeping the last five."""
    return [*recent, duration_min][-DURATION_SAMPLES:]


def is_full_mow(mowed_min: float, typical_min: float) -> bool:
    """Return whether a run counts as a full mow."""
    return mowed_min / typical_min >= FULL_MOW_RATIO


def growth_after_mow(growth_mm: float, mowed_min: float, typical_min: float) -> float:
    """Return the growth left after a full or partial mow."""
    if is_full_mow(mowed_min, typical_min):
        return 0.0
    return growth_mm * (1 - mowed_min / typical_min)
