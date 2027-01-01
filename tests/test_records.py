"""What mows do to the records of a zone."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.mowsense.engine import records
from custom_components.mowsense.models import LastRun, MowSenseConfig, ZoneState

NOW = datetime(2026, 6, 3, 4, tzinfo=UTC)
BEFORE = NOW - timedelta(days=5)


@pytest.fixture
def state() -> ZoneState:
    return ZoneState(predicted_growth_mm=10, last_mow=BEFORE)


def _credit(
    config: MowSenseConfig, state: ZoneState, minutes: float, interrupted: bool = False
) -> bool:
    return records.credit_run(
        config.zones[0],
        state,
        minutes=minutes,
        ended_at=NOW,
        day=NOW.date(),
        interrupted=interrupted,
    )


def test_partial_runs_keep_last_mow(config: MowSenseConfig, state: ZoneState) -> None:
    """R12."""
    assert not _credit(config, state, 41.9)
    assert state.last_mow == BEFORE
    assert state.predicted_growth_mm == pytest.approx(10 * (1 - 41.9 / 60))
    assert (state.partial_mow_on, state.partial_runs) == (NOW.date(), 1)


def test_interrupted_run_may_repeat(config: MowSenseConfig, state: ZoneState) -> None:
    state.partial_runs = 2
    assert not _credit(config, state, 20, interrupted=True)
    assert (state.partial_mow_on, state.partial_runs) == (None, 2)


def test_full_mow(config: MowSenseConfig, state: ZoneState) -> None:
    """R12."""
    state.partial_runs = 2
    assert _credit(config, state, 42)
    assert state.last_mow == NOW
    assert (state.predicted_growth_mm, state.partial_runs) == (0, 0)
    assert state.recent_durations_min == [42]


def test_record_full_mow(state: ZoneState) -> None:
    """R12: the latest run counts, whenever it is recorded."""
    state.last_run = LastRun(ended_at=NOW - timedelta(hours=3), duration_min=30, full=0)
    records.record_full_mow(state, NOW)
    assert state.last_mow == NOW - timedelta(hours=3)
    assert state.recent_durations_min == [30]


def test_record_full_mow_without_a_run(state: ZoneState) -> None:
    records.record_full_mow(state, NOW)
    assert state.last_mow == NOW
    assert state.recent_durations_min == []


def test_reset_growth(state: ZoneState) -> None:
    """R12."""
    records.reset_growth(state, NOW)
    assert (state.predicted_growth_mm, state.last_mow) == (0, NOW)
    assert state.recent_durations_min == []


def test_simulated_runs(config: MowSenseConfig, state: ZoneState) -> None:
    zone = config.zones[0]
    records.credit_simulated_run(zone, state, minutes=30, ended_at=NOW)
    assert state.simulated_growth_mm == pytest.approx(5)
    assert records.effective_state(state, dry_run=True).last_mow == BEFORE
    records.credit_simulated_run(zone, state, minutes=60, ended_at=NOW)
    effective = records.effective_state(state, dry_run=True)
    assert (effective.predicted_growth_mm, effective.last_mow) == (0, NOW)
    assert records.effective_state(state, dry_run=False) is state
    assert (state.predicted_growth_mm, state.last_mow) == (10, BEFORE)
    assert (state.last_run, state.recent_durations_min) == (None, [])
    _credit(config, state, 60)  # a real mow makes the simulated one pointless
    assert state.simulated_growth_mm is None
