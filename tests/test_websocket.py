"""The panel's API: results, input checks and who may use it."""

import asyncio
import json
from base64 import b64decode
from collections.abc import AsyncGenerator
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.mowsense.const import SwitchName
from custom_components.mowsense.models import (
    LogKind,
    MowSenseConfig,
    StartType,
    UnassignedRun,
)
from custom_components.mowsense.vision import VisionError
from custom_components.mowsense.vision.ollama import OllamaModel
from custom_components.mowsense.websocket_api import ADMIN_COMMANDS, COMMANDS

from .home import Home
from .lawn import HOSE, SQUARE, decode, encode, picture

READ = {"subscribe", "config/get", "history/list", "references/list", "dataset/list"}
TURF = {
    "preset": "kikuyu",
    "t_base": 9,
    "t_opt": 27,
    "t_max": 39,
    "peak_mm_per_day": 7,
    "target_cut_height_mm": 45,
}
ACTION = [{"action": "script.mow", "data": {"zone": "{{ zone_id }}"}}]
# A valid request for every command. None of these IDs exist, except "front".
REQUESTS: dict[str, dict[str, Any]] = {
    "subscribe": {},
    "config/get": {},
    "history/list": {"kind": "log"},
    "references/list": {"zone_id": "front"},
    "dataset/list": {},
    "config/update": {"changes": {}},
    "zone/save": {"changes": {"name": "Back", "turf": TURF}},
    "zone/delete": {"item_id": "front"},
    "zone/reorder": {"zone_ids": ["front"]},
    "passage/save": {"changes": {"name": "Door", "cover_entity_id": "cover.door"}},
    "passage/delete": {"item_id": "gate"},
    "occupancy/save": {
        "changes": {"name": "Dog", "sensor_entity_ids": ["binary_sensor.dog"]}
    },
    "occupancy/delete": {"item_id": "kids"},
    "ollama/models": {"url": "http://ollama.local:11434"},
    "zone/action": {"zone_id": "front", "action": "skip_today"},
    "evaluate": {},
    "session/resume": {},
    "switch/set": {"switch": "vacation_pause", "on": True},
    "alert/action": {"alert_id": "x", "action": "skip_today"},
    "passage/test": {"passage_id": "gate", "open": True},
    "vision/test": {"zone_id": "front"},
    "polygon/preview": {"camera_entity_id": "camera.front"},
    "references/capture": {"zone_id": "front"},
    "references/pin": {"reference_id": "x", "pinned": True},
    "references/delete": {"reference_id": "x"},
    "history/feedback": {"snapshot_id": "x"},
    "dataset/delete": {"item_id": "x"},
}


class Panel:
    """A connection of the panel."""

    def __init__(self, home: Home, client: Any) -> None:
        self.home, self.client = home, client

    async def send(self, name: str, **fields: Any) -> dict[str, Any]:
        """Send a command and return the whole answer."""
        await self.client.send_json_auto_id({"type": f"mowsense/{name}", **fields})
        return await self.receive()

    async def receive(self) -> dict[str, Any]:
        async with asyncio.timeout(20):
            return await self.client.receive_json()

    async def ask(self, name: str, **fields: Any) -> Any:
        """Send a command that must work and return its result."""
        answer = await self.send(name, **fields)
        assert answer["success"], answer
        return answer["result"]

    async def fail(self, name: str, **fields: Any) -> dict[str, Any]:
        """Send a command that must be refused, changing no settings."""
        before = self.home.config
        answer = await self.send(name, **fields)
        assert not answer["success"], answer
        assert self.home.config is before
        return answer["error"]

    async def events(self, until: str) -> list[dict[str, Any]]:
        """Return the events of a vision test up to a state."""
        found = []
        while not found or found[-1]["state"] != until:
            found.append((await self.receive())["event"])
        return found


@pytest.fixture
async def panel(home: Home, hass_ws_client: Any) -> AsyncGenerator[Panel]:
    client = await hass_ws_client(home.hass)
    yield Panel(home, client)
    await client.close()


@pytest.fixture
async def visitor(
    home: Home, hass_ws_client: Any, hass_read_only_access_token: str
) -> AsyncGenerator[Panel]:
    """A signed-in user who is not an admin."""
    client = await hass_ws_client(home.hass, hass_read_only_access_token)
    yield Panel(home, client)
    await client.close()


# --- Access ---


def test_every_command_is_covered() -> None:
    assert set(REQUESTS) == set(COMMANDS)
    assert set(COMMANDS) - ADMIN_COMMANDS == READ


