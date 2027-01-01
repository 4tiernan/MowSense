"""The mower's battery and zone."""

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, SimEntity


class Battery(SimEntity, SensorEntity):
    """Falls while mowing and rises in the dock."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> int:
        """The charge."""
        return round(self.garden.battery)


class CurrentZone(SimEntity, SensorEntity):
    """The zone that was started last."""

    @property
    def native_value(self) -> str | None:
        """Its name."""
        return self.garden.zone


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add(
        [
            Battery(garden, "sim_mower_battery", "Sim mower battery"),
            CurrentZone(garden, "sim_mower_zone", "Sim mower zone"),
        ]
    )
