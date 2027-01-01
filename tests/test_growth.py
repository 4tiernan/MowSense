"""Growth, light and soil water.

Expected numbers were worked out from the formulas in docs/SPEC.md section 6, apart
from this code. ``delta`` is FAO-56 equation 13, whose rounded constant 4098 makes it
differ from the exact slope of the vapour pressure curve in the fifth digit.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.mowsense.engine import growth
from custom_components.mowsense.engine.growth import HOUR, Conditions
from custom_components.mowsense.engine.turf import (
    growth_target_mm,
    growth_target_too_high,
    turf_from_preset,
)
from custom_components.mowsense.models import (
    Exposure,
    TurfPreset,
    WeatherHour,
    Zone,
    ZoneState,
)

START = datetime(2026, 6, 1, tzinfo=UTC)
# 24 h of this radiation is exactly 12 MJ/m², which gives f_light = 1 in full sun.
FULL_LIGHT_W = 12 / (24 * 0.0036)


def _night(_at: datetime) -> float:
    return -30.0


def _hour(start: datetime, **values: float) -> WeatherHour:
    defaults = {
        "temperature_c": 20.0,
        "humidity": 50.0,
        "wind_ms": 2.0,
        "cloud": 0.5,
        "solar_w": FULL_LIGHT_W,
        "rain_mm": 0.0,
        "et_mm": 0.0,
    }
    return WeatherHour(start=start, covered_s=3600, **{**defaults, **values})


def _hours(end: datetime, count: int, **values: float) -> list[WeatherHour]:
    return [_hour(end - i * HOUR, **values) for i in range(count, 0, -1)]


def _zone(**values: object) -> Zone:
    return Zone(
        name="Front",
        mower_id="mower",
        created_at=START,
        turf=turf_from_preset(TurfPreset.KENTUCKY_BLUEGRASS),
        **values,
    )


@pytest.mark.parametrize(
    ("preset", "values", "target"),
    [
        (TurfPreset.KENTUCKY_BLUEGRASS, (4, 20, 33, 4.0, 65), 19.5),
        (TurfPreset.PERENNIAL_RYEGRASS, (4, 20, 33, 5.5, 55), 16.5),
        (TurfPreset.TALL_FESCUE, (5, 22, 35, 5.5, 75), 22.5),
        (TurfPreset.FINE_FESCUE, (4, 18, 31, 3.0, 65), 19.5),
        (TurfPreset.COOL_SEASON_MIX, (4, 20, 33, 4.5, 65), 19.5),
        (TurfPreset.BERMUDA, (12, 31, 42, 5.0, 30), 9.0),
        (TurfPreset.ZOYSIA, (12, 30, 41, 2.5, 40), 12.0),
        (TurfPreset.ST_AUGUSTINE, (12, 30, 40, 4.5, 60), 18.0),
        (TurfPreset.KIKUYU, (9, 27, 39, 7.0, 45), 13.5),
        (TurfPreset.CENTIPEDE, (13, 30, 40, 2.0, 45), 13.5),
    ],
)
def test_presets(preset: TurfPreset, values: tuple[float, ...], target: float) -> None:
    turf = turf_from_preset(preset).validated()
    assert (
        turf.t_base,
        turf.t_opt,
        turf.t_max,
        turf.peak_mm_per_day,
        turf.target_cut_height_mm,
    ) == values
    assert growth_target_mm(turf) == pytest.approx(target)


def test_growth_target_warning() -> None:
    turf = turf_from_preset(TurfPreset.ZOYSIA)  # 40 mm
    assert not growth_target_too_high(turf)
    turf.growth_target_mm = 20
    assert growth_target_mm(turf) == 20
    assert not growth_target_too_high(turf)
    turf.growth_target_mm = 20.1
    assert growth_target_too_high(turf)


@pytest.mark.parametrize(
    ("preset", "temperature", "expected"),
    [
        (TurfPreset.KENTUCKY_BLUEGRASS, -5, 0),
        (TurfPreset.KENTUCKY_BLUEGRASS, 4, 0),
        (TurfPreset.KENTUCKY_BLUEGRASS, 10, 0.529073),
        (TurfPreset.KENTUCKY_BLUEGRASS, 20, 1),
        (TurfPreset.KENTUCKY_BLUEGRASS, 26, 0.796844),
        (TurfPreset.KENTUCKY_BLUEGRASS, 33, 0),
        (TurfPreset.KENTUCKY_BLUEGRASS, 45, 0),
        (TurfPreset.BERMUDA, 20, 0.448907),
    ],
)
def test_temperature_factor(
    preset: TurfPreset, temperature: float, expected: float
) -> None:
    factor = growth.temperature_factor(temperature, turf_from_preset(preset))
    assert factor == pytest.approx(expected, abs=1e-6)


@pytest.mark.parametrize(
    ("energy", "exposure", "expected"),
    [(12, 1.0, 1.0), (30, 1.0, 1.0), (6, 1.0, 0.5), (12, 0.4, 0.4), (1, 1.0, 0.1)],
)
def test_light_factor(energy: float, exposure: float, expected: float) -> None:
    assert growth.light_factor(energy, exposure) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("elevation", "cloud", "expected"),
    [(30, 0, 425), (30, 1, 106.25), (30, 0.5, 394.80408), (1, 0, 0), (-10, 0, 0)],
)
def test_solar_estimate(elevation: float, cloud: float, expected: float) -> None:
    assert growth.estimate_solar_w(elevation, cloud) == pytest.approx(expected)


def test_soil_and_water() -> None:
    assert growth.evapotranspiration_mm(20, 425) == pytest.approx(0.278792, abs=1e-6)
    assert growth.evapotranspiration_mm(10, 100) == pytest.approx(0.053, abs=1e-6)
    assert growth.evapotranspiration_mm(20, 0) == 0
    assert growth.soil_water(12.5, 2, 0.5) == 14
    assert growth.soil_water(24, 5, 0) == 25
    assert growth.soil_water(0.1, 0, 0.5) == 0
    assert growth.water_factor(6.25, irrigated=False) == 0.5
    assert growth.water_factor(0, irrigated=False) == 0.2
    assert growth.water_factor(20, irrigated=False) == 1
    assert growth.water_factor(0, irrigated=True) == 1


def test_growth_of_one_hour() -> None:
    """A case in which every factor matters, with calculated evapotranspiration."""
    zone = _zone(growth_scale=1.5)
    zone.turf.exposure = Exposure.PART_SHADE
    state = ZoneState(updated_at=START, soil_water_mm=5)
    end = START + HOUR
    hours = _hours(end, 24, temperature_c=10.0, solar_w=100.0)
    hours[-1].rain_mm = 1.0
    hours[-1].et_mm = None
    growth.advance_growth(zone, state, hours, end, _night)

    assert state.soil_water_mm == pytest.approx(5.947, abs=1e-6)
    assert state.predicted_growth_mm == pytest.approx(0.0317157, abs=1e-6)
    assert state.updated_at == end


def test_recent_growth_per_day() -> None:
    """In perfect conditions it is the peak growth. It changes nothing."""
    zone, state = _zone(), ZoneState(soil_water_mm=20)
    hours = _hours(START, 30)
    rate = growth.recent_growth_per_day(zone, state, hours, START, _night)
    assert rate == pytest.approx(4.0)
    zone.growth_scale = 0.5
    rate = growth.recent_growth_per_day(zone, state, hours, START, _night)
    assert rate == pytest.approx(2.0)
    assert state.predicted_growth_mm == 0
    later = START + 48 * HOUR
    assert growth.recent_growth_per_day(zone, state, hours, later, _night) == 0


def test_source_evapotranspiration_replaces_the_formula() -> None:
    state = ZoneState(updated_at=START, soil_water_mm=10)
    end = START + HOUR
    growth.advance_growth(_zone(), state, _hours(end, 24, et_mm=0.75), end, _night)
    assert state.soil_water_mm == pytest.approx(9.25)


@pytest.mark.parametrize(
    ("day", "expected_hours", "expected_growth"),
    [
        (date(2026, 10, 3), 24, 4.0),
        (date(2026, 10, 4), 23, 3.833333),  # clocks go forward
        (date(2026, 4, 5), 25, 4.166667),  # clocks go back
    ],
)
def test_growth_over_a_local_day(
    day: date, expected_hours: int, expected_growth: float
) -> None:
    """In perfect conditions growth is 4 mm in 24 h, so DST days get 23 or 25 h."""
    sydney = ZoneInfo("Australia/Sydney")
    start = datetime.combine(day, time(), sydney)
    end = datetime.combine(day + timedelta(days=1), time(), sydney)
    assert len(growth.hour_range(start, end)) == expected_hours

    state = ZoneState(updated_at=start)
    hours = _hours(end.astimezone(UTC), 60)
    growth.advance_growth(_zone(), state, hours, end, _night)
    assert state.predicted_growth_mm == pytest.approx(expected_growth, abs=1e-6)


def test_only_full_hours_count_once() -> None:
    hours = _hours(START + 3 * HOUR, 30)
    state = ZoneState()
    growth.advance_growth(_zone(), state, hours, START + HOUR / 2, _night)
    assert (state.updated_at, state.predicted_growth_mm) == (START, 0)
    for minutes in (40, 59, 60, 61, 119):
        now = START + timedelta(minutes=minutes)
        growth.advance_growth(_zone(), state, hours, now, _night)
    assert state.predicted_growth_mm == pytest.approx(4 / 24)
    assert state.updated_at == START + HOUR


def test_unknown_light_is_estimated_from_the_sun() -> None:
    hours = {START - HOUR: _hour(START - HOUR, solar_w=100)}
    energy = growth.solar_energy_24h(hours, START, lambda at: 30.0)
    # One known hour, and 23 hours at 30° with unknown cloud (n = 0.5).
    assert energy == pytest.approx((100 + 23 * 394.80408) * 0.0036)


def test_hourly_records_are_time_weighted() -> None:
    hours: list[WeatherHour] = []
    first = Conditions(temperature_c=10, humidity=40, wind_ms=1, cloud=0, solar_w=100)
    second = Conditions(temperature_c=20, humidity=80, wind_ms=3, cloud=1, solar_w=400)
    growth.record_conditions(hours, START, START + HOUR / 4, first, 0.5)
    # 90 minutes: 45 in the first hour and 45 in the second.
    growth.record_conditions(hours, START + HOUR / 4, START + 1.75 * HOUR, second, 3)

    assert [item.start for item in hours] == [START, START + HOUR]
    record = hours[0]
    assert record.covered_s == 3600
    assert record.temperature_c == pytest.approx(17.5)
    assert record.humidity == pytest.approx(70)
    assert record.wind_ms == pytest.approx(2.5)
    assert record.cloud == pytest.approx(0.75)
    assert record.solar_w == pytest.approx(325)
    assert record.rain_mm == pytest.approx(2)
    assert hours[1].covered_s == 2700
    assert hours[1].rain_mm == pytest.approx(1.5)


def test_gaps_use_history_then_the_average_of_the_last_24_hours() -> None:
    # The first six hours are too old to count.
    hours = [_hour(START - i * HOUR, temperature_c=50.0) for i in range(30, 24, -1)]
    hours += _hours(START, 12, temperature_c=10.0, rain_mm=0.0)
    hours += [
        _hour(START - i * HOUR, temperature_c=20.0, rain_mm=2.0)
        for i in range(24, 12, -1)
    ]
    missing = [START, START + HOUR, START + 2 * HOUR]
    growth.fill_gaps(hours, missing, [_hour(START + HOUR, temperature_c=3.0)])

    filled = {item.start: item for item in hours if item.start >= START}
    assert list(filled) == missing
    assert filled[START].temperature_c == pytest.approx(15)
    assert filled[START].rain_mm == pytest.approx(1)
    assert filled[START + HOUR].temperature_c == 3
    assert filled[START + 2 * HOUR].temperature_c == pytest.approx(15)


def test_gap_without_any_known_weather_stays_empty() -> None:
    hours: list[WeatherHour] = []
    growth.fill_gaps(hours, [START], [])
    assert hours == []


@pytest.mark.parametrize(
    ("mowed", "typical", "expected"),
    [(60, 60, 0), (42, 60, 0), (63, 90, 0), (41.9, 60, 3.01667), (15, 60, 7.5)],
)
def test_mow_credit(mowed: float, typical: float, expected: float) -> None:
    """70% of the typical duration is a full mow; less is credited in part."""
    left = growth.growth_after_mow(10, mowed, typical)
    assert left == pytest.approx(expected, abs=1e-4)


def test_typical_duration() -> None:
    assert growth.typical_duration_min(60, []) == 60
    assert growth.typical_duration_min(60, [30]) == 30
    assert growth.typical_duration_min(60, [30, 40]) == 35
    assert growth.typical_duration_min(60, [90, 30, 31]) == 31
    assert growth.add_duration([1, 2, 3, 4, 5], 6) == [2, 3, 4, 5, 6]
