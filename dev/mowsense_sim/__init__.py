"""A simulated mower and garden, only for the local Home Assistant of scripts/dev.sh."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

DOMAIN = "mowsense_sim"
CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.COVER,
    Platform.LAWN_MOWER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.WEATHER,
]
STEP = timedelta(seconds=5)
MOW_S = 600  # the mower goes home by itself after this
RETURN_S = 20
GATE_S = 10


@dataclass
class Garden:
    """The state of everything that is simulated."""

    activity: str = "docked"
    battery: float = 100.0
    zone: str | None = None
    since_s: float = 0.0
    mowed_s: float = 0.0
    gate: float = 0.0  # 1 is open
    gate_target: float = 0.0
    switches: dict[str, bool] = field(default_factory=dict)
    listeners: list[Callable[[], None]] = field(default_factory=list)

    @callback
    def changed(self) -> None:
        """Update every entity."""
        for listener in self.listeners:
            listener()

    def set_activity(self, activity: str) -> None:
        """Do something else from now on."""
        self.activity, self.since_s = activity, 0.0
        self.changed()

    def mow(self, zone: str | None = None) -> None:
        """Start in a zone, or go on with the last one."""
        if zone or self.activity == "docked":
            self.zone, self.mowed_s = zone or self.zone, 0.0
        self.set_activity("mowing")

    def dock(self) -> None:
        """Go home."""
        if self.activity != "docked":
            self.set_activity("returning")

    @callback
    def step(self, _now: datetime) -> None:
        """Move time on."""
        seconds = STEP.total_seconds()
        self.since_s += seconds
        move = seconds / GATE_S
        self.gate += max(-move, min(move, self.gate_target - self.gate))
        if self.activity == "mowing":
            self.mowed_s += seconds
            self.battery = max(0.0, self.battery - 0.5)
            if self.mowed_s >= MOW_S or self.battery <= 20:
                self.dock()
        elif self.activity == "returning" and self.since_s >= RETURN_S:
            self.set_activity("docked")
        elif self.activity == "docked":
            self.battery = min(100.0, self.battery + 2)
        self.changed()


class SimEntity(Entity):
    """An entity of the garden."""

    _attr_should_poll = False

    def __init__(self, garden: Garden, key: str, name: str) -> None:
        """Name it."""
        self.garden, self.key = garden, key
        self._attr_unique_id, self._attr_name = key, name

    async def async_added_to_hass(self) -> None:
        """Follow the garden."""
        self.garden.listeners.append(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        """Stop following it."""
        self.garden.listeners.remove(self.async_write_ha_state)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Create the garden."""
    garden: Any = Garden()
    hass.data[DOMAIN] = garden
    async_track_time_interval(hass, garden.step, STEP)
    for platform in PLATFORMS:
        hass.async_create_task(
            async_load_platform(hass, platform, DOMAIN, {"sim": True}, config)
        )
    return True
