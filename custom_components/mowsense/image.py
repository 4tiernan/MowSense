"""Images: the latest evaluated frame of each zone."""

from datetime import datetime
from typing import override

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MowSenseConfigEntry, MowSenseData
from .entity import ZoneEntity, async_add_zone_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the image of every zone."""
    data = entry.runtime_data
    async_add_zone_entities(
        entry, async_add_entities, lambda zone_id: [LastCheckImage(hass, data, zone_id)]
    )


class LastCheckImage(ZoneEntity, ImageEntity):
    """The stitched image of the latest obstacle check."""

    def __init__(self, hass: HomeAssistant, data: MowSenseData, zone_id: str) -> None:
        """Create the entity."""
        ZoneEntity.__init__(self, data, "last_check", zone_id)
        ImageEntity.__init__(self, hass)

    @property
    @override
    def image_last_updated(self) -> datetime | None:  # type: ignore[override]
        """When the image was made."""
        state = self._data.state.data.zones.get(self._zone_id)
        return state.last_image_at if state else None

    @override
    def image(self) -> bytes | None:
        """Return the image. Runs in an executor."""
        snapshots = self._data.coordinator.checker.snapshots
        try:
            return snapshots.last_check_path(self._zone_id).read_bytes()
        except OSError:
            return None