async def test_only_admins_may_do_more_than_read(visitor: Panel) -> None:
    home = visitor.home
    config, log = home.config, len(home.entry.runtime_data.history.data.log)
    for name, fields in REQUESTS.items():
        answer = await visitor.send(name, **fields)
        if name in READ:
            assert answer["success"], name
            if name == "subscribe":
                assert "overview" in (await visitor.receive())["event"]
        else:
            assert answer["error"]["code"] == "unauthorized", name
    assert home.config is config
    assert len(home.entry.runtime_data.history.data.log) == log
    assert home.model.requests == []


async def test_requests_need_their_fields(panel: Panel) -> None:
    for name, fields in REQUESTS.items():
        error = await panel.fail(name, **fields, nonsense=1)
        assert error["code"] == "invalid_format", name
        required = {k for k in fields if name != "ollama/models"}
        for missing in required:
            rest = {key: value for key, value in fields.items() if key != missing}
            error = await panel.fail(name, **rest)
            assert error["code"] == "invalid_format", (name, missing)
            error = await panel.fail(name, **{**fields, missing: {"bad": [None]}})
            assert error["code"] in ("invalid_format", "not_found"), (name, missing)


async def test_unknown_items(panel: Panel) -> None:
    for name, fields in (
        ("references/list", {"zone_id": "x"}),
        ("zone/save", {"item_id": "x", "changes": {"name": "Y"}}),
        ("zone/delete", {"item_id": "x"}),
        ("passage/save", {"item_id": "x", "changes": {"name": "Y"}}),
        ("passage/delete", {"item_id": "x"}),
        ("occupancy/save", {"item_id": "x", "changes": {"name": "Y"}}),
        ("occupancy/delete", {"item_id": "x"}),
        ("references/pin", {"reference_id": "x", "pinned": True}),
        ("references/delete", {"reference_id": "x"}),
        ("dataset/delete", {"item_id": "x"}),
    ):
        assert (await panel.fail(name, **fields))["code"] == "not_found", name
    for name, fields, key in (
        ("zone/action", {"zone_id": "x", "action": "just_mow"}, "unknown_zone"),
        ("zone/action", {"zone_id": "x", "action": "skip_today"}, "unknown_zone"),
        ("switch/set", {"switch": "auto_mow", "on": True}, "unknown_zone"),
        ("references/capture", {"zone_id": "x"}, "unknown_zone"),
        ("passage/test", {"passage_id": "x", "open": True}, "unknown_passage"),
        ("history/feedback", {"snapshot_id": "x"}, "unknown_snapshot"),
        ("session/resume", {}, "nothing_to_resume"),
    ):
        assert (await panel.fail(name, **fields))["translation_key"] == key, name


async def test_not_loaded(home: Home, panel: Panel) -> None:
    await home.hass.config_entries.async_unload(home.entry.entry_id)
    for name, fields in REQUESTS.items():
        if name != "subscribe":
            answer = await panel.send(name, **fields)
            assert answer["error"]["translation_key"] == "not_loaded", name
    await home.hass.config_entries.async_setup(home.entry.entry_id)


# --- Reading ---


async def test_subscription(home: Home, panel: Panel) -> None:
    hass = home.hass
    hass.states.async_set("lawn_mower.robot", "docked")
    assert await panel.ask("subscribe") is None
    overview = (await panel.receive())["event"]["overview"]
    assert overview["switches"]["dry_run"] is True
    assert overview["mower_state"] == "docked"
    assert overview["session"] is None
    zone = overview["zones"]["front"]
    assert "auto_mow_off" in zone["blockers"]
    assert zone["references"] == 0
    assert zone["obstacle_check_enabled"] is True

    # A change of the settings says so, and the new state follows.
    await home.coordinator.async_set_switch(SwitchName.VACATION_PAUSE, True)
    assert (await panel.receive())["event"] == {"config_changed": True}
    event = (await panel.receive())["event"]
    assert event["overview"]["switches"]["vacation_pause"] is True

    # It goes on after a reload.
    assert await hass.config_entries.async_reload(home.entry.entry_id)
    while "config_changed" not in (await panel.receive())["event"]:
        pass
    assert (await panel.receive())["event"]["overview"]["zones"]["front"] is not None


