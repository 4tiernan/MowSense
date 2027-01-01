"""Starting: checks, the schedule, obstacle checks and races."""

from datetime import date, timedelta
from typing import Any

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.mowsense.const import SwitchName
from custom_components.mowsense.control.actuator import ActuationResult
from custom_components.mowsense.models import (
    FailurePolicy,
    LogKind,
    MowSenseConfig,
    StartType,
    ValidationError,
)
from custom_components.mowsense.vision import VisionStatus

from .yard import MOWER, NOON, Yard

SCHEDULED, FORCE_WEATHER, FORCE_ALL, JUST_MOW = StartType
TODAY = date(2026, 6, 3)
FORCED = pytest.mark.parametrize("start_type", [FORCE_WEATHER, FORCE_ALL])


def _add_camera(config: MowSenseConfig) -> None:
    config.zones[0].camera_entity_id = "camera.front"


# --- The schedule ---


async def test_auto_mow_off_never_starts(yard: Yard) -> None:
    """R1 and K1: a clear result changes nothing for a zone that is turned off."""
    await yard.change(_add_camera)
    await yard.advance(minutes=30)
    assert yard.vision.checks == []
    yard.coordinator._vision_passed_at["front"] = NOON + timedelta(minutes=40)
    await yard.advance(minutes=30)
    assert yard.session is None
    result = await yard.start(SCHEDULED)
    assert result.blockers == ("auto_mow_off",)
    assert yard.calls == []


async def test_auto_mow_turned_off_during_the_check(yard: Yard) -> None:
    await yard.change(_add_camera)
    yard.vision.during = lambda: yard.coordinator.async_set_switch(
        SwitchName.AUTO_MOW, False, "front"
    )
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=10)
    assert yard.vision.checks == [("front", SCHEDULED)]
    assert yard.calls == []


async def test_scheduled_mow_with_a_camera(yard: Yard) -> None:
    await yard.change(_add_camera)
    await yard.switch("auto_mow", True)
    await yard.advance(4)
    assert yard.vision.checks == [("front", SCHEDULED)]
    assert yard.take() == ["open", "mow"]


async def test_start_at_the_planned_time(yard: Yard) -> None:
    """The check runs up to 15 minutes ahead, and the mow starts on time."""

    def change(config: MowSenseConfig) -> None:
        _add_camera(config)
        config.zones[0].auto_mow = True
        for window in config.zones[0].windows:
            window.start = window.start.replace(hour=12, minute=47)

    await yard.change(change)  # it is 12:10
    await yard.advance(minutes=20)
    assert yard.vision.checks == []
    await yard.advance(minutes=8)
    assert len(yard.vision.checks) == 1
    await yard.advance(minutes=8)
    assert yard.calls == []
    await yard.advance(minutes=1)
    assert yard.take() == ["open", "mow"]
    assert len(yard.vision.checks) == 1


async def test_no_check_while_another_check_fails(yard: Yard) -> None:
    """R10."""
    await yard.change(_add_camera)
    await yard.people("on")
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=20)
    assert yard.vision.checks == []
    await yard.people("off")
    await yard.advance(4)
    assert len(yard.vision.checks) == 1


async def test_next_zone_follows(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        back = config.validated().zones[0]
        back.id, back.name, back.order = "back", "Back lawn", 1
        config.zones[0].auto_mow = back.auto_mow = True
        config.zones.append(back)

    await yard.change(change)
    yard.state.data.zones["back"].predicted_growth_mm = 19.6
    await yard.advance(2)
    assert yard.session.zone_id == "front"
    await yard.mower("mowing")
    await yard.advance(minutes=60)
    await yard.mower("returning", "docked")
    yard.take()
    await yard.advance(minutes=2)
    await yard.advance(2)
    assert yard.take() == ["close", "open", "mow"]
    assert yard.session.zone_id == "back"


# --- Obstacle checks ---


@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_WEATHER])
@pytest.mark.parametrize(
    ("status", "policy", "starts"),
    [
        (VisionStatus.CLEAR, FailurePolicy.FAIL_CLOSED, True),
        (VisionStatus.OBSTACLE, FailurePolicy.FAIL_OPEN, False),
        (VisionStatus.FAILED, FailurePolicy.FAIL_CLOSED, False),
        (VisionStatus.FAILED, FailurePolicy.FAIL_OPEN, True),
    ],
)
async def test_vision_outcomes(
    yard: Yard,
    start_type: StartType,
    status: VisionStatus,
    policy: FailurePolicy,
    starts: bool,
) -> None:
    def change(config: MowSenseConfig) -> None:
        _add_camera(config)
        config.zones[0].vision.failure_policy = policy

    await yard.change(change)
    yard.vision.status = status
    if start_type is SCHEDULED:
        await yard.switch("auto_mow", True)
        await yard.advance(4)
    else:
        await yard.start(start_type)
    assert yard.vision.checks == [("front", start_type)]
    assert yard.take() == (["open", "mow"] if starts else [])
    obstacle = status is VisionStatus.OBSTACLE
    assert yard.zone.obstacle_blocked_on == (TODAY if obstacle else None)
    assert yard.zone.vision_failed_on == (None if starts or obstacle else TODAY)
    problems = [e.code for e in yard.sink.events if e.type == "vision_problem"]
    assert problems == ([] if status is VisionStatus.CLEAR else [f"vision_{status}"])
    await yard.advance(minutes=10)
    assert len(yard.vision.checks) == 1


