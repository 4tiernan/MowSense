"""Whole mows: completion, credit, interruptions and people."""

from datetime import date, timedelta
from typing import Any

import pytest

from custom_components.mowsense.models import (
    ActiveSession,
    LogKind,
    MowSenseConfig,
    OccupancyAction,
    SessionPhase,
    StartType,
)

from .yard import BATTERY, NOON, PASSED, Yard

SCHEDULED, FORCE_WEATHER, FORCE_ALL, JUST_MOW = StartType
TODAY = date(2026, 6, 3)


async def _battery(yard: Yard, level: str) -> None:
    def change(config: MowSenseConfig) -> None:
        config.mowers[0].battery_entity_id = BATTERY

    yard.hass.states.async_set(BATTERY, level)
    if yard.config.data.mowers[0].battery_entity_id is None:
        await yard.change(change)
    await yard.settle()


async def _go_home(yard: Yard) -> None:
    """Let the mower drive home and the session end."""
    await yard.mower("returning", "docked")
    await yard.advance(minutes=3)


@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_WEATHER, FORCE_ALL])
async def test_full_mow(yard: Yard, start_type: StartType) -> None:
    """A complete mow, with the gate operated four times."""
    if start_type is SCHEDULED:
        await yard.switch("auto_mow", True)
        await yard.advance(2)
    else:
        assert (await yard.start(start_type)).accepted
    assert yard.take() == ["open", "mow"]
    assert yard.phase == "starting"

    await yard.mower("mowing")
    assert yard.phase == "mowing"
    await yard.advance(minutes=4)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["close"]
    await yard.advance(minutes=55)
    assert yard.take() == []

    await yard.mower("returning")
    assert yard.take() == ["open"]
    await yard.mower("docked")
    assert yard.phase == "closing"
    assert yard.zone.predicted_growth_mm == 0
    await yard.advance(119)
    assert yard.take() == []
    await yard.advance(1)
    assert yard.take() == ["close"]
    assert yard.session is None

    assert yard.zone.last_mow > NOON
    assert yard.zone.recent_durations_min == [pytest.approx(60, abs=0.1)]
    assert yard.zone.partial_mow_on is None
    assert yard.state.data.stopped_by_person_on is None
    assert yard.urgent() == []
    assert yard.log(LogKind.COMMAND) == [
        *("open_passage", "start", "close_passage", "open_passage", "close_passage")
    ]


