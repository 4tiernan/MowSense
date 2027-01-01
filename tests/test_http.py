"""Access to evaluated images, the image entity and the test service."""

from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

from homeassistant.components import frontend
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

from custom_components.mowsense.const import DOMAIN
from custom_components.mowsense.http import (
    BUNDLE,
    async_sign_snapshot,
    bundle_url,
)
from custom_components.mowsense.models import DatasetCategory

from .home import Home
from .lawn import HOSE, encode, picture

IMAGE = "image.front_lawn_last_check"


async def test_snapshot_access(
    home: Home, hass_client: Any, hass_client_no_auth: Any, freezer: Any
) -> None:
    first, second = await home.check(), await home.check()
    path = f"/api/mowsense/snapshot/{first}"
    signed_in, anyone = await hass_client(), await hass_client_no_auth()

    response = await signed_in.get(path)
    assert response.status == 200
    assert response.content_type == "image/jpeg"
    assert await response.read() == home.model.requests[0].images[0]
    assert (await signed_in.get("/api/mowsense/snapshot/nonsense")).status == 404

    assert (await anyone.get(path)).status == 401
    assert (await anyone.get(f"{path}?authSig=nonsense")).status == 401
    signed = async_sign_snapshot(home.hass, first)
    response = await anyone.get(signed)
    assert response.status == 200
    assert await response.read() == home.model.requests[0].images[0]
    # A signature is for exactly one picture.
    assert (await anyone.get(signed.replace(first, second))).status == 401
    freezer.tick(timedelta(hours=25))
    assert (await anyone.get(signed)).status == 401


async def test_deleted_snapshot(home: Home, hass_client: Any) -> None:
    snapshot_id = await home.check()
    client = await hass_client()
    snapshots = home.coordinator.checker.snapshots
    raw, stitched = snapshots.paths(snapshots.get(snapshot_id))
    await home.hass.async_add_executor_job(stitched.unlink)
    url = f"/api/mowsense/snapshot/{snapshot_id}"
    assert (await client.get(url)).status == 404
    await snapshots.async_delete({snapshot_id})
    assert (await client.get(url)).status == 404
    assert not await home.hass.async_add_executor_job(raw.exists)


async def test_last_check_image(home: Home, hass_client: Any) -> None:
    hass, client = home.hass, await hass_client()
    assert hass.states.get(IMAGE).state == "unknown"
    url = f"/api/image_proxy/{IMAGE}"
    assert (await client.get(url)).status == 500  # there is none yet

    snapshot_id = await home.check()
    zone = home.entry.runtime_data.state.data.zones["front"]
    assert hass.states.get(IMAGE).state == zone.last_image_at.isoformat()
    await home.coordinator.checker.snapshots.async_delete({snapshot_id})
    response = await client.get(url)
    assert response.status == 200
    assert await response.read() == home.model.requests[0].images[0]


async def test_obstacle_reaches_the_entities(home: Home) -> None:
    sensor = "binary_sensor.front_lawn_obstacle_detected"
    assert home.hass.states.get(sensor).state == "unknown"
    home.model.answer = HOSE
    await home.check()
    assert home.hass.states.get(sensor).state == "on"
    assert home.hass.states.get(sensor).attributes["objects"] == ["garden hose"]
    assert home.hass.states.get("binary_sensor.mowsense_any_obstacle").state == "on"


async def test_vision_service_responds(home: Home) -> None:
    home.model.answer = HOSE
    registry = dr.async_get(home.hass)
    device = next(
        item
        for item in dr.async_entries_for_config_entry(registry, home.entry.entry_id)
        if (DOMAIN, "front") in item.identifiers
    )
    response = await home.hass.services.async_call(
        DOMAIN,
        "test_vision",
        {"device_id": device.id},
        blocking=True,
        return_response=True,
    )
    assert response["status"] == "obstacle"
    assert response["objects"] == ["garden hose"]
    assert home.coordinator.checker.snapshots.records() == []
    state = home.hass.states.get("binary_sensor.front_lawn_obstacle_detected")
    assert state.state == "unknown"



async def test_every_image_needs_a_user_or_a_signature(
    home: Home, hass_client: Any, hass_client_no_auth: Any
) -> None:
    checker = home.coordinator.checker
    snapshot_id = await home.check()
    await checker.async_confirm(snapshot_id)
    await home.coordinator.async_mark_clean_reference("front")
    signed_in, anyone = await hass_client(), await hass_client_no_auth()
    (reference,) = checker.references.records()
    confirmed = checker.dataset.records()[0]
    assert confirmed.category is DatasetCategory.CLEAN
    for path, kind, body in (
        (f"reference/{reference.id}", "image/png", encode(picture())),
        (f"dataset/{confirmed.id}", "image/jpeg", home.model.requests[0].images[0]),
    ):
        url = f"/api/mowsense/{path}"
        assert (await anyone.get(url)).status == 401
        response = await signed_in.get(url)
        assert response.status == 200
        assert response.content_type == kind
        assert await response.read() == body
        signed = frontend_sign(home.hass, url)
        assert (await anyone.get(signed)).status == 200
        other = signed.replace(path.partition("/")[2], "other")
        assert (await anyone.get(other)).status == 401
        assert (await signed_in.get(f"{url}x")).status == 404


def frontend_sign(hass: HomeAssistant, path: str) -> str:
    """Sign a path like the command that the panel uses."""
    return async_sign_path(hass, path, timedelta(seconds=30), use_content_user=True)


# --- The panel ---


async def test_panel_is_shown_while_loaded(
    home: Home, hass_client_no_auth: Any
) -> None:
    hass = home.hass
    panel = hass.data[frontend.DATA_PANELS]["mowsense"].to_response()
    assert panel["title"] == "MowSense"
    assert panel["require_admin"] is False
    url = panel["config"]["_panel_custom"]["module_url"]
    assert url == await hass.async_add_executor_job(bundle_url, BUNDLE)

    # The bundle itself has no secrets, and browsers load it without a token.
    response = await (await hass_client_no_auth()).get(url)
    assert response.status == 200
    assert "javascript" in response.content_type
    assert "max-age" in response.headers["Cache-Control"]
    assert await response.read() == await hass.async_add_executor_job(BUNDLE.read_bytes)

    assert await hass.config_entries.async_reload(home.entry.entry_id)
    assert "mowsense" in hass.data[frontend.DATA_PANELS]
    assert await hass.config_entries.async_unload(home.entry.entry_id)
    assert "mowsense" not in hass.data[frontend.DATA_PANELS]
    assert await hass.config_entries.async_setup(home.entry.entry_id)


def test_bundle_url_follows_its_contents(tmp_path: Path) -> None:
    bundle = tmp_path / "mowsense-panel.js"
    bundle.write_text("one")
    first = bundle_url(bundle)
    assert first == bundle_url(bundle)
    bundle.write_text("two")
    assert bundle_url(bundle) != first
    assert first.partition("?v=")[0] == bundle_url(bundle).partition("?v=")[0]


async def test_missing_bundle_does_not_stop_mowsense(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    with patch("custom_components.mowsense.http.BUNDLE", tmp_path / "missing.js"):
        assert await async_setup_component(hass, DOMAIN, {})
    assert "/mowsense_static" not in str(hass.http.app.router.resources())
