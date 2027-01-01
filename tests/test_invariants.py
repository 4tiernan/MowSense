"""Random events in the yard. Whatever happens, these rules hold."""

import random

import pytest

from custom_components.mowsense.models import (
    ChargingBehaviour,
    MowSenseConfig,
    OccupancyAction,
    SessionPhase,
    StartType,
)

from .yard import BATTERY, GATE, MOWER, Yard

MOWER_STATES = ("docked", "mowing", "returning", "paused", "error", "unavailable")
NEXT = {  # what a mower plausibly does by itself or through people
    "docked": ("mowing", "docked", "unavailable"),
    "mowing": ("returning", "paused", "error", "docked", "unavailable"),
    "returning": ("docked", "paused", "error", "mowing"),
    "paused": ("mowing", "returning", "docked"),
    "error": ("paused", "docked", "returning"),
    "unavailable": MOWER_STATES,
}
DRAINING_CALLS = {"dock", "pause", "open", "close"}


class Referee:
    """Checks every call at the moment it is made."""

    def __init__(self, yard: Yard) -> None:
        self.yard = yard
        for name in ("mow", "dock", "pause", "resume", "go", "open", "close"):
            yard.during[name] = lambda name=name: self.check(name)

    def check(self, name: str) -> None:
        yard = self.yard
        mower = yard.hass.states.get(MOWER).state
        session = yard.session
        assert session is not None, name
        assert not session.simulated, name
        if yard.config.data.switches.dry_run:
            assert session.phase is SessionPhase.DRAINING, name
        if session.phase is SessionPhase.DRAINING:
            assert name in DRAINING_CALLS
        if name == "close":
            assert mower in ("docked", "mowing")
        if name == "resume":
            assert mower in ("paused", "mowing")
            if session.start_type is not None:
                assert yard.hass.states.get("binary_sensor.yard").state == "off"
        if name == "mow" and session.start_type is not StartType.JUST_MOW:
            assert mower == "docked"
            assert yard.gate_state == "open"
            assert yard.hass.states.get("binary_sensor.yard").state == "off"


async def _event(yard: Yard, rng: random.Random) -> None:
    mower = yard.hass.states.get(MOWER).state
    match rng.randrange(9):
        case 0 | 1:
            await yard.mower(rng.choice(NEXT[mower]))
        case 2:
            await yard.start(rng.choice(list(StartType)))
        case 3:
            name = rng.choice(("dry_run", "master_enable", "vacation_pause"))
            await yard.switch(
                name, rng.random() < (0.3 if name != "master_enable" else 0.7)
            )
        case 4:
            await yard.people(rng.choice(("on", "off", "off", "unavailable")))
        case 5:
            yard.gate_works = rng.random() < 0.8
            yard.gate(rng.choice(("open", "closed", "opening", "unavailable")))
            await yard.settle()
        case 6:
            yard.hass.states.async_set(BATTERY, str(rng.randrange(100)))
            await yard.settle()
        case 7:
            yard.condition = rng.choice(("sunny", "sunny", "rainy"))
        case 8 if rng.random() < 0.3:
            await yard.restart()
    await yard.advance(rng.choice((0, 5, 60, 130, 660)))


@pytest.mark.parametrize("seed", range(12))
async def test_rules_hold(
    yard: Yard, caplog: pytest.LogCaptureFixture, seed: int
) -> None:
    rng = random.Random(seed)

    def change(config: MowSenseConfig) -> None:
        config.mowers[0].battery_entity_id = BATTERY
        config.zones[0].auto_mow = True
        config.passages[0].charging = rng.choice(list(ChargingBehaviour))
        config.passages[0].open_when_unavailable = rng.random() < 0.5
        rule = config.occupancy_rules[0]
        rule.action = rng.choice(list(OccupancyAction))
        if rule.action is OccupancyAction.GO_TO:
            rule.go_to_action_id = "shed"

    yard.hass.states.async_set(BATTERY, "90")
    await yard.change(change)
    Referee(yard)
    for _ in range(60):
        await _event(yard, rng)
        assert yard.state.data.validated() == yard.state.data

    # When all is calm and the mower is home, every session ends.
    yard.condition, yard.gate_works = "sunny", True
    await yard.switch("auto_mow", False)
    await yard.people("on")
    await yard.mower("returning", "docked")
    yard.gate("open")
    await yard.settle()
    await yard.advance(minutes=190)
    assert yard.session is None, yard.session
    assert yard.hass.states.get(GATE).state in ("open", "closed")
    assert "could not be continued" not in caplog.text
    assert "Refused to" not in caplog.text
    failures = [
        item for item in yard.history.data.log if item.data.get("result") == "failed"
    ]
    assert failures == []  # a broken rule fails the call it was checked in