async def test_subscription_shows_sessions_and_alerts(home: Home, panel: Panel) -> None:
    home.hass.states.async_set("lawn_mower.robot", "docked")
    home.model.answer = HOSE
    snapshot_id = await home.check()
    await panel.ask("subscribe")
    overview = (await panel.receive())["event"]["overview"]
    (alert,) = overview["alerts"]
    assert alert["can_start"] is True
    assert alert["snapshot"]["id"] == snapshot_id
    assert alert["snapshot"]["objects"] == ["garden hose"]
    assert overview["zones"]["front"]["obstacle_check"]["obstacle"] is True

    home.hass.states.async_set("binary_sensor.yard", "off")
    start = StartType.FORCE_BYPASS_ALL
    await home.coordinator.async_request_start("front", start, "test")
    while (event := (await panel.receive())["event"]).get("overview") is None or (
        event["overview"]["session"] is None
    ):
        pass
    session = event["overview"]["session"]
    assert (session["zone_id"], session["simulated"]) == ("front", True)


async def test_old_alerts_are_not_shown(
    home: Home, panel: Panel, freezer: Any
) -> None:
    home.model.answer = HOSE
    await home.check()
    freezer.tick(timedelta(hours=3))  # the same day, but too late to start
    await panel.ask("subscribe")
    (alert,) = (await panel.receive())["event"]["overview"]["alerts"]
    assert alert["can_start"] is False
    freezer.tick(timedelta(hours=12))
    await panel.ask("subscribe")
    assert (await panel.receive())["event"]["overview"]["alerts"] == []


async def test_config_hides_credentials(panel: Panel, visitor: Panel) -> None:
    url = "http://user:secret@ollama.local:11434"
    await panel.ask("config/update", changes={"ollama": {"url": url}})
    result = await panel.ask("config/get")
    assert result["config"]["ollama"]["url"] == url
    assert result["presets"]["kikuyu"]["t_opt"] == 27
    result = await visitor.ask("config/get")
    assert result["config"]["ollama"]["url"] == "http://ollama.local:11434"
    assert "secret" not in str(result)


async def test_history(home: Home, panel: Panel) -> None:
    log = home.coordinator.log
    for i in range(5):
        log.add(LogKind.EVENT, f"event_{i}", zone_id="front" if i % 2 else "back")
    page = await panel.ask("history/list", kind="log", limit=2)
    assert [item["code"] for item in page["items"]] == ["event_4", "event_3"]
    assert page["more"] is True
    before = page["items"][-1]["id"]
    page = await panel.ask("history/list", kind="log", limit=2, before=before)
    assert [item["code"] for item in page["items"]] == ["event_2", "event_1"]
    page = await panel.ask("history/list", kind="log", zone_id="back")
    assert [i["code"] for i in page["items"]] == ["event_4", "event_2", "event_0"]
    assert page["more"] is False
    page = await panel.ask("history/list", kind="log", before="gone")
    assert page == {"items": [], "more": False}


async def test_feedback(home: Home, panel: Panel) -> None:
    clear = await home.check()
    home.model.answer = HOSE
    hose = await home.check()
    home.model.answer = VisionError("timeout")
    failed = await home.check()

    page = await panel.ask("history/list", kind="snapshots")
    assert [item["id"] for item in page["items"]] == [failed, hose, clear]
    assert [item["clear"] for item in page["items"]] == [None, False, True]
    assert [bool(item["alert"]) for item in page["items"]] == [True, True, False]

    result = await panel.ask("history/feedback", snapshot_id=clear)
    assert result == {"category": "clean"}
    result = await panel.ask("history/feedback", snapshot_id=hose)
    assert result == {"category": "obstacle"}
    error = await panel.fail("history/feedback", snapshot_id=hose)
    assert error["translation_key"] == "feedback_given"
    error = await panel.fail("history/feedback", snapshot_id=failed)
    assert error["translation_key"] == "no_result"

    page = await panel.ask("dataset/list")
    assert [item["category"] for item in page["items"]] == ["obstacle", "clean"]
    assert page["total_bytes"] == sum(item["size_bytes"] for item in page["items"])
    await panel.ask("dataset/delete", item_id=page["items"][0]["id"])
    page = await panel.ask("dataset/list")
    assert [item["category"] for item in page["items"]] == ["clean"]


async def test_feedback_that_cannot_be_saved(home: Home, panel: Panel) -> None:
    clear = await home.check()
    dataset = home.coordinator.checker.dataset
    with patch.object(dataset, "async_add", side_effect=OSError):
        error = await panel.fail("history/feedback", snapshot_id=clear)
    assert error["translation_key"] == "image_not_saved"
    await panel.ask("history/feedback", snapshot_id=clear)


# --- Settings ---