async def test_vision_fails_closed_until_it_is_set_up(yard: Yard) -> None:
    """Without a server and model, nothing is asked and nothing starts."""
    yard.coordinator._vision = yard.coordinator.checker
    await yard.change(_add_camera)
    await yard.start(FORCE_WEATHER)
    assert yard.calls == []
    assert yard.session is None
    assert yard.zone.vision_failed_on == TODAY


async def test_bypass_all_skips_the_obstacle_check(yard: Yard) -> None:
    await yard.change(_add_camera)
    await yard.start(FORCE_ALL)
    assert yard.vision.checks == []
    assert yard.take() == ["open", "mow"]


@pytest.mark.parametrize("switch", ["dry_run", "vacation_pause"])
async def test_switch_during_the_obstacle_check(yard: Yard, switch: str) -> None:
    await yard.change(_add_camera)

    async def during() -> None:
        await yard.coordinator.async_set_switch(SwitchName(switch), True)

    yard.vision.during = during
    await yard.start(FORCE_WEATHER)
    assert yard.calls == []
    assert yard.session is None


# --- Forced starts ---


@FORCED
@pytest.mark.parametrize(
    ("state", "reason"),
    [
        *((s, "mower_not_docked") for s in ("mowing", "paused", "returning", "error")),
        *((s, "mower_unavailable") for s in ("unavailable", "unknown")),
    ],
)
async def test_force_needs_a_docked_mower(
    yard: Yard, start_type: StartType, state: str, reason: str
) -> None:
    """Q3."""
    await yard.mower(state)
    result = await yard.start(start_type)
    assert reason in result.blockers
    assert not result.accepted
    assert yard.calls == []


async def test_just_mow_ignores_everything_but_a_session(yard: Yard) -> None:
    """Q2."""
    await yard.switch("master_enable", False)
    await yard.switch("vacation_pause", True)
    await yard.people("on")
    await yard.mower("paused")
    assert (await yard.start(JUST_MOW)).accepted
    assert yard.take() == ["mow"]
    assert (await yard.start(JUST_MOW)).blockers == ("session_active",)


async def test_just_mow_is_rejected_during_a_drain(yard: Yard) -> None:
    await yard.mow()
    await yard.switch("master_enable", False)
    assert yard.phase == "draining"
    assert (await yard.start(JUST_MOW)).blockers == ("session_active",)


@FORCED
async def test_force_ignores_a_skip_once(yard: Yard, start_type: StartType) -> None:
    """R9: the flag stays, so the schedule still waits until tomorrow."""
    await yard.switch("auto_mow", True)
    await yard.coordinator.async_skip_today("front")
    yard.state.data.stopped_by_person_on = TODAY
    yard.zone.obstacle_blocked_on = TODAY
    await yard.advance(minutes=6)
    assert yard.calls == []
    await yard.mow(start_type)
    await yard.advance(minutes=10)
    await yard.switch("vacation_pause", True)
    await yard.mower("returning", "docked")
    await yard.advance(minutes=3)
    await yard.switch("vacation_pause", False)
    assert yard.session is None
    assert yard.zone.skipped_on == TODAY
    assert yard.zone.obstacle_blocked_on == TODAY
    yard.take()
    await yard.advance(minutes=10)
    assert yard.take() == []


async def test_product_countdown(yard: Yard) -> None:
    await yard.coordinator.async_log_product("front")
    until = yard.zone.product_until
    assert until == NOON + timedelta(days=3, minutes=10)
    assert (await yard.start(FORCE_WEATHER)).blockers == ("product_countdown",)
    await yard.coordinator.async_clear_product("front")
    assert yard.zone.product_until is None
    await yard.coordinator.async_log_product("front", 1)
    result = await yard.start(FORCE_ALL)
    assert result.accepted
    assert result.warnings == ("product_countdown",)


# --- Passages and the start ---


