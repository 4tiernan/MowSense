"""Past weather of a weather entity, read from a real recorder database."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from homeassistant.components.recorder import Recorder
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.mowsense.weather import HOUR
from custom_components.mowsense.weather.ha_entities import HaWeatherProvider

NOW = datetime(2026, 6, 1, 10, tzinfo=UTC)
ESTIMATE = 321.0


def _estimate(_at: datetime, _cloud: float) -> float:
    return ESTIMATE


@pytest.fixture(autouse=True)
def _custom_integrations() -> None:
    """Replace the shared fixture, which starts Home Assistant before the recorder."""


async def test_weather_entity_history(
    recorder_mock: Recorder, hass: HomeAssistant, freezer: Any
) -> None:
    def write(at: datetime, state: str, temperature: float) -> None:
        freezer.move_to(at)
        hass.states.async_set(
            "weather.home",
            state,
            {"temperature": temperature, "temperature_unit": "°C", "humidity": 50},
        )

    write(NOW + timedelta(minutes=10), "sunny", 10)
    write(NOW + timedelta(minutes=40), "rainy", 20)
    write(NOW + timedelta(hours=1, minutes=30), "unavailable", 0)
    freezer.move_to(NOW + 6 * HOUR)
    await async_wait_recording_done(hass)

    provider = HaWeatherProvider(hass, "weather.home", _estimate)
    hours = await provider.async_get_history(NOW, NOW + 5 * HOUR)
    assert [hour.start for hour in hours] == [NOW, NOW + HOUR]
    first, second = hours
    assert first.temperature_c == 15
    assert first.rain_mm == 0.5
    assert first.cloud == 0.5
    assert first.solar_w == ESTIMATE
    assert (second.temperature_c, second.rain_mm) == (20, 1)  # the 10:40 state
