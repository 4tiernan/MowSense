"""Passages during a mow (spec section 10)."""

from typing import Any

import pytest

from custom_components.mowsense.models import (
    ChargingBehaviour,
    MowSenseConfig,
    OccupancyAction,
)

from .yard import BATTERY, CONTACT, GATE, MOWER, PASSED, Yard


def _gate(**values: Any) -> Any:
    def change(config: MowSenseConfig) -> None:
        for name, value in values.items():
            setattr(config.passages[0], name, value)
        config.mowers[0].battery_entity_id = BATTERY

    return change


async def _battery(yard: Yard, level: str) -> None:
    yard.hass.states.async_set(BATTERY, level)
    await yard.settle()


async def _transit(yard: Yard) -> None:
    """Mow until the gate is closed behind the mower."""
    await yard.mow()
    await yard.advance(minutes=5)
    assert yard.take() == ["close"]


@pytest.mark.parametrize("state", ["returning", "paused", "error"])
async def test_reopens_and_never_closes(yard: Yard, state: str) -> None:
    """R6."""
    await _transit(yard)
    await yard.mower(state)
    assert yard.take() == ["open"]
    await yard.advance(minutes=60)
    assert yard.take() == []
    await yard.mower("unavailable")
    await yard.advance(minutes=60)
    assert yard.take() == []
    assert yard.gate_state == "open"


@pytest.mark.parametrize("state", ["returning", "paused", "error", "unavailable"])
async def test_mower_turns_back_as_the_gate_is_about_to_close(
    yard: Yard, state: str
) -> None:
    """R6: the report arrives while the close command is being saved."""
    await yard.mow()
    save = yard.state.async_save

    async def turn_back() -> None:
        await save()
        if yard.session.passages[0].open is False:
            yard.hass.states.async_set(MOWER, state)

    yard.state.async_save = turn_back  # type: ignore[method-assign]
    await yard.advance(minutes=5)
    assert yard.take() == []
    assert yard.gate_state == "open"


async def test_mower_turns_back_while_the_gate_closes(yard: Yard) -> None:
    yard.during["close"] = lambda: yard.hass.states.async_set(MOWER, "returning")
    await yard.mow()
    await yard.advance(minutes=5)
    assert yard.take() == ["close", "open"]
    assert yard.gate_state == "open"
    assert yard.session.passages[0].confirmed


async def test_old_report_does_not_confirm_a_reopened_gate(yard: Yard) -> None:
    """The gate still reports open when it is told to close and open again."""
    await yard.mow()
    yard.gate_works = False
    await yard.advance(minutes=5)
    await yard.mower("returning")
    assert yard.take() == ["close", "open"]
    assert not yard.session.passages[0].confirmed
    yard.gate("closing")
    await yard.advance(20)
    assert not yard.session.passages[0].confirmed
    yard.gate("open")
    await yard.settle()
    assert yard.session.passages[0].confirmed


async def test_gate_does_not_reopen(yard: Yard) -> None:
    """The mower is paused, and continues home once the gate is open."""
    await _transit(yard)
    yard.gate_works = False
    await yard.mower("returning")
    await yard.advance(59)
    assert yard.take() == ["open"]
    await yard.advance(1)
    assert yard.take() == ["pause"]
    assert yard.urgent() == ["passage_not_open"]
    await yard.mower("paused")
    await yard.advance(minutes=10)
    assert yard.take() == []
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["dock"]
    await yard.mower("returning", "docked")
    assert yard.state.data.stopped_by_person_on is None


async def test_gate_does_not_reopen_during_a_drain(yard: Yard) -> None:
    """Pausing and docking stay allowed while dry_run is on."""
    await _transit(yard)
    yard.gate_works = False
    await yard.switch("dry_run", True)
    assert yard.take() == ["dock", "open"]
    await yard.mower("returning")
    await yard.advance(60)
    assert yard.take() == ["pause"]
    await yard.mower("paused")
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["dock"]
    yard.gate_works = True
    await yard.mower("returning", "docked")
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    assert yard.session is None


async def test_gate_does_not_close(yard: Yard) -> None:
    await yard.mow()
    yard.gate_works = False
    await yard.advance(minutes=5)
    assert yard.take() == ["close"]
    await yard.advance(60)
    assert yard.urgent() == ["passage_not_closed"]
    await yard.mower("returning", "docked")
    await yard.advance(minutes=4)
    assert yard.urgent()[-1] == "passage_not_closed"


async def test_leaving_the_dock_cancels_the_timer(yard: Yard) -> None:
    await yard.mow()
    await yard.advance(minutes=50)
    yard.take()
    await yard.mower("returning", "docked")
    await yard.advance(100)
    await yard.mower("returning")
    await yard.advance(minutes=10)
    assert yard.take() == ["open"]
    await yard.mower("docked")
    await yard.advance(119)
    assert yard.take() == []
    await yard.advance(1)
    assert yard.take() == ["close"]


