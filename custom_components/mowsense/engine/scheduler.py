"""When zones are due and may start (spec section 5)."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Final

from ..const import BlockerReason
from ..models import MowSenseConfig, Zone, ZoneState
from .growth import typical_duration_min
from .turf import growth_target_mm

DAY: Final = timedelta(days=1)
VISION_LEAD: Final = timedelta(minutes=15)
VISION_VALIDITY: Final = timedelta(minutes=30)
# Windows and blockouts repeat weekly, so a zone without a start in this many days
# has none at all.
SEARCH_DAYS: Final = 8
# Growth that needs longer than this to reach the target is not a useful estimate.
MAX_FORECAST_DAYS: Final = 365


@dataclass(frozen=True, slots=True)
class Interval:
    """A period in UTC, without its end."""

    start: datetime
    end: datetime


def to_utc(day: date, at: time, tz: tzinfo, *, fold: int = 0) -> datetime:
    """Convert a local wall-clock time.

    A time skipped by a DST change moves forward by the change. ``fold=1`` picks the
    second pass of a repeated time.
    """
    return datetime.combine(day, at, tz).replace(fold=fold).astimezone(UTC)


def _days(first: date, count: int) -> Iterator[date]:
    return (first + i * DAY for i in range(count))


# --- Due rules --------------------------------------------------------------------


def days_since_mow(
    zone: Zone, state: ZoneState, at: datetime, tz: tzinfo
) -> tuple[int, bool]:
    """Return local calendar days since the last mow and whether there was one.

    Without one, days count from the creation of the zone.
    """
    since = state.last_mow or zone.created_at
    days = (at.astimezone(tz).date() - since.astimezone(tz).date()).days
    return days, state.last_mow is not None


def is_within_min_interval(
    zone: Zone, state: ZoneState, at: datetime, tz: tzinfo
) -> bool:
    """Return whether the zone was mowed too recently."""
    days, mowed = days_since_mow(zone, state, at, tz)
    return mowed and days < zone.min_interval_days


def is_due_by_max_interval(
    zone: Zone, state: ZoneState, at: datetime, tz: tzinfo
) -> bool:
    """Return whether the zone is due whatever its growth."""
    days, _ = days_since_mow(zone, state, at, tz)
    return 0 < zone.max_interval_days <= days


def due_ratio(zone: Zone, state: ZoneState, at: datetime, tz: tzinfo) -> float:
    """Return growth / target, which is at least 1.0 at the maximum interval."""
    ratio = state.predicted_growth_mm / growth_target_mm(zone.turf)
    return max(1.0, ratio) if is_due_by_max_interval(zone, state, at, tz) else ratio


# --- Windows and blockouts --------------------------------------------------------


def planned_start(zone: Zone, now: datetime, tz: tzinfo) -> datetime | None:
    """Return the preferred start, or now if it has passed.

    After the latest start, this is the preferred start of the next allowed day.
    """
    now = now.astimezone(UTC)
    for day in _days(now.astimezone(tz).date(), SEARCH_DAYS):
        if (window := zone.windows[day.weekday()]) is None:
            continue
        if now <= to_utc(day, window.latest_start, tz):
            return max(now, to_utc(day, window.start, tz))
    return None


def latest_start(zone: Zone, at: datetime, tz: tzinfo) -> datetime | None:
    """Return the latest start on the local day of a moment, if there is a window."""
    day = at.astimezone(tz).date()
    if (window := zone.windows[day.weekday()]) is None:
        return None
    return to_utc(day, window.latest_start, tz)


def is_in_window(zone: Zone, at: datetime, tz: tzinfo) -> bool:
    """Return whether the zone may start at a moment."""
    day = at.astimezone(tz).date()
    if (window := zone.windows[day.weekday()]) is None:
        return False
    start = to_utc(day, window.start, tz)
    return start <= at.astimezone(UTC) <= to_utc(day, window.latest_start, tz)


def blocked_intervals(
    config: MowSenseConfig, zone_id: str, start: datetime, end: datetime, tz: tzinfo
) -> list[Interval]:
    """Return quiet hours and blockouts of a zone that overlap a period."""
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    first = start.astimezone(tz).date() - DAY  # may have begun the day before
    count = (end.astimezone(tz).date() - first).days + 1
    every_day = range(7)
    rules = [
        (item.weekdays, item.start, item.end)
        for item in config.blockouts
        if item.zone_ids is None or zone_id in item.zone_ids
    ]
    if quiet := config.quiet_hours:
        rules.append((list(every_day), quiet.start, quiet.end))

    found = []
    for day in _days(first, count):
        for weekdays, begins, ends in rules:
            if day.weekday() not in weekdays:
                continue
            last_day = day + DAY if ends <= begins else day
            interval = Interval(
                to_utc(day, begins, tz), to_utc(last_day, ends, tz, fold=1)
            )
            if interval.start < end and interval.end > start:
                found.append(interval)
    return sorted(found, key=lambda item: item.start)


def _duration(zone: Zone, state: ZoneState) -> timedelta:
    return timedelta(
        minutes=typical_duration_min(
            zone.typical_duration_min, state.recent_durations_min
        )
    )


def schedule_blockers(
    config: MowSenseConfig, zone: Zone, state: ZoneState, at: datetime, tz: tzinfo
) -> set[BlockerReason]:
    """Return the failing schedule checks for a start at ``at``."""
    at = at.astimezone(UTC)
    failing = set()
    if due_ratio(zone, state, at, tz) < 1:
        failing.add(BlockerReason.GROWTH_BELOW_TARGET)
    if is_within_min_interval(zone, state, at, tz):
        failing.add(BlockerReason.MIN_INTERVAL)
    if not is_in_window(zone, at, tz):
        failing.add(BlockerReason.OUTSIDE_WINDOW)
    blocked = blocked_intervals(config, zone.id, at, at + _duration(zone, state), tz)
    if any(item.start <= at for item in blocked):
        failing.add(BlockerReason.BLOCKOUT)
    elif blocked:
        failing.add(BlockerReason.WOULD_OVERRUN_BLOCKOUT)
    if state.product_until is not None and at < state.product_until:
        failing.add(BlockerReason.PRODUCT_COUNTDOWN)
    return failing


def next_mow(
    config: MowSenseConfig,
    zone: Zone,
    state: ZoneState,
    now: datetime,
    tz: tzinfo,
    *,
    blocked_today: bool,
    growth_per_day_mm: float = 0.0,
) -> datetime | None:
    """Return the next start that the schedule allows, or None if there is none.

    This is an estimate. A zone below its target is due when it reaches the target at
    ``growth_per_day_mm``, or at its maximum interval if that comes first.
    """
    now = now.astimezone(UTC)
    days, mowed = days_since_mow(zone, state, now, tz)
    shortest = zone.min_interval_days - days if mowed else 0
    missing = growth_target_mm(zone.turf) - state.predicted_growth_mm
    due: list[tuple[datetime, int]] = []  # not before this moment and this many days
    if missing <= 0:
        due.append((now, shortest))
    else:
        if growth_per_day_mm * MAX_FORECAST_DAYS >= missing:
            due.append((now + missing / growth_per_day_mm * DAY, shortest))
        if zone.max_interval_days:
            due.append((now, zone.max_interval_days - days))
    starts = [
        _first_start(
            config,
            zone,
            state,
            now=now,
            tz=tz,
            earliest=earliest,
            wait=max(wait, int(blocked_today)),
        )
        for earliest, wait in due
    ]
    return min((start for start in starts if start is not None), default=None)


def _first_start(
    config: MowSenseConfig,
    zone: Zone,
    state: ZoneState,
    *,
    now: datetime,
    tz: tzinfo,
    earliest: datetime,
    wait: int,
) -> datetime | None:
    """Return the first free start in a window, at least ``wait`` days from today."""
    if state.product_until is not None:
        earliest = max(earliest, state.product_until.astimezone(UTC))
    first = max(now.astimezone(tz).date() + wait * DAY, earliest.astimezone(tz).date())
    duration = _duration(zone, state)
    for day in _days(first, SEARCH_DAYS):
        if (window := zone.windows[day.weekday()]) is None:
            continue
        start = max(earliest, to_utc(day, window.start, tz))
        latest = to_utc(day, window.latest_start, tz)
        while start <= latest:
            blocked = blocked_intervals(config, zone.id, start, start + duration, tz)
            if not blocked:
                return start
            start = max(item.end for item in blocked)
    return None


# --- Choosing a zone and its vision check -----------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class Candidate:
    """A zone as seen by the choice of the next one to mow."""

    zone_id: str
    ratio: float
    order: int
    planned_start: datetime | None
    ready_except_vision: bool  # evaluated for the planned start
    low_light: bool = False


def by_priority(candidates: Iterable[Candidate]) -> list[Candidate]:
    """Sort by growth / target, then by the order in the GUI."""
    return sorted(candidates, key=lambda item: (-item.ratio, item.order))


def next_in_line(candidates: Iterable[Candidate], now: datetime) -> str | None:
    """Return the zone to check and mow next.

    Zones that are blocked, waiting for light or more than 15 minutes away from their
    planned start are passed over.
    """
    for item in by_priority(candidates):
        if (
            item.ready_except_vision
            and not item.low_light
            and item.planned_start is not None
            and is_in_lead(item.planned_start, now)
        ):
            return item.zone_id
    return None


def is_in_lead(planned: datetime, now: datetime) -> bool:
    """Return whether non-vision checks are evaluated for the planned start yet."""
    return now.astimezone(UTC) >= planned.astimezone(UTC) - VISION_LEAD


def is_vision_valid(checked_at: datetime | None, start: datetime) -> bool:
    """Return whether a vision result is still valid for a start."""
    if checked_at is None:
        return False
    return start.astimezone(UTC) - checked_at.astimezone(UTC) <= VISION_VALIDITY
