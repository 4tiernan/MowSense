"""Access to evaluated images, the image entity and the test service."""

from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mowsense.const import DOMAIN
from custom_components.mowsense.http import async_sign_snapshot
from custom_components.mowsense.models import MowSenseConfig, StartType

from .lawn import HOSE, FakeProvider, add_camera, fake_camera, fake_provider

IMAGE = "image.front_lawn_last_check"


class Home:
    """A loaded entry with a zone that is checked for obstacles."""

    def __init__(
        self, hass: HomeAssistant, entry: MockConfigEntry, model: FakeProvider
    ) -> None:
        self.hass, self.entry, self.model = hass, entry, model

    @property
    def coordinator(self) -> Any:
        return self.entry.runtime_data.coordinator

    async def check(self) -> str:
        """Run a real check and return the ID of its picture."""
        zone = self.coordinator.config.data.zones[0]
        await self.coordinator.async_check_vision(zone, StartType.FORCE_BYPASS_WEATHER)
        await self.hass.async_block_till_done()
        return self.coordinator.checker.snapshots.records()[-1].id


@pytest.fixture
async def home(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    media_root: Path,
    config: MowSenseConfig,
    freezer: Any,
) -> AsyncGenerator[Home]:
    await hass.config.async_set_time_zone("Australia/Sydney")
    hass.config.latitude, hass.config.longitude = -34.0, 151.0
    freezer.move_to(datetime(2026, 6, 3, 2, tzinfo=UTC))  # noon
    add_camera(config.zones[0])
    hass_storage["mowsense.config"] = {
        "version": 1,
        "minor_version": 1,
        "key": "mowsense.config",
        "data": config.to_dict(),
    }
    entry = MockConfigEntry(domain=DOMAIN, title="MowSense", data={})
    entry.add_to_hass(hass)
    with fake_camera(), fake_provider() as model:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        yield Home(hass, entry, model)
        await hass.config_entries.async_unload(entry.entry_id)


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

