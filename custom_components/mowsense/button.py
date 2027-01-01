"""Buttons: start a mow, mark a clean reference and reset growth."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MowSenseConfigEntry, MowSenseData
from .entity import ZoneEntity, async_add_zone_entities
from .models import StartType
from .services import async_start_mow

MOW_BUTTONS = {
    "force_mow_bypass_weather": StartType.FORCE_BYPASS_WEATHER,
    "force_mow_bypass_all": StartType.FORCE_BYPASS_ALL,
    "just_mow": StartType.JUST_MOW,
}


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons of every zone."""
    data = entry.runtime_data
    async_add_zone_entities(
        entry,
        async_add_entities,
        lambda zone_id: [
            *(MowButton(data, key, zone_id) for key in MOW_BUTTONS),
            MarkCleanButton(data, "mark_clean_reference", zone_id),
            ResetGrowthButton(data, "reset_growth", zone_id),
        ],
    )


class MowButton(ZoneEntity, ButtonEntity):
    """Starts a mow. Unavailable while the zone has no start action."""

    def __init__(self, data: MowSenseData, key: str, zone_id: str) -> None:
        """Create the button for one of ``MOW_BUTTONS``."""
        super().__init__(data, key, zone_id)
        self._start_type = MOW_BUTTONS[key]

    @property
    @override
    def available(self) -> bool:
        """Whether the zone can be mowed at all."""
        return (zone := self.zone) is not None and bool(zone.start_action)

    @override
    async def async_press(self) -> None:
        """Start, or raise an error that says why not."""
        await async_start_mow(
            self.hass,
            self._data.coordinator,
            self._zone_id,
            self._start_type,
            origin="button",
        )


class MarkCleanButton(ZoneEntity, ButtonEntity):
    """Saves the current camera frame as a clean reference."""

    @override
    async def async_press(self) -> None:
        """Save it."""
        await self._data.coordinator.async_mark_clean_reference(self._zone_id)


class ResetGrowthButton(ZoneEntity, ButtonEntity):
    """Treats the zone as mowed now."""

    @override
    async def async_press(self) -> None:
        """Reset the growth."""
        await self._data.coordinator.async_reset_growth(self._zone_id)