async def test_start_action_gets_its_variables(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        names = ("zone_id", "zone_name", "mower_entity_id", "reason")
        data = {name: f"{{{{ {name} }}}}" for name in names}
        config.zones[0].start_action = [{"action": "script.mow", "data": data}]

    await yard.change(change)
    await yard.start()
    assert yard.data[-1].data == {
        "zone_id": "front",
        "zone_name": "Front lawn",
        "mower_entity_id": "lawn_mower.robot",
        "reason": "force_bypass_all",
    }


async def test_override_actions_replace_the_defaults(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.mowers[0].dock_action = [{"action": "script.go"}]

    await yard.change(change)
    await yard.mow()
    await yard.switch("master_enable", False)
    assert yard.take() == ["go"]


async def test_partial_mow(yard: Yard) -> None:
    """A manual dock after half the time: credit it and respect it for the day."""
    await _battery(yard, "90")
    await yard.mow(SCHEDULED)
    await yard.advance(minutes=30)
    growth = yard.zone.predicted_growth_mm
    await _go_home(yard)
    assert yard.session is None
    assert yard.zone.last_mow is None
    assert yard.zone.predicted_growth_mm == pytest.approx(growth / 2, rel=0.01)
    assert yard.zone.partial_mow_on == TODAY
    assert yard.zone.partial_runs == 1
    assert yard.zone.recent_durations_min == []
    assert yard.state.data.stopped_by_person_on == TODAY

    yard.take()
    await yard.advance(minutes=20)
    assert yard.take() == []  # nothing starts again today


async def test_record_full_mow_and_reset(yard: Yard) -> None:
    await _battery(yard, "90")
    await yard.mow()
    await yard.advance(minutes=30)
    await _go_home(yard)
    ended = yard.zone.last_run.ended_at
    await yard.coordinator.async_record_full_mow("front")
    assert yard.zone.last_mow == ended
    assert yard.zone.predicted_growth_mm == 0
    assert yard.zone.recent_durations_min == [pytest.approx(30, abs=0.1)]
    await yard.coordinator.async_record_full_mow("front")  # no second sample
    assert len(yard.zone.recent_durations_min) == 1

    yard.zone.predicted_growth_mm = 5
    await yard.coordinator.async_reset_growth("front")
    assert yard.zone.predicted_growth_mm == 0
    assert yard.zone.last_mow > ended
    assert len(yard.zone.recent_durations_min) == 1


async def test_new_typical_duration_clears_the_samples(yard: Yard) -> None:
    yard.zone.recent_durations_min = [50.0]

    def change(config: MowSenseConfig) -> None:
        config.zones[0].typical_duration_min = 40

    await yard.change(change)
    assert yard.zone.recent_durations_min == []


# --- Recharging ---


@pytest.mark.parametrize("battery", [None, "20"])
async def test_recharge_counts_as_one_mow(yard: Yard, battery: str | None) -> None:
    """R16: the gate stays open, and both stretches of mowing add up."""
    await yard.mow()
    await yard.advance(minutes=30)
    if battery:
        await _battery(yard, battery)
    yard.take()
    await yard.mower("returning", "docked")
    assert yard.phase == "recharging"
    await yard.advance(minutes=90)
    assert yard.gate_state == "open"
    assert yard.take() == ["open"]

    await yard.mower("mowing")
    assert yard.phase == "mowing"
    await yard.advance(minutes=20)
    await _go_home(yard)
    assert yard.zone.recent_durations_min == [pytest.approx(50, abs=0.1)]
    assert yard.state.data.stopped_by_person_on is None


async def test_recharge_limit(yard: Yard) -> None:
    await yard.mow(SCHEDULED)
    await yard.advance(minutes=10)
    await yard.mower("returning", "docked")
    yard.take()
    await yard.advance(minutes=179)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["dock"]  # cancels the mower's own resume
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None
    assert yard.zone.partial_mow_on == TODAY


async def test_rain_ends_a_recharge(yard: Yard) -> None:
    await yard.mow(SCHEDULED)
    await yard.advance(minutes=10)
    await yard.mower("returning", "docked")
    yard.take()
    yard.condition = "rainy"
    await yard.advance(minutes=5)
    assert yard.take()[0] == "dock"
    await yard.advance(minutes=2)
    assert yard.gate_state == "closed"
    assert yard.zone.partial_mow_on is None


# --- The interruption table of section 9 ---


@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_WEATHER, FORCE_ALL, JUST_MOW])
@pytest.mark.parametrize("cause", ["rain", "blockout"])
async def test_rain_or_blockout(yard: Yard, start_type: StartType, cause: str) -> None:
    await yard.mow(start_type)
    await yard.advance(minutes=30)
    yard.take()
    if cause == "rain":
        yard.condition = "rainy"
        await yard.advance(minutes=5)
    else:

        def change(config: MowSenseConfig) -> None:
            blockout = config.blockouts[0]
            blockout.weekdays = [2]
            blockout.start = blockout.start.replace(hour=12)
            blockout.end = blockout.end.replace(hour=13)

        await yard.change(change)
    if start_type is not SCHEDULED:
        assert "dock" not in yard.take()
        assert yard.phase == "mowing"
        return
    assert yard.take()[:2] == ["dock", "open"]
    growth = yard.zone.predicted_growth_mm
    await _go_home(yard)
    assert yard.session is None
    assert yard.zone.predicted_growth_mm < 0.6 * growth
    assert yard.zone.partial_mow_on is None  # may run again today
    assert yard.zone.partial_runs == 0
    assert yard.zone.last_mow is None
    assert yard.state.data.stopped_by_person_on is None


async def test_blockout_is_noticed_when_it_begins(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.zones[0].typical_duration_min = 30
        blockout = config.blockouts[0]
        blockout.weekdays = [2]
        blockout.start = blockout.start.replace(hour=12, minute=47)
        blockout.end = blockout.end.replace(hour=13)

    await yard.change(change)
    await yard.mow(SCHEDULED)  # at about 12:10
    await yard.advance(minutes=36)
    assert "dock" not in yard.take()
    await yard.advance(minutes=1)
    assert "dock" in yard.take()


@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_WEATHER, FORCE_ALL])
@pytest.mark.parametrize("state", ["paused", "returning", "docked"])
async def test_person_stops_the_mower(
    yard: Yard, start_type: StartType, state: str
) -> None:
    await _battery(yard, "90")
    await yard.mow(start_type)
    await yard.advance(minutes=10)
    yard.take()
    await yard.mower(state)
    assert yard.state.data.stopped_by_person_on == TODAY
    assert yard.take() == (["open"] if state != "docked" else [])
    await yard.advance(minutes=1)
    assert yard.take() == []  # only the passage is managed
    if state != "docked":
        await _go_home(yard)
        assert yard.take() == ["close"]
    await yard.advance(minutes=3)
    assert yard.session is None


