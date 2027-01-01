"""A gate that takes 10 seconds to move."""

from typing import Any

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class Gate(SimEntity, CoverEntity):
    """The gate."""

    _attr_device_class = CoverDeviceClass.GATE
    _attr_supported_features = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE

    @property
    def is_closed(self) -> bool:
        """Whether it is fully closed."""
        return self.garden.gate == 0

    @property
    def is_opening(self) -> bool:
        """Whether it is on its way open."""
        return self.garden.gate < self.garden.gate_target

    @property
    def is_closing(self) -> bool:
        """Whether it is on its way closed."""
        return self.garden.gate > self.garden.gate_target

    async def async_open_cover(self, **_: Any) -> None:
        """Open."""
        self.garden.gate_target = 1.0
        self.garden.changed()

    async def async_close_cover(self, **_: Any) -> None:
        """Close."""
        self.garden.gate_target = 0.0
        self.garden.changed()


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add([Gate(garden, "sim_gate", "Sim gate")])