async def test_zones(home: Home, panel: Panel) -> None:
    saved = await panel.ask("zone/save", changes={"name": "Back", "turf": TURF})
    back = home.config.zones[1]
    assert back.id == saved["id"]
    assert (back.mower_id, back.order, back.auto_mow) == ("mower", 1, False)
    assert back.start_action == []

    changes = {"start_action": ACTION, "typical_duration_min": 30}
    await panel.ask("zone/save", item_id=back.id, changes=changes)
    back = home.config.zones[1]
    assert (back.name, back.typical_duration_min) == ("Back", 30)
    assert back.start_action == ACTION  # as entered, templates included

    await panel.ask("zone/reorder", zone_ids=[back.id, "front"])
    result = await panel.ask("config/get")
    names = [zone["name"] for zone in result["config"]["zones"]]
    assert names == ["Back", "Front lawn"]
    error = await panel.fail("zone/reorder", zone_ids=["front"])
    assert error["message"].startswith("zone_ids: ")


async def test_invalid_zone_values_are_refused(panel: Panel) -> None:
    for changes, path in (
        ({"turf": {**TURF, "t_opt": 8}}, "turf.t_opt"),
        ({"turf": {**TURF, "t_max": 27}}, "turf.t_max"),
        ({"turf": {**TURF, "target_cut_height_mm": 0}}, "turf.target_cut_height_mm"),
        ({"polygon": [[0, 0], [1, 1]]}, "polygon"),
        ({"polygon": [[0, 0], [1, 1], [1, 0], [0, 1]]}, "polygon"),
        ({"polygon": [[0, 0], [1.1, 0], [1, 1]]}, "polygon[1]"),
        ({"polygon": [[0, 0], [1, 0], [1, 1, 1]]}, "polygon[2]"),
        ({"max_interval_days": 2}, "max_interval_days"),
        ({"camera_entity_id": "light.x"}, "camera_entity_id"),
        ({"vision": {"confidence_threshold": 2}}, "vision.confidence_threshold"),
        ({"passage_ids": ["x"]}, "zones[0].passage_ids"),
        ({"start_action": [{"nonsense": 1}]}, "start_action"),
        ({"start_action": [{"action": "a.b", "data": {"x": "{{ x"}}]}, "start_action"),
        ({"start_action": "script.mow"}, "start_action"),
        ({"windows": [None]}, "windows"),
        ({"name": " "}, "name"),
        ({"id": "y"}, "id"),
        ({"auto_mow": True}, "auto_mow"),
        ({"order": 4}, "order"),
        ({"colour": "green"}, "colour"),
    ):
        error = await panel.fail("zone/save", item_id="front", changes=changes)
        assert error["code"] == "invalid_format"
        assert error["message"].startswith(f"{path}: "), (error, path)


async def test_start_action_cannot_be_removed_from_a_scheduled_zone(
    panel: Panel,
) -> None:
    await panel.ask("switch/set", switch="auto_mow", on=True, zone_id="front")
    error = await panel.fail("zone/save", item_id="front", changes={"start_action": []})
    assert "without a start action" in error["message"]
    await panel.ask("switch/set", switch="auto_mow", on=False, zone_id="front")
    await panel.ask("zone/save", item_id="front", changes={"start_action": []})
    error = await panel.fail("switch/set", switch="auto_mow", on=True, zone_id="front")
    assert error["translation_key"] == "auto_mow_needs_start_action"


async def test_deleting_a_zone_never_widens_a_rule(home: Home, panel: Panel) -> None:
    def prepare(config: MowSenseConfig) -> None:
        config.blockouts[0].zone_ids = ["front"]

    saved = await panel.ask("zone/save", changes={"name": "Back", "turf": TURF})
    await panel.ask(
        "occupancy/save",
        changes={
            "name": "Both",
            "sensor_entity_ids": ["binary_sensor.dog"],
            "zone_ids": ["front", saved["id"]],
        },
    )
    await home.entry.runtime_data.config.async_update(prepare)
    await panel.ask("zone/delete", item_id="front")
    assert [zone.name for zone in home.config.zones] == ["Back"]
    assert home.config.blockouts == []
    (rule,) = home.config.occupancy_rules  # the one that was only about it is gone
    assert (rule.name, rule.zone_ids) == ("Both", [saved["id"]])


