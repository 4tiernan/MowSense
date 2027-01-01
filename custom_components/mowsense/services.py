"""Services. Each acts on the zone of a device, through the coordinator's commands."""

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.translation import async_translate_state

from .const import DOMAIN
from .coordinator import DEFAULT_PRODUCT_DAYS, MowSenseCoordinator
from .devices import async_get_zone_id
from .models import StartType

if TYPE_CHECKING:
    from . import MowSenseConfigEntry

ATTR_BYPASS = "bypass"
ATTR_DAYS = "days"
BYPASS = {
    "weather": StartType.FORCE_BYPASS_WEATHER,
    "all": StartType.FORCE_BYPASS_ALL,
}

type Handler = Callable[
    [MowSenseCoordinator, str, ServiceCall], Awaitable[ServiceResponse]
]


async def async_start_mow(
    hass: HomeAssistant,
    coordinator: MowSenseCoordinator,
    zone_id: str,
    start_type: StartType,
    *,
    origin: str,
) -> None:
    """Start a mow, or raise an error that names every check that blocks it."""
    result = await coordinator.async_request_start(zone_id, start_type, origin)
    if result.accepted:
        return
    reasons = ", ".join(
        async_translate_state(hass, reason.value, "sensor", DOMAIN, "status", None)
        for reason in result.blockers
    )
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="start_rejected",
        translation_placeholders={"reasons": reasons},
    )


async def _force_mow(
    coordinator: MowSenseCoordinator, zone_id: str, call: ServiceCall
) -> None:
    start_type = BYPASS[call.data[ATTR_BYPASS]]
    await async_start_mow(
        call.hass, coordinator, zone_id, start_type, origin="service"
    )


async def _just_mow(
    coordinator: MowSenseCoordinator, zone_id: str, call: ServiceCall
) -> None:
    await async_start_mow(
        call.hass, coordinator, zone_id, StartType.JUST_MOW, origin="service"
    )


async def _test_vision(
    coordinator: MowSenseCoordinator, zone_id: str, _call: ServiceCall
) -> ServiceResponse:
    return (await coordinator.async_test_vision(zone_id)).details()


# Name -> what it does and its fields besides the zone.
SERVICES: dict[str, tuple[Handler, dict[Any, Any]]] = {
    "force_mow": (
        _force_mow,
        {vol.Optional(ATTR_BYPASS, default="weather"): vol.In(list(BYPASS))},
    ),
    "just_mow": (_just_mow, {}),
    "skip_today": (lambda c, zone_id, _: c.async_skip_today(zone_id), {}),
    "reset_growth": (lambda c, zone_id, _: c.async_reset_growth(zone_id), {}),
    "record_full_mow": (lambda c, zone_id, _: c.async_record_full_mow(zone_id), {}),
    "log_product_application": (
        lambda c, zone_id, call: c.async_log_product(zone_id, call.data[ATTR_DAYS]),
        {vol.Optional(ATTR_DAYS, default=DEFAULT_PRODUCT_DAYS): vol.Coerce(float)},
    ),
    "clear_product_countdown": (
        lambda c, zone_id, _: c.async_clear_product(zone_id),
        {},
    ),
    "mark_clean_reference": (
        lambda c, zone_id, _: c.async_mark_clean_reference(zone_id),
        {},
    ),
    "test_vision": (_test_vision, {}),
}
ADMIN_SERVICES = {"test_vision"}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register every service."""
    for name, (handler, fields) in SERVICES.items():
        schema = vol.Schema({vol.Required(ATTR_DEVICE_ID): cv.string, **fields})
        action = _with_zone(hass, handler)
        if name in ADMIN_SERVICES:
            async_register_admin_service(
                hass, DOMAIN, name, action, schema, SupportsResponse.OPTIONAL
            )
        else:
            hass.services.async_register(DOMAIN, name, action, schema)


def _with_zone(
    hass: HomeAssistant, handler: Handler
) -> Callable[[ServiceCall], Awaitable[ServiceResponse]]:
    """Give a handler the coordinator and zone that a call is about."""

    async def handle(call: ServiceCall) -> ServiceResponse:
        entries: list[MowSenseConfigEntry] = hass.config_entries.async_loaded_entries(
            DOMAIN
        )
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        zone_id = async_get_zone_id(hass, call.data[ATTR_DEVICE_ID])
        if zone_id is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_zone"
            )
        return await handler(entries[0].runtime_data.coordinator, zone_id, call)

    return handle
