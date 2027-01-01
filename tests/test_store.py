"""Stores: saving, loading, updating and migrating."""

from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.mowsense.models import (
    DecisionLogEntry,
    LogKind,
    MowSenseConfig,
    ValidationError,
    ZoneState,
)
from custom_components.mowsense.store import (
    SAVE_DELAY_S,
    ConfigStore,
    HistoryStore,
    StateStore,
    migrate,
)


async def test_config_round_trip(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    store = ConfigStore(hass)
    assert await store.async_load() is False
    await store.async_create(config)

    saved = hass_storage["mowsense.config"]
    assert saved["version"] == 1
    assert saved["data"]["zones"][0]["name"] == "Front lawn"

    again = ConfigStore(hass)
    assert await again.async_load() is True
    assert again.data == config


async def test_config_update_saves_and_notifies(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    store = ConfigStore(hass)
    await store.async_create(config)
    seen: list[MowSenseConfig] = []
    remove = store.async_add_listener(seen.append)

    def turn_off(draft: MowSenseConfig) -> None:
        draft.switches.dry_run = False

    result = await store.async_update(turn_off)
    assert seen == [result]
    assert store.data.switches.dry_run is False
    assert hass_storage["mowsense.config"]["data"]["switches"]["dry_run"] is False

    remove()
    await store.async_update(turn_off)
    assert len(seen) == 1


async def test_invalid_update_changes_nothing(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    store = ConfigStore(hass)
    await store.async_create(config)
    seen: list[MowSenseConfig] = []
    store.async_add_listener(seen.append)
    before = hass_storage["mowsense.config"]["data"]

    def enable_without_action(draft: MowSenseConfig) -> None:
        draft.zones[0].name = "Changed"
        draft.zones[0].start_action = []
        draft.zones[0].auto_mow = True

    with pytest.raises(ValidationError) as caught:
        await store.async_update(enable_without_action)
    assert caught.value.path == "zones[0].auto_mow"
    assert store.data.zones[0].name == "Front lawn"
    assert hass_storage["mowsense.config"]["data"] == before
    assert seen == []


async def test_auto_mow_with_start_action(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    store = ConfigStore(hass)
    await store.async_create(config)

    def enable(draft: MowSenseConfig) -> None:
        draft.zones[0].auto_mow = True

    assert (await store.async_update(enable)).zones[0].auto_mow is True


async def test_state_and_history_round_trip(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    state = StateStore(hass)
    await state.async_load()
    state.data.zones["front"] = ZoneState(
        predicted_growth_mm=3.5, last_mow=dt_util.utcnow()
    )
    await state.async_save()
    history = HistoryStore(hass)
    await history.async_load()
    history.data.log.append(
        DecisionLogEntry(at=dt_util.utcnow(), kind=LogKind.COMMAND, code="dock")
    )
    await history.async_save()

    assert set(hass_storage) >= {"mowsense.state", "mowsense.history"}
    for store in (state, history):
        again = type(store)(hass)
        await again.async_load()
        assert again.data == store.data


async def test_scheduled_save(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    store = StateStore(hass)
    await store.async_load()
    store.data.zones["front"] = ZoneState()
    store.async_schedule_save()
    assert "mowsense.state" not in hass_storage

    async_fire_time_changed(
        hass, dt_util.utcnow() + timedelta(seconds=SAVE_DELAY_S + 1)
    )
    await hass.async_block_till_done()
    assert "front" in hass_storage["mowsense.state"]["data"]["zones"]


async def test_data_before_loading(hass: HomeAssistant) -> None:
    with pytest.raises(RuntimeError):
        _ = ConfigStore(hass).data


def test_migrations_run_in_order() -> None:
    migrations = {
        1: lambda data: {**data, "steps": ["one"]},
        2: lambda data: {**data, "steps": [*data["steps"], "two"]},
    }
    assert migrate(migrations, 1, 3, {"a": 1}) == {"a": 1, "steps": ["one", "two"]}
    assert migrate(migrations, 3, 3, {"a": 1}) == {"a": 1}
    with pytest.raises(ValueError, match="version 3"):
        migrate(migrations, 1, 4, {})


@pytest.mark.parametrize("store_class", [ConfigStore, StateStore, HistoryStore])
async def test_old_file_is_migrated_and_saved(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    config: MowSenseConfig,
    monkeypatch: pytest.MonkeyPatch,
    store_class: type[ConfigStore | StateStore | HistoryStore],
) -> None:
    record = config if store_class is ConfigStore else store_class.RECORD()
    hass_storage[store_class.KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": store_class.KEY,
        "data": {"old": record.to_dict()},
    }
    monkeypatch.setattr(store_class, "VERSION", 2)
    monkeypatch.setattr(store_class, "MIGRATIONS", {1: lambda data: data["old"]})

    store = store_class(hass)
    await store.async_load()
    assert store.data == record
    assert hass_storage[store_class.KEY]["version"] == 2
    assert hass_storage[store_class.KEY]["data"] == record.to_dict()
