"""Water on the grass and frost.

Expected numbers were worked out from the formulas in docs/SPEC.md section 7, apart
from this code. Dew points were found by bisection on the vapour pressure curve.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.mowsense.engine import wetness
from custom_components.mowsense.engine.growth import HOUR, Conditions
from custom_components.mowsense.models import TemperatureReading

NOW = datetime(2026, 6, 1, 6, tzinfo=UTC)
COOL_NIGHT = Conditions(
    temperature_c=10, humidity=90, wind_ms=1, cloud=0.25, solar_w=0
)
CALM_FOG = Conditions(temperature_c=10, humidity=100, wind_ms=0, cloud=0, solar_w=0)
WARM_DAY = Conditions(temperature_c=20, humidity=50, wind_ms=2, cloud=0, solar_w=500)


def _step(water: float, conditions: Conditions, **changes: float | bool) -> float:
    values = {
        "hours": 1.0,
        "rain_mm": 0.0,
        "daylight": False,
        "exposure_factor": 1.0,
        "drying_scale": 1.0,
        **changes,
    }
    return wetness.step_water(water, conditions, **values)


@pytest.mark.parametrize(
    ("water", "score"), [(0, 0), (0.24, 40), (0.3, 50), (0.6, 100), (1.2, 100)]
)
def test_score(water: float, score: float) -> None:
    assert wetness.wetness_score(water) == pytest.approx(score)


def test_dew_point() -> None:
    assert wetness.dew_point(10, 90) == pytest.approx(8.437631, abs=1e-5)
    assert wetness.dew_point(20, 50) == pytest.approx(9.269629, abs=1e-5)
    assert wetness.dew_point(20, 100) == pytest.approx(20)
    assert wetness.dew_point(20, 0) < -30  # a faulty reading must not raise


def test_surface_temperature() -> None:
    assert wetness.surface_temperature(COOL_NIGHT, daylight=False) == 8.3125
    assert wetness.surface_temperature(COOL_NIGHT, daylight=True) == 10
    assert wetness.surface_temperature(CALM_FOG, daylight=False) == 7
    windy = Conditions(temperature_c=10, humidity=90, wind_ms=9, cloud=0, solar_w=0)
    assert wetness.surface_temperature(windy, daylight=False) == 10


def test_night_step() -> None:
    """0.2 mm + 0.00438 mm of dew - 0.02395 mm of drying."""
    assert _step(0.2, COOL_NIGHT) == pytest.approx(0.180434, abs=1e-6)


def test_day_step() -> None:
    """0.8 mm + 0.1 mm of rain - half an hour at 0.58871 mm/h."""
    result = _step(
        0.8,
        WARM_DAY,
        hours=0.5,
        rain_mm=0.1,
        daylight=True,
        exposure_factor=0.7,
        drying_scale=1.2,
    )
    assert result == pytest.approx(0.605644, abs=1e-6)


def test_dew_is_capped() -> None:
    """Saturated air on a calm clear night adds the maximum of 0.07 mm/h."""
    assert _step(0.1, CALM_FOG) == pytest.approx(0.17)
    assert _step(0.1, CALM_FOG, hours=3) == pytest.approx(0.31)
    assert _step(0.48, CALM_FOG) == pytest.approx(0.5)


@pytest.mark.parametrize("water", [0.5, 0.51, 0.9, 1.2])
def test_dew_leaves_a_wet_lawn_unchanged(water: float) -> None:
    """R11. Saturated air does not dry, so any change would come from dew."""
    assert wetness.dew_rate(CALM_FOG, daylight=False) > 0
    assert _step(water, CALM_FOG) == water


def test_rain_comes_before_dew() -> None:
    assert _step(0.4, CALM_FOG, rain_mm=0.3) == pytest.approx(0.7)
    assert _step(0.4, CALM_FOG, rain_mm=5) == 1.2


def test_water_never_goes_below_zero() -> None:
    assert _step(0.1, WARM_DAY, daylight=True) == 0


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        # From 22:00 to 04:00 local time at 0.07 mm/h of dew.
        (date(2026, 10, 2), 0.42),
        (date(2026, 10, 3), 0.35),  # clocks go forward: 5 h
        (date(2026, 4, 4), 0.49),  # clocks go back: 7 h
    ],
)
def test_dew_through_a_dst_night(day: date, expected: float) -> None:
    sydney = ZoneInfo("Australia/Sydney")
    now = datetime.combine(day, time(22), sydney).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time(4), sydney)
    end = end.astimezone(UTC)
    water = 0.0
    while now < end:
        step = min(timedelta(minutes=5), end - now)
        water = _step(water, CALM_FOG, hours=step / HOUR)
        now += step
    assert water == pytest.approx(expected)


def test_frost_is_remembered_for_three_hours() -> None:
    lows: list[TemperatureReading] = []
    for minutes, temperature in ((0, 5), (10, 2), (20, 3), (60, 8), (70, 6)):
        at = NOW + timedelta(minutes=minutes)
        wetness.record_temperature(lows, at, temperature)
        assert wetness.had_frost(lows, at, 2) is (minutes >= 10)

    frost_at = NOW + timedelta(minutes=10)
    assert wetness.had_frost(lows, frost_at + 3 * HOUR, 2)
    later = frost_at + 3 * HOUR + timedelta(seconds=1)
    assert not wetness.had_frost(lows, later, 2)
    assert wetness.had_frost(lows, later, 3)  # a raised limit sees the other low
    wetness.record_temperature(lows, later, 9)
    assert [low.temperature_c for low in lows] == [3, 6, 9]


def test_no_frost_just_above_the_limit() -> None:
    lows: list[TemperatureReading] = []
    wetness.record_temperature(lows, NOW, 2.1)
    assert not wetness.had_frost(lows, NOW, 2)
