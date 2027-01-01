"""Shared fixtures."""

from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_component,
)

from custom_components.mowsense.const import (
    CONF_MOWER_ENTITY_ID,
    CONF_OLLAMA_URL,
    CONF_WEATHER_ENTITY_ID,
    CONF_WEATHER_SOURCE,
    DOMAIN,
)
from custom_components.mowsense.models import MowSenseConfig
from custom_components.mowsense.weather.open_meteo import OpenMeteoProvider

from .home import Home
from .lawn import add_camera, fake_camera, fake_provider
from .yard import Yard


@pytest.fixture(autouse=True)
def _custom_integrations(
    hass: HomeAssistant, enable_custom_integrations: None
) -> None:
    """Let Home Assistant load the integration from this repo.

    The frontend counts as set up, because its files are not installed for tests.
    """
    mock_component(hass, "frontend")


@pytest.fixture
def no_open_meteo() -> Generator[None]:
    """Keep tests from contacting the real weather service."""
    with patch.object(OpenMeteoProvider, "async_get_snapshot", return_value=None):
        yield


@pytest.fixture
def media_root(hass: HomeAssistant, tmp_path: Path) -> Path:
    """Point the Home Assistant config folder at a temporary one."""
    hass.config.config_dir = str(tmp_path)
    return tmp_path / "mowsense"


@pytest.fixture
def setup_data() -> dict[str, Any]:
    """Return what the config flow passes to the first setup."""
    return {
        CONF_MOWER_ENTITY_ID: "lawn_mower.robot",
        CONF_WEATHER_SOURCE: "ha_entity",
        CONF_WEATHER_ENTITY_ID: "weather.home",
        CONF_OLLAMA_URL: "http://ollama.local:11434",
    }


@pytest.fixture
def config_data() -> dict[str, Any]:
    """Return settings that use every kind of record."""
    return {
        "mowers": [
            {
                "id": "mower",
                "entity_id": "lawn_mower.robot",
                "go_to_actions": [
                    {"id": "shed", "name": "Shed", "action": [{"action": "script.go"}]}
                ],
            }
        ],
        "zones": [
            {
                "id": "front",
                "name": "Front lawn",
                "mower_id": "mower",
                "created_at": "2026-06-01T08:00:00+10:00",
                "turf": {
                    "preset": "cool_season_mix",
                    "t_base": 4,
                    "t_opt": 20,
                    "t_max": 33,
                    "peak_mm_per_day": 4.5,
                    "target_cut_height_mm": 65,
                },
                "start_action": [
                    {"action": "script.mow", "data": {"zone": "{{ zone_id }}"}}
                ],
                "polygon": [[0.1, 0.1], [0.9, 0.1], [0.5, 0.9]],
                "passage_ids": ["gate"],
            }
        ],
        "passages": [
            {"id": "gate", "name": "Side gate", "cover_entity_id": "cover.gate"}
        ],
        "occupancy_rules": [
            {
                "id": "kids",
                "name": "Kids",
                "sensor_entity_ids": ["binary_sensor.yard"],
                "zone_ids": ["front"],
                "action": "go_to",
                "go_to_action_id": "shed",
            }
        ],
        "blockouts": [
            {
                "id": "party",
                "name": "Party",
                "weekdays": [5],
                "start": "22:00:00",
                "end": "02:00:00",
            }
        ],
        "weather": {"source": "ha_entity", "entity_id": "weather.home"},
    }


@pytest.fixture
def config(config_data: dict[str, Any]) -> MowSenseConfig:
    """Return the same settings as a record."""
    return MowSenseConfig.from_dict(config_data)


@pytest.fixture
async def yard(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    freezer: Any,
    config: MowSenseConfig,
) -> AsyncGenerator[Yard]:
    """Return a running coordinator with a docked mower and a closed gate."""
    result = Yard(hass, freezer, config)
    await result.async_setup()
    yield result
    await result.async_close()


@pytest.fixture
async def home(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    media_root: Path,
    config: MowSenseConfig,
    freezer: Any,
) -> AsyncGenerator[Home]:
    await hass.config.async_set_time_zone("Australia/Sydney")
    hass.config.latitude, hass.config.longitude = -34.0, 151.0
    freezer.move_to(datetime(2026, 6, 3, 2, tzinfo=UTC))  # noon
    add_camera(config.zones[0])
    hass_storage["mowsense.config"] = {
        "version": 1,
        "minor_version": 1,
        "key": "mowsense.config",
        "data": config.to_dict(),
    }
    entry = MockConfigEntry(domain=DOMAIN, title="MowSense", data={})
    entry.add_to_hass(hass)
    with fake_camera() as camera, fake_provider() as model:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        yield Home(hass, entry, model, camera)
        await hass.config_entries.async_unload(entry.entry_id)
