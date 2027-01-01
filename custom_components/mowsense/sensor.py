"""Sensors: why a zone is not being mowed, wetness and growth."""

from typing import Any, override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MowSenseConfigEntry, MowSenseData
from .const import STATUS_READY, BlockerReason
from .entity import SnapshotEntity, async_add_zone_entities


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: MowSenseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of every zone."""
    data = entry.runtime_data
    async_add_zone_entities(
        entry,
        async_add_entities,
        lambda zone_id: [
            StatusSensor(data, zone_id),
            WetnessSensor(data, zone_id),
            GrowthSensor(data, zone_id),
        ],
    )


class StatusSensor(SnapshotEntity, SensorEntity):
    """The first scheduled check that fails."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the sensor."""
        super().__init__(data, "status", zone_id)
        self._attr_options = [STATUS_READY, *(item.value for item in BlockerReason)]

    @property
    @override
    def native_value(self) -> str:
        """The stable name of the check."""
        first = self.snapshot.scheduled.first
        return first.reason.value if first else STATUS_READY

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Everything else that explains the decision."""
        snapshot, zone = self.snapshot, self.zone
        next_mow = snapshot.next_mow
        return {
            "failing_checks": [
                item.reason.value for item in snapshot.scheduled.blockers
            ],
            "next_mow": dt_util.as_local(next_mow) if next_mow else None,
            "weather_fallbacks": snapshot.weather_fallbacks,
            "dry_run": snapshot.scheduled.dry_run,
            "obstacle_check_enabled": (
                zone is not None and self._data.coordinator.needs_vision(zone)
            ),
        }


class WetnessSensor(SnapshotEntity, SensorEntity):
    """How wet the grass is, from 0 to 100."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_suggested_display_precision = 0

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the sensor."""
        super().__init__(data, "wetness_score", zone_id)

    @property
    @override
    def native_value(self) -> float:
        """The score."""
        return self.snapshot.wetness_score


class GrowthSensor(SnapshotEntity, SensorEntity):
    """Predicted growth since the last mow."""

    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.MILLIMETERS
    _attr_suggested_display_precision = 1

    def __init__(self, data: MowSenseData, zone_id: str) -> None:
        """Create the sensor."""
        super().__init__(data, "predicted_growth_mm", zone_id)

    @property
    @override
    def native_value(self) -> float:
        """The real growth, which simulated mows do not change."""
        return self.snapshot.predicted_growth_mm

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The growth that counts after a simulated mow."""
        if (simulated := self.snapshot.simulated_growth_mm) is None:
            return None
        return {"simulated_growth_mm": round(simulated, 2)}
