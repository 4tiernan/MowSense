"""MowSense as it runs in Home Assistant, with a fake camera and model."""

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mowsense.models import MowSenseConfig, StartType

from .lawn import FakeCamera, FakeProvider


class Home:
    """A loaded entry with a zone that is checked for obstacles."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: MockConfigEntry,
        model: FakeProvider,
        camera: FakeCamera,
    ) -> None:
        self.hass, self.entry = hass, entry
        self.model, self.camera = model, camera

    @property
    def coordinator(self) -> Any:
        return self.entry.runtime_data.coordinator

    @property
    def config(self) -> MowSenseConfig:
        return self.entry.runtime_data.config.data

    async def check(self) -> str:
        """Run a real check and return the ID of its picture."""
        zone = self.coordinator.config.data.zones[0]
        await self.coordinator.async_check_vision(zone, StartType.FORCE_BYPASS_WEATHER)
        await self.hass.async_block_till_done()
        return self.coordinator.checker.snapshots.records()[-1].id
