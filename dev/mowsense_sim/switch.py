"""What a person can change in the garden."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class Toggle(SimEntity, SwitchEntity):
    """Something that is there or not."""

    @property
    def is_on(self) -> bool:
        """Whether it is there."""
        return self.garden.switches.get(self.key, False)

    async def async_turn_on(self, **_: Any) -> None:
        """Put it there."""
        self.garden.switches[self.key] = True
        self.garden.changed()

    async def async_turn_off(self, **_: Any) -> None:
        """Take it away."""
        self.garden.switches[self.key] = False
        self.garden.changed()


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add(
        [
            Toggle(garden, "sim_people", "Sim people in the yard"),
            Toggle(garden, "sim_toy", "Sim toy on the lawn"),
            Toggle(garden, "sim_rain", "Sim rain"),
        ]
    )