async def test_passages(home: Home, panel: Panel) -> None:
    error = await panel.fail("passage/delete", item_id="gate")
    assert "Front lawn" in error["message"]
    await panel.ask("zone/save", item_id="front", changes={"passage_ids": []})
    await panel.ask("passage/delete", item_id="gate")
    assert home.config.passages == []
    changes = {"name": "Door", "cover_entity_id": "cover.door"}
    saved = await panel.ask("passage/save", changes=changes)
    changes = {"contact_inverted": True, "open_timeout_s": 90}
    await panel.ask("passage/save", item_id=saved["id"], changes=changes)
    (passage,) = home.config.passages
    assert (passage.name, passage.open_timeout_s) == ("Door", 90)
    for changes in ({"cover_entity_id": "light.x"}, {"open_timeout_s": 0}, {"id": "a"}):
        await panel.fail("passage/save", item_id=saved["id"], changes=changes)
    await panel.fail("passage/save", changes={"name": "No cover"})


async def test_occupancy_rules(home: Home, panel: Panel) -> None:
    changes = {"action": "pause", "go_to_action_id": None, "zone_ids": None}
    await panel.ask("occupancy/save", item_id="kids", changes=changes)
    assert home.config.occupancy_rules[0].zone_ids is None
    for changes in (
        {"sensor_entity_ids": []},
        {"sensor_entity_ids": ["light.x"]},
        {"action": "go_to"},
        {"zone_ids": []},
        {"zone_ids": ["x"]},
    ):
        await panel.fail("occupancy/save", item_id="kids", changes=changes)
    await panel.ask("occupancy/delete", item_id="kids")
    assert home.config.occupancy_rules == []


async def test_settings(home: Home, panel: Panel) -> None:
    changes = {
        "mower": {"recharge_threshold": 25, "dock_action": [{"action": "script.dock"}]},
        "quiet_hours": None,
        "blockouts": [
            {"name": "Nap", "weekdays": [0], "start": "12:00", "end": "13:00"}
        ],
        "weather": {"frost_limit_c": 3},
        "ollama": {"model": "some-model"},
        "notifications": {"started_finished": {"mobile_services": ["notify.phone"]}},
        "retention": {"history_days": 10},
    }
    await panel.ask("config/update", changes=changes)
    config = home.config
    assert config.mowers[0].id == "mower"
    assert config.mowers[0].recharge_threshold == 25
    assert config.mowers[0].go_to_actions  # fields that are not named stay
    assert config.quiet_hours is None
    assert config.blockouts[0].name == "Nap"
    assert config.weather.entity_id == "weather.home"
    assert config.weather.frost_limit_c == 3
    assert config.notifications.started_finished.mobile_services == ["notify.phone"]
    assert config.notifications.vision_problem.persistent is True
    assert config.retention.history_days == 10


async def test_invalid_settings_are_refused(home: Home, panel: Panel) -> None:
    home.hass.states.async_set("weather.daily", "sunny", {"supported_features": 1})
    for changes, path in (
        ({"switches": {"dry_run": False}}, "switches"),
        ({"zones": []}, "zones"),
        ({"mower": {"id": "x"}}, "id"),
        ({"mower": []}, "mower"),
        ({"mower": {"entity_id": "light.x"}}, "mower.entity_id"),
        ({"mower": {"go_to_actions": []}}, "occupancy_rules[0].go_to_action_id"),
        ({"mower": {"dock_action": [{"x": 1}]}}, "mower.dock_action"),
        (
            {"mower": {"go_to_actions": [{"name": "A", "action": [{"x": 1}]}]}},
            "mower.go_to_actions[0].action",
        ),
        ({"mower": {"current_zone_template": "{{ x"}}, "mower.current_zone_template"),
        ({"weather": {"entity_id": "weather.daily"}}, "weather.entity_id"),
        ({"weather": {"entity_id": "weather.gone"}}, "weather.entity_id"),
        ({"weather": {"overrides": {"wind": "light.x"}}}, "weather.overrides.wind"),
        ({"ollama": {"url": "ftp://x"}}, "ollama.url"),
        ({"notifications": {"x": {}}}, "notifications.x"),
        ({"retention": {"history_days": 0}}, "retention.history_days"),
        ({"quiet_hours": {"start": "25:00"}}, "quiet_hours.start"),
        (
            {"blockouts": [{"name": "A", "weekdays": [], "start": "1", "end": "2"}]},
            "blockouts[0]",
        ),
    ):
        error = await panel.fail("config/update", changes=changes)
        assert error["message"].startswith(path), (error, path)


