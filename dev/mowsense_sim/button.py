"""A button for each zone, as many mowers have."""

from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class MowZone(SimEntity, ButtonEntity):
    """Starts the mower in one zone."""

    async def async_press(self) -> None:
        """Start."""
        self.garden.mow(self.key.removeprefix("sim_mow_"))


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add(
        [
            MowZone(garden, "sim_mow_front", "Sim mow front"),
            MowZone(garden, "sim_mow_back", "Sim mow back"),
        ]
    )
