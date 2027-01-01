"""Images and the panel over HTTP (spec sections 13, 15 and 16)."""

import logging
from datetime import timedelta
from hashlib import sha256
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Final

from aiohttp import web
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import (
    KEY_HASS,
    HomeAssistantView,
    StaticPathConfig,
)
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, NAME

if TYPE_CHECKING:
    from . import MowSenseConfigEntry
    from .vision.checker import VisionChecker

_LOGGER = logging.getLogger(__name__)

SNAPSHOT_URL: Final = "/api/mowsense/snapshot/{snapshot_id}"
# Long enough to look at an alert later on the same day.
SIGNATURE_LIFETIME: Final = timedelta(hours=24)

BUNDLE: Final = Path(__file__).parent / "frontend" / "mowsense-panel.js"
BUNDLE_URL: Final = "/mowsense_static/mowsense-panel.js"
PANEL_ELEMENT: Final = "mowsense-panel"
DATA_MODULE_URL: HassKey[str] = HassKey("mowsense_module_url")

_CONTENT_TYPES: Final = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}


@callback
def async_sign_snapshot(hass: HomeAssistant, snapshot_id: str) -> str:
    """Return a path that shows one image to whoever has it, until it expires."""
    path = SNAPSHOT_URL.format(snapshot_id=snapshot_id)
    return async_sign_path(hass, path, SIGNATURE_LIFETIME, use_content_user=True)


class _ImageView(HomeAssistantView):
    """Serves one kind of image to signed-in users or signed URLs."""

    requires_auth = True
    kind: ClassVar[str]  # the image store of the checker

    async def _async_serve(self, request: web.Request, item_id: str) -> web.Response:
        """Return the last file of an item: the stitched image, if it has one."""
        entries: list[MowSenseConfigEntry] = request.app[
            KEY_HASS
        ].config_entries.async_loaded_entries(DOMAIN)
        if entries:
            checker: VisionChecker = entries[0].runtime_data.coordinator.checker
            store: Any = getattr(checker, self.kind)
            if record := store.get(item_id):
                try:
                    image = (await store.async_read(record))[-1]
                except OSError:
                    return web.Response(status=HTTPStatus.NOT_FOUND)
                suffix = store.paths(record)[-1].suffix
                return web.Response(
                    body=image,
                    content_type=_CONTENT_TYPES.get(suffix, "application/octet-stream"),
                    headers={
                        "Cache-Control": "private, max-age=3600",
                        "X-Content-Type-Options": "nosniff",
                    },
                )
        return web.Response(status=HTTPStatus.NOT_FOUND)


class SnapshotView(_ImageView):
    """The stitched image of a check."""

    url = SNAPSHOT_URL
    name = "api:mowsense:snapshot"
    kind = "snapshots"

    async def get(self, request: web.Request, snapshot_id: str) -> web.Response:
        """Return the image."""
        return await self._async_serve(request, snapshot_id)


class ReferenceView(_ImageView):
    """The raw frame of a clean reference."""

    url = "/api/mowsense/reference/{reference_id}"
    name = "api:mowsense:reference"
    kind = "references"

    async def get(self, request: web.Request, reference_id: str) -> web.Response:
        """Return the image."""
        return await self._async_serve(request, reference_id)


class DatasetView(_ImageView):
    """The stitched image of a dataset item."""

    url = "/api/mowsense/dataset/{item_id}"
    name = "api:mowsense:dataset"
    kind = "dataset"

    async def get(self, request: web.Request, item_id: str) -> web.Response:
        """Return the image."""
        return await self._async_serve(request, item_id)


IMAGE_VIEWS: Final = (SnapshotView, ReferenceView, DatasetView)


# --- The panel --------------------------------------------------------------------


def bundle_url(path: Path) -> str:
    """Return the URL of the bundle, which changes with its contents. Blocking."""
    return f"{BUNDLE_URL}?v={sha256(path.read_bytes()).hexdigest()[:16]}"


async def async_register_bundle(hass: HomeAssistant) -> None:
    """Serve the bundle. Without it there is no panel, but mowing goes on."""
    try:
        url = await hass.async_add_executor_job(bundle_url, BUNDLE)
    except OSError as err:
        _LOGGER.error("The panel is missing: %s", type(err).__name__)
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(BUNDLE_URL, str(BUNDLE), cache_headers=True)]
    )
    hass.data[DATA_MODULE_URL] = url


async def async_register_panel(hass: HomeAssistant, entry: MowSenseConfigEntry) -> None:
    """Show the panel in the sidebar of every user while the entry is loaded."""
    if (url := hass.data.get(DATA_MODULE_URL)) is None:
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=DOMAIN,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=NAME,
        sidebar_icon="mdi:robot-mower",
        module_url=url,
        require_admin=False,
    )
    entry.async_on_unload(lambda: frontend.async_remove_panel(hass, DOMAIN))