async def test_gate_does_not_open(yard: Yard) -> None:
    """R5 and K4: no start, the gate is closed again and people are told."""
    yard.gate_works = False
    await yard.switch("auto_mow", True)
    await yard.advance(2)
    assert yard.take() == ["open"]
    yard.gate("opening")
    await yard.advance(59)
    assert yard.take() == []
    await yard.advance(1)
    assert yard.take() == ["close"]
    assert yard.urgent() == ["passage_not_confirmed"]
    yard.gate("closed")
    await yard.settle()
    assert yard.session is None
    await yard.advance(minutes=20)
    assert yard.take() == []  # the schedule does not try again today

    yard.gate_works = True
    await yard.start(FORCE_ALL)  # but a person may
    assert yard.take() == ["open", "mow"]


async def test_every_gate_must_be_open(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        second = config.passages[0].validated()
        second.id, second.cover_entity_id = "door", "cover.door"
        config.passages.append(second)
        config.zones[0].passage_ids.append("door")

    await yard.change(change)
    await yard.start()
    assert yard.take() == ["open", "open"]
    yard.hass.states.async_set("cover.door", "opening")
    await yard.advance(60)
    assert yard.take() == ["close", "close"]
    targets = [call.data["entity_id"] for call in yard.data]
    assert targets == ["cover.gate", "cover.door"] * 2


@pytest.mark.parametrize("state", ["returning", "error", "unavailable"])
async def test_mower_changes_while_the_gate_opens(yard: Yard, state: str) -> None:
    yard.gate_works = False
    await yard.start()
    assert yard.take() == ["open"]
    await yard.mower(state)
    yard.gate("open")
    await yard.settle()
    await yard.advance(30)
    assert yard.take() == []  # neither started nor closed
    yard.gate_works = True
    await yard.mower("docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_person_starts_the_mower_while_the_gate_opens(yard: Yard) -> None:
    """The mow becomes theirs, but the mower waits for the gate."""
    yard.gate_works = False
    await yard.start()
    yard.take()
    await yard.mower("mowing")
    assert yard.take() == ["pause", "open"]
    await yard.mower("paused")
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["resume"]
    assert yard.session.start_type is None


async def test_mower_leaves_during_the_open_call(yard: Yard) -> None:
    yard.during["open"] = lambda: yard.hass.states.async_set(MOWER, "error")
    await yard.start()
    await yard.advance(minutes=5)
    assert yard.take() == ["open"]


async def test_gate_closes_before_the_start(yard: Yard) -> None:
    """The start action is not sent if the gate closes at the last moment."""
    save = yard.state.async_save
    yard.gate_works = False

    async def close_during_save() -> None:
        await save()
        if yard.phase == "starting" and yard.calls == ["open"]:
            yard.gate("closed")

    yard.state.async_save = close_during_save  # type: ignore[method-assign]
    await yard.start()
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["open", "open"]
    await yard.advance(60)
    assert yard.take() == ["close"]
    assert yard.urgent() == ["passage_not_confirmed"]


async def test_checks_are_repeated_before_the_start(yard: Yard) -> None:
    yard.gate_works = False
    await yard.switch("auto_mow", True)
    await yard.advance(2)
    await yard.people("on")
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["open", "close"]
    assert yard.urgent() == []


async def test_start_is_not_confirmed(yard: Yard) -> None:
    await yard.switch("auto_mow", True)
    await yard.advance(2)
    assert yard.take() == ["open", "mow"]
    await yard.advance(119)
    assert yard.take() == []
    await yard.advance(1)
    assert yard.take() == ["close"]
    assert yard.urgent() == ["start_not_confirmed"]
    assert yard.session is None
    await yard.advance(minutes=20)
    assert yard.take() == []  # no second try


async def test_unconfirmed_start_outside_the_dock(yard: Yard) -> None:
    await yard.start()
    await yard.mower("error")
    yard.take()
    await yard.advance(minutes=5)
    assert yard.take() == []
    assert yard.gate_state == "open"  # until the mower is home
    await yard.mower("docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_start_action_fails(yard: Yard) -> None:
    yard.hass.services.async_remove("script", "mow")
    await yard.start()
    assert yard.urgent() == ["start_failed"]
    assert yard.take() == ["open"]
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]


# --- dry_run at each point of a start ---


async def _set_dry_run(yard: Yard) -> None:
    await yard.coordinator.async_set_switch(SwitchName.DRY_RUN, True)


async def test_dry_run_before_anything_was_sent(yard: Yard) -> None:
    await yard.coordinator.async_request_start("front", FORCE_ALL, "test")
    await _set_dry_run(yard)
    await yard.settle()
    assert yard.calls == []
    assert yard.session is None


@pytest.mark.parametrize("kind", ["open", "mow"])
async def test_dry_run_right_before_a_call(yard: Yard, kind: str) -> None:
    """It turns on while the session is being saved, just before the call."""
    save, turned_on = yard.state.async_save, []

    async def slow_save() -> None:
        await save()
        sent = yard.session and yard.session.start_sent_at
        if not turned_on and (kind == "open" or sent):
            turned_on.append(True)
            await _set_dry_run(yard)

    yard.state.async_save = slow_save  # type: ignore[method-assign]
    await yard.start()
    await yard.advance(minutes=5)
    assert turned_on
    # After a real open, the drain docks to be sure and closes the gate (Q1).
    assert yard.take() == ([] if kind == "open" else ["open", "dock", "close"])
    assert yard.session is None


@pytest.mark.parametrize("during", ["open", "mow"])
async def test_dry_run_during_a_call(yard: Yard, during: str) -> None:
    yard.during[during] = lambda: _set_dry_run(yard)
    await yard.start()
    if during == "open":
        assert yard.take() == ["open", "close"]  # the mower never left (Q1)
    else:
        assert yard.take() == ["open", "mow", "dock"]
        await yard.mower("mowing")  # it leaves anyway
        assert yard.take() == ["dock"]
        await yard.mower("returning", "docked")
        await yard.advance(minutes=2)
        assert yard.take() == ["close"]
    assert yard.session is None


async def test_dry_run_while_the_gate_opens(yard: Yard) -> None:
    yard.gate_works = False
    await yard.start()
    yard.gate("opening")
    await yard.switch("dry_run", True)
    assert yard.take() == ["open", "close"]
    yard.gate("closed")
    await yard.advance(10)
    assert yard.session is None


async def test_dry_run_while_waiting_for_confirmation(yard: Yard) -> None:
    await yard.start()
    yard.take()
    await yard.switch("dry_run", True)
    assert yard.take() == ["dock"]
    await yard.advance(119)
    assert yard.take() == []  # the mower may still leave
    await yard.advance(1)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_dry_run_off_discards_the_simulation(yard: Yard) -> None:
    await yard.switch("dry_run", True)
    await yard.start()
    assert yard.session.simulated
    await yard.advance(minutes=10)
    await yard.switch("dry_run", False)
    assert yard.session is None
    await yard.advance(minutes=10)
    assert yard.calls == []


@pytest.mark.parametrize("switch", ["master_enable", "vacation_pause"])
async def test_switches_end_a_simulated_mow(yard: Yard, switch: str) -> None:
    await yard.switch("dry_run", True)
    await yard.start()
    await yard.advance(minutes=10)
    await yard.switch(switch, switch != "master_enable")
    await yard.advance(minutes=3)
    assert yard.session is None
    assert yard.calls == []


async def test_real_mow_replaces_a_simulated_one(yard: Yard) -> None:
    await yard.switch("dry_run", True)
    await yard.start()
    await yard.mower("mowing")
    assert not yard.session.simulated
    assert yard.session.start_type is None
    await yard.advance(minutes=50)
    await yard.mower("returning", "docked")
    assert yard.zone.last_mow is not None
    assert yard.calls == []


# --- Other commands ---


async def test_unknown_targets(yard: Yard) -> None:
    facade = yard.coordinator
    for call in (
        facade.async_request_start("x", FORCE_ALL, "test"),
        facade.async_skip_today("x"),
        facade.async_reset_growth("x"),
        facade.async_set_switch(SwitchName.AUTO_MOW, True),
        facade.async_test_passage("x", open_it=True),
        facade.async_assign_manual_mow("x", "front"),
        facade.async_log_product("front", 0),
        facade.async_resume_session(),
    ):
        with pytest.raises(ServiceValidationError):
            await call


async def test_auto_mow_needs_a_start_action(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.zones[0].start_action = []

    await yard.change(change)
    with pytest.raises(ValidationError):
        await yard.switch("auto_mow", True)
    assert (await yard.start(JUST_MOW)).blockers == ("start_action_missing",)


async def test_passage_test(yard: Yard) -> None:
    async def check(**values: Any) -> ActuationResult:
        return await yard.coordinator.async_test_passage("gate", **values)

    assert await check(open_it=True) is ActuationResult.SENT
    assert await check(open_it=False) is ActuationResult.SENT
    assert yard.take() == ["open", "close"]
    await yard.mower("returning")
    assert await check(open_it=False) is ActuationResult.REFUSED
    await yard.mower("docked")
    await yard.switch("dry_run", True)
    assert await check(open_it=True) is ActuationResult.SIMULATED
    await yard.switch("dry_run", False)
    await yard.mow()
    assert await check(open_it=True) is ActuationResult.REFUSED
    assert yard.take() == []


async def test_evaluations_are_logged_when_they_change(yard: Yard) -> None:
    await yard.advance(minutes=20)
    assert yard.log(LogKind.EVALUATION) == ["auto_mow_off"]
    await yard.people("on")
    await yard.advance(2)
    entry = yard.history.data.log[-1]
    assert entry.data == {"all": ["auto_mow_off", "occupied"]}