async def test_mower_passed_sensor(yard: Yard) -> None:
    await yard.change(_gate(mower_passed_entity_id=PASSED))
    yard.hass.states.async_set(PASSED, "off")
    await yard.mow()
    await yard.advance(minutes=20)
    assert yard.take() == []  # without the sensor there is no timer
    yard.hass.states.async_set(PASSED, "on")
    await yard.settle()
    assert yard.take() == ["close"]

    # After a resume the mower is through already, so the timer decides.
    await yard.mower("paused", "mowing")
    assert yard.take() == ["open"]
    await yard.advance(minutes=4)
    assert yard.take() == []
    await yard.advance(minutes=1)
    assert yard.take() == ["close"]


@pytest.mark.parametrize("inverted", [False, True])
async def test_contact_sensor_decides(yard: Yard, inverted: bool) -> None:
    """R16: the cover state does not matter, and neither does a lost sensor."""
    await yard.change(_gate(contact_entity_id=CONTACT, contact_inverted=inverted))
    opened, closed = ("off", "on") if inverted else ("on", "off")
    yard.hass.states.async_set(CONTACT, closed)
    await yard.start()
    assert yard.gate_state == "open"
    assert yard.take() == ["open"]
    for state in ("unavailable", "unknown"):
        yard.hass.states.async_set(CONTACT, state)
        await yard.advance(5)
        assert yard.take() == []
    yard.hass.states.async_set(CONTACT, opened)
    await yard.settle()
    assert yard.take() == ["mow"]


# --- While recharging ---


async def _recharge(yard: Yard, **values: Any) -> None:
    await yard.change(_gate(**values))
    await _battery(yard, "90")
    await _transit(yard)
    await _battery(yard, "20")
    await yard.mower("returning", "docked")
    assert yard.phase == "recharging"
    assert yard.take() == ["open"]


async def test_opens_before_departure(yard: Yard) -> None:
    await _recharge(yard, charging=ChargingBehaviour.OPEN_BEFORE_DEPARTURE)
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    await _battery(yard, "79")
    assert yard.take() == []
    await _battery(yard, "80")
    assert yard.take() == ["open"]
    await _battery(yard, "79")
    await yard.advance(minutes=5)
    assert yard.take() == []
    await yard.mower("mowing")
    assert yard.phase == "mowing"


async def test_battery_unavailable_keeps_it_open(yard: Yard) -> None:
    await _recharge(yard, charging=ChargingBehaviour.OPEN_BEFORE_DEPARTURE)
    await _battery(yard, "unavailable")
    await yard.advance(minutes=30)
    assert yard.take() == []


async def test_mower_leaves_through_a_closed_gate(yard: Yard) -> None:
    await _recharge(yard, charging=ChargingBehaviour.STAY_CLOSED)
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    await _battery(yard, "95")
    yard.gate_works = False
    await yard.mower("mowing")
    assert yard.take() == ["pause", "open"]
    assert yard.urgent() == ["left_with_passage_closed"]
    await yard.mower("paused")
    await yard.advance(30)
    assert yard.take() == []
    yard.gate("open")
    await yard.settle()
    assert yard.take() == ["resume"]
    await yard.mower("mowing")
    assert yard.phase == "mowing"
    assert yard.state.data.stopped_by_person_on is None


async def test_mower_goes_on_before_the_gate_is_open(yard: Yard) -> None:
    await _recharge(yard, charging=ChargingBehaviour.STAY_CLOSED)
    await yard.advance(minutes=2)
    yard.gate_works = False
    await yard.mower("mowing", "paused")
    yard.take()
    await yard.mower("mowing")
    assert yard.take() == ["pause", "open"]


# --- Mower unavailable ---


@pytest.mark.parametrize("option", [False, True])
async def test_mower_unavailable(yard: Yard, option: bool) -> None:
    await yard.change(_gate(open_when_unavailable=option))
    await _transit(yard)
    await yard.mower("unavailable")
    await yard.advance(119)
    assert yard.urgent() == []
    assert yard.take() == []
    await yard.advance(1)
    assert yard.urgent() == ["mower_unavailable"]
    assert yard.take() == (["open"] if option else [])
    await yard.advance(minutes=30)
    assert yard.urgent() == ["mower_unavailable"]
    await yard.mower("mowing")
    await yard.advance(minutes=1)
    assert yard.take() == (["close"] if option else [])


async def test_closes_while_waiting_at_the_dock(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.occupancy_rules[0].action = OccupancyAction.DOCK

    await yard.change(change)
    await yard.mow()
    await yard.people("on")
    await yard.mower("returning", "docked")
    yard.take()
    await yard.advance(minutes=2)
    assert yard.take() == ["close"]
    await yard.mower("mowing")  # it leaves by itself
    assert yard.take() == ["dock", "open"]
    assert yard.hass.states.get(GATE).state == "open"
