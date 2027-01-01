"""Devices: one for MowSense and one for each zone."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType

from .const import DOMAIN, NAME
from .models import MowSenseConfig

# Also in services.yaml, so that only zones are offered there.
ZONE_MODEL = "Lawn zone"


@callback
def async_sync_devices(
    hass: HomeAssistant, entry: ConfigEntry, config: MowSenseConfig
) -> None:
    """Create, rename and remove devices, so that every zone has one."""
    registry = dr.async_get(hass)
    hub = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, DOMAIN)},
        name=NAME,
        entry_type=DeviceEntryType.SERVICE,
    )
    wanted = {hub.id}
    for zone in config.zones:
        device = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, zone.id)},
            name=zone.name,
            model=ZONE_MODEL,
            entry_type=DeviceEntryType.SERVICE,
            via_device_id=hub.id,
        )
        wanted.add(device.id)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if device.id not in wanted:
            registry.async_remove_device(device.id)


@callback
def async_get_zone_id(hass: HomeAssistant, device_id: str) -> str | None:
    """Return the ID that a zone's device stands for, or None for other devices."""
    device = dr.async_get(hass).async_get(device_id)
    for domain, value in device.identifiers if device else ():
        if domain == DOMAIN and value != DOMAIN:
            return value
    return None
