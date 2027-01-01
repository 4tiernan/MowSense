"""People on the lawn and the contact of the gate."""

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class Motion(SimEntity, BinarySensorEntity):
    """On while the switch "People in the yard" is on."""

    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    @property
    def is_on(self) -> bool:
        """Whether someone is there."""
        return self.garden.switches.get("sim_people", False)


class GateContact(SimEntity, BinarySensorEntity):
    """On once the gate is fully open."""

    _attr_device_class = BinarySensorDeviceClass.OPENING

    @property
    def is_on(self) -> bool:
        """Whether the gate is open."""
        return self.garden.gate == 1


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add(
        [
            Motion(garden, "sim_yard_occupancy", "Sim yard occupancy"),
            GateContact(garden, "sim_gate_open", "Sim gate open"),
        ]
    )
