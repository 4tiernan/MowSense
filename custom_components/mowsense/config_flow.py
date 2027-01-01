"""Config flow. It collects only what the first setup needs."""

from typing import Any

import voluptuous as vol
from homeassistant.components.weather import DOMAIN as WEATHER_DOMAIN
from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import ATTR_SUPPORTED_FEATURES
from homeassistant.helpers import selector

from .const import (
    CONF_MOWER_ENTITY_ID,
    CONF_OLLAMA_URL,
    CONF_WEATHER_ENTITY_ID,
    CONF_WEATHER_SOURCE,
    DOMAIN,
    NAME,
)
from .models import WeatherSource, is_http_url

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_MOWER_ENTITY_ID): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="lawn_mower")
        ),
        vol.Required(
            CONF_WEATHER_SOURCE, default=WeatherSource.HA_ENTITY.value
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[source.value for source in WeatherSource],
                translation_key=CONF_WEATHER_SOURCE,
            )
        ),
        vol.Optional(CONF_OLLAMA_URL): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
        ),
    }
)
WEATHER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_WEATHER_ENTITY_ID): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=WEATHER_DOMAIN)
        )
    }
)


class MowSenseConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the mower, the weather source and an optional Ollama URL.

    The manifest's single_config_entry setting refuses a second entry.
    """

    VERSION = 1

    def __init__(self) -> None:
        """Start without values."""
        self._data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the mower, weather source and Ollama URL."""
        errors = {}
        if user_input is not None:
            url = user_input.get(CONF_OLLAMA_URL, "").strip()
            if url and not is_http_url(url):
                errors[CONF_OLLAMA_URL] = "invalid_url"
            else:
                self._data = {
                    CONF_MOWER_ENTITY_ID: user_input[CONF_MOWER_ENTITY_ID],
                    CONF_WEATHER_SOURCE: user_input[CONF_WEATHER_SOURCE],
                }
                if url:
                    self._data[CONF_OLLAMA_URL] = url
                if user_input[CONF_WEATHER_SOURCE] == WeatherSource.OPEN_METEO:
                    return await self.async_step_open_meteo()
                return await self.async_step_weather_entity()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_weather_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a weather entity that has an hourly forecast."""
        errors = {}
        if user_input is not None:
            entity_id = user_input[CONF_WEATHER_ENTITY_ID]
            state = self.hass.states.get(entity_id)
            features = state.attributes.get(ATTR_SUPPORTED_FEATURES, 0) if state else 0
            if state is None:
                errors[CONF_WEATHER_ENTITY_ID] = "entity_not_found"
            elif not features & WeatherEntityFeature.FORECAST_HOURLY:
                errors[CONF_WEATHER_ENTITY_ID] = "no_hourly_forecast"
            else:
                self._data[CONF_WEATHER_ENTITY_ID] = entity_id
                return self.async_create_entry(title=NAME, data=self._data)
        return self.async_show_form(
            step_id="weather_entity",
            data_schema=self.add_suggested_values_to_schema(WEATHER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_open_meteo(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Explain what Open-Meteo receives before it is used."""
        if user_input is not None:
            return self.async_create_entry(title=NAME, data=self._data)
        return self.async_show_form(step_id="open_meteo", data_schema=vol.Schema({}))
