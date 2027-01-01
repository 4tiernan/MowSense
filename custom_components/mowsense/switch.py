"""Switches: dry run, master, vacation pause and automatic mowing per zone."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MowSenseConfigEntry, MowSenseData
from .const import DOMAIN, SwitchName
from .entity import MowSenseEntity, ZoneEntity, async_add_zone_entities
from .models import ValidationError

GLOBAL_SWITCHES = (
    SwitchName.DRY_RUN,
    SwitchName.VACATION_PAUSE,
    SwitchName.MASTER_ENABLE,
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switches."""
    data = entry.runtime_data
    async_add_entities([GlobalSwitch(data, name) for name in GLOBAL_SWITCHES])
    async_add_zone_entities(
        entry, async_add_entities, lambda zone_id: [AutoMowSwitch(data, zone_id)]
    )


class GlobalSwitch(MowSenseEntity, SwitchEntity):
    """A switch that applies to every zone."""

    def __init__(self, data: MowSenseData, name: SwitchName) -> None:
        """Create the switch."""
        super().__init__(data, name.value)
        self._switch = name

    @property
    @override
    def is_on(self) -> bool:
        """The stored setting."""
        return getattr(self._data.config.data.switches, self._switch.value)

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn it on."""
        await self._data.coordinator.async_set_switch(self._switch, True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn it off."""
        await self._data.coordinator.async_set_switch(self._switch, False)


class AutoMowSwitch(ZoneEntity, SwitchEntity):
    """Whether a zone is mowed by schedule."""

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the switch."""
        super().__init__(data, SwitchName.AUTO_MOW.value, zone_id)

    @property
    @override
    def is_on(self) -> bool:
        """The stored setting."""
        return (zone := self.zone) is not None and zone.auto_mow

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn it on, if the zone has a start action."""
        try:
            await self._data.coordinator.async_set_switch(
                SwitchName.AUTO_MOW, True, self._zone_id
            )
        except ValidationError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="auto_mow_needs_start_action",
            ) from err

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn it off."""
        await self._data.coordinator.async_set_switch(
            SwitchName.AUTO_MOW, False, self._zone_id
        )
