"""Config flow. It collects only what the first setup needs."""

from typing import Any

import voluptuous as vol
from homeassistant.components.weather import DOMAIN as WEATHER_DOMAIN
from homeassistant.config_entries import ConfigEntryState, ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_MOWER_ENTITY_ID,
    CONF_OLLAMA_URL,
    CONF_WEATHER_ENTITY_ID,
    CONF_WEATHER_SOURCE,
    DOMAIN,
    NAME,
)
from .models import MowSenseConfig, WeatherSource, is_http_url
from .settings import update_settings
from .weather.ha_entities import find_entity_problem

# Not in the translations, which must not contain URLs.
PLACEHOLDERS = {"example_url": "http://192.168.1.10:11434"}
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

    Reconfiguring asks the same again. It changes the settings that the panel edits,
    because nothing is kept in the entry itself.

    The manifest's single_config_entry setting refuses a second entry.
    """

    VERSION = 1

    def __init__(self) -> None:
        """Start without values."""
        self._data: dict[str, Any] = {}
        # The settings so far, when reconfiguring.
        self._current: MowSenseConfig | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the mower, weather source and Ollama URL."""
        return await self._async_step_main("user", user_input, user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the same values again, starting from the current settings."""
        entry = self._get_reconfigure_entry()
        if entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        self._current = entry.runtime_data.config.data
        suggested = user_input or {
            CONF_MOWER_ENTITY_ID: self._current.mowers[0].entity_id,
            CONF_WEATHER_SOURCE: self._current.weather.source.value,
            CONF_OLLAMA_URL: self._current.ollama.url or "",
        }
        return await self._async_step_main("reconfigure", user_input, suggested)

    async def _async_step_main(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        suggested: dict[str, Any] | None,
    ) -> ConfigFlowResult:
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
                    if (
                        self._current
                        and self._current.weather.source is WeatherSource.OPEN_METEO
                    ):
                        return await self._async_finish()  # already agreed
                    return await self.async_step_open_meteo()
                return await self.async_step_weather_entity()
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, suggested),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )

    async def async_step_weather_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a weather entity that has an hourly forecast."""
        errors = {}
        current = self._current.weather.entity_id if self._current else None
        if user_input is not None:
            entity_id = user_input[CONF_WEATHER_ENTITY_ID]
            # The one in use may be unavailable just now.
            if entity_id != current and (
                problem := find_entity_problem(self.hass, entity_id)
            ):
                errors[CONF_WEATHER_ENTITY_ID] = problem
            else:
                self._data[CONF_WEATHER_ENTITY_ID] = entity_id
                return await self._async_finish()
        return self.async_show_form(
            step_id="weather_entity",
            data_schema=self.add_suggested_values_to_schema(
                WEATHER_SCHEMA, user_input or {CONF_WEATHER_ENTITY_ID: current}
            ),
            errors=errors,
        )

    async def async_step_open_meteo(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Explain what Open-Meteo receives before it is used."""
        if user_input is not None:
            return await self._async_finish()
        return self.async_show_form(step_id="open_meteo", data_schema=vol.Schema({}))

    async def _async_finish(self) -> ConfigFlowResult:
        """Create the entry, or change the settings of the existing one."""
        if self._current is None:
            return self.async_create_entry(title=NAME, data=self._data)
        entry = self._get_reconfigure_entry()
        if entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        weather = {"source": self._data[CONF_WEATHER_SOURCE]}
        if entity_id := self._data.get(CONF_WEATHER_ENTITY_ID):
            weather["entity_id"] = entity_id
        changes = {
            "mower": {"entity_id": self._data[CONF_MOWER_ENTITY_ID]},
            "weather": weather,
            "ollama": {"url": self._data.get(CONF_OLLAMA_URL)},
        }
        await entry.runtime_data.config.async_update(
            lambda config: update_settings(config, changes)
        )
        return self.async_update_and_abort(entry)
