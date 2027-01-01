"""What all MowSense entities share, and keeping them in step with the zones."""

from collections.abc import Callable, Iterable
from typing import override

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MowSenseConfigEntry, MowSenseData
from .const import DOMAIN
from .coordinator import ZoneSnapshot
from .models import MowSenseConfig, Zone


class MowSenseEntity(Entity):
    """An entity of MowSense itself, or of a zone if ``zone_id`` is given."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, data: MowSenseData, key: str, zone_id: str | None = None
    ) -> None:
        """``key`` is the name in the spec. It sets the entity ID and translations."""
        self._data = data
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{zone_id or DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, zone_id or DOMAIN)})

    @property
    @override
    def suggested_object_id(self) -> str:
        """Keep entity IDs the same in every language. The device name precedes it."""
        return self._key

    @override
    async def async_added_to_hass(self) -> None:
        """Update after every evaluation and every change of the settings."""
        self.async_on_remove(
            self._data.coordinator.async_add_listener(self.async_write_ha_state)
        )
        self.async_on_remove(self._data.config.async_add_listener(self._on_config))

    @callback
    def _on_config(self, _config: MowSenseConfig) -> None:
        self.async_write_ha_state()


class ZoneEntity(MowSenseEntity):
    """An entity of a zone."""

    def __init__(self, data: MowSenseData, key: str, zone_id: str) -> None:
        """Create the entity for a zone."""
        super().__init__(data, key, zone_id)
        self._zone_id = zone_id

    @property
    def zone(self) -> Zone | None:
        """The settings of the zone, or None if it was just deleted."""
        zones = self._data.config.data.zones
        return next((zone for zone in zones if zone.id == self._zone_id), None)

    @property
    @override
    def available(self) -> bool:
        """Whether the zone still exists."""
        return self.zone is not None


class SnapshotEntity(ZoneEntity):
    """An entity that shows the latest evaluation of a zone."""

    @property
    def snapshot(self) -> ZoneSnapshot:
        """The latest evaluation. Only valid while the entity is available."""
        return self._data.coordinator.snapshots[self._zone_id]

    @property
    @override
    def available(self) -> bool:
        """Whether the zone was evaluated."""
        return super().available and self._zone_id in self._data.coordinator.snapshots


@callback
def async_add_zone_entities(
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    create: Callable[[str], Iterable[Entity]],
) -> None:
    """Add the entities of every zone, now and whenever a zone is added.

    ``create`` gets a zone ID. Entities go away together with the zone's device.
    """
    known: set[str] = set()

    @callback
    def add_new(config: MowSenseConfig) -> None:
        zone_ids = [zone.id for zone in config.zones]
        new = [zone_id for zone_id in zone_ids if zone_id not in known]
        known.clear()
        known.update(zone_ids)
        if new:
            async_add_entities(
                [entity for zone_id in new for entity in create(zone_id)]
            )

    store = entry.runtime_data.config
    entry.async_on_unload(store.async_add_listener(add_new))
    add_new(store.data)
