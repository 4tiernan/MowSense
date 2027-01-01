"""The buttons of notifications, as tapped on a phone."""

from collections.abc import AsyncGenerator
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from custom_components.mowsense.alerts import EVENT_TAP, AlertAction, AlertReply
from custom_components.mowsense.const import BlockerReason
from custom_components.mowsense.models import (
    Alert,
    ClearBehaviour,
    DatasetCategory,
    FailurePolicy,
    LogKind,
    MowSenseConfig,
    StartType,
    UnassignedRun,
)
from custom_components.mowsense.notify import Button, encode_button
from custom_components.mowsense.vision import VisionError

from .lawn import HOSE, FakeProvider, add_camera, answer, fake_camera, fake_provider
from .yard import Yard

TODAY = date(2026, 6, 3)
MOW, SKIP, CLEAN = AlertAction


class Blocked(Yard):
    """A yard in which a garden hose was found at 12:10."""

    model: FakeProvider

    @property
    def alert(self) -> Alert:
        return self.state.data.alerts[-1]

    async def use(self, action: AlertAction, alert: Alert | None = None) -> AlertReply:
        reply = await self.coordinator.alerts.async_use(
            (alert or self.alert).id, action, "test"
        )
        await self.settle()
        return reply

    async def tap(self, button: Button, target: str) -> None:
        self.hass.bus.async_fire(EVENT_TAP, {"action": encode_button(button, target)})
        await self.settle()

    def reasons(self) -> list[str]:
        return self.sink.events[-1].data["reasons"]


@pytest.fixture
async def blocked(media_root: Path, yard: Yard) -> AsyncGenerator[Blocked]:
    yard.__class__ = Blocked
    with fake_camera(), fake_provider() as model:
        yard.model = model
        model.answer = HOSE
        yard.coordinator._vision = yard.coordinator.checker

        def change(config: MowSenseConfig) -> None:
            add_camera(config.zones[0])
            config.zones[0].auto_mow = True

        await yard.change(change)
        await yard.advance(4)
        assert yard.zone.obstacle_blocked_on == TODAY
        assert yard.calls == []
        yield yard


# --- Mow Anyway and Skip Today ---


async def test_mow_anyway(blocked: Blocked) -> None:
    alert = blocked.alert
    await blocked.tap(Button.MOW_ANYWAY, alert.id)
    assert blocked.take() == ["open", "mow"]
    assert blocked.session.start_type is StartType.FORCE_BYPASS_ALL
    assert blocked.zone.obstacle_blocked_on == TODAY  # for this run only
    assert len(blocked.model.requests) == 1


async def test_repeated_taps(blocked: Blocked) -> None:
    """R20: an alert works once, also for its other buttons and at the same time."""
    alert = blocked.alert
    for button in (Button.MOW_ANYWAY, Button.MOW_ANYWAY, Button.MARK_CLEAN):
        blocked.hass.bus.async_fire(
            EVENT_TAP, {"action": encode_button(button, alert.id)}
        )
    await blocked.settle()
    assert blocked.take() == ["open", "mow"]
    await blocked.mower("mowing")
    await blocked.advance(minutes=50)
    await blocked.mower("returning", "docked")
    await blocked.advance(minutes=3)
    blocked.take()
    await blocked.tap(Button.MOW_ANYWAY, alert.id)
    assert await blocked.use(SKIP) is AlertReply.USED
    assert blocked.calls == []
    assert blocked.zone.skipped_on is None
    assert blocked.coordinator.checker.references.records() == []
    assert blocked.log(LogKind.EVENT).count("alert_used") == 4


async def test_taps_survive_a_restart(blocked: Blocked) -> None:
    await blocked.use(SKIP)
    alert_id = blocked.alert.id
    await blocked.restart()
    await blocked.tap(Button.MOW_ANYWAY, alert_id)
    assert blocked.calls == []


