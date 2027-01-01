"""The mower. It mows for 10 minutes and then goes home."""

from typing import Any

from homeassistant.components.lawn_mower import (
    LawnMowerActivity,
    LawnMowerEntity,
    LawnMowerEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class Mower(SimEntity, LawnMowerEntity):
    """The mower."""

    _attr_supported_features = (
        LawnMowerEntityFeature.START_MOWING
        | LawnMowerEntityFeature.PAUSE
        | LawnMowerEntityFeature.DOCK
    )

    @property
    def activity(self) -> LawnMowerActivity:
        """What it does."""
        return LawnMowerActivity(self.garden.activity)

    async def async_start_mowing(self) -> None:
        """Start or go on."""
        self.garden.mow()

    async def async_pause(self) -> None:
        """Stop here."""
        self.garden.set_activity("paused")

    async def async_dock(self) -> None:
        """Go home."""
        self.garden.dock()


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add([Mower(garden, "sim_mower", "Sim mower")])
