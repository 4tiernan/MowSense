"""HTTP access to evaluated images (spec sections 13 and 15)."""

from datetime import timedelta
from http import HTTPStatus
from typing import TYPE_CHECKING, Final

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

if TYPE_CHECKING:
    from . import MowSenseConfigEntry

SNAPSHOT_URL: Final = "/api/mowsense/snapshot/{snapshot_id}"
# Long enough to look at an alert later on the same day.
SIGNATURE_LIFETIME: Final = timedelta(hours=24)


@callback
def async_sign_snapshot(hass: HomeAssistant, snapshot_id: str) -> str:
    """Return a path that shows one image to whoever has it, until it expires."""
    path = SNAPSHOT_URL.format(snapshot_id=snapshot_id)
    return async_sign_path(hass, path, SIGNATURE_LIFETIME, use_content_user=True)


class SnapshotView(HomeAssistantView):
    """Serves the stitched image of a check to signed-in users or signed URLs."""

    url = SNAPSHOT_URL
    name = "api:mowsense:snapshot"
    requires_auth = True

    async def get(self, request: web.Request, snapshot_id: str) -> web.Response:
        """Return the image."""
        entries: list[MowSenseConfigEntry] = request.app[
            KEY_HASS
        ].config_entries.async_loaded_entries(DOMAIN)
        if entries:
            snapshots = entries[0].runtime_data.coordinator.checker.snapshots
            if record := snapshots.get(snapshot_id):
                try:
                    _, stitched = await snapshots.async_read(record)
                except OSError:
                    return web.Response(status=HTTPStatus.NOT_FOUND)
                return web.Response(
                    body=stitched,
                    content_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=3600"},
                )
        return web.Response(status=HTTPStatus.NOT_FOUND)