async def test_mow_anyway_expires(blocked: Blocked) -> None:
    """R20: 2 hours, and then it only says so."""
    first = blocked.alert
    await blocked.advance(minutes=119)
    assert blocked.coordinator.alerts._may_start(first)
    await blocked.advance(minutes=2)
    assert await blocked.use(MOW) is AlertReply.EXPIRED
    assert blocked.sink.events[-1].code == "alert_expired"
    assert blocked.calls == []


async def test_rejected_start_can_be_tried_again(blocked: Blocked) -> None:
    await blocked.people("on")
    assert await blocked.use(MOW) is AlertReply.START_REJECTED
    assert blocked.reasons() == ["occupied"]
    assert blocked.sink.events[-1].data["buttons"]
    await blocked.people("off")
    assert await blocked.use(MOW) is AlertReply.MOW_STARTED
    assert blocked.take() == ["open", "mow"]


async def test_older_alert_after_a_newer_check(blocked: Blocked) -> None:
    """R20: an old tap neither uses a newer alert nor mows in spite of it."""
    old = blocked.alert
    await blocked.advance(minutes=5)
    await blocked.start(StartType.FORCE_BYPASS_WEATHER)
    new = blocked.alert
    assert new.id != old.id
    assert await blocked.use(MOW, old) is AlertReply.EXPIRED
    assert blocked.calls == []
    assert not new.used
    assert await blocked.use(MOW, new) is AlertReply.MOW_STARTED


async def test_alert_of_a_dry_run_never_mows_for_real(blocked: Blocked) -> None:
    blocked.zone.obstacle_blocked_on = None
    await blocked.switch("dry_run", True)
    await blocked.advance(4)
    alert = blocked.alert
    assert alert.simulated
    await blocked.switch("dry_run", False)
    assert await blocked.use(MOW) is AlertReply.EXPIRED
    await blocked.switch("dry_run", True)
    alert.used = False
    assert await blocked.use(MOW) is AlertReply.MOW_STARTED
    assert blocked.session.simulated
    assert blocked.calls == []


async def test_skip_today(blocked: Blocked) -> None:
    await blocked.tap(Button.SKIP_TODAY, blocked.alert.id)
    assert blocked.zone.skipped_on == TODAY
    assert blocked.sink.events[-1].code == "alert_skipped"
    assert not blocked.sink.events[-1].data["buttons"]
    assert await blocked.use(MOW) is AlertReply.USED
    assert blocked.calls == []


async def test_skip_today_means_the_day_of_the_alert(blocked: Blocked) -> None:
    alert = blocked.alert
    blocked.freezer.tick(timedelta(hours=13))
    assert await blocked.use(SKIP, alert) is AlertReply.EXPIRED
    assert blocked.zone.skipped_on is None


@pytest.mark.parametrize(
    "action",
    [None, 5, "", "REPLY", "MOWSENSE_", "MOWSENSE_MOW_", "MOWSENSE_EAT_x", "MOWSENSE"],
)
async def test_other_taps_are_ignored(blocked: Blocked, action: Any) -> None:
    blocked.hass.bus.async_fire(EVENT_TAP, {"action": action})
    await blocked.tap(Button.MOW_ANYWAY, "0" * 32)
    await blocked.tap(Button.ZONE, "nonsense")
    await blocked.tap(Button.RESUME, "nonsense")
    assert blocked.calls == []
    assert not blocked.alert.used


# --- Mark as Clean ---


async def test_mark_as_clean_mows(blocked: Blocked) -> None:
    await blocked.tap(Button.MARK_CLEAN, blocked.alert.id)
    assert blocked.take() == ["open", "mow"]
    assert blocked.session.start_type is StartType.SCHEDULED
    assert blocked.zone.obstacle_blocked_on is None
    assert blocked.zone.obstacle_check.obstacle is False
    checker = blocked.coordinator.checker
    (snapshot,) = checker.snapshots.records()
    (reference,) = checker.references.records()
    (item,) = checker.dataset.records()
    raw, stitched = await checker.snapshots.async_read(snapshot)
    assert await checker.references.async_read(reference) == [raw]
    assert item.category is DatasetCategory.FALSE_POSITIVE
    assert await checker.dataset.async_read(item) == [raw, stitched]
    assert blocked.sink.events[-1].code in ("alert_clean_started", "started")