async def test_ollama_models(panel: Panel) -> None:
    target = "custom_components.mowsense.websocket_api.async_list_models"
    with patch(target, return_value=[OllamaModel("a", True), OllamaModel("b", None)]):
        result = await panel.ask("ollama/models", url="http://other.local")
    assert result["error"] is None
    assert result["models"][0] == {"name": "a", "vision": True}
    with patch(target, side_effect=VisionError("connection_failed")):
        result = await panel.ask("ollama/models", url="http://other.local")
    assert result == {"models": [], "error": "connection_failed"}
    assert (await panel.fail("ollama/models"))["code"] == "invalid_format"  # none saved
    await panel.fail("ollama/models", url="file:///etc/passwd")


# --- Control ---


async def test_zone_actions(home: Home, panel: Panel, freezer: Any) -> None:
    state = home.entry.runtime_data.state.data
    for action in ("skip_today", "reset_growth", "record_full_mow", "log_product"):
        await panel.ask("zone/action", zone_id="front", action=action)
    zone = state.zones["front"]
    assert zone.skipped_on is not None
    assert zone.last_mow is not None
    first = zone.product_until
    await panel.ask("zone/action", zone_id="front", action="log_product", days=1.5)
    assert first - zone.product_until == timedelta(days=1.5)
    await panel.ask("zone/action", zone_id="front", action="clear_product")
    assert zone.product_until is None
    for days in (0, -1, 400, "3", True):
        fields = {"zone_id": "front", "action": "log_product", "days": days}
        await panel.fail("zone/action", **fields)

    run = UnassignedRun(id="run", ended_at=zone.last_mow, duration_min=60)
    state.unassigned_runs.append(run)
    await panel.fail("zone/action", zone_id="front", action="assign_manual_mow")
    fields = {"zone_id": "front", "action": "assign_manual_mow", "run_id": "run"}
    await panel.ask("zone/action", **fields)
    assert state.unassigned_runs == []
    assert zone.last_run.duration_min == 60
    await panel.fail("zone/action", **fields)


async def test_evaluate(home: Home, panel: Panel, freezer: Any) -> None:
    before = home.coordinator.snapshots["front"].evaluated_at
    freezer.tick(60)
    await panel.ask("evaluate")
    snapshot = home.coordinator.snapshots["front"]
    assert snapshot.evaluated_at - before >= timedelta(seconds=60)
    await panel.ask("subscribe")
    event = (await panel.receive())["event"]
    status = event["overview"]["zones"]["front"]
    assert status["evaluated_at"] == snapshot.evaluated_at.isoformat()


async def test_starts(home: Home, panel: Panel) -> None:
    fields = {"zone_id": "front", "action": "force_mow_bypass_all"}
    result = await panel.ask("zone/action", **fields)
    assert result["accepted"] is False
    assert "mower_unavailable" in result["blockers"]
    home.hass.states.async_set("lawn_mower.robot", "docked")
    home.hass.states.async_set("binary_sensor.yard", "off")
    await panel.ask("zone/action", zone_id="front", action="log_product")
    result = await panel.ask("zone/action", **fields)
    assert result["accepted"] is True
    assert result["warnings"] == ["product_countdown"]
    result = await panel.ask("zone/action", zone_id="front", action="just_mow")
    assert result["blockers"] == ["session_active"]


async def test_switches(home: Home, panel: Panel) -> None:
    await panel.ask("switch/set", switch="dry_run", on=False)
    assert home.config.switches.dry_run is False
    await panel.fail("switch/set", switch="nonsense", on=False)
    await panel.fail("switch/set", switch="dry_run", on="yes")


async def test_alert_actions(home: Home, panel: Panel) -> None:
    home.model.answer = HOSE
    await home.check()
    (alert,) = home.entry.runtime_data.state.data.alerts
    result = await panel.ask("alert/action", alert_id="x", action="skip_today")
    assert result == {"reply": "alert_unknown"}
    await panel.fail("alert/action", alert_id=alert.id, action="nonsense")
    result = await panel.ask("alert/action", alert_id=alert.id, action="mark_clean")
    assert result == {"reply": "alert_clean_waiting"}
    result = await panel.ask("alert/action", alert_id=alert.id, action="mow_anyway")
    assert result == {"reply": "alert_used"}
    page = await panel.ask("history/list", kind="snapshots")
    assert page["items"][0]["feedback"] == "false_positive"
    assert page["items"][0]["alert"] is None


