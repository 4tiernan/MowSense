"""Entities and services, on a real config entry."""

from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
import voluptuous as vol
import yaml
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockUser

from custom_components.mowsense import services
from custom_components.mowsense.const import DOMAIN, BlockerReason, SwitchName
from custom_components.mowsense.coordinator import (
    MowSenseCoordinator,
    StartResult,
    ZoneSnapshot,
)
from custom_components.mowsense.devices import ZONE_MODEL
from custom_components.mowsense.engine import gates
from custom_components.mowsense.models import (
    MowSenseConfig,
    ObstacleState,
    SessionPhase,
    StartType,
    ZoneState,
)
from custom_components.mowsense.vision.checker import CheckRun

NOW = datetime(2026, 6, 3, 2, tzinfo=UTC)
ZONE_ENTITIES = {
    "switch.front_lawn_auto_mow",
    "binary_sensor.front_lawn_obstacle_detected",
    "binary_sensor.front_lawn_ready_to_mow",
    "sensor.front_lawn_status",
    "sensor.front_lawn_wetness_score",
    "sensor.front_lawn_predicted_growth_mm",
    "button.front_lawn_force_mow_bypass_weather",
    "button.front_lawn_force_mow_bypass_all",
    "button.front_lawn_just_mow",
    "button.front_lawn_mark_clean_reference",
    "button.front_lawn_reset_growth",
    "image.front_lawn_last_check",
}
GLOBAL_ENTITIES = {
    "switch.mowsense_dry_run",
    "switch.mowsense_vacation_pause",
    "switch.mowsense_master_enable",
    "binary_sensor.mowsense_any_obstacle",
}


def _snapshot(
    *failing: BlockerReason, zone_id: str = "front", **changes: Any
) -> ZoneSnapshot:
    facts = gates.GateFacts(failing=frozenset(failing), dry_run=True)
    values = {
        "zone_id": zone_id,
        "evaluated_at": NOW,
        "predicted_growth_mm": 12.5,
        "simulated_growth_mm": None,
        "growth_target_mm": 19.5,
        "wetness_score": 30.0,
        "scheduled": gates.evaluate(facts, StartType.SCHEDULED),
        "planned_start": NOW,
        "next_mow": NOW,
        "next_in_line": False,
        "vision_check_due": False,
    }
    return ZoneSnapshot(**{**values, **changes})


class Home:
    """A loaded entry of which the test decides every evaluation."""

    def __init__(self, hass: HomeAssistant, entry: MockConfigEntry) -> None:
        self.hass, self.entry = hass, entry

    @property
    def data(self) -> Any:
        return self.entry.runtime_data

    async def evaluated(self, *snapshots: ZoneSnapshot) -> None:
        coordinator = self.data.coordinator
        coordinator.snapshots = {item.zone_id: item for item in snapshots}
        for listener in list(coordinator._listeners):
            listener()
        await self.hass.async_block_till_done()

    async def change(self, mutator: Any) -> None:
        await self.data.config.async_update(mutator)
        await self.hass.async_block_till_done()

    def state(self, entity_id: str) -> str:
        return self.hass.states.get(entity_id).state

    def attributes(self, entity_id: str) -> Any:
        return self.hass.states.get(entity_id).attributes

    def device(self, identifier: str) -> dr.DeviceEntry | None:
        devices = dr.async_entries_for_config_entry(
            dr.async_get(self.hass), self.entry.entry_id
        )
        wanted = {(DOMAIN, identifier)}
        return next((item for item in devices if item.identifiers == wanted), None)

    def device_id(self, identifier: str) -> str:
        return self.device(identifier).id

    def entity_ids(self) -> set[str]:
        entries = er.async_entries_for_config_entry(
            er.async_get(self.hass), self.entry.entry_id
        )
        return {item.entity_id for item in entries}

    async def act(self, domain: str, service: str, entity_id: str) -> None:
        await self.hass.services.async_call(
            domain, service, {"entity_id": entity_id}, blocking=True
        )
        await self.hass.async_block_till_done()

    async def call(self, service: str, device: str = "front", **data: Any) -> None:
        data["device_id"] = self.device_id(device)
        await self.hass.services.async_call(DOMAIN, service, data, blocking=True)


