"""Weather sources, local sensors and the documented fallbacks."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.mowsense.models import WeatherOverrides, WeatherSettings
from custom_components.mowsense.weather import HOUR, ForecastHour, WeatherSnapshot
from custom_components.mowsense.weather.ha_entities import HaWeatherProvider
from custom_components.mowsense.weather.open_meteo import URL, OpenMeteoProvider
from custom_components.mowsense.weather.resolver import (
    WeatherResolver,
    cloud_fraction,
    is_rain_expected,
)

NOW = datetime(2026, 6, 1, 10, tzinfo=UTC)
ESTIMATE = 321.0
FORECAST = (ForecastHour(start=NOW, condition="sunny", precipitation_mm=0.0),)


def _estimate(_at: datetime, _cloud: float) -> float:
    return ESTIMATE


def _snapshot(**values: Any) -> WeatherSnapshot:
    defaults = {
        "observed_at": NOW,
        "temperature_c": 18.0,
        "humidity": 60.0,
        "wind_ms": 3.0,
        "condition": "cloudy",
        "forecast": FORECAST,
    }
    return WeatherSnapshot(**{**defaults, **values})


def _settings(**overrides: str) -> WeatherSettings:
    return WeatherSettings(
        source="ha_entity",
        entity_id="weather.home",
        overrides=WeatherOverrides(**overrides),
    ).validated()


@pytest.fixture
def resolver(hass: HomeAssistant) -> WeatherResolver:
    """Return a resolver with a fixed solar estimate."""
    return WeatherResolver(hass, _estimate)


# --- R14: forecasts and cloud cover ---


def _expected(*hours: dict[str, Any], now: datetime = NOW) -> bool:
    forecast = [
        ForecastHour(start=NOW + i * HOUR, **values) for i, values in enumerate(hours)
    ]
    return is_rain_expected(forecast, now, probability_limit=60, amount_limit_mm=1)


def _values(
    probability: float | None, amount: float | None, condition: str = "sunny"
) -> dict[str, Any]:
    return {
        "precipitation_probability": probability,
        "precipitation_mm": amount,
        "condition": condition,
    }


@pytest.mark.parametrize(
    ("hours", "expected"),
    [
        # Both values: either threshold blocks, and the condition is not used.
        ([_values(59, 0.9, "rainy")], False),
        ([_values(60, 0)], True),
        ([_values(0, 1)], True),
        # The probability is the highest and the amount is the total.
        ([_values(30, 0), _values(40, 0)], False),
        ([_values(0, 0), _values(65, 0)], True),
        ([_values(0, 0.25), _values(0, 0.5), _values(0, 0.25)], True),
        ([_values(0, 0.25), _values(0, 0.25), _values(0, 0.25)], False),
        # Only one value: that threshold decides.
        ([_values(60, None)], True),
        ([_values(59, None, "rainy")], False),
        ([_values(None, 1)], True),
        ([_values(None, 0.9, "rainy")], False),
        # Neither: the condition decides.
        ([_values(None, None, "sunny")], False),
        ([_values(None, None, "rainy")], True),
        ([_values(None, None, "pouring")], True),
        ([_values(None, None, "lightning-rainy")], True),
        ([_values(None, None, "snowy")], True),
        ([_values(None, None, "snowy-rainy")], True),
        ([_values(None, None, "hail")], True),
        ([_values(None, None, "lightning")], False),
        # Each hour uses its own best data.
        ([_values(0, 0), _values(None, None, "rainy")], True),
        # The fourth hour is too far ahead.
        ([_values(0, 0)] * 3 + [_values(100, 9)], False),
    ],
)
def test_forecast_rain(hours: list[dict[str, Any]], expected: bool) -> None:
    assert _expected(*hours) is expected


def test_forecast_window_moves_with_time() -> None:
    hours = [_values(0, 0)] * 3 + [_values(100, 0)]
    assert not _expected(*hours)
    assert _expected(*hours, now=NOW + timedelta(minutes=1))
    # Hours that have ended no longer count, and partly used ones count in part.
    assert not _expected(_values(100, 9), _values(0, 0), now=NOW + HOUR)
    assert _expected(_values(0, 1.5), now=NOW + timedelta(minutes=20))
    assert not _expected(_values(0, 1.5), now=NOW + timedelta(minutes=21))


@pytest.mark.parametrize(
    ("coverage", "condition", "expected"),
    [
        (25, "rainy", 0.25),
        (0, "rainy", 0.0),
        (None, "sunny", 0.0),
        (None, "clear-night", 0.0),
        (None, "windy", 0.2),
        (None, "partlycloudy", 0.4),
        (None, "windy-variant", 0.6),
        (None, "cloudy", 0.9),
        (None, "lightning", 0.9),
        (None, "fog", 1.0),
        (None, "rainy", 1.0),
        (None, "pouring", 1.0),
        (None, "lightning-rainy", 1.0),
        (None, "snowy", 1.0),
        (None, "snowy-rainy", 1.0),
        (None, "hail", 1.0),
        (None, "exceptional", 0.5),
        (None, "something_new", 0.5),
        (None, None, 0.5),
    ],
)
def test_cloud_fraction(
    coverage: float | None, condition: str | None, expected: float
) -> None:
    assert cloud_fraction(coverage, condition) == expected


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"forecast": (ForecastHour(start=NOW, precipitation_mm=0.3),)}, 0.3),
        ({"condition": "rainy"}, 0.0),  # the forecast says 0 mm for this hour
        ({"condition": "rainy", "forecast": (ForecastHour(start=NOW),)}, 1.0),
        ({"condition": "rainy", "forecast": ()}, 1.0),
        ({"condition": "cloudy", "forecast": ()}, 0.0),
    ],
)
def test_rainfall_without_a_sensor(
    resolver: WeatherResolver, values: dict[str, Any], expected: float
) -> None:
    weather = resolver.resolve(_snapshot(**values), _settings(), NOW)
    assert weather.rain_mm_per_h == expected
    assert resolver.take_rain(weather, _settings(), 0.5, NOW) == expected / 2


# --- R13: local sensors and stale weather ---


async def test_local_sensors_replace_base_values(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    for entity_id, state, unit in (
        ("sensor.temperature", "68", "°F"),
        ("sensor.humidity", "45", "%"),
        ("sensor.wind", "18", "km/h"),
        ("sensor.solar", "500", "W/m²"),
    ):
        hass.states.async_set(entity_id, state, {"unit_of_measurement": unit})
    hass.states.async_set("binary_sensor.rain", "off")
    settings = _settings(
        temperature="sensor.temperature",
        humidity="sensor.humidity",
        wind="sensor.wind",
        solar="sensor.solar",
        rain_state="binary_sensor.rain",
    )
    weather = resolver.resolve(_snapshot(), settings, NOW)
    assert weather.conditions is not None
    assert weather.conditions.temperature_c == pytest.approx(20)
    assert weather.conditions.humidity == 45
    assert weather.conditions.wind_ms == pytest.approx(5)
    assert weather.conditions.solar_w == 500
    assert weather.fallbacks == {}
    assert not weather.stale
    assert not weather.raining


@pytest.mark.parametrize(
    ("state", "attributes"),
    [
        (None, {}),
        ("unavailable", {}),
        ("unknown", {}),
        ("wet", {}),
        ("nan", {}),
        ("5", {"unit_of_measurement": "bananas"}),
    ],
)
async def test_unavailable_sensors_fall_back_to_base_weather(
    hass: HomeAssistant,
    resolver: WeatherResolver,
    state: str | None,
    attributes: dict[str, str],
) -> None:
    sensors = {
        name: f"sensor.{name}"
        for name in ("temperature", "humidity", "wind", "solar", "rainfall")
    }
    if state is not None:
        for entity_id in sensors.values():
            hass.states.async_set(entity_id, state, attributes)
    sensors["rain_state"] = "binary_sensor.rain"
    weather = resolver.resolve(_snapshot(), _settings(**sensors), NOW)

    assert weather.conditions is not None
    assert weather.conditions.temperature_c == 18
    assert weather.conditions.humidity == 60
    assert weather.conditions.wind_ms == 3
    assert weather.conditions.solar_w == ESTIMATE
    assert weather.fallbacks == sensors
    assert not weather.stale


async def test_stale_base_weather_blocks_despite_local_sensors(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    hass.states.async_set("sensor.temperature", "20")
    hass.states.async_set("sensor.humidity", "50")
    settings = _settings(temperature="sensor.temperature", humidity="sensor.humidity")
    for snapshot, stale in (
        (_snapshot(observed_at=NOW - timedelta(hours=2)), False),
        (_snapshot(observed_at=NOW - timedelta(hours=2, seconds=1)), True),
        (_snapshot(temperature_c=None), True),
        (_snapshot(humidity=None), True),
        (_snapshot(forecast=()), True),
        (None, True),
    ):
        weather = resolver.resolve(snapshot, settings, NOW)
        assert weather.stale is stale
        assert weather.temperature_c == 20


def test_missing_wind_counts_as_calm(resolver: WeatherResolver) -> None:
    weather = resolver.resolve(_snapshot(wind_ms=None), _settings(), NOW)
    assert weather.conditions is not None
    assert weather.conditions.wind_ms == 0
    assert not weather.stale


def test_source_solar_is_used_before_the_estimate(resolver: WeatherResolver) -> None:
    weather = resolver.resolve(_snapshot(solar_w=77.0), _settings(), NOW)
    assert weather.conditions is not None
    assert weather.conditions.solar_w == 77


@pytest.mark.parametrize(
    ("sensor", "condition", "raining"),
    [
        ("on", "sunny", True),
        ("off", "sunny", False),
        ("off", "rainy", True),
        ("unavailable", "sunny", False),
        ("unavailable", "rainy", True),
    ],
)
async def test_current_rain(
    hass: HomeAssistant,
    resolver: WeatherResolver,
    sensor: str,
    condition: str,
    raining: bool,
) -> None:
    hass.states.async_set("binary_sensor.rain", sensor)
    settings = _settings(rain_state="binary_sensor.rain")
    weather = resolver.resolve(_snapshot(condition=condition), settings, NOW)
    assert weather.raining is raining
    assert weather.rain_sensor_on is (sensor == "on")


async def test_growing_rainfall_total(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    settings = _settings(rainfall="sensor.rain", rainfall_kind="growing_total")
    snapshot = _snapshot(forecast=(ForecastHour(start=NOW, precipitation_mm=6.0),))

    def take(state: str, unit: str = "mm") -> float:
        hass.states.async_set("sensor.rain", state, {"unit_of_measurement": unit})
        weather = resolver.resolve(snapshot, settings, NOW)
        return resolver.take_rain(weather, settings, 0.5, NOW)

    assert take("10") == 3  # the first total has nothing to compare with
    assert take("10") == 0
    assert take("10.5") == pytest.approx(0.5)
    assert take("10.4") == 0  # noise
    assert take("0.2") == pytest.approx(0.2)  # reset
    assert take("1", "in") == pytest.approx(25.2)
    assert take("unavailable") == 3
    assert take("50") == 3  # the forecast already covered the time without a sensor
    assert take("51") == 1


def _follow_24h_total(
    hass: HomeAssistant, resolver: WeatherResolver, totals: list[float | str]
) -> list[float]:
    """Return the new rain for a 24-hour total that is read every hour."""
    settings = _settings(rainfall="sensor.rain")
    result = []
    for i, total in enumerate(totals):
        now = NOW + i * HOUR
        hass.states.async_set("sensor.rain", str(total), {"unit_of_measurement": "mm"})
        snapshot = _snapshot(
            observed_at=now, forecast=(ForecastHour(start=now, precipitation_mm=7.0),)
        )
        weather = resolver.resolve(snapshot, settings, now)
        result.append(resolver.take_rain(weather, settings, 1, now))
    return result


@pytest.mark.parametrize("lag", [0, 1])
async def test_old_rain_leaving_a_24h_total_is_not_new_rain(
    hass: HomeAssistant, resolver: WeatherResolver, lag: int
) -> None:
    """A shower leaves the total a day later, at once or in steps."""
    day = 24 + lag
    totals = [0.0, 4.0, 10.0] + [10.0] * (day - 2) + [6.0] + [0.0] * 30
    rain = _follow_24h_total(hass, resolver, totals)
    assert rain[1:3] == [4, 6]
    assert sum(rain[3:]) == 0


async def test_rain_before_the_24h_total_was_followed(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    """The first total is old rain of unknown age, also after an outage."""
    rain = _follow_24h_total(
        hass, resolver, [10.0] * 10 + ["unavailable"] + [12.0] * 23 + [0.0] * 30
    )
    assert rain[0] == rain[10] == rain[11] == 7  # from the forecast
    assert sum(rain) == 21


async def test_long_rain_in_a_24h_total(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    """Steady rain keeps the total level after a day, but it still counts."""
    totals = [float(min(i, 24)) for i in range(73)]
    rain = _follow_24h_total(hass, resolver, totals)
    assert sum(rain[1:25]) == 24
    assert 44 <= sum(rain[25:]) <= 48


async def test_daily_total_in_24h_mode(
    hass: HomeAssistant, resolver: WeatherResolver
) -> None:
    """Rain today starts again at midnight, and only later rises are new."""
    rain = _follow_24h_total(hass, resolver, [0.0, 8.0, 8.0, 0.0, 3.0, 3.0, 9.0])
    assert rain[1:] == [8, 0, 0, 3, 0, 6]


async def test_rainfall_rate(hass: HomeAssistant, resolver: WeatherResolver) -> None:
    settings = _settings(rainfall="sensor.rain")
    for unit, expected in (("mm/h", 2), ("in/h", 50.8)):
        hass.states.async_set("sensor.rain", "4", {"unit_of_measurement": unit})
        weather = resolver.resolve(_snapshot(), settings, NOW)
        rain = resolver.take_rain(weather, settings, 0.5, NOW)
        assert rain == pytest.approx(expected)


# --- Weather entity ---


WEATHER_ATTRIBUTES = {
    "temperature": 50,
    "temperature_unit": "°F",
    "humidity": 80,
    "wind_speed": 36,
    "wind_speed_unit": "km/h",
    "precipitation_unit": "in",
}


@pytest.fixture
def forecast_service(hass: HomeAssistant) -> dict[str, Any]:
    """Register weather.get_forecasts; change the returned dict to control it."""
    control: dict[str, Any] = {"forecast": [], "error": None, "calls": []}

    async def handle(call: ServiceCall) -> dict[str, Any]:
        control["calls"].append(dict(call.data))
        if control["error"]:
            raise control["error"]
        return {"weather.home": {"forecast": control["forecast"]}}

    hass.services.async_register(
        "weather", "get_forecasts", handle, supports_response=SupportsResponse.ONLY
    )
    return control


async def test_weather_entity(
    hass: HomeAssistant, freezer: Any, forecast_service: dict[str, Any]
) -> None:
    freezer.move_to(NOW)
    hass.states.async_set("weather.home", "rainy", WEATHER_ATTRIBUTES)
    forecast_service["forecast"] = [
        {
            "datetime": "2026-06-01T20:00:00+10:00",
            "condition": "rainy",
            "precipitation": 0.1,
        },
        {"datetime": "2026-06-01T11:00:00+00:00", "precipitation_probability": 70},
    ]
    provider = HaWeatherProvider(hass, "weather.home", _estimate)
    snapshot = await provider.async_get_snapshot()

    assert snapshot is not None
    assert snapshot.observed_at == NOW
    assert snapshot.temperature_c == pytest.approx(10)
    assert snapshot.humidity == 80
    assert snapshot.wind_ms == pytest.approx(10)
    assert snapshot.cloud_coverage is None
    assert snapshot.solar_w is None
    first, second = snapshot.forecast
    assert first.start == NOW
    assert first.precipitation_mm == pytest.approx(2.54)
    assert first.precipitation_probability is None
    assert second.start == NOW + HOUR
    assert second.precipitation_mm is None
    assert second.precipitation_probability == 70
    assert forecast_service["calls"] == [
        {"entity_id": "weather.home", "type": "hourly"}
    ]


async def test_forecast_is_kept_for_two_hours(
    hass: HomeAssistant, freezer: Any, forecast_service: dict[str, Any]
) -> None:
    freezer.move_to(NOW)
    hass.states.async_set("weather.home", "sunny", WEATHER_ATTRIBUTES)
    provider = HaWeatherProvider(hass, "weather.home", _estimate)
    forecast_service["forecast"] = [{"datetime": NOW.isoformat(), "precipitation": 0}]
    snapshot = await provider.async_get_snapshot()
    assert snapshot is not None
    assert len(snapshot.forecast) == 1

    forecast_service["error"] = HomeAssistantError("down")
    freezer.move_to(NOW + 2 * HOUR)
    snapshot = await provider.async_get_snapshot()
    assert snapshot is not None
    assert len(snapshot.forecast) == 1

    freezer.move_to(NOW + 2 * HOUR + timedelta(seconds=1))
    snapshot = await provider.async_get_snapshot()
    assert snapshot is not None
    assert snapshot.forecast == ()


@pytest.mark.parametrize("state", [None, "unavailable", "unknown"])
async def test_weather_entity_without_data(
    hass: HomeAssistant, state: str | None
) -> None:
    if state:
        hass.states.async_set("weather.home", state)
    provider = HaWeatherProvider(hass, "weather.home", _estimate)
    assert await provider.async_get_snapshot() is None
    assert await provider.async_get_history(NOW - HOUR, NOW) == []  # no recorder


# --- Open-Meteo ---


def _hourly(count: int, **values: list[float | None]) -> dict[str, Any]:
    start = int(NOW.timestamp())
    defaults = {
        "temperature_2m": 15,
        "relative_humidity_2m": 70,
        "wind_speed_10m": 2,
        "cloud_cover": 40,
        "weather_code": 3,
        "shortwave_radiation": 200,
        "precipitation": 0,
        "precipitation_probability": 5,
        "et0_fao_evapotranspiration": 0.1,
    }
    return {
        "time": [start + i * 3600 for i in range(count)],
        **{name: [value] * count for name, value in defaults.items()},
        **values,
    }


def _answer(**hourly: list[float | None]) -> dict[str, Any]:
    return {
        "current": {
            "time": int(NOW.timestamp()),
            "temperature_2m": 16.5,
            "relative_humidity_2m": 65,
            "wind_speed_10m": 4.2,
            "cloud_cover": 30,
            "weather_code": 61,
            "shortwave_radiation": 410.0,
        },
        "hourly": _hourly(6, **hourly),
    }


async def test_open_meteo(
    hass: HomeAssistant, freezer: Any, aioclient_mock: AiohttpClientMocker
) -> None:
    freezer.move_to(NOW)
    hass.config.latitude, hass.config.longitude = 12.34567, -45.67891
    # Sums at 11:00 belong to the hour from 10:00 to 11:00.
    aioclient_mock.get(
        URL,
        json=_answer(
            precipitation=[9, 0.4, 0, 0, 0, 0],
            precipitation_probability=[99, 80, 0, 0, 0, 0],
            et0_fao_evapotranspiration=[9, 0.3, 0, 0, 0, 0],
        ),
    )
    provider = OpenMeteoProvider(hass)
    snapshot = await provider.async_get_snapshot()

    assert snapshot is not None
    assert snapshot.observed_at == NOW
    assert snapshot.temperature_c == 16.5
    assert snapshot.wind_ms == 4.2
    assert snapshot.condition == "rainy"
    assert snapshot.solar_w == 410
    assert snapshot.et_mm == 0.3
    assert snapshot.forecast[0] == ForecastHour(
        start=NOW,
        condition="cloudy",
        precipitation_probability=80,
        precipitation_mm=0.4,
    )
    query = aioclient_mock.mock_calls[0][1].query
    assert (query["latitude"], query["longitude"]) == ("12.35", "-45.68")

    freezer.move_to(NOW + timedelta(minutes=14))
    assert await provider.async_get_snapshot() is snapshot
    assert aioclient_mock.call_count == 1
    freezer.move_to(NOW + timedelta(minutes=15))
    await provider.async_get_snapshot()
    assert aioclient_mock.call_count == 2


@pytest.mark.parametrize(
    "answer", [{"status": 500}, {"json": {"error": True}}, {"exc": TimeoutError()}]
)
async def test_open_meteo_failure(
    hass: HomeAssistant,
    freezer: Any,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
    answer: dict[str, Any],
) -> None:
    """The last answer is kept, with its own time, and nothing private is logged."""
    caplog.set_level(logging.DEBUG, logger="custom_components.mowsense")
    hass.config.latitude, hass.config.longitude = 12.34567, -45.67891
    freezer.move_to(NOW)
    aioclient_mock.get(URL, json=_answer())
    provider = OpenMeteoProvider(hass)
    snapshot = await provider.async_get_snapshot()

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **answer)
    freezer.move_to(NOW + timedelta(minutes=15))
    assert await provider.async_get_snapshot() is snapshot
    await provider.async_get_snapshot()
    assert aioclient_mock.call_count == 1  # waits before trying again
    freezer.move_to(NOW + timedelta(minutes=20))
    await provider.async_get_snapshot()
    assert aioclient_mock.call_count == 2

    ours = [r.getMessage() for r in caplog.records if "mowsense" in r.name]
    assert ours
    assert not [text for text in ours if "12.3" in text or "45.6" in text]
    assert not [text for text in ours if "http" in text]


async def test_open_meteo_history(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    hourly = _hourly(
        4,
        temperature_2m=[11, None, 13, 14],
        weather_code=[3, 3, 61, 3],
        cloud_cover=[40, 40, None, 40],
        precipitation=[9, 1.5, 0, None],
        shortwave_radiation=[900, 100, 200, 300],
    )
    aioclient_mock.get(URL, json={"hourly": hourly})
    hours = await OpenMeteoProvider(hass).async_get_history(NOW, NOW + 3 * HOUR)

    assert [hour.start for hour in hours] == [NOW, NOW + 2 * HOUR]  # 11:00 has a gap
    first, last = hours
    assert (first.temperature_c, first.rain_mm, first.solar_w) == (11, 1.5, 100)
    assert (first.cloud, first.et_mm) == (0.4, 0.1)
    # Missing amount and cloud cover come from the condition, never from 0.
    assert (last.rain_mm, last.cloud) == (1.0, 1.0)
