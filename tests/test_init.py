"""Setup, unloading and removal."""

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mowsense.const import DOMAIN
from custom_components.mowsense.models import MowSenseConfig, ZoneState
from custom_components.mowsense.store import ConfigStore


def _add_entry(hass: HomeAssistant, data: dict[str, Any]) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="MowSense", data=data)
    entry.add_to_hass(hass)
    return entry


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _files(root: Path) -> list[str]:
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))


def _issue(hass: HomeAssistant) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, "config_missing")


async def test_first_setup_moves_values_to_the_store(
    hass: HomeAssistant, hass_storage: dict[str, Any], setup_data: dict[str, Any]
) -> None:
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert dict(entry.data) == {}
    config = entry.runtime_data.config.data
    assert config.mowers[0].entity_id == "lawn_mower.robot"
    assert config.weather.entity_id == "weather.home"
    assert config.ollama.url == "http://ollama.local:11434"
    assert config.switches.dry_run is True
    saved = hass_storage["mowsense.config"]["data"]
    assert saved["mowers"][0]["entity_id"] == "lawn_mower.robot"


async def test_settings_come_only_from_the_store(
    hass: HomeAssistant, hass_storage: dict[str, Any], setup_data: dict[str, Any]
) -> None:
    """Leftover entry data from an interrupted setup never beats saved settings."""
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)
    mower_id = entry.runtime_data.config.data.mowers[0].id

    stale = {**setup_data, "mower_entity_id": "lawn_mower.stale"}
    hass.config_entries.async_update_entry(entry, data=stale)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert dict(entry.data) == {}
    mower = entry.runtime_data.config.data.mowers[0]
    assert (mower.id, mower.entity_id) == (mower_id, "lawn_mower.robot")


async def test_setup_interrupted_before_the_config_was_saved(
    hass: HomeAssistant, hass_storage: dict[str, Any], setup_data: dict[str, Any]
) -> None:
    entry = _add_entry(hass, setup_data)
    with patch.object(ConfigStore, "async_create", side_effect=RuntimeError):
        await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert dict(entry.data) == setup_data
    assert "mowsense.config" not in hass_storage

    await hass.config_entries.async_reload(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED
    assert dict(entry.data) == {}


async def test_missing_config_stops_setup(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    entry = _add_entry(hass, {})
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert _issue(hass) is not None
    assert "mowsense.config" not in hass_storage

    await ConfigStore(hass).async_create(config)
    await hass.config_entries.async_reload(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED
    assert _issue(hass) is None


@pytest.mark.parametrize("key", ["mowsense.config", "mowsense.state"])
async def test_invalid_stored_data_stops_setup_and_is_kept(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    setup_data: dict[str, Any],
    key: str,
) -> None:
    broken = {"version": 1, "minor_version": 1, "key": key, "data": {"nonsense": 1}}
    hass_storage[key] = broken
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert hass_storage[key]["data"] == {"nonsense": 1}


async def test_unload_saves_waiting_changes(
    hass: HomeAssistant, hass_storage: dict[str, Any], setup_data: dict[str, Any]
) -> None:
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)
    store = entry.runtime_data.state
    store.data.zones["front"] = ZoneState(predicted_growth_mm=2)
    store.async_schedule_save()
    assert await hass.config_entries.async_unload(entry.entry_id)
    zones = hass_storage["mowsense.state"]["data"]["zones"]
    assert zones["front"]["predicted_growth_mm"] == 2


async def test_removal_keeps_only_dataset_images(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    media_root: Path,
    setup_data: dict[str, Any],
) -> None:
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)
    await entry.runtime_data.state.async_save()
    await entry.runtime_data.history.async_save()
    for name in ("history", "references", "last_check", "dataset/clean"):
        (media_root / name).mkdir(parents=True)
        (media_root / name / "image.jpg").write_bytes(b"x")

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert not [key for key in hass_storage if key.startswith("mowsense")]
    assert _files(media_root) == ["dataset", "dataset/clean", "dataset/clean/image.jpg"]


async def test_removal_without_images(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    media_root: Path,
    setup_data: dict[str, Any],
) -> None:
    entry = _add_entry(hass, setup_data)
    await _setup(hass, entry)
    await hass.config_entries.async_remove(entry.entry_id)
    assert _files(media_root.parent) == []
