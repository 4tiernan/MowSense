"""Binary sensors: obstacles and whether a zone is ready to mow."""

from typing import Any, override

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MowSenseConfigEntry, MowSenseData
from .entity import (
    MowSenseEntity,
    SnapshotEntity,
    ZoneEntity,
    async_add_zone_entities,
)
from .models import ObstacleState


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    data = entry.runtime_data
    async_add_entities([AnyObstacleSensor(data)])
    async_add_zone_entities(
        entry,
        async_add_entities,
        lambda zone_id: [ObstacleSensor(data, zone_id), ReadySensor(data, zone_id)],
    )


def _last_check(data: MowSenseData, zone_id: str) -> ObstacleState | None:
    state = data.state.data.zones.get(zone_id)
    return state.obstacle_check if state else None


def _has_obstacle(data: MowSenseData, zone_id: str) -> bool | None:
    """Return None, which means unknown, before a check and after a failed one."""
    check = _last_check(data, zone_id)
    return check.obstacle if check else None


class AnyObstacleSensor(MowSenseEntity, BinarySensorEntity):
    """Whether any zone has an obstacle."""

    def __init__(self, data: MowSenseData) -> None:
        """Create the sensor."""
        super().__init__(data, "any_obstacle")

    @property
    @override
    def is_on(self) -> bool | None:
        """On for any obstacle, else unknown if a zone with a camera is unknown."""
        zones = self._data.config.data.zones
        if any(_has_obstacle(self._data, zone.id) for zone in zones):
            return True
        unknown = any(
            zone.camera_entity_id and _has_obstacle(self._data, zone.id) is None
            for zone in zones
        )
        return None if unknown else False

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """The names of the zones with obstacles."""
        return {
            "zones": [
                zone.name
                for zone in self._data.config.data.zones
                if _has_obstacle(self._data, zone.id)
            ]
        }


class ObstacleSensor(ZoneEntity, BinarySensorEntity):
    """What the latest obstacle check of a zone found."""

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the sensor."""
        super().__init__(data, "obstacle_detected", zone_id)

    @property
    @override
    def is_on(self) -> bool | None:
        """Whether there was an obstacle, or None if that is unknown."""
        return _has_obstacle(self._data, self._zone_id)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Details of the check."""
        if (check := _last_check(self._data, self._zone_id)) is None:
            return None
        return {
            "confidence": check.confidence,
            "objects": list(check.objects),
            "reasoning": check.reasoning,
            "checked_at": check.checked_at,
            "model": check.model,
        }


class ReadySensor(SnapshotEntity, BinarySensorEntity):
    """Whether every scheduled check passes."""

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the sensor."""
        super().__init__(data, "ready_to_mow", zone_id)

    @property
    @override
    def is_on(self) -> bool:
        """Whether the zone could be mowed by schedule now."""
        return self.snapshot.scheduled.ready
