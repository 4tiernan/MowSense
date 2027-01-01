"""R21: a restart in each state of a session."""

from datetime import date

import pytest

from custom_components.mowsense.models import (
    MowSenseConfig,
    OccupancyAction,
    StartType,
)

from .yard import NOON, Yard

TODAY = date(2026, 6, 3)


def _dock_rule(config: MowSenseConfig) -> None:
    config.occupancy_rules[0].action = OccupancyAction.DOCK


async def test_checking(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.zones[0].camera_entity_id = "camera.front"

    await yard.change(change)
    yard.vision.during = yard.coordinator.async_stop
    await yard.start(StartType.FORCE_BYPASS_WEATHER)
    assert yard.phase == "checking"
    yard.vision.during = None
    await yard.restart()
    assert yard.session is None
    await yard.advance(minutes=5)
    assert yard.calls == []


async def test_opening(yard: Yard) -> None:
    """The mow is given up and the gate closed, even if its state is not known."""
    yard.gate_works = False
    await yard.start()
    assert yard.take() == ["open"]
    await yard.restart("docked", "open")
    await yard.advance(minutes=3)
    assert yard.take() == ["close"]
    yard.gate("closed")
    await yard.settle()
    assert yard.session is None


@pytest.mark.parametrize("mower", ["docked", "mowing"])
async def test_starting(yard: Yard, mower: str) -> None:
    await yard.start()
    assert yard.take() == ["open", "mow"]
    await yard.restart(mower)
    if mower == "mowing":
        assert yard.phase == "mowing"
        await yard.advance(minutes=5)
        assert yard.take() == ["close"]
        return
    await yard.advance(minutes=3)
    assert yard.take() == ["close"]
    assert yard.session is None
    assert yard.urgent() == ["start_not_confirmed"]


@pytest.mark.parametrize("mower", ["mowing", "returning", "paused", "error"])
async def test_mowing_and_still_out(yard: Yard, mower: str) -> None:
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.restart(mower)
    assert yard.take() == ([] if mower == "mowing" else ["open"])
    assert yard.session is not None
    if mower == "mowing":
        await yard.advance(minutes=34)
        await yard.mower("returning", "docked")
        assert yard.zone.last_mow is not None  # the time around it counts


async def test_mowing_and_docked(yard: Yard) -> None:
    """Only the time that was seen counts."""
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.state.async_save()
    await yard.restart("docked", minutes=120)
    assert yard.phase == "closing" or yard.session is None
    assert yard.zone.last_run.duration_min == pytest.approx(10, abs=1.1)
    await yard.advance(minutes=3)
    assert yard.session is None
    assert yard.gate_state == "closed"
    assert yard.take() == []  # the gate was closed after the transit


async def test_docked_with_an_open_gate(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=1)
    await yard.restart("docked")
    await yard.advance(119)
    assert yard.take() == []
    await yard.advance(2)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_returning(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=50)
    await yard.mower("returning")
    yard.take()
    await yard.restart("returning")
    assert yard.take() == []
    await yard.mower("docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.zone.last_mow is not None


async def test_recharging(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=10)
    await yard.mower("returning", "docked")
    yard.take()
    await yard.restart("docked")
    await yard.advance(minutes=30)
    assert yard.phase == "recharging"
    assert yard.take() == []
    await yard.restart("mowing")
    assert yard.phase == "mowing"
    await yard.advance(minutes=150)
    assert yard.take() == ["close"]


async def test_paused_by_occupancy(yard: Yard) -> None:
    await yard.mow()
    await yard.people("on")
    await yard.mower("paused")
    yard.take()
    await yard.people("off")
    await yard.advance(minutes=9)
    await yard.restart("paused")
    await yard.advance(minutes=9)
    assert yard.take() == []  # the area must be clear for 10 minutes again
    await yard.advance(minutes=1)
    assert yard.take() == ["resume"]


@pytest.mark.parametrize("opening", [False, True])
async def test_waiting_docked(yard: Yard, opening: bool) -> None:
    await yard.change(_dock_rule)
    await yard.mow()
    await yard.people("on")
    await yard.mower("returning", "docked")
    await yard.advance(minutes=2)
    await yard.people("off")
    yard.take()
    if opening:
        yard.gate_works = False
        await yard.advance(minutes=10)
        assert yard.take() == ["open"]
    await yard.restart("docked", "closed")
    yard.gate_works = True
    assert yard.phase == "waiting_docked"
    await yard.advance(minutes=9)
    assert "mow" not in yard.calls
    await yard.advance(minutes=1)
    assert yard.take()[-2:] == ["open", "mow"]


async def test_closing(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=50)
    await yard.mower("returning", "docked")
    assert yard.phase == "closing"
    yard.take()
    last_mow = yard.zone.last_mow
    await yard.restart("docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None
    assert yard.zone.last_mow == last_mow
    assert len(yard.zone.recent_durations_min) == 1  # credited once


@pytest.mark.parametrize("mower", ["mowing", "returning", "docked"])
async def test_draining(yard: Yard, mower: str) -> None:
    await yard.mow()
    await yard.advance(minutes=10)
    yard.take()
    await yard.switch("dry_run", True)
    assert yard.take() == ["dock", "open"]
    await yard.restart(mower)
    assert yard.phase == "draining"
    assert yard.take() == (["dock"] if mower == "mowing" else [])
    await yard.mower("docked")
    await yard.advance(minutes=3)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_dry_run_on_but_not_draining_yet(yard: Yard) -> None:
    """Home Assistant stopped between saving the switch and the session."""
    await yard.mow()

    def change(config: MowSenseConfig) -> None:
        config.switches.dry_run = True

    await yard.coordinator.async_stop()
    await yard.config.async_update(change)
    await yard.restart("mowing")
    assert yard.phase == "draining"
    assert yard.take() == ["dock"]


async def test_unknown_mower(yard: Yard) -> None:
    """Nothing is sent, however long it takes. ``restart`` checks the first second."""
    await yard.mow()

    def change(config: MowSenseConfig) -> None:
        config.passages[0].open_when_unavailable = True

    await yard.change(change)
    await yard.switch("vacation_pause", True)
    yard.take()
    await yard.restart("unavailable")
    await yard.advance(minutes=30)
    assert yard.take() == []
    assert yard.urgent() == ["mower_unavailable"]
    await yard.mower("mowing")
    assert yard.take() == ["dock"]


async def test_simulated(yard: Yard) -> None:
    await yard.switch("dry_run", True)
    await yard.start()
    await yard.advance(minutes=10)
    await yard.restart("docked")
    assert yard.session.simulated
    await yard.advance(minutes=52)
    assert yard.session is None
    assert yard.zone.simulated_last_mow > NOON
    assert yard.zone.last_mow is None
    assert yard.calls == []


async def test_no_session(yard: Yard) -> None:
    await yard.restart("docked")
    assert yard.session is None
    await yard.restart("mowing")
    assert yard.session.start_type is None
    assert yard.calls == []
