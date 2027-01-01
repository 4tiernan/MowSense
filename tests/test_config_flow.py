"""Config flow."""

from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mowsense.const import DOMAIN

HOURLY = {"supported_features": 2}
DAILY_ONLY = {"supported_features": 1}


async def _submit_user(hass: HomeAssistant, **values: Any) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"mower_entity_id": "lawn_mower.robot", **values}
    )


async def test_weather_entity(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    hass.states.async_set("weather.home", "sunny", HOURLY)
    result = await _submit_user(
        hass, weather_source="ha_entity", ollama_url="http://ollama.local:11434"
    )
    assert result["step_id"] == "weather_entity"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"weather_entity_id": "weather.home"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY

    config = result["result"].runtime_data.config.data
    assert config.mowers[0].entity_id == "lawn_mower.robot"
    assert config.weather.source == "ha_entity"
    assert config.weather.entity_id == "weather.home"
    assert config.ollama.url == "http://ollama.local:11434"


async def test_open_meteo(
    hass: HomeAssistant, hass_storage: dict[str, Any], no_open_meteo: None
) -> None:
    result = await _submit_user(hass, weather_source="open_meteo")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "open_meteo"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY

    config = result["result"].runtime_data.config.data
    assert config.weather.source == "open_meteo"
    assert config.weather.entity_id is None
    assert config.ollama.url is None


@pytest.mark.parametrize(
    ("attributes", "error"),
    [
        (DAILY_ONLY, "no_hourly_forecast"),
        ({}, "no_hourly_forecast"),
        (None, "entity_not_found"),
    ],
)
async def test_weather_entity_refused(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    attributes: dict[str, Any] | None,
    error: str,
) -> None:
    if attributes is not None:
        hass.states.async_set("weather.daily", "sunny", attributes)
    hass.states.async_set("weather.home", "sunny", HOURLY)
    result = await _submit_user(hass, weather_source="ha_entity")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"weather_entity_id": "weather.daily"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"weather_entity_id": error}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"weather_entity_id": "weather.home"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_invalid_ollama_url(hass: HomeAssistant) -> None:
    result = await _submit_user(
        hass, weather_source="open_meteo", ollama_url="ollama.local"
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"ollama_url": "invalid_url"}


async def test_second_entry_refused(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
