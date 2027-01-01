"""A drain from each state (Q1 and section 2)."""

from collections.abc import Callable

import pytest

from custom_components.mowsense.const import SwitchName
from custom_components.mowsense.models import MowSenseConfig, OccupancyAction

from .yard import Yard


async def _enter(yard: Yard, phase: str) -> None:
    """Bring a real session into a phase, with the gate open where it can be."""
    if phase == "opening":
        yard.gate_works = False
        await yard.start()
        yard.gate("open")  # really open, but not handled yet
        return
    if phase == "starting":
        await yard.start()
    elif phase == "waiting_docked":

        def change(config: MowSenseConfig) -> None:
            config.occupancy_rules[0].action = OccupancyAction.DOCK

        await yard.change(change)
        await yard.mow()
        await yard.people("on")
        await yard.mower("returning", "docked")
    else:
        await yard.mow()
        await yard.advance(minutes=50 if phase == "closing" else 10)
        states = {
            "mowing": [],
            "paused": ["paused"],
            "returning": ["returning"],
            "recharging": ["returning", "docked"],
            "closing": ["returning", "docked"],
        }[phase]
        await yard.mower(*states)
    assert yard.phase == phase


@pytest.mark.parametrize("switch", ["dry_run", "master_enable", "vacation_pause"])
@pytest.mark.parametrize(
    "phase",
    [
        *("opening", "starting", "mowing", "paused", "returning"),
        *("recharging", "waiting_docked", "closing"),
    ],
)
async def test_drain_from(yard: Yard, phase: str, switch: str) -> None:
    await _enter(yard, phase)
    yard.take()
    yard.gate_works = True
    await yard.coordinator.async_set_switch(
        SwitchName(switch), switch != "master_enable"
    )
    await yard.settle()
    if phase == "opening":
        # The mower never started, so the gate closes at once.
        assert yard.take() == ["close"]
        assert yard.session is None
        return
    assert yard.phase == "draining"
    docks = phase not in ("waiting_docked", "closing")
    assert ("dock" in yard.calls) is docks
    if phase not in ("starting", "recharging", "waiting_docked", "closing"):
        assert yard.gate_state == "open"
        await yard.mower("returning", "docked")
    yard.take()
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None
    assert yard.gate_state == "closed"
    await yard.advance(minutes=10)
    assert yard.take() == []


async def test_mower_leaves_again_during_a_drain(yard: Yard) -> None:
    await _enter(yard, "recharging")
    await yard.switch("dry_run", True)
    yard.take()
    await yard.advance(minutes=1)
    await yard.mower("mowing")
    assert yard.take() == ["dock"]
    await yard.advance(minutes=5)
    assert yard.take() == []
    await yard.mower("returning", "docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]


async def test_drain_while_the_mower_is_unavailable(yard: Yard) -> None:
    await _enter(yard, "mowing")
    yard.take()
    await yard.mower("unavailable")
    await yard.switch("dry_run", True)
    await yard.advance(minutes=10)
    assert yard.take() == []
    await yard.mower("mowing")
    assert yard.take() == ["dock", "open"]


def _dry_run_during_save(yard: Yard, moment: Callable[[], bool]) -> list[bool]:
    """Turn dry_run on while a command is being saved, just before it is sent."""
    save, turned_on = yard.state.async_save, []

    async def slow_save() -> None:
        await save()
        if not turned_on and moment():
            turned_on.append(True)
            await yard.coordinator.async_set_switch(SwitchName.DRY_RUN, True)

    yard.state.async_save = slow_save  # type: ignore[method-assign]
    return turned_on


async def test_dry_run_right_before_the_pause_at_a_closed_gate(yard: Yard) -> None:
    """The pause belongs to the drain, so it must not be lost."""
    await yard.mow()
    await yard.advance(minutes=5)
    yard.gate_works = False
    await yard.mower("returning")
    assert yard.take() == ["close", "open"]
    turned_on = _dry_run_during_save(
        yard, lambda: bool(yard.session and yard.session.gate_hold)
    )
    await yard.advance(60)
    assert turned_on
    assert yard.phase == "draining"
    assert yard.take() == ["pause"]
    await yard.mower("paused")
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["dock"]


async def test_dry_run_right_before_the_dock_that_ends_a_recharge(yard: Yard) -> None:
    """Without it, the mower could resume by itself and meet a closed gate."""
    await _enter(yard, "recharging")
    yard.take()
    turned_on = _dry_run_during_save(yard, lambda: yard.phase == "closing")
    await yard.advance(minutes=181)
    assert turned_on
    assert yard.take()[:1] == ["dock"]
    await yard.advance(minutes=3)
    assert yard.session is None
    assert yard.gate_state == "closed"


async def test_restart_while_paused_at_a_closed_gate(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=5)
    yard.gate_works = False
    await yard.mower("returning")
    await yard.advance(60)
    await yard.mower("paused")
    assert yard.take() == ["close", "open", "pause"]
    await yard.restart("paused", "closed")
    await yard.advance(minutes=5)
    assert set(yard.take()) <= {"open"}
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["dock"]
