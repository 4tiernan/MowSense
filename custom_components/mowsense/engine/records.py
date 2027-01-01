"""What mows do to the records of a zone (spec section 9)."""

from dataclasses import replace
from datetime import date, datetime

from ..models import LastRun, Zone, ZoneState
from . import growth


def typical_duration(zone: Zone, state: ZoneState) -> float:
    """Return the typical duration of a zone in minutes."""
    return growth.typical_duration_min(
        zone.typical_duration_min, state.recent_durations_min
    )


def effective_state(state: ZoneState, *, dry_run: bool) -> ZoneState:
    """Return the state that decides when the zone is due.

    During a dry run this includes what simulated mows did.
    """
    if not dry_run or state.simulated_growth_mm is None:
        return state
    return replace(
        state,
        predicted_growth_mm=state.simulated_growth_mm,
        last_mow=state.simulated_last_mow or state.last_mow,
    )


def discard_simulation(state: ZoneState) -> None:
    """Forget what simulated mows did."""
    state.simulated_growth_mm = state.simulated_last_mow = None


def _set_mowed(state: ZoneState, at: datetime) -> None:
    state.predicted_growth_mm = 0.0
    state.last_mow = max(at, state.last_mow or at)
    state.partial_runs = 0
    discard_simulation(state)


def credit_run(
    zone: Zone,
    state: ZoneState,
    *,
    minutes: float,
    ended_at: datetime,
    day: date,
    interrupted: bool,
) -> bool:
    """Record a real run and return whether it was a full mow.

    ``day`` is the local day on which it ended, and ``interrupted`` whether MowSense
    ended it, which lets the zone run again on that day.
    """
    typical = typical_duration(zone, state)
    full = growth.is_full_mow(minutes, typical)
    state.last_run = LastRun(ended_at=ended_at, duration_min=minutes, full=full)
    if full:
        _set_mowed(state, ended_at)
        state.recent_durations_min = growth.add_duration(
            state.recent_durations_min, minutes
        )
        return True
    state.predicted_growth_mm = growth.growth_after_mow(
        state.predicted_growth_mm, minutes, typical
    )
    if state.simulated_growth_mm is not None:
        state.simulated_growth_mm = growth.growth_after_mow(
            state.simulated_growth_mm, minutes, typical
        )
    if not interrupted:
        state.partial_mow_on = day
        state.partial_runs += 1
    return False


def credit_simulated_run(
    zone: Zone, state: ZoneState, *, minutes: float, ended_at: datetime
) -> bool:
    """Record a simulated run, which leaves every real value alone."""
    typical = typical_duration(zone, state)
    before = state.simulated_growth_mm
    if before is None:
        before = state.predicted_growth_mm
    state.simulated_growth_mm = growth.growth_after_mow(before, minutes, typical)
    full = growth.is_full_mow(minutes, typical)
    if full:
        state.simulated_last_mow = ended_at
    return full


def record_full_mow(state: ZoneState, now: datetime) -> None:
    """Count the latest run as a full mow, or a mow now if there is none."""
    run = state.last_run
    if run is None:
        _set_mowed(state, now)
        return
    _set_mowed(state, run.ended_at)
    if not run.full and run.duration_min > 0:
        state.recent_durations_min = growth.add_duration(
            state.recent_durations_min, run.duration_min
        )
    run.full = True


def reset_growth(state: ZoneState, now: datetime) -> None:
    """Start growing from zero, as after a mow now."""
    _set_mowed(state, now)