async def _add_entry(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> MockConfigEntry:
    hass_storage["mowsense.config"] = {
        "version": 1,
        "minor_version": 1,
        "key": "mowsense.config",
        "data": config.to_dict(),
    }
    hass.states.async_set("lawn_mower.robot", "docked")
    hass.states.async_set("binary_sensor.yard", "off")
    entry = MockConfigEntry(domain=DOMAIN, title="MowSense", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


@pytest.fixture
async def home(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> AsyncGenerator[Home]:
    """Return an entry with one evaluated zone."""
    await hass.config.async_set_time_zone("Australia/Sydney")
    with patch.object(MowSenseCoordinator, "async_evaluate"):
        home = Home(hass, await _add_entry(hass, hass_storage, config))
        await home.evaluated(_snapshot())
        yield home
        await hass.config_entries.async_unload(home.entry.entry_id)


# --- Entities ---


async def test_entity_ids(home: Home) -> None:
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES


async def test_entities_wait_for_the_first_evaluation(home: Home) -> None:
    await home.evaluated()
    for name in (
        "sensor.front_lawn_status",
        "sensor.front_lawn_wetness_score",
        "binary_sensor.front_lawn_ready_to_mow",
    ):
        assert home.state(name) == "unavailable"
    assert home.state("switch.front_lawn_auto_mow") == "off"


async def test_status(home: Home) -> None:
    status, ready = "sensor.front_lawn_status", "binary_sensor.front_lawn_ready_to_mow"
    assert home.state(status) == "ready"
    assert home.state(ready) == "on"
    await home.evaluated(
        _snapshot(
            BlockerReason.RAINING,
            BlockerReason.AUTO_MOW_OFF,
            weather_fallbacks={"wind": "sensor.wind"},
        )
    )
    assert home.state(status) == "auto_mow_off"  # first in the fixed order
    assert home.state(ready) == "off"
    attributes = home.attributes(status)
    assert attributes["failing_checks"] == ["auto_mow_off", "raining"]
    assert attributes["next_mow"] == NOW
    assert attributes["next_mow"].isoformat() == "2026-06-03T12:00:00+10:00"
    assert attributes["weather_fallbacks"] == {"wind": "sensor.wind"}
    assert attributes["dry_run"] is True
    assert attributes["obstacle_check_enabled"] is False
    entry = er.async_get(home.hass).async_get(status)
    assert entry.entity_category == "diagnostic"

    await home.change(
        lambda config: setattr(config.zones[0], "camera_entity_id", "camera.front")
    )
    await home.evaluated(_snapshot(next_mow=None))
    assert home.attributes(status)["obstacle_check_enabled"] is True
    assert home.attributes(status)["next_mow"] is None


@pytest.mark.parametrize("reason", list(BlockerReason))
async def test_every_reason_is_a_status(home: Home, reason: BlockerReason) -> None:
    await home.evaluated(_snapshot(reason))
    assert home.state("sensor.front_lawn_status") == reason.value


async def test_growth_and_wetness(home: Home) -> None:
    growth = "sensor.front_lawn_predicted_growth_mm"
    assert float(home.state("sensor.front_lawn_wetness_score")) == 30
    assert float(home.state(growth)) == 12.5
    assert home.attributes(growth)["unit_of_measurement"] == "mm"
    assert "simulated_growth_mm" not in home.attributes(growth)
    await home.evaluated(_snapshot(simulated_growth_mm=1.234, wetness_score=40.0))
    assert float(home.state("sensor.front_lawn_wetness_score")) == 40
    assert float(home.state(growth)) == 12.5
    assert home.attributes(growth)["simulated_growth_mm"] == 1.23


async def test_growth_uses_the_units_of_the_user(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    with patch.object(MowSenseCoordinator, "async_evaluate"):
        home = Home(hass, await _add_entry(hass, hass_storage, config))
        await home.evaluated(_snapshot(predicted_growth_mm=25.4))
        growth = "sensor.front_lawn_predicted_growth_mm"
        assert home.attributes(growth)["unit_of_measurement"] == "in"
        assert float(home.state(growth)) == pytest.approx(1)


async def test_obstacle_detected(home: Home) -> None:
    obstacle = "binary_sensor.front_lawn_obstacle_detected"
    zone = home.data.state.data.zones["front"]
    assert home.state(obstacle) == "unknown"
    zone.obstacle_check = ObstacleState(
        checked_at=NOW,
        obstacle=True,
        confidence=0.91,
        objects=["hose"],
        reasoning="A hose",
        model="some-model",
    )
    await home.evaluated(_snapshot())
    assert home.state(obstacle) == "on"
    shown = home.attributes(obstacle)
    assert {
        key: shown[key]
        for key in ("confidence", "objects", "reasoning", "checked_at", "model")
    } == {
        "confidence": 0.91,
        "objects": ["hose"],
        "reasoning": "A hose",
        "checked_at": NOW,
        "model": "some-model",
    }
    zone.obstacle_check.obstacle = False
    await home.evaluated(_snapshot())
    assert home.state(obstacle) == "off"
    zone.obstacle_check.obstacle = None  # a failed check
    await home.evaluated(_snapshot())
    assert home.state(obstacle) == "unknown"
    assert home.data.state.data.validated() == home.data.state.data


def _add_back(config: MowSenseConfig) -> None:
    draft = config.to_dict()
    zone = {**draft["zones"][0], "id": "back", "name": "Back lawn"}
    config.zones.append(type(config.zones[0]).from_dict(zone))


@pytest.mark.parametrize(
    ("front", "back", "cameras", "expected"),
    [
        (None, None, (), "off"),  # zones without a camera are never checked
        (None, None, ("front",), "unknown"),
        (False, None, ("front",), "off"),
        (False, None, ("front", "back"), "unknown"),
        (False, False, ("front", "back"), "off"),
        (True, None, ("front", "back"), "on"),
        (None, True, ("front", "back"), "on"),
    ],
)
async def test_any_obstacle(
    home: Home,
    front: bool | None,
    back: bool | None,
    cameras: tuple[str, ...],
    expected: str,
) -> None:
    def change(config: MowSenseConfig) -> None:
        _add_back(config)
        for zone in config.zones:
            zone.camera_entity_id = f"camera.{zone.id}" if zone.id in cameras else None

    await home.change(change)
    for zone_id, obstacle in (("front", front), ("back", back)):
        home.data.state.data.zones[zone_id] = ZoneState(
            obstacle_check=ObstacleState(checked_at=NOW, obstacle=obstacle)
        )
    await home.evaluated(_snapshot())
    entity_id = "binary_sensor.mowsense_any_obstacle"
    assert home.state(entity_id) == expected
    names = [n for n, on in (("Front lawn", front), ("Back lawn", back)) if on]
    assert home.attributes(entity_id)["zones"] == names


@pytest.mark.parametrize(
    ("entity_id", "name", "zone_id"),
    [
        ("switch.mowsense_dry_run", SwitchName.DRY_RUN, None),
        ("switch.mowsense_master_enable", SwitchName.MASTER_ENABLE, None),
        ("switch.mowsense_vacation_pause", SwitchName.VACATION_PAUSE, None),
        ("switch.front_lawn_auto_mow", SwitchName.AUTO_MOW, "front"),
    ],
)
async def test_switches(
    home: Home, entity_id: str, name: SwitchName, zone_id: str | None
) -> None:
    def stored() -> bool:
        config = home.data.config.data
        return getattr(config.zones[0] if zone_id else config.switches, name.value)

    original = MowSenseCoordinator.async_set_switch
    with patch.object(
        MowSenseCoordinator, "async_set_switch", autospec=True, side_effect=original
    ) as facade:
        for on in (True, False, True):
            await home.act("switch", "turn_on" if on else "turn_off", entity_id)
            assert facade.call_args.args[1:3] == (name, on)
            assert stored() is on
            assert home.state(entity_id) == ("on" if on else "off")


async def test_auto_mow_needs_a_start_action(home: Home) -> None:
    await home.change(lambda config: setattr(config.zones[0], "start_action", []))
    with pytest.raises(ServiceValidationError) as error:
        await home.act("switch", "turn_on", "switch.front_lawn_auto_mow")
    assert error.value.translation_key == "auto_mow_needs_start_action"
    assert home.state("switch.front_lawn_auto_mow") == "off"
    assert not home.data.config.data.zones[0].auto_mow


MOW_BUTTONS = {
    "button.front_lawn_force_mow_bypass_weather": StartType.FORCE_BYPASS_WEATHER,
    "button.front_lawn_force_mow_bypass_all": StartType.FORCE_BYPASS_ALL,
    "button.front_lawn_just_mow": StartType.JUST_MOW,
}


@pytest.mark.parametrize(("entity_id", "start_type"), MOW_BUTTONS.items())
async def test_mow_buttons(home: Home, entity_id: str, start_type: StartType) -> None:
    with patch.object(
        MowSenseCoordinator,
        "async_request_start",
        return_value=StartResult(session_id="x"),
    ) as facade:
        await home.act("button", "press", entity_id)
        facade.assert_awaited_once_with("front", start_type, "button")

        facade.return_value = StartResult(
            session_id=None,
            blockers=(BlockerReason.OCCUPIED, BlockerReason.SESSION_ACTIVE),
        )
        with pytest.raises(ServiceValidationError) as error:
            await home.act("button", "press", entity_id)
    assert error.value.translation_placeholders == {
        "reasons": "Lawn is occupied, A mow is already active"
    }


async def test_mow_buttons_need_a_start_action(home: Home) -> None:
    await home.change(lambda config: setattr(config.zones[0], "start_action", []))
    with patch.object(MowSenseCoordinator, "async_request_start") as facade:
        for entity_id in MOW_BUTTONS:
            assert home.state(entity_id) == "unavailable"
            await home.act("button", "press", entity_id)
    facade.assert_not_called()
    assert home.state("button.front_lawn_reset_growth") != "unavailable"


async def test_other_buttons(home: Home) -> None:
    for key in ("reset_growth", "mark_clean_reference"):
        with patch.object(MowSenseCoordinator, f"async_{key}") as facade:
            await home.act("button", "press", f"button.front_lawn_{key}")
        facade.assert_awaited_once_with("front")
    with pytest.raises(HomeAssistantError) as error:
        await home.act("button", "press", "button.front_lawn_mark_clean_reference")
    assert error.value.translation_key == "vision_not_set_up"


# --- Zones that come and go ---


async def test_zones_change(home: Home, caplog: pytest.LogCaptureFixture) -> None:
    entities = er.async_get(home.hass)
    unique_ids = {id_: entities.async_get(id_).unique_id for id_ in ZONE_ENTITIES}

    await home.change(_add_back)
    back = {item.replace("front", "back") for item in ZONE_ENTITIES}
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES | back
    assert home.state("switch.back_lawn_auto_mow") == "off"
    assert home.state("sensor.back_lawn_status") == "unavailable"
    await home.evaluated(_snapshot(), _snapshot(zone_id="back"))
    assert home.state("sensor.back_lawn_status") == "ready"

    # A new name changes what people see, but no IDs that automations use.
    await home.change(lambda config: setattr(config.zones[0], "name", "Orchard"))
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES | back
    assert {id_: entities.async_get(id_).unique_id for id_ in ZONE_ENTITIES} == (
        unique_ids
    )
    status = home.attributes("sensor.front_lawn_status")
    assert status["friendly_name"] == "Orchard Status"

    await home.change(lambda config: config.zones.pop())
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES
    assert home.device("back") is None
    assert home.hass.states.get("sensor.back_lawn_status") is None
    await home.evaluated(_snapshot())
    assert home.hass.states.get("sensor.back_lawn_status") is None

    await home.change(_add_back)  # the same ID again
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES | back
    assert home.state("switch.back_lawn_auto_mow") == "off"
    assert not [item for item in caplog.records if item.levelname == "ERROR"]


async def test_reload_keeps_entities(home: Home) -> None:
    entry = home.entry
    assert await home.hass.config_entries.async_unload(entry.entry_id)
    assert home.state("switch.mowsense_dry_run") == "unavailable"
    with pytest.raises(ServiceValidationError) as error:
        await home.call("skip_today")
    assert error.value.translation_key == "not_loaded"

    assert await home.hass.config_entries.async_setup(entry.entry_id)
    await home.hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert home.entity_ids() == ZONE_ENTITIES | GLOBAL_ENTITIES
    assert home.state("switch.mowsense_dry_run") == "on"


# --- Services ---


@pytest.mark.parametrize(
    ("service", "data", "method", "arguments"),
    [
        ("skip_today", {}, "async_skip_today", ()),
        ("reset_growth", {}, "async_reset_growth", ()),
        ("record_full_mow", {}, "async_record_full_mow", ()),
        ("log_product_application", {}, "async_log_product", (3.0,)),
        ("log_product_application", {"days": 7}, "async_log_product", (7.0,)),
        ("clear_product_countdown", {}, "async_clear_product", ()),
        ("mark_clean_reference", {}, "async_mark_clean_reference", ()),
        ("test_vision", {}, "async_test_vision", ()),
    ],
)
async def test_services(
    home: Home,
    service: str,
    data: dict[str, Any],
    method: str,
    arguments: tuple[Any, ...],
) -> None:
    with patch.object(MowSenseCoordinator, method, return_value=CheckRun()) as facade:
        await home.call(service, **data)
    facade.assert_awaited_once_with("front", *arguments)


@pytest.mark.parametrize(
    ("service", "data", "start_type"),
    [
        ("force_mow", {}, StartType.FORCE_BYPASS_WEATHER),
        ("force_mow", {"bypass": "weather"}, StartType.FORCE_BYPASS_WEATHER),
        ("force_mow", {"bypass": "all"}, StartType.FORCE_BYPASS_ALL),
        ("just_mow", {}, StartType.JUST_MOW),
    ],
)
async def test_mow_services(
    home: Home, service: str, data: dict[str, Any], start_type: StartType
) -> None:
    accepted = AsyncMock(return_value=StartResult(session_id="x"))
    with patch.object(MowSenseCoordinator, "async_request_start", accepted):
        await home.call(service, **data)
    accepted.assert_awaited_once_with("front", start_type, "service")


async def test_invalid_calls(home: Home, hass: HomeAssistant) -> None:
    other = dr.async_get(hass).async_get_or_create(
        config_entry_id=home.entry.entry_id, identifiers={("other", "front")}
    )
    assert set(hass.services.async_services()[DOMAIN]) == set(services.SERVICES)
    for name in services.SERVICES:
        for device_id in ("nonsense", other.id, home.device_id(DOMAIN)):
            with pytest.raises(ServiceValidationError) as error:
                await hass.services.async_call(
                    DOMAIN, name, {"device_id": device_id}, blocking=True
                )
            assert error.value.translation_key == "unknown_zone"
        with pytest.raises(vol.Invalid):
            await hass.services.async_call(DOMAIN, name, {}, blocking=True)
    with pytest.raises(vol.Invalid):
        await home.call("force_mow", bypass="everything")
    for days in (0, -1, 366, float("nan")):
        with pytest.raises(ServiceValidationError):
            await home.call("log_product_application", days=days)


async def test_vision_test_is_for_admins(
    home: Home, hass: HomeAssistant, hass_read_only_user: MockUser
) -> None:
    data = {"device_id": home.device_id("front")}
    with patch.object(MowSenseCoordinator, "async_test_vision") as facade:
        with pytest.raises(Unauthorized):
            await hass.services.async_call(
                DOMAIN,
                "test_vision",
                data,
                blocking=True,
                context=Context(user_id=hass_read_only_user.id),
            )
        facade.assert_not_called()
    with pytest.raises(HomeAssistantError) as error:
        await home.call("test_vision")
    assert error.value.translation_key == "vision_not_set_up"


def test_service_descriptions() -> None:
    """The form in the GUI matches what the services accept."""
    path = Path(services.__file__).with_suffix(".yaml")
    described = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert set(described) == set(services.SERVICES)
    for name, (_, fields) in services.SERVICES.items():
        shown = described[name]["fields"]
        assert set(shown) == {"device_id", *(str(key) for key in fields)}
        assert shown["device_id"]["selector"]["device"]["filter"] == {
            "integration": DOMAIN,
            "model": ZONE_MODEL,
        }
    bypass = described["force_mow"]["fields"]["bypass"]["selector"]["select"]
    assert bypass["options"] == list(services.BYPASS)


# --- Together ---


async def test_a_dry_run_from_the_dashboard(
    hass: HomeAssistant, hass_storage: dict[str, Any], config: MowSenseConfig
) -> None:
    """Nothing is patched: a button starts a session and sends no real command."""
    called: list[str] = []
    for domain, service in (("script", "mow"), ("cover", "open_cover")):
        hass.services.async_register(
            domain, service, lambda call: called.append(call.service)
        )
    home = Home(hass, await _add_entry(hass, hass_storage, config))
    assert home.state("switch.mowsense_dry_run") == "on"
    assert home.state("sensor.front_lawn_status") == "auto_mow_off"
    assert "weather_stale" in (
        home.attributes("sensor.front_lawn_status")["failing_checks"]
    )

    await home.act("button", "press", "button.front_lawn_force_mow_bypass_all")
    session = home.data.state.data.session
    assert session.simulated
    assert session.phase in (SessionPhase.STARTING, SessionPhase.MOWING)
    with pytest.raises(ServiceValidationError) as error:
        await home.call("just_mow")
    assert error.value.translation_placeholders == {
        "reasons": "A mow is already active"
    }
    assert called == []
    await hass.config_entries.async_unload(home.entry.entry_id)