async def test_passage_test_obeys_dry_run(
    home: Home, panel: Panel, hass: HomeAssistant
) -> None:
    calls: list[str] = []
    for service in ("open_cover", "close_cover"):
        hass.services.async_register(
            "cover", service, lambda call: calls.append(call.service)
        )
    hass.states.async_set("lawn_mower.robot", "docked")
    for open_it in (True, False):
        result = await panel.ask("passage/test", passage_id="gate", open=open_it)
        assert result == {"result": "simulated"}
    assert calls == []
    await panel.ask("switch/set", switch="dry_run", on=False)
    for open_it in (True, False):
        result = await panel.ask("passage/test", passage_id="gate", open=open_it)
        assert result == {"result": "sent"}
    assert calls == ["open_cover", "close_cover"]
    hass.states.async_set("lawn_mower.robot", "returning")
    result = await panel.ask("passage/test", passage_id="gate", open=False)
    assert result == {"result": "refused"}


# --- Vision ---


async def test_vision_test(home: Home, panel: Panel) -> None:
    home.model.answer = HOSE
    await panel.ask("vision/test", zone_id="front")
    running, done = await panel.events("done")
    assert running == {"state": "running"}
    assert (done["status"], done["objects"]) == ("obstacle", ["garden hose"])
    assert done["image"].startswith("data:image/jpeg;base64,")
    state = home.entry.runtime_data.state.data
    assert state.zones["front"].obstacle_check is None
    assert state.alerts == []
    assert home.coordinator.checker.snapshots.records() == []

    await panel.ask("vision/test", zone_id="x")
    (event,) = await panel.events("error")
    assert event["error"] == "unknown_zone"


async def test_vision_test_waits_and_can_be_cancelled(home: Home, panel: Panel) -> None:
    home.model.gate = asyncio.Event()
    first = home.hass.async_create_task(home.check())
    await home.model.asked.wait()
    await panel.ask("vision/test", zone_id="front")
    assert (await panel.receive())["event"] == {"state": "queued"}
    await panel.ask("vision/test", zone_id="front")
    assert (await panel.receive())["event"]["error"] == "vision_busy"
    await panel.client.send_json_auto_id({"type": "unsubscribe_events"})
    await panel.receive()  # which needs a subscription
    home.model.gate.set()
    await first
    assert (await panel.receive())["event"] == {"state": "running"}
    assert (await panel.receive())["event"]["status"] == "clear"

    # Leaving the page stops a test, so that it does not block others.
    home.model.gate = asyncio.Event()
    answer = await panel.send("vision/test", zone_id="front")
    assert (await panel.receive())["event"] == {"state": "running"}
    await panel.client.send_json_auto_id(
        {"type": "unsubscribe_events", "subscription": answer["id"]}
    )
    assert (await panel.receive())["success"]
    home.model.gate = None
    await panel.ask("vision/test", zone_id="front")
    assert (await panel.events("done"))[0]["state"] == "running"


async def test_polygon_preview(home: Home, panel: Panel) -> None:
    fields = {"camera_entity_id": "camera.front"}
    frame = await panel.ask("polygon/preview", **fields)
    assert (frame["width"], frame["height"]) == (400, 300)
    masked = await panel.ask(
        "polygon/preview", **fields, polygon=[list(point) for point in SQUARE]
    )
    assert (masked["width"], masked["height"]) == (400, 300)  # of the camera
    assert masked["image"] != frame["image"]
    home.camera.frame = encode(picture((4000, 3000)))
    frame = await panel.ask("polygon/preview", **fields)
    assert (frame["width"], frame["height"]) == (4000, 3000)
    image = decode(b64decode(frame["image"].partition(",")[2]))
    assert image.size == (1600, 1200)

    for polygon in ([[0, 0], [1, 1]], [[0, 0], [2, 0], [1, 1]], [[0], [1], [2]]):
        await panel.fail("polygon/preview", **fields, polygon=polygon)
    await panel.fail("polygon/preview", camera_entity_id="light.x")
    home.camera.frame = b"nonsense"
    error = await panel.fail("polygon/preview", **fields)
    assert error["translation_key"] == "image_unreadable"


async def test_references(home: Home, panel: Panel) -> None:
    await panel.ask("references/capture", zone_id="front")
    (item,) = await panel.ask("references/list", zone_id="front")
    assert (item["width"], item["height"], item["pinned"]) == (400, 300, False)
    assert item["mismatched"] is None
    for size, mismatched in (([800, 600], False), ([1600, 900], True)):
        fields = {"zone_id": "front", "frame_size": size}
        (item,) = await panel.ask("references/list", **fields)
        assert item["mismatched"] is mismatched
    await panel.fail("references/list", zone_id="front", frame_size=[0, 0])
    await panel.ask("references/pin", reference_id=item["id"], pinned=True)
    (item,) = await panel.ask("references/list", zone_id="front")
    assert item["pinned"] is True
    await panel.ask("references/delete", reference_id=item["id"])
    assert await panel.ask("references/list", zone_id="front") == []


