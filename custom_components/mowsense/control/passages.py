"""When passages open and close, and whether they did (spec section 10)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from homeassistant.components.cover import CoverState
from homeassistant.components.lawn_mower import LawnMowerActivity
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from ..models import ChargingBehaviour, Passage, PassageRun, SessionPhase
from .actuator import SAFE_TO_CLOSE

UNAVAILABLE_AFTER: Final = timedelta(minutes=2)
# A start that was not confirmed may still be carried out for this long.
LATE_START: Final = timedelta(minutes=2)
# After a reversed command, an old report does not prove anything for this long.
REVERSAL_SETTLE: Final = timedelta(seconds=10)

# Returns whether a moment has come. The caller is woken up when it does.
type Due = Callable[[datetime], bool]


def reads_open(hass: HomeAssistant, passage: Passage) -> bool | None:
    """Return whether a passage is open, or None if that is not certain."""
    if passage.contact_entity_id:
        contact = hass.states.get(passage.contact_entity_id)
        if contact is None or contact.state not in (STATE_ON, STATE_OFF):
            return None
        return (contact.state == STATE_ON) is not passage.contact_inverted
    cover = hass.states.get(passage.cover_entity_id)
    return {CoverState.OPEN: True, CoverState.CLOSED: False}.get(
        cover.state if cover else None  # type: ignore[arg-type]
    )


def has_worked(hass: HomeAssistant, run: PassageRun, due: Due) -> bool:
    """Return whether the passage is where the last command sent it."""
    if run.open is None or run.commanded_at is None:
        return False
    if reads_open(hass, run.passage) is not run.open:
        return False
    if not run.reversed or run.confirmed:
        return True
    # The passage may not have reacted to the earlier command yet.
    source = run.passage.contact_entity_id or run.passage.cover_entity_id
    state = hass.states.get(source)
    fresh = state is not None and state.last_reported >= run.commanded_at
    return fresh or due(run.commanded_at + REVERSAL_SETTLE)


@dataclass(frozen=True, slots=True, kw_only=True)
class RouteState:
    """What decides about the passages of a session."""

    phase: SessionPhase
    mower: str | None  # None if unknown
    unavailable_since: datetime | None
    mowing_since: datetime | None
    docked_since: datetime | None
    dock_sent_at: datetime | None
    start_sent_at: datetime | None  # a start that is not confirmed
    battery: float | None
    may_close_in_transit: bool


def wants_open(run: PassageRun, route: RouteState, due: Due) -> bool | None:
    """Return whether a passage should be open, or None to leave it as it is."""
    if route.mower is None:
        unavailable = route.unavailable_since
        if (
            run.passage.open_when_unavailable
            and unavailable is not None
            and due(unavailable + UNAVAILABLE_AFTER)
        ):
            return True
        return None
    if route.phase in (SessionPhase.OPENING, SessionPhase.STARTING):
        return True
    if route.mower not in SAFE_TO_CLOSE:
        return True
    if route.mower == LawnMowerActivity.MOWING:
        return not _is_transit_over(run, route, due)
    if route.phase is SessionPhase.RECHARGING and _stays_open(run, route):
        return True
    delay = timedelta(seconds=run.passage.docked_close_delay_s)
    if is_settled(route, due, delay):
        return False
    return True if run.open else None  # no need to open it behind the mower


def is_settled(route: RouteState, due: Due, delay: timedelta = timedelta(0)) -> bool:
    """Return whether the mower has been docked for a while, and will stay there."""
    if route.mower != LawnMowerActivity.DOCKED or route.docked_since is None:
        return False
    since = max(route.docked_since, route.dock_sent_at or route.docked_since)
    if route.start_sent_at:  # it may still leave
        delay = max(delay, LATE_START)
        since = max(since, route.start_sent_at)
    return due(since + delay)


def _is_transit_over(run: PassageRun, route: RouteState, due: Due) -> bool:
    """Return whether a mowing mower is through the passage and still out there."""
    if (
        route.phase is not SessionPhase.MOWING
        or not route.may_close_in_transit
        or route.mowing_since is None
    ):
        return False
    if run.passage.mower_passed_entity_id:
        if run.passed_at is None:
            return False
        if run.passed_at > route.mowing_since:
            return True
    # Without a sensor, or after a resume in the yard, the timer decides.
    delay = timedelta(seconds=run.passage.transit_close_delay_s)
    return due(route.mowing_since + delay)


def _stays_open(run: PassageRun, route: RouteState) -> bool:
    """Apply the charging setting to a docked mower."""
    passage = run.passage
    if passage.charging is ChargingBehaviour.KEEP_OPEN:
        return True
    if passage.charging is ChargingBehaviour.STAY_CLOSED:
        return False
    if route.battery is None or route.battery >= passage.pre_open_battery:
        return True
    # Opened ahead of departure: do not close because the level wavers.
    return bool(
        run.open
        and run.commanded_at
        and route.docked_since
        and run.commanded_at > route.docked_since
    )


def give_command(run: PassageRun, *, is_open: bool) -> None:
    """Note that the passage is about to be opened or closed."""
    run.reversed = run.commanded_at is not None and run.open is not is_open
    run.open = is_open
    run.commanded_at = dt_util.utcnow()
    run.confirmed = run.alerted = False
