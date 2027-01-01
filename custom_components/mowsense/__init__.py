"""MowSense: automated lawn mowing for Home Assistant."""

import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_MOWER_ENTITY_ID,
    CONF_OLLAMA_URL,
    CONF_WEATHER_ENTITY_ID,
    CONF_WEATHER_SOURCE,
    DIR_HISTORY,
    DIR_LAST_CHECK,
    DIR_REFERENCES,
    DOMAIN,
    ISSUE_CONFIG_MISSING,
    MEDIA_DIR,
)
from .coordinator import MowSenseCoordinator
from .devices import async_sync_devices
from .http import IMAGE_VIEWS, async_register_bundle, async_register_panel
from .models import MowSenseConfig, ValidationError
from .services import async_setup_services
from .store import ConfigStore, HistoryStore, StateStore
from .websocket_api import async_announce_loaded, async_setup_commands

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass(slots=True, kw_only=True)
class MowSenseData:
    """Objects that live as long as the config entry is loaded."""

    config: ConfigStore
    state: StateStore
    history: HistoryStore
    coordinator: MowSenseCoordinator


type MowSenseConfigEntry = ConfigEntry[MowSenseData]


def _initial_config(data: Mapping[str, Any]) -> MowSenseConfig:
    """Build the first settings from the values of the config flow."""
    return MowSenseConfig.from_dict(
        {
            "mowers": [{"entity_id": data.get(CONF_MOWER_ENTITY_ID)}],
            "weather": {
                "source": data.get(CONF_WEATHER_SOURCE),
                "entity_id": data.get(CONF_WEATHER_ENTITY_ID),
            },
            "ollama": {"url": data.get(CONF_OLLAMA_URL)},
        }
    )


async def async_setup(hass: HomeAssistant, _config: ConfigType) -> bool:
    """Register the services, commands and URLs.

    They stay when the entry is not loaded.
    """
    async_setup_services(hass)
    async_setup_commands(hass)
    for view in IMAGE_VIEWS:
        hass.http.register_view(view())
    await async_register_bundle(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MowSenseConfigEntry) -> bool:
    """Load the stores, creating the settings on the first setup."""
    config = ConfigStore(hass)
    state = StateStore(hass)
    history = HistoryStore(hass)
    try:
        if not await config.async_load():
            if not entry.data:
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    ISSUE_CONFIG_MISSING,
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key=ISSUE_CONFIG_MISSING,
                )
                raise ConfigEntryError(
                    translation_domain=DOMAIN, translation_key=ISSUE_CONFIG_MISSING
                )
            await config.async_create(_initial_config(entry.data))
        await state.async_load()
        await history.async_load()
    except ValidationError as err:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="storage_invalid",
            translation_placeholders={"error": str(err)},
        ) from err

    # The settings are saved, so the setup values are no longer needed. If this was
    # interrupted last time, the saved settings win and only this step is repeated.
    if entry.data:
        hass.config_entries.async_update_entry(entry, data={})
    ir.async_delete_issue(hass, DOMAIN, ISSUE_CONFIG_MISSING)

    coordinator = MowSenseCoordinator(hass, config, state, history)
    entry.runtime_data = MowSenseData(
        config=config, state=state, history=history, coordinator=coordinator
    )
    coordinator.async_start()
    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, coordinator.async_stop)
    )

    # Before the platforms, because their entities need the devices.
    @callback
    def sync_devices(settings: MowSenseConfig) -> None:
        async_sync_devices(hass, entry, settings)

    sync_devices(config.data)
    entry.async_on_unload(config.async_add_listener(sync_devices))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_register_panel(hass, entry)
    async_announce_loaded(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MowSenseConfigEntry) -> bool:
    """Stop evaluating and write changes that are still waiting to be saved."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.coordinator.async_stop()
    await entry.runtime_data.state.async_flush()
    await entry.runtime_data.history.async_flush()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: MowSenseConfigEntry) -> None:
    """Delete stores, history and references, but keep dataset images."""
    for store in (ConfigStore(hass), StateStore(hass), HistoryStore(hass)):
        await store.async_remove()
    ir.async_delete_issue(hass, DOMAIN, ISSUE_CONFIG_MISSING)
    await hass.async_add_executor_job(
        _remove_media, Path(hass.config.path(MEDIA_DIR))
    )


def _remove_media(root: Path) -> None:
    for name in (DIR_HISTORY, DIR_REFERENCES, DIR_LAST_CHECK):
        shutil.rmtree(root / name, ignore_errors=True)
    if root.is_dir() and not any(root.iterdir()):
        root.rmdir()