@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_WEATHER, FORCE_ALL])
@pytest.mark.parametrize(
    ("switch", "on"),
    [("master_enable", False), ("vacation_pause", True), ("dry_run", True)],
)
async def test_global_switch_docks_first(
    yard: Yard, start_type: StartType, switch: str, on: bool
) -> None:
    await yard.mow(start_type)
    await yard.advance(minutes=10)
    yard.take()
    await yard.switch(switch, on)
    assert yard.phase == "draining"
    assert yard.take() == ["dock", "open"]
    assert not (await yard.start(FORCE_ALL)).accepted
    await yard.switch(switch, not on)  # changing it back does not undo the drain
    assert yard.phase == "draining"
    await yard.switch(switch, on)
    await _go_home(yard)
    assert yard.take() == ["close"]
    assert yard.session is None
    assert yard.zone.last_run is not None
    assert yard.zone.partial_mow_on is None


@pytest.mark.parametrize("switch", ["master_enable", "vacation_pause", "dry_run"])
async def test_just_mow_only_sends_the_start_action(yard: Yard, switch: str) -> None:
    """Nothing else, whatever happens to the mower or the switches."""
    await yard.start(JUST_MOW)
    await yard.mower("mowing")
    await yard.people("on")
    await yard.advance(minutes=10)
    await yard.switch(switch, switch != "master_enable")
    assert yard.phase == "mowing"
    await yard.mower("paused", "mowing", "error", "returning", "docked")
    await yard.advance(minutes=200)
    assert yard.calls == ["mow"]
    assert yard.session is None
    assert yard.zone.last_run.duration_min == pytest.approx(10, abs=0.1)
    assert yard.state.data.stopped_by_person_on is None


async def test_mower_error_is_not_a_person(yard: Yard) -> None:
    await _battery(yard, "90")
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.mower("error")
    assert yard.take() == ["open"]
    assert yard.urgent() == ["mower_error"]
    await _go_home(yard)
    assert yard.state.data.stopped_by_person_on is None
    assert yard.zone.partial_mow_on == TODAY


async def test_paused_time_does_not_count(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=20)
    await yard.mower("paused")
    await yard.advance(minutes=60)
    await yard.mower("mowing")
    assert yard.phase == "mowing"
    await yard.advance(minutes=25)
    await _go_home(yard)
    assert yard.zone.last_run.duration_min == pytest.approx(45, abs=0.1)


async def test_lost_mower_keeps_its_time(yard: Yard) -> None:
    """Time counts through a short loss of contact, but not without an end."""
    await yard.mow()
    await yard.advance(minutes=10)
    await yard.mower("unavailable")
    await yard.advance(minutes=1)
    await yard.mower("mowing")
    await yard.advance(minutes=9)
    await yard.mower("unavailable")
    await yard.advance(minutes=30)
    assert yard.urgent() == ["mower_unavailable"]
    await yard.mower("docked")
    assert yard.session.mowed_s == pytest.approx(20 * 60, abs=2)


# --- Occupancy ---


def _rule(**values: Any) -> Any:
    def change(config: MowSenseConfig) -> None:
        for name, value in values.items():
            setattr(config.occupancy_rules[0], name, value)

    return change


@pytest.mark.parametrize("state", ["on", "unavailable", "unknown"])
@pytest.mark.parametrize("start_type", [SCHEDULED, FORCE_ALL])
async def test_pause_and_resume(yard: Yard, start_type: StartType, state: str) -> None:
    await yard.mow(start_type)
    await yard.advance(minutes=10)
    yard.take()
    await yard.people(state)
    assert yard.take() == ["pause", "open"]
    await yard.mower("paused")
    await yard.advance(minutes=5)
    await yard.people("off")
    await yard.advance(minutes=9)
    await yard.people("on")  # starts the 10 minutes again
    await yard.people("off")
    await yard.advance(minutes=9)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["resume"]
    await yard.mower("mowing")
    assert yard.phase == "mowing"
    await yard.advance(minutes=4)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["close"]  # the transit timer started again
    assert yard.state.data.stopped_by_person_on is None


