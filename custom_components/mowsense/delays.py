"""Notices when a zone that should be mowed is not, and why (spec section 13)."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final

from homeassistant.util import dt as dt_util

from .const import BlockerReason
from .engine import gates, scheduler
from .models import Zone
from .notify import EventType, MowSenseEvent

SENSOR_PATIENCE: Final = timedelta(minutes=30)

_CHECK = gates.Check
_VISION: Final = frozenset({BlockerReason.VISION_PENDING, BlockerReason.LOW_LIGHT})
_SENSORS: Final = frozenset(
    {
        BlockerReason.OCCUPANCY_SENSOR_UNAVAILABLE,
        BlockerReason.BATTERY_SENSOR_UNAVAILABLE,
        BlockerReason.WEATHER_STALE,
    }
)
# Checks that can hold up a zone that is due. The others mean that it is not due, that
# a person decided it, or that people were already told.
_DELAYING: Final = frozenset(
    {
        _CHECK.BLOCKOUT_AND_FROST,
        _CHECK.RAIN_AND_DEW,
        _CHECK.OCCUPANCY,
        _CHECK.MOWER,
        _CHECK.BATTERY,
        _CHECK.VISION,
    }
)


@dataclass(frozen=True, slots=True)
class Delay:
    """A zone that could not start inside its window."""

    day: date
    reason: BlockerReason


class DelayWatcher:
    """Compares evaluations over time and returns what people should hear."""

    def __init__(self, sensor_alerts: Callable[[], dict[str, date]]) -> None:
        """``sensor_alerts`` returns the stored days of the latest sensor alerts."""
        self._sensor_alerts = sensor_alerts
        self._delays: dict[str, Delay] = {}
        self._told: dict[str, date] = {}  # zone -> day of the last "delayed"
        self._blocked_since: dict[str, datetime] = {}  # sensor -> since when

    def started(self, zone_id: str) -> None:
        """Forget the delay of a zone that is being mowed."""
        self._delays.pop(zone_id, None)

    def update(
        self,
        zones: Iterable[Zone],
        results: Mapping[str, gates.GateResult],
        sensors: Mapping[str, Mapping[BlockerReason, Iterable[str]]],
        now: datetime,
    ) -> list[MowSenseEvent]:
        """Look at the scheduled checks of every zone as of now.

        ``sensors`` tells which sensors cause the sensor problems of each zone.
        """
        today = dt_util.as_local(now).date()
        events: list[MowSenseEvent] = []
        blocking: dict[str, str] = {}  # sensor -> a zone that it blocks
        for zone in zones:
            result = results[zone.id]
            events += self._check_delay(zone, result, now, today)
            for reason in _blocking_sensors(result):
                for sensor in sensors[zone.id].get(reason, ()):
                    blocking.setdefault(sensor, zone.id)
        events += self._check_sensors(blocking, results, now, today)
        return events

    def _check_delay(
        self, zone: Zone, result: gates.GateResult, now: datetime, today: date
    ) -> list[MowSenseEvent]:
        events = []

        def report(code: str, reason: BlockerReason) -> None:
            events.append(
                MowSenseEvent(
                    type=EventType.DELAYED_SKIPPED,
                    code=code,
                    zone_id=zone.id,
                    simulated=result.dry_run,
                    data={"reason": reason.value},
                )
            )

        if delay := self._delays.get(zone.id):
            window = zone.windows[delay.day.weekday()]
            tz = dt_util.get_default_time_zone()
            if window is None or not zone.auto_mow:
                del self._delays[zone.id]
            elif now > scheduler.to_utc(delay.day, window.latest_start, tz):
                del self._delays[zone.id]
                report("skipped", delay.reason)
        reasons = [b.reason for b in result.blockers if b.reason not in _VISION]
        low_light = result.has(BlockerReason.LOW_LIGHT)
        if (reasons or low_light) and all(
            item.check in _DELAYING for item in result.blockers
        ):
            reason = reasons[0] if reasons else BlockerReason.LOW_LIGHT
            self._delays[zone.id] = Delay(today, reason)
            if self._told.get(zone.id) != today:
                self._told[zone.id] = today
                report("delayed", reason)
        return events

    def _check_sensors(
        self,
        blocking: Mapping[str, str],
        results: Mapping[str, gates.GateResult],
        now: datetime,
        today: date,
    ) -> list[MowSenseEvent]:
        self._blocked_since = {
            sensor: self._blocked_since.get(sensor, now) for sensor in blocking
        }
        alerts = self._sensor_alerts()
        events = []
        for sensor, zone_id in blocking.items():
            if (
                now - self._blocked_since[sensor] < SENSOR_PATIENCE
                or alerts.get(sensor) == today
            ):
                continue
            alerts[sensor] = today
            events.append(
                MowSenseEvent(
                    type=EventType.SENSOR_PROBLEM,
                    code="sensor_problem",
                    zone_id=zone_id,
                    simulated=results[zone_id].dry_run,
                    data={"sensor": sensor},
                )
            )
        return events


def _blocking_sensors(result: gates.GateResult) -> set[BlockerReason]:
    """Return the sensor problems of a zone that nothing else blocks."""
    reasons = {item.reason for item in result.blockers} - _VISION
    if BlockerReason.WEATHER_STALE in reasons:
        # Old weather also decides these, so they are part of the same problem.
        reasons -= {
            BlockerReason.WET_LAWN,
            BlockerReason.RAINING,
            BlockerReason.RAIN_FORECAST,
            BlockerReason.FROST,
        }
    return reasons if reasons <= _SENSORS else set()
