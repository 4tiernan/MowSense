"""Config flow."""

from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mowsense.const import DOMAIN

from .home import Home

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


async def _reconfigure(home: Home, **values: Any) -> dict[str, Any]:
    flow = home.hass.config_entries.flow
    context = {"source": SOURCE_RECONFIGURE, "entry_id": home.entry.entry_id}
    result = await flow.async_init(DOMAIN, context=context)
    assert result["step_id"] == "reconfigure"
    return await flow.async_configure(result["flow_id"], values)


async def test_reconfigure(home: Home) -> None:
    """It changes the settings that the panel uses, and nothing else."""
    hass, old = home.hass, home.config
    flow = hass.config_entries.flow
    context = {"source": SOURCE_RECONFIGURE, "entry_id": home.entry.entry_id}
    result = await flow.async_init(DOMAIN, context=context)
    suggested = {
        str(key): (key.description or {}).get("suggested_value")
        for key in result["data_schema"].schema
    }
    assert suggested == {
        "mower_entity_id": old.mowers[0].entity_id,
        "weather_source": "ha_entity",
        "ollama_url": old.ollama.url or "",
    }
    flow.async_abort(result["flow_id"])

    values = {"mower_entity_id": "lawn_mower.new", "weather_source": "ha_entity"}
    result = await _reconfigure(home, **values, ollama_url="http://other.local:11435")
    assert result["step_id"] == "weather_entity"
    hass.states.async_set("weather.other", "sunny", DAILY_ONLY)
    refused = await flow.async_configure(
        result["flow_id"], {"weather_entity_id": "weather.other"}
    )
    assert refused["errors"] == {"weather_entity_id": "no_hourly_forecast"}
    assert home.config is old
    hass.states.async_set("weather.other", "sunny", HOURLY)
    result = await flow.async_configure(
        result["flow_id"], {"weather_entity_id": "weather.other"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    expected = old.to_dict()
    expected["mowers"][0]["entity_id"] = "lawn_mower.new"
    expected["weather"]["entity_id"] = "weather.other"
    expected["ollama"]["url"] = "http://other.local:11435"
    assert home.config.to_dict() == expected
    assert not home.entry.data


async def test_reconfigure_to_open_meteo(home: Home, no_open_meteo: None) -> None:
    values = {"mower_entity_id": "lawn_mower.robot", "weather_source": "open_meteo"}
    result = await _reconfigure(home, **values)
    assert result["step_id"] == "open_meteo"  # asks for consent first
    assert home.config.weather.source == "ha_entity"
    result = await home.hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["reason"] == "reconfigure_successful"
    assert home.config.weather.source == "open_meteo"
    assert home.config.ollama.url is None
    # It does not ask for the same consent again.
    result = await _reconfigure(home, **values)
    assert result["reason"] == "reconfigure_successful"


async def test_reconfigure_needs_a_running_entry(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_loaded"


async def test_second_entry_refused(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
