"""Records: defaults, conversion and validation."""

import json
import math
import re
from collections.abc import Callable
from datetime import UTC, datetime, time
from pathlib import Path
from typing import Any

import pytest

from custom_components.mowsense import const, models
from custom_components.mowsense.models import (
    ActiveSession,
    Alert,
    ChargingBehaviour,
    DatasetMeta,
    DecisionLogEntry,
    FailurePolicy,
    LastRun,
    LogKind,
    MowSenseConfig,
    MowSenseHistory,
    MowSenseState,
    Passage,
    PassageRun,
    ReferenceMeta,
    SessionPhase,
    SnapshotMeta,
    StartType,
    ValidationError,
    ZoneState,
    validate_polygon,
)

NOW = datetime(2026, 6, 1, 8, 30, tzinfo=UTC)


def test_new_install_defaults() -> None:
    config = MowSenseConfig.from_dict(
        {
            "mowers": [{"entity_id": "lawn_mower.robot"}],
            "weather": {"source": "open_meteo"},
        }
    )
    assert config.switches.dry_run is True
    assert config.switches.master_enable is True
    assert config.switches.vacation_pause is False
    assert config.zones == []
    assert config.quiet_hours is not None
    assert (config.quiet_hours.start, config.quiet_hours.end) == (time(18), time(8))
    assert config.ollama.url is None

    mower = config.mowers[0]
    assert mower.recharge_threshold == 30
    assert mower.start_confirm_timeout_s == 120

    weather = config.weather
    assert weather.wetness_limit == 40
    assert weather.rain_probability_limit == 60
    assert weather.rain_amount_limit_mm == 1
    assert weather.frost_limit_c == 2

    routes = config.notifications
    assert routes.vision_problem.persistent
    assert routes.mower_passage_problem.persistent
    assert routes.which_zone.persistent
    assert routes.sensor_problem.persistent
    assert not routes.started_finished.persistent
    assert not routes.delayed_skipped.persistent
    assert routes.vision_problem.mobile_services == []

    assert config.retention.history_days == 30
    assert config.retention.dataset_max_mb == 1024


def test_zone_passage_and_rule_defaults(config_data: dict[str, Any]) -> None:
    del config_data["zones"][0]["start_action"]
    config = MowSenseConfig.from_dict(config_data)

    zone = config.zones[0]
    assert zone.auto_mow is False
    assert zone.start_action == []
    assert (zone.min_interval_days, zone.max_interval_days) == (2, 14)
    assert zone.typical_duration_min == 60
    assert zone.turf.growth_target_mm is None
    assert len(zone.windows) == 7
    for window in zone.windows:
        assert window is not None
        assert (window.start, window.latest_start) == (time(10), time(15))
    assert zone.vision.failure_policy is FailurePolicy.FAIL_CLOSED
    assert zone.vision.confidence_threshold == 0.70
    assert zone.vision.min_sun_elevation == 5
    assert zone.vision.min_brightness == 40

    passage = config.passages[0]
    assert passage.open_timeout_s == 60
    assert passage.transit_close_delay_s == 300
    assert passage.docked_close_delay_s == 120
    assert passage.charging is ChargingBehaviour.KEEP_OPEN
    assert passage.pre_open_battery == 80
    assert passage.open_when_unavailable is False
    assert passage.contact_inverted is False

    rule = config.occupancy_rules[0]
    assert rule.on_clear is models.ClearBehaviour.AUTO_RESUME
    assert (rule.clear_delay_min, rule.max_pause_min) == (10, 30)


def test_zone_state_defaults() -> None:
    state = ZoneState()
    assert state.soil_water_mm == 12.5
    assert state.surface_water_mm == 0
    assert state.predicted_growth_mm == 0
    assert state.last_mow is None


def test_config_round_trip(config: MowSenseConfig) -> None:
    data = json.loads(json.dumps(config.to_dict()))
    assert MowSenseConfig.from_dict(data) == config
    assert config.zones[0].polygon[0] == (0.1, 0.1)
    assert config.zones[0].created_at.utcoffset() is not None


