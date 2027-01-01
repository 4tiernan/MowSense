"""Due rules, windows, blockouts and the choice of the next zone."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.mowsense.engine import scheduler
from custom_components.mowsense.engine.scheduler import Candidate
from custom_components.mowsense.models import (
    Blockout,
    MowSenseConfig,
    MowWindow,
    QuietHours,
    Zone,
    ZoneState,
)

TZ = ZoneInfo("Australia/Sydney")
TARGET = 19.5  # of the zone in the shared settings


def _at(text: str, *, fold: int = 0) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=TZ, fold=fold)


@pytest.fixture
def zone(config: MowSenseConfig) -> Zone:
    """Return a zone created on 2026-06-01, a Monday, with all default rules."""
    config.blockouts = []
    return config.zones[0]


def _schedule(
    config: MowSenseConfig, at: str | datetime, **state: Any
) -> set[str]:
    state = {"predicted_growth_mm": TARGET, **state}
    at = _at(at) if isinstance(at, str) else at
    return {
        reason.value
        for reason in scheduler.schedule_blockers(
            config, config.zones[0], ZoneState(**state), at, TZ
        )
    }


# --- Due rules ---


def test_growth_target(config: MowSenseConfig, zone: Zone) -> None:
    at = "2026-06-03T12:00"
    assert _schedule(config, at) == set()
    assert _schedule(config, at, predicted_growth_mm=19.4) == {"growth_below_target"}


def test_minimum_interval_counts_calendar_days(
    config: MowSenseConfig, zone: Zone
) -> None:
    last = _at("2026-06-08T14:30")
    assert _schedule(config, "2026-06-09T14:45", last_mow=last) == {"min_interval"}
    assert _schedule(config, "2026-06-10T10:00", last_mow=last) == set()


def test_maximum_interval(config: MowSenseConfig, zone: Zone) -> None:
    last = _at("2026-06-08T14:30")
    state = {"predicted_growth_mm": 0.0, "last_mow": last}
    assert _schedule(config, "2026-06-21T12:00", **state) == {"growth_below_target"}
    assert _schedule(config, "2026-06-22T12:00", **state) == set()
    zone.max_interval_days = 0
    assert _schedule(config, "2027-06-22T12:00", **state) == {"growth_below_target"}


def test_zone_that_was_never_mowed(config: MowSenseConfig, zone: Zone) -> None:
    """The maximum interval counts from creation; the minimum does not apply."""
    assert _schedule(config, "2026-06-01T12:00") == set()
    short = {"predicted_growth_mm": 0.0}
    assert _schedule(config, "2026-06-14T12:00", **short) == {"growth_below_target"}
    assert _schedule(config, "2026-06-15T12:00", **short) == set()


def test_due_ratio(zone: Zone) -> None:
    at = _at("2026-06-20T12:00")
    for last, grown, expected in (
        ("2026-06-10T12:00", 39.0, 2.0),
        ("2026-06-10T12:00", 9.75, 0.5),
        ("2026-06-01T12:00", 9.75, 1.0),  # due by the maximum interval
        ("2026-06-01T12:00", 39.0, 2.0),
    ):
        state = ZoneState(predicted_growth_mm=grown, last_mow=_at(last))
        assert scheduler.due_ratio(zone, state, at, TZ) == pytest.approx(expected)


def test_product_countdown(config: MowSenseConfig, zone: Zone) -> None:
    until = _at("2026-06-05T12:00")
    blocked = _schedule(config, "2026-06-05T11:59", product_until=until)
    assert blocked == {"product_countdown"}
    assert _schedule(config, "2026-06-05T12:00", product_until=until) == set()


# --- Windows and blockouts ---


@pytest.mark.parametrize(
    ("at", "expected"),
    [
        ("09:59", {"outside_window"}),
        ("10:00", set()),
        ("15:00", set()),
        ("15:01", {"outside_window"}),
    ],
)
def test_window(
    config: MowSenseConfig, zone: Zone, at: str, expected: set[str]
) -> None:
    assert _schedule(config, f"2026-06-03T{at}") == expected


def test_day_without_a_window(config: MowSenseConfig, zone: Zone) -> None:
    zone.windows[2] = None  # Wednesday
    assert _schedule(config, "2026-06-03T12:00") == {"outside_window"}
    assert _schedule(config, "2026-06-04T12:00") == set()


@pytest.mark.parametrize(
    ("at", "expected"),
    [
        ("06-03T07:59", "blockout"),
        ("06-03T08:00", None),
        ("06-03T17:00", None),  # 60 minutes end exactly when quiet hours begin
        ("06-03T17:01", "would_overrun_blockout"),
        ("06-03T18:00", "blockout"),
        ("06-03T23:30", "blockout"),
        ("06-04T00:30", "blockout"),
    ],
)
def test_quiet_hours(
    config: MowSenseConfig, zone: Zone, at: str, expected: str | None
) -> None:
    zone.windows = [MowWindow(start=time(0), latest_start=time(23, 59))] * 7
    assert _schedule(config, f"2026-{at}") == ({expected} if expected else set())


def test_overrun_uses_the_median_duration(config: MowSenseConfig, zone: Zone) -> None:
    zone.windows = [MowWindow(start=time(10), latest_start=time(17, 30))] * 7
    at = "2026-06-03T17:20"
    assert _schedule(config, at) == {"would_overrun_blockout"}
    assert _schedule(config, at, recent_durations_min=[30, 40, 90]) == set()


def test_blockout_across_midnight_belongs_to_its_first_day(
    config: MowSenseConfig, zone: Zone
) -> None:
    config.quiet_hours = None
    zone.windows = [MowWindow(start=time(0), latest_start=time(23, 59))] * 7
    config.blockouts = [
        Blockout(name="Friday", weekdays=[4], start=time(22), end=time(2))
    ]
    assert _schedule(config, "2026-06-05T23:00") == {"blockout"}
    assert _schedule(config, "2026-06-06T01:59") == {"blockout"}
    assert _schedule(config, "2026-06-06T02:00") == set()
    assert _schedule(config, "2026-06-05T01:00") == set()  # the night before


def test_blockout_for_another_zone(config: MowSenseConfig, zone: Zone) -> None:
    item = Blockout(name="Lunch", weekdays=[2], start=time(12), end=time(13))
    config.blockouts = [item]
    assert _schedule(config, "2026-06-03T12:30") == {"blockout"}
    item.zone_ids = ["back"]
    assert _schedule(config, "2026-06-03T12:30") == set()
    item.zone_ids = ["back", "front"]
    assert _schedule(config, "2026-06-03T12:30") == {"blockout"}


def test_blockout_with_equal_times_lasts_a_day(
    config: MowSenseConfig, zone: Zone
) -> None:
    config.blockouts = [
        Blockout(name="Sunday", weekdays=[6], start=time(0), end=time(0))
    ]
    assert _schedule(config, "2026-06-07T12:00") == {"blockout"}
    assert _schedule(config, "2026-06-08T12:00") == set()


# --- DST: Sydney skips 02:00-03:00 on 2026-10-04 and repeats it on 2026-04-05 ---


def test_overrun_is_measured_in_real_time(config: MowSenseConfig, zone: Zone) -> None:
    config.quiet_hours = QuietHours(start=time(3, 30), end=time(5))
    zone.windows = [MowWindow(start=time(0), latest_start=time(23))] * 7
    # 60 minutes from 01:45 end at 03:45 when the clocks skip an hour ...
    assert _schedule(config, "2026-10-04T01:45") == {"would_overrun_blockout"}
    assert _schedule(config, "2026-10-03T01:45") == set()
    # ... and at 02:30, for the second time, when they repeat one.
    second = _at("2026-04-05T02:45", fold=1)
    assert _schedule(config, _at("2026-04-05T02:45")) == set()
    assert _schedule(config, second) == {"would_overrun_blockout"}


def test_blockout_covers_both_passes_of_a_repeated_hour(
    config: MowSenseConfig, zone: Zone
) -> None:
    config.quiet_hours = QuietHours(start=time(1), end=time(2, 30))
    zone.windows = [MowWindow(start=time(0), latest_start=time(23))] * 7
    assert _schedule(config, _at("2026-04-05T02:45")) == {"blockout"}
    assert _schedule(config, _at("2026-04-05T02:15", fold=1)) == {"blockout"}
    assert _schedule(config, _at("2026-04-05T02:30", fold=1)) == set()


def test_skipped_time_moves_forward() -> None:
    skipped = scheduler.to_utc(date(2026, 10, 4), time(2, 30), TZ)
    assert skipped == _at("2026-10-04T03:30").astimezone(UTC)


def test_planned_start_keeps_local_time_across_dst(zone: Zone) -> None:
    now = _at("2026-10-03T16:00")
    planned = scheduler.planned_start(zone, now, TZ)
    assert planned == datetime(2026, 10, 3, 23, tzinfo=UTC)  # 10:00 at UTC+11
    assert planned - now.astimezone(UTC) == timedelta(hours=17)


# --- Planned start and next mow ---


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        ("2026-06-03T07:00", "2026-06-03T10:00"),
        ("2026-06-03T12:34", "2026-06-03T12:34"),
        ("2026-06-03T15:00", "2026-06-03T15:00"),
        ("2026-06-03T15:01", "2026-06-05T10:00"),  # no mowing on Thursday
    ],
)
def test_planned_start(zone: Zone, now: str, expected: str) -> None:
    zone.windows[3] = None
    assert scheduler.planned_start(zone, _at(now), TZ) == _at(expected)


def test_planned_start_without_any_window(zone: Zone) -> None:
    zone.windows = [None] * 7
    assert scheduler.planned_start(zone, _at("2026-06-03T12:00"), TZ) is None


def _next(
    config: MowSenseConfig,
    now: str,
    *,
    blocked_today: bool = False,
    growth_per_day_mm: float = 0.0,
    **state: Any,
) -> datetime | None:
    state = {"predicted_growth_mm": TARGET, **state}
    return scheduler.next_mow(
        config,
        config.zones[0],
        ZoneState(**state),
        _at(now),
        TZ,
        blocked_today=blocked_today,
        growth_per_day_mm=growth_per_day_mm,
    )


def test_next_mow(config: MowSenseConfig, zone: Zone) -> None:
    now = "2026-06-10T08:00"
    last = _at("2026-06-09T12:00")
    assert _next(config, now) == _at("2026-06-10T10:00")
    assert _next(config, now, blocked_today=True) == _at("2026-06-11T10:00")
    assert _next(config, now, last_mow=last) == _at("2026-06-11T10:00")
    until = _at("2026-06-12T13:00")
    assert _next(config, now, product_until=until) == until
    assert _next(config, now, product_until=_at("2026-06-12T16:00")) == _at(
        "2026-06-13T10:00"
    )


def test_next_mow_below_the_target_is_the_maximum_interval(
    config: MowSenseConfig, zone: Zone
) -> None:
    state = {"predicted_growth_mm": 1.0, "last_mow": _at("2026-06-09T12:00")}
    assert _next(config, "2026-06-10T08:00", **state) == _at("2026-06-23T10:00")
    zone.max_interval_days = 0
    assert _next(config, "2026-06-10T08:00", **state) is None


def test_next_mow_follows_the_growth_rate(config: MowSenseConfig, zone: Zone) -> None:
    now = "2026-06-10T08:00"
    state = {"predicted_growth_mm": TARGET - 6, "growth_per_day_mm": 2.0}
    last = _at("2026-06-09T12:00")
    assert _next(config, now, last_mow=last, **state) == _at("2026-06-13T10:00")
    # A change of the growth target changes the estimate.
    zone.turf.growth_target_mm = TARGET - 3
    assert _next(config, now, last_mow=last, **state) == _at("2026-06-12T10:00")
    zone.turf.growth_target_mm = None
    # The intervals still hold.
    zone.min_interval_days = 5
    assert _next(config, now, last_mow=last, **state) == _at("2026-06-14T10:00")
    state["growth_per_day_mm"] = 0.01
    assert _next(config, now, last_mow=last, **state) == _at("2026-06-23T10:00")
    zone.max_interval_days = 0
    assert _next(config, now, last_mow=last, **state) is None


def test_next_mow_avoids_blockouts(config: MowSenseConfig, zone: Zone) -> None:
    lunch = Blockout(
        name="Lunch", weekdays=list(range(7)), start=time(10, 30), end=time(12)
    )
    config.blockouts = [lunch]
    # 60 minutes from 10:00 would run into it, so the mow starts afterwards.
    assert _next(config, "2026-06-10T08:00") == _at("2026-06-10T12:00")
    lunch.end = time(16)
    assert _next(config, "2026-06-10T08:00") is None


# --- Choosing a zone ---


def _candidate(zone_id: str, ratio: float, **values: Any) -> Candidate:
    defaults = {
        "order": 0,
        "planned_start": _at("2026-06-03T10:00"),
        "ready_except_vision": True,
    }
    return Candidate(zone_id=zone_id, ratio=ratio, **{**defaults, **values})


def test_priority() -> None:
    zones = [
        _candidate("a", 1.0, order=3),
        _candidate("b", 1.5, order=2),
        _candidate("c", 1.0, order=1),
    ]
    assert [item.zone_id for item in scheduler.by_priority(zones)] == ["b", "c", "a"]


def test_blocked_zones_are_passed_over() -> None:
    now = _at("2026-06-03T10:00")
    blocked = _candidate("a", 3.0, ready_except_vision=False)
    dark = _candidate("b", 2.0, low_light=True)
    later = _candidate("c", 1.9, planned_start=_at("2026-06-03T11:00"))
    never = _candidate("d", 1.8, planned_start=None)
    ready = _candidate("e", 1.0)
    zones = [blocked, dark, later, never]
    assert scheduler.next_in_line([*zones, ready], now) == "e"
    assert scheduler.next_in_line(zones, now) is None


def test_lead_time() -> None:
    zones = [_candidate("a", 1.0)]
    assert scheduler.next_in_line(zones, _at("2026-06-03T09:44:59")) is None
    assert scheduler.next_in_line(zones, _at("2026-06-03T09:45")) == "a"


def test_vision_validity() -> None:
    checked = _at("2026-06-03T09:45")
    assert scheduler.is_vision_valid(checked, _at("2026-06-03T10:15"))
    assert not scheduler.is_vision_valid(checked, _at("2026-06-03T10:15:01"))
    assert not scheduler.is_vision_valid(None, checked)
