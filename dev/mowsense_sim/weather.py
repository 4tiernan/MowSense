"""Mild weather, or rain if the switch is on."""

from datetime import timedelta
from typing import Any

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import UnitOfPrecipitationDepth, UnitOfSpeed, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DOMAIN, SimEntity


class SimWeather(SimEntity, WeatherEntity):
    """The weather, with an hourly forecast."""

    _attr_supported_features = WeatherEntityFeature.FORECAST_HOURLY
    _attr_native_temperature = 21.0
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_native_wind_speed = 2.0
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_humidity = 55
    _attr_cloud_coverage = 20
    _attr_force_update = True  # the weather stays fresh

    @property
    def condition(self) -> str:
        """Sun or rain."""
        return "rainy" if self.garden.switches.get("sim_rain") else "sunny"

    async def async_forecast_hourly(self) -> list[Forecast]:
        """Return more of the same."""
        rain = self.condition == "rainy"
        start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        return [
            Forecast(
                datetime=(start + timedelta(hours=i)).isoformat(),
                condition=self.condition,
                native_temperature=21.0,
                humidity=55,
                cloud_coverage=20,
                native_wind_speed=2.0,
                native_precipitation=2.0 if rain else 0.0,
                precipitation_probability=90 if rain else 0,
            )
            for i in range(48)
        ]


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add([SimWeather(garden, "sim_weather", "Sim weather")])