def test_state_and_history_round_trip() -> None:
    state = MowSenseState(
        zones={
            "front": ZoneState(
                updated_at=NOW,
                last_mow=NOW,
                last_run=LastRun(ended_at=NOW, duration_min=42, full=True),
                recent_durations_min=[42.0],
                skipped_on=NOW.date(),
            )
        },
        session=ActiveSession(
            zone_id="front",
            start_type=StartType.SCHEDULED,
            phase=SessionPhase.OPENING,
            simulated=False,
            started_at=NOW,
            phase_since=NOW,
            passages=[
                PassageRun(
                    passage=Passage(
                        id="gate", name="Gate", cover_entity_id="cover.gate"
                    ),
                    open=True,
                    commanded_at=NOW,
                )
            ],
        ),
        alerts=[Alert(zone_id="front", created_at=NOW)],
    )
    history = MowSenseHistory(
        log=[
            DecisionLogEntry(
                at=NOW, kind=LogKind.EVALUATION, code="frost", data={"all": ["frost"]}
            )
        ],
        snapshots=[
            SnapshotMeta(
                zone_id="front",
                taken_at=NOW,
                raw_file="a.jpg",
                stitched_file="b.jpg",
                clear=True,
                confidence=0.9,
            )
        ],
        references=[
            ReferenceMeta(
                zone_id="front", captured_at=NOW, file="r.jpg", width=640, height=480
            )
        ],
        dataset=[
            DatasetMeta(
                zone_id="front",
                added_at=NOW,
                category=models.DatasetCategory.CLEAN,
                raw_file="a.jpg",
                stitched_file="b.jpg",
                size_bytes=123,
            )
        ],
    )
    for record in (state, history):
        data = json.loads(json.dumps(record.to_dict()))
        assert type(record).from_dict(data) == record


def test_validated_copy_is_independent(config: MowSenseConfig) -> None:
    copy = config.validated()
    copy.zones[0].start_action[0]["data"]["zone"] = "changed"
    copy.zones[0].polygon.clear()
    assert config.zones[0].start_action[0]["data"]["zone"] == "{{ zone_id }}"
    assert len(config.zones[0].polygon) == 3