@pytest.mark.parametrize(
    "reason", ["auto_mow_off", "raining", "blockout", "frost", "occupied", "skipped"]
)
async def test_mark_as_clean_obeys_every_other_check(
    blocked: Blocked, reason: str
) -> None:
    """R1 and K1: it stands in for the obstacle check and for nothing else."""
    match reason:
        case "auto_mow_off":
            await blocked.switch("auto_mow", False)
        case "raining":
            blocked.set_weather("rainy")
            await blocked.advance(4)
        case "blockout":

            def change(config: MowSenseConfig) -> None:
                config.quiet_hours.start = config.quiet_hours.start.replace(hour=12)

            await blocked.change(change)
        case "frost":
            limit = lambda config: setattr(config.weather, "frost_limit_c", 30)  # noqa: E731
            await blocked.change(limit)
        case "occupied":
            await blocked.people("on")
        case "skipped":
            await blocked.coordinator.async_skip_today("front")
            reason = "skipped_today"
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_WAITING
    assert reason in blocked.reasons()
    assert blocked.calls == []
    assert blocked.session is None
    assert len(blocked.coordinator.checker.references.records()) == 1


async def test_mark_as_clean_after_the_latest_start(blocked: Blocked) -> None:
    def change(config: MowSenseConfig) -> None:
        for window in config.zones[0].windows:
            window.latest_start = window.latest_start.replace(hour=12, minute=30)

    await blocked.change(change)
    await blocked.advance(minutes=60)
    assert blocked.coordinator.snapshots["front"].scheduled.has(
        BlockerReason.OUTSIDE_WINDOW
    )
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_STARTED
    assert blocked.take() == ["open", "mow"]
    # Only that one session was allowed to start late.
    result = await blocked.coordinator.async_request_start(
        "front", StartType.SCHEDULED, "test"
    )
    assert "outside_window" in result.blockers


async def test_mark_as_clean_before_the_planned_start(blocked: Blocked) -> None:
    """It waits for the planned start, and needs no second check."""

    def change(config: MowSenseConfig) -> None:
        for window in config.zones[0].windows:
            window.start = window.start.replace(hour=12, minute=25)

    await blocked.change(change)
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_WAITING
    assert blocked.reasons() == ["outside_window"]
    await blocked.advance(minutes=13)
    assert blocked.calls == []
    await blocked.advance(minutes=3)
    assert blocked.take()[:2] == ["open", "mow"]
    assert len(blocked.model.requests) == 1


async def test_mark_as_clean_after_two_hours_only_saves(blocked: Blocked) -> None:
    await blocked.advance(minutes=125)
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_SAVED
    assert len(blocked.coordinator.checker.references.records()) == 1
    assert blocked.zone.obstacle_blocked_on == TODAY
    assert blocked.zone.obstacle_check.obstacle is True
    assert blocked.calls == []
    assert await blocked.use(CLEAN) is AlertReply.USED
    assert len(blocked.coordinator.checker.references.records()) == 1


async def test_mark_as_clean_without_the_picture(blocked: Blocked) -> None:
    with patch(
        "custom_components.mowsense.vision.images._write", side_effect=OSError
    ):
        assert await blocked.use(CLEAN) is AlertReply.NOT_SAVED
    assert blocked.zone.obstacle_blocked_on == TODAY
    assert blocked.calls == []
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_STARTED  # the disk is back


async def test_mark_as_clean_with_pinned_references(blocked: Blocked) -> None:
    checker = blocked.coordinator.checker
    for _ in range(4):
        await blocked.coordinator.async_mark_clean_reference("front")
    for item in checker.references.records():
        await checker.references.async_pin(item.id, True)
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_STARTED
    assert len(checker.references.records()) == 4
    categories = [item.category for item in checker.dataset.records()]
    assert categories.count(DatasetCategory.FALSE_POSITIVE) == 1