# --- The browser tests of the panel ---


def assert_same_shape(real: Any, sample: Any, path: str) -> None:
    """Check that a made-up answer has the fields of a real one."""
    if isinstance(real, dict) and isinstance(sample, dict):
        assert sample.keys() == real.keys(), path
        for key, value in real.items():
            assert_same_shape(value, sample[key], f"{path}.{key}")
    elif isinstance(real, list) and isinstance(sample, list):
        for item in sample if real else []:
            assert_same_shape(real[0], item, f"{path}[]")
    elif real is not None and sample is not None:
        numbers = isinstance(real, (int, float)) and isinstance(sample, (int, float))
        assert type(real) is type(sample) or numbers, path


async def test_browser_tests_use_real_answers(home: Home, panel: Panel) -> None:
    """The panel is tested with ``fixtures.json`` in place of this API."""
    file = Path(__file__).parents[1] / "frontend" / "test" / "fixtures.json"
    text = await home.hass.async_add_executor_job(file.read_text, "utf-8")
    samples = json.loads(text)
    config = samples["config/get"]["config"]
    assert MowSenseConfig.from_dict(config).to_dict() == config

    home.hass.states.async_set("lawn_mower.robot", "docked")
    home.hass.states.async_set("binary_sensor.yard", "off")
    clear = await home.check()
    home.model.answer = HOSE
    await home.check()
    state = home.entry.runtime_data.state.data
    await panel.ask("zone/action", zone_id="front", action="record_full_mow")
    ended_at = state.zones["front"].last_mow
    run = UnassignedRun(id="run", ended_at=ended_at, duration_min=60)
    state.unassigned_runs.append(run)
    await panel.ask("references/capture", zone_id="front")

    async def compare(name: str, sample: str = "", **fields: Any) -> None:
        answer = await panel.ask(name, **fields)
        assert_same_shape(answer, samples.pop(sample or name), sample or name)

    answer, sample = await panel.ask("config/get"), samples.pop("config/get")
    real_presets, some = answer.pop("presets"), sample.pop("presets")
    assert some == {name: real_presets[name] for name in some}
    assert_same_shape(answer, sample, "config/get")
    await compare("history/list", "history/list snapshots", kind="snapshots")
    await compare("history/feedback", snapshot_id=clear)
    await compare("dataset/list")
    await compare("references/list", zone_id="front", frame_size=[1600, 900])
    await compare("polygon/preview", camera_entity_id="camera.front")
    await compare("passage/test", passage_id="gate", open=True)
    target = "custom_components.mowsense.websocket_api.async_list_models"
    with patch(target, return_value=[OllamaModel("a", True)]):
        await compare("ollama/models", url="http://ollama.local")
    await panel.ask("vision/test", zone_id="front")
    *_, done = await panel.events("done")
    assert_same_shape(done, samples.pop("vision/test"), "vision/test")
    just_mow = {"zone_id": "front", "action": "just_mow"}
    await compare("zone/action", "zone/action just_mow", **just_mow)
    await panel.ask("zone/action", **just_mow)  # refused
    with patch.object(home.coordinator.sessions, "async_resume", return_value=None):
        await compare("session/resume")
    await panel.ask("subscribe")
    event = (await panel.receive())["event"]
    real = event["overview"].pop("zones")["front"]
    for zone in samples["subscribe"]["overview"].pop("zones").values():
        assert zone["weather_fallbacks"].keys() <= {"temperature"}  # any sensor
        zone["weather_fallbacks"] = real["weather_fallbacks"]
        assert_same_shape(real, zone, "zones")
    assert event["overview"]["session"]
    assert event["overview"]["alerts"][0]["snapshot"]
    assert event["overview"]["unassigned_runs"]
    assert_same_shape(event, samples.pop("subscribe"), "subscribe")
    await compare("alert/action", alert_id="x", action="skip_today")
    log = samples["history/list log"]["items"]
    found = (await panel.ask("history/list", kind="log"))["items"]
    data = {(item["kind"], item["code"]): item["data"] for item in found}
    for item in log:  # the data depends on the code
        if real := data.get((item["kind"], item["code"])):
            assert_same_shape(real, item["data"], item["code"])
        item["data"] = found[0]["data"]
    await compare("history/list", "history/list log", kind="log")
    assert not samples  # all compared