async def test_resume_from_the_dock_is_a_full_start(yard: Yard) -> None:
    """R17: the gate is confirmed and the start action runs, not a bare resume."""
    await yard.change(_rule(action=OccupancyAction.DOCK))
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.people("on")
    assert yard.take() == ["dock", "open"]
    await yard.mower("returning", "docked")
    assert yard.phase == "waiting_docked"
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]

    yard.gate_works = False
    await yard.people("off")
    await yard.advance(minutes=10)
    assert yard.take() == ["open"]
    assert yard.phase == "opening"
    await yard.advance(30)
    assert yard.take() == []
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["mow"]
    await yard.mower("mowing")
    await yard.advance(minutes=40)
    yard.gate_works = True
    yard.gate("closed")
    await _go_home(yard)
    assert yard.zone.recent_durations_min == [pytest.approx(50, abs=0.1)]


async def test_occupied_again_before_the_second_start(yard: Yard) -> None:
    await yard.change(_rule(action=OccupancyAction.DOCK))
    await yard.mow()
    await yard.people("on")
    await yard.mower("returning", "docked")
    await yard.people("off")
    await yard.advance(minutes=9)
    yard.gate_works = False
    yard.take()
    await yard.advance(minutes=1)
    await yard.people("on")
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["open", "close"]
    assert yard.phase == "waiting_docked"


async def test_occupancy_limit(yard: Yard) -> None:
    await yard.mow(SCHEDULED)
    await yard.advance(minutes=10)
    yard.take()
    await yard.people("on")
    await yard.mower("paused")
    yard.take()
    await yard.advance(minutes=29)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["dock"]
    await _go_home(yard)
    assert yard.session is None
    assert yard.zone.partial_mow_on is None  # rescheduled


async def test_notify_waits_for_the_button(yard: Yard) -> None:
    await yard.change(_rule(on_clear="notify"))
    await yard.mow()
    await yard.people("on")
    await yard.mower("paused")
    yard.take()
    assert await yard.coordinator.async_resume_session() == "occupied"
    await yard.people("off")
    await yard.advance(minutes=12)
    assert yard.take() == []
    codes = [event.code for event in yard.sink.events]
    assert codes.count("area_clear") == 1
    assert await yard.coordinator.async_resume_session() is None
    await yard.settle()
    assert yard.take() == ["resume"]


async def test_go_to_action(yard: Yard) -> None:
    await yard.change(_rule(action=OccupancyAction.GO_TO, go_to_action_id="shed"))
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.people("on")
    assert yard.take() == ["go", "open"]
    await yard.mower("returning", "mowing", "paused")  # on its way to the shed
    assert yard.phase == "paused"
    await yard.people("off")
    await yard.advance(minutes=10)
    assert yard.take() == ["resume"]
    await yard.mower("mowing")
    await yard.advance(minutes=1)
    assert yard.session.mowed_s == pytest.approx(600, abs=2)


async def test_failed_go_to_pauses(yard: Yard) -> None:
    await yard.change(_rule(action=OccupancyAction.GO_TO, go_to_action_id="shed"))
    await yard.mow()
    yard.hass.services.async_remove("script", "go")
    await yard.people("on")
    assert yard.take() == ["pause"]
    assert yard.urgent() == ["go_to_failed"]


async def test_mower_resumes_into_an_occupied_area(yard: Yard) -> None:
    await yard.mow()
    await yard.people("on")
    await yard.mower("paused")
    yard.take()
    await yard.mower("mowing")
    assert yard.take() == ["pause"]


async def test_person_docks_during_a_hold(yard: Yard) -> None:
    await yard.mow()
    await yard.people("on")
    await yard.mower("paused", "returning")
    assert yard.state.data.stopped_by_person_on == TODAY
    await yard.people("off")
    await yard.mower("docked")
    yard.take()
    await yard.advance(minutes=15)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_rain_during_a_hold(yard: Yard) -> None:
    await yard.mow(SCHEDULED)
    await yard.people("on")
    await yard.mower("paused")
    yard.take()
    yard.condition = "rainy"
    await yard.advance(minutes=5)
    assert yard.take() == ["dock"]


async def test_unconfirmed_resume(yard: Yard) -> None:
    await yard.mow()
    await yard.people("on")
    await yard.mower("paused")
    await yard.people("off")
    await yard.advance(minutes=10)
    yard.take()
    await yard.advance(minutes=3)
    assert yard.urgent() == ["resume_not_confirmed"]
    assert yard.take() == []  # no second try by itself
    await yard.advance(minutes=17)
    assert yard.take() == ["dock"]  # the limit still applies


# --- Manual mows ---