async def test_failed_check_has_an_alert_too(blocked: Blocked) -> None:
    blocked.model.answer = VisionError("timeout")
    await blocked.start(StartType.FORCE_BYPASS_WEATHER)
    data = blocked.sink.events[-2].data
    assert (data["error"], data["alert_id"]) == ("timeout", blocked.alert.id)
    assert blocked.zone.vision_failed_on == TODAY
    assert await blocked.use(CLEAN) is AlertReply.CLEAN_STARTED
    assert blocked.zone.vision_failed_on is None


async def test_no_buttons_when_the_mow_goes_on(blocked: Blocked) -> None:
    def change(config: MowSenseConfig) -> None:
        config.zones[0].vision.failure_policy = FailurePolicy.FAIL_OPEN

    await blocked.change(change)
    blocked.model.answer = VisionError("timeout")
    count = len(blocked.state.data.alerts)
    await blocked.start(StartType.FORCE_BYPASS_WEATHER)
    assert blocked.take() == ["open", "mow"]
    assert len(blocked.state.data.alerts) == count
    (event,) = [e for e in blocked.sink.events if e.code == "vision_failed"]
    assert "alert_id" not in event.data


async def test_alerts_are_forgotten_with_their_pictures(blocked: Blocked) -> None:
    await blocked.switch("auto_mow", False)
    blocked.freezer.tick(timedelta(days=31))
    blocked.set_weather()
    await blocked.coordinator.async_evaluate()
    await blocked.coordinator._async_care_for_images()
    assert blocked.state.data.alerts == []
    assert blocked.coordinator.checker.snapshots.records() == []


async def test_clear_check_after_an_alert(blocked: Blocked) -> None:
    """A newer clear result also ends what the old alert could do."""
    old = blocked.alert
    blocked.model.answer = answer()
    await blocked.advance(minutes=1)
    await blocked.start(StartType.FORCE_BYPASS_WEATHER)
    assert blocked.take() == ["open", "mow"]
    assert await blocked.use(MOW, old) is AlertReply.EXPIRED


# --- Other buttons ---


async def test_resume_button(yard: Yard) -> None:
    yard.__class__ = Blocked

    def change(config: MowSenseConfig) -> None:
        config.occupancy_rules[0].on_clear = ClearBehaviour.NOTIFY

    await yard.change(change)
    await yard.mow()

    async def interrupt() -> str:
        await yard.people("on")
        await yard.mower("paused")
        await yard.people("off")
        await yard.advance(minutes=11)
        event = yard.sink.events[-1]
        assert event.type == "resume_prompt"
        return event.data["prompt"]

    first = await interrupt()
    yard.take()
    await yard.tap(Button.RESUME, first)
    assert yard.take() == ["resume"]
    await yard.mower("mowing")
    await yard.advance(minutes=2)
    await yard.tap(Button.RESUME, first)  # repeated
    assert yard.take() == []

    second = await interrupt()
    yard.take()
    await yard.tap(Button.RESUME, first)  # about the earlier interruption
    assert yard.take() == []
    await yard.people("on")
    await yard.tap(Button.RESUME, second)
    assert yard.take() == []
    assert yard.sink.events[-1].code == "resume_rejected"


async def test_which_zone_buttons(yard: Yard) -> None:
    yard.__class__ = Blocked
    run = UnassignedRun(id="abc", ended_at=yard.zone.updated_at, duration_min=55)
    yard.state.data.unassigned_runs.append(run)
    await yard.tap(Button.ZONE, "abc_nonsense")
    assert yard.state.data.unassigned_runs == [run]
    await yard.tap(Button.ZONE, "abc_front")
    assert yard.state.data.unassigned_runs == []
    assert yard.zone.last_mow == run.ended_at
    yard.zone.last_mow = None
    await yard.tap(Button.ZONE, "abc_front")  # repeated
    assert yard.zone.last_mow is None