def _zone(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data["zones"][0].update(changes)


def _turf(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data["zones"][0]["turf"].update(changes)


def _rule(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data["occupancy_rules"][0].update(changes)


def _passage(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data["passages"][0].update(changes)


def _mower(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data["mowers"][0].update(changes)


def _top(**changes: Any) -> Callable[[dict[str, Any]], None]:
    return lambda data: data.update(changes)


@pytest.mark.parametrize(
    ("change", "path"),
    [
        (_zone(auto_mow=True, start_action=[]), "zones[0].auto_mow"),
        (_zone(name="  "), "zones[0].name"),
        (_zone(surprise=1), "zones[0].surprise"),
        (_zone(created_at="2026-06-01T08:00:00"), "zones[0].created_at"),
        (_zone(mower_id="other"), "zones[0].mower_id"),
        (_zone(passage_ids=["other"]), "zones[0].passage_ids"),
        (_zone(passage_ids=["gate", "gate"]), "zones[0].passage_ids"),
        (_zone(camera_entity_id="sensor.camera"), "zones[0].camera_entity_id"),
        (_zone(min_interval_days=5, max_interval_days=5), "zones[0].max_interval_days"),
        (_zone(min_interval_days=-1), "zones[0].min_interval_days"),
        (_zone(min_interval_days=1.5), "zones[0].min_interval_days"),
        (_zone(growth_scale=0), "zones[0].growth_scale"),
        (_zone(growth_scale=math.nan), "zones[0].growth_scale"),
        (_zone(growth_scale="1"), "zones[0].growth_scale"),
        (_zone(auto_mow=1), "zones[0].auto_mow"),
        (_zone(windows=[None] * 6), "zones[0].windows"),
        (
            _zone(windows=[{"start": "12:00", "latest_start": "11:00"}] * 7),
            "zones[0].windows[0].latest_start",
        ),
        (_zone(polygon=[[0.1, 0.1], [0.9, 0.1]]), "zones[0].polygon"),
        (_zone(polygon=[[0, 0], [1.01, 0], [1, 1]]), "zones[0].polygon[1]"),
        (_zone(polygon=[[0, 0], [1, 0, 0], [1, 1]]), "zones[0].polygon[1]"),
        (_zone(vision={"failure_policy": "x"}), "zones[0].vision.failure_policy"),
        (_turf(t_base=20), "zones[0].turf.t_opt"),
        (_turf(t_max=20), "zones[0].turf.t_max"),
        (_turf(preset="moss"), "zones[0].turf.preset"),
        (_rule(sensor_entity_ids=[]), "occupancy_rules[0].sensor_entity_ids"),
        (
            _rule(sensor_entity_ids=["sensor.x"]),
            "occupancy_rules[0].sensor_entity_ids",
        ),
        (_rule(zone_ids=["other"]), "occupancy_rules[0].zone_ids"),
        (_rule(go_to_action_id=None), "occupancy_rules[0].go_to_action_id"),
        (_rule(go_to_action_id="other"), "occupancy_rules[0].go_to_action_id"),
        (_rule(action="pause"), "occupancy_rules[0].go_to_action_id"),
        (_passage(cover_entity_id="switch.gate"), "passages[0].cover_entity_id"),
        (_passage(pre_open_battery=101), "passages[0].pre_open_battery"),
        (_mower(entity_id=None), "mowers[0].entity_id"),
        (_mower(dock_action={"action": "x.y"}), "mowers[0].dock_action"),
        (_mower(dock_action=[{"at": NOW}]), "mowers[0].dock_action[0].at"),
        (
            _mower(
                current_zone_entity_id="sensor.zone", current_zone_template="{{ 1 }}"
            ),
            "mowers[0].current_zone_template",
        ),
        (_top(mowers=[]), "mowers"),
        (_top(weather={"source": "ha_entity"}), "weather.entity_id"),
        (_top(ollama={"url": "ftp://host"}), "ollama.url"),
        (_top(ollama={"url": "http://host:port"}), "ollama.url"),
        (
            _top(notifications={"which_zone": {"mobile_services": ["light.on"]}}),
            "notifications.which_zone.mobile_services",
        ),
    ],
)
def test_invalid_config(
    config_data: dict[str, Any], change: Callable[[dict[str, Any]], None], path: str
) -> None:
    change(config_data)
    with pytest.raises(ValidationError) as caught:
        MowSenseConfig.from_dict(config_data)
    assert caught.value.path == path


def test_duplicate_zone_ids_are_refused(config_data: dict[str, Any]) -> None:
    config_data["zones"] *= 2
    with pytest.raises(ValidationError, match="duplicate ID"):
        MowSenseConfig.from_dict(config_data)


def test_required_field(config_data: dict[str, Any]) -> None:
    del config_data["zones"][0]["turf"]["t_opt"]
    with pytest.raises(ValidationError, match=re.escape("zones[0].turf.t_opt")):
        MowSenseConfig.from_dict(config_data)


@pytest.mark.parametrize(
    ("minimum", "maximum"), [(2, 0), (0, 1), (2, 3)], ids=["disabled", "zero", "next"]
)
def test_valid_intervals(
    config_data: dict[str, Any], minimum: int, maximum: int
) -> None:
    _zone(min_interval_days=minimum, max_interval_days=maximum)(config_data)
    MowSenseConfig.from_dict(config_data)


@pytest.mark.parametrize(
    "points",
    [
        [(0, 0), (1, 0), (0, 1)],
        [(0, 0), (0.5, 0), (1, 0), (1, 1)],  # extra point on a straight edge
        [(0, 0), (1, 0), (1, 1), (0.5, 0.2), (0, 1)],  # concave
    ],
)
def test_valid_polygons(points: list[models.Point]) -> None:
    validate_polygon(points)
    validate_polygon(points[::-1])


@pytest.mark.parametrize(
    "points",
    [
        [(0, 0), (1, 1), (1, 0), (0, 1)],  # bow tie
        [(0, 0), (0.5, 0), (1, 0)],  # a line
        [(0, 0), (1, 0), (0.5, 0), (0.5, 1)],  # folds back
        [(0, 0), (1, 0), (1, 1), (0.5, 0), (0, 1)],  # touches an edge
        [(0, 0), (1, 0), (1, 1), (0, 0)],  # repeated point
        [(0, 0), (1, 0), (1, math.nan)],
        [(0, 0), (1, 0), (1, -0.1)],
    ],
)
def test_invalid_polygons(points: list[models.Point]) -> None:
    with pytest.raises(ValidationError):
        validate_polygon(points)


@pytest.mark.parametrize("name", ["../a.jpg", "a/b.jpg", "a\\b.jpg", "a", "", "..jpg"])
def test_file_names_cannot_leave_their_folder(name: str) -> None:
    with pytest.raises(ValidationError):
        ReferenceMeta(
            zone_id="front", captured_at=NOW, file=name, width=1, height=1
        ).validated()


ROOT = Path(models.__file__).parent
PURE = [Path(const.__file__), Path(models.__file__), *(ROOT / "engine").glob("**/*.py")]


@pytest.mark.parametrize("path", PURE, ids=lambda path: path.stem)
def test_no_home_assistant_imports(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import) homeassistant", source, re.MULTILINE)