async def test_manual_mow_is_only_recorded(yard: Yard) -> None:
    await yard.mower("mowing")
    assert yard.phase == "mowing"
    assert yard.session.start_type is None
    assert yard.session.zone_id == "front"
    await yard.advance(minutes=50)
    assert (await yard.start(JUST_MOW)).blockers == ("session_active",)
    await yard.mower("returning", "docked")
    assert yard.session is None
    assert yard.zone.predicted_growth_mm == 0
    assert yard.zone.last_mow is not None
    assert yard.calls == []


def _add_back_zone(config: MowSenseConfig) -> None:
    back = config.validated().zones[0]
    back.id, back.name, back.order = "back", "Back lawn", 1
    config.zones.append(back)


@pytest.mark.parametrize("template", [False, True])
async def test_manual_mow_uses_the_current_zone(yard: Yard, template: bool) -> None:
    def change(config: MowSenseConfig) -> None:
        _add_back_zone(config)
        if template:
            text = "{{ states('sensor.zone') }}"
            config.mowers[0].current_zone_template = text
        else:
            config.mowers[0].current_zone_entity_id = "sensor.zone"

    await yard.change(change)
    yard.hass.states.async_set("sensor.zone", "back lawn")
    await yard.mower("mowing")
    await yard.advance(minutes=50)
    await yard.mower("returning", "docked")
    assert yard.state.data.zones["back"].last_mow is not None
    assert yard.zone.last_mow is None


async def test_manual_mow_of_an_unknown_zone(yard: Yard) -> None:
    await yard.change(_add_back_zone)
    await yard.mower("mowing")
    await yard.advance(minutes=50)
    await yard.mower("returning", "docked")
    assert yard.session is None
    assert yard.sink.events[-1].code == "which_zone"
    assert yard.zone.last_mow is None
    (run,) = yard.state.data.unassigned_runs
    assert run.duration_min == pytest.approx(50, abs=0.1)

    await yard.coordinator.async_assign_manual_mow(run.id, "back")
    assert yard.state.data.zones["back"].last_mow == run.ended_at
    assert yard.state.data.unassigned_runs == []
    assert yard.zone.last_mow is None


async def test_person_starts_the_mower_after_rain(yard: Yard) -> None:
    """The first run is credited, the second one is manual, and the gate is safe."""
    await yard.mow(SCHEDULED)
    await yard.advance(minutes=10)
    yard.condition = "rainy"
    await yard.advance(minutes=5)
    await yard.mower("returning", "docked")
    await yard.advance(60)
    assert yard.gate_state == "open"
    yard.take()
    await yard.mower("mowing")
    assert yard.session.start_type is None
    await yard.advance(minutes=30)
    assert yard.take() == []  # held open until the mower is home
    await yard.mower("docked")
    await yard.advance(minutes=180)
    assert yard.gate_state == "closed"
    assert yard.session is None


# --- Changes during a mow ---


async def test_deleted_zone_and_passage(yard: Yard) -> None:
    """The mower is brought home, and the gate it used is still closed."""
    await yard.mow()

    def change(config: MowSenseConfig) -> None:
        config.zones, config.passages, config.occupancy_rules = [], [], []

    await yard.change(change)
    assert yard.take() == ["dock"]
    await _go_home(yard)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_session_state_is_always_valid(yard: Yard) -> None:
    await yard.mow()
    await yard.people("on")
    assert yard.state.data.validated() == yard.state.data


async def test_command_failures_are_reported_and_retried(yard: Yard) -> None:
    await yard.mow()
    yard.hass.services.async_remove("lawn_mower", "dock")
    await yard.switch("master_enable", False)
    assert yard.urgent() == ["dock_failed"]
    yard.hass.services.async_register("lawn_mower", "dock", yard._handle)
    await yard.advance(59)
    assert yard.take() == []
    await yard.advance(1)
    assert yard.take() == ["dock"]
    assert yard.urgent() == ["dock_failed"]


async def test_log_expires(yard: Yard) -> None:
    await yard.start()
    await yard.mower("mowing", "docked")
    assert yard.log(LogKind.SESSION)
    yard.history.data.log[0].at -= timedelta(days=31)
    first = yard.history.data.log[0].id
    await yard.advance(minutes=5)
    assert first not in [item.id for item in yard.history.data.log]
    assert yard.history.data.validated() == yard.history.data


def test_phases_match_the_model() -> None:
    session = ActiveSession(
        start_type=None,
        phase=SessionPhase.MOWING,
        simulated=False,
        started_at=NOON,
        phase_since=NOON,
    )
    assert session.validated() == session
    assert PASSED.startswith("binary_sensor.")
