"""Evaluates every zone, starts scheduled mows and carries out people's commands."""

import asyncio
import logging
from collections.abc import Callable, Coroutine, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Final

from astral.sun import elevation
from homeassistant.const import (
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.sun import get_astral_observer
from homeassistant.util import dt as dt_util

from .alerts import EVENT_TAP, AlertDesk
from .const import DOMAIN, BlockerReason, SwitchName
from .control.actuator import ActuationResult, Actuator, Command
from .control.occupancy import rules_for
from .control.passages import Due
from .control.session import SessionManager
from .decision_log import DecisionLog
from .delays import DelayWatcher
from .engine import gates, growth, records, scheduler, wetness
from .engine.turf import EXPOSURE_FACTORS, growth_target_mm
from .models import (
    CommandKind,
    FailurePolicy,
    LogKind,
    Mower,
    MowSenseConfig,
    ObstacleState,
    StartType,
    WeatherHour,
    WeatherSettings,
    WeatherSource,
    Zone,
    ZoneState,
)
from .notify import EventSink, EventType, MowSenseEvent, Notifier
from .store import ConfigStore, HistoryStore, StateStore
from .vision import VisionGate, VisionOutcome, VisionStatus
from .vision.checker import CheckRun, VisionChecker
from .weather import WeatherProvider, WeatherSnapshot, as_number
from .weather.ha_entities import HaWeatherProvider
from .weather.open_meteo import OpenMeteoProvider
from .weather.resolver import ResolvedWeather, WeatherResolver

_LOGGER = logging.getLogger(__name__)

EVALUATION_INTERVAL: Final = timedelta(minutes=5)
DEBOUNCE_S: Final = 1.5
DEBOUNCE_MAX_S: Final = 5.0
# A longer time without weather is a gap, which is filled from history or averages.
MAX_STEP: Final = timedelta(hours=1)
DEFAULT_PRODUCT_DAYS: Final = 3.0
IMAGE_CARE_INTERVAL: Final = timedelta(hours=1)
# Stops an obstacle check that should have ended by itself. Much longer than any check
# takes, including the wait for the ones before it.
VISION_LIMIT_S: Final = 900
# A frame that was too dark is tried again at the second evaluation after it.
DARK_RETRY: Final = timedelta(minutes=9)
# Waiting for light ends a little before the latest start, so that a zone that is set to
# mow after a failed check can still start in time.
LIGHT_MARGIN: Final = timedelta(minutes=1)


class ChangeDebouncer:
    """Runs an action once changes stop for 1.5 s, or 5 s after the first change."""

    def __init__(
        self, loop: asyncio.AbstractEventLoop, action: Callable[[], None]
    ) -> None:
        """Start idle."""
        self._loop = loop
        self._action = action
        self._deadline: float | None = None
        self._timer: asyncio.TimerHandle | None = None

    def trigger(self) -> None:
        """Report a change."""
        now = self._loop.time()
        if self._deadline is None:
            self._deadline = now + DEBOUNCE_MAX_S
        if self._timer:
            self._timer.cancel()
        delay = max(0.0, min(DEBOUNCE_S, self._deadline - now))
        self._timer = self._loop.call_later(delay, self._fire)

    def cancel(self) -> None:
        """Forget waiting changes."""
        if self._timer:
            self._timer.cancel()
        self._timer = self._deadline = None

    def _fire(self) -> None:
        self._timer = self._deadline = None
        self._action()


@dataclass(frozen=True, slots=True, kw_only=True)
class ZoneSnapshot:
    """What the latest evaluation found for a zone."""

    zone_id: str
    evaluated_at: datetime
    predicted_growth_mm: float
    simulated_growth_mm: float | None  # after simulated mows
    growth_target_mm: float
    wetness_score: float
    scheduled: gates.GateResult  # every scheduled check, as of now
    planned_start: datetime | None
    next_mow: datetime | None
    next_in_line: bool  # would be checked for obstacles, then mowed
    vision_check_due: bool
    weather_fallbacks: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class StartResult:
    """What became of a request to mow."""

    session_id: str | None  # None if it was rejected
    blockers: tuple[BlockerReason, ...] = ()
    warnings: tuple[BlockerReason, ...] = ()

    @property
    def accepted(self) -> bool:
        """Whether a session began. It can still be stopped by a later check."""
        return self.session_id is not None


class MowSenseCoordinator:
    """Keeps growth and wetness up to date, evaluates the checks and starts mows.

    Entities, services, notification taps and the panel all use its command methods.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        config: ConfigStore,
        state: StateStore,
        history: HistoryStore,
        *,
        vision: VisionGate | None = None,
        sink: EventSink | None = None,
    ) -> None:
        """Create the coordinator without starting it."""
        self.hass = hass
        self.snapshots: dict[str, ZoneSnapshot] = {}
        self.config = self._config = config
        self.state = self._state = state
        self._provider = self._create_provider(config.data.weather)
        self._provider_key = self._key(config.data.weather)
        self._resolver = WeatherResolver(hass, self._estimate_solar)
        self._debouncer = ChangeDebouncer(hass.loop, self._evaluate_soon)
        self._lock = asyncio.Lock()
        self._listeners: list[Callable[[], None]] = []
        self._unsubscribe: list[Callable[[], None]] = []
        self._unsubscribe_states: Callable[[], None] | None = None
        self._tasks: set[asyncio.Task[None]] = set()
        # When each zone last passed its vision check.
        self._vision_passed_at: dict[str, datetime] = {}
        # When each zone was last too dark to check, by its picture.
        self._dark_at: dict[str, datetime] = {}
        self._light_deadlines: list[datetime] = []
        self.checker = VisionChecker(hass, config, history, self._sun_elevation)
        self._vision = vision or self.checker
        self._vision_task: asyncio.Task[None] | None = None
        self.log = self._log = DecisionLog(config, history)
        self._notifier = Notifier(hass, config, self._log)
        self.sink = self._sink = sink or self._notifier
        self.alerts = AlertDesk(self)
        self._delays = DelayWatcher(lambda: self._state.data.sensor_alerts)
        self._actuator = Actuator(hass, config, state, self._log)
        self.sessions = SessionManager(
            hass,
            config=config,
            state=state,
            actuator=self._actuator,
            rules=self,
            sink=self._sink,
            log=self._log,
        )
        self._base_weather: WeatherSnapshot | None = None
        self._running = False
        self._cancel_start_timer: Callable[[], None] | None = None
        # A session that Mark as Clean started, which may begin after the latest start.
        self._late_session_id: str | None = None
        self._logged: dict[str, tuple[BlockerReason, ...]] = {}
        self._entered_durations: dict[str, float] = {}

    # --- Lifecycle ---

    @callback
    def async_start(self) -> None:
        """Follow time, settings and entities, and evaluate once now."""
        self._running = True
        self._sync_zones()
        self._unsubscribe = [
            async_track_time_interval(
                self.hass, self._on_interval, EVALUATION_INTERVAL
            ),
            async_track_time_interval(
                self.hass, self._on_image_care, IMAGE_CARE_INTERVAL
            ),
            self._config.async_add_listener(self._on_config_change),
            self.hass.bus.async_listen(EVENT_TAP, self.alerts.async_on_tap),
        ]
        self._track_entities()
        self.sessions.async_start()
        self.run_in_background(
            self._async_care_for_images(startup=True), "mowsense image care"
        )
        self._evaluate_soon()

    async def async_stop(self, _event: Event | None = None) -> None:
        """Stop following changes and wait for running work to end."""
        self._running = False
        self._clear_start_timer()
        self._actuator.async_stop()
        await self.sessions.async_stop()
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        if self._unsubscribe_states:
            self._unsubscribe_states()
            self._unsubscribe_states = None
        self._debouncer.cancel()
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await self._notifier.async_stop()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call the listener after every evaluation. Returns a function to stop."""
        self._listeners.append(listener)

        @callback
        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    @staticmethod
    def _key(settings: WeatherSettings) -> tuple[WeatherSource, str | None]:
        return settings.source, settings.entity_id

    def _create_provider(self, settings: WeatherSettings) -> WeatherProvider:
        if settings.source is WeatherSource.OPEN_METEO or settings.entity_id is None:
            return OpenMeteoProvider(self.hass)
        return HaWeatherProvider(self.hass, settings.entity_id, self._estimate_solar)

    @callback
    def _track_entities(self) -> None:
        if self._unsubscribe_states:
            self._unsubscribe_states()
        self._unsubscribe_states = async_track_state_change_event(
            self.hass, _relevant_entities(self._config.data), self._on_state_change
        )

    @callback
    def _on_config_change(self, config: MowSenseConfig) -> None:
        if self._provider_key != (key := self._key(config.weather)):
            self._provider_key = key
            self._provider = self._create_provider(config.weather)
        self._sync_zones()
        self._track_entities()
        self._debouncer.trigger()

    @callback
    def _on_state_change(self, _event: Event[Any]) -> None:
        self._debouncer.trigger()

    @callback
    def _on_interval(self, _now: datetime) -> None:
        self._evaluate_soon()

    @callback
    def _evaluate_soon(self) -> None:
        # In the background, so a slow weather source cannot delay startup.
        self.run_in_background(self.async_evaluate(), "mowsense evaluation")

    @callback
    def _on_image_care(self, _now: datetime) -> None:
        self.run_in_background(self._async_care_for_images(), "mowsense image care")

    async def _async_care_for_images(self, *, startup: bool = False) -> None:
        """Delete images that are due. Problems must not affect anything else."""
        try:
            if startup:
                await self.checker.async_finish_deletions()
            await self.checker.async_apply_retention()
        except Exception as err:
            _LOGGER.warning("Could not tidy up images: %s", type(err).__name__)

    def run_in_background(
        self, work: Coroutine[Any, Any, None], name: str
    ) -> asyncio.Task[None]:
        """Run a task that ends with the coordinator."""
        task = self.hass.async_create_background_task(work, name)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    # --- Sun ---

    def _sun_elevation(self, at: datetime) -> float:
        return elevation(get_astral_observer(self.hass), at)

    def _estimate_solar(self, at: datetime, cloud: float) -> float:
        return growth.estimate_solar_w(self._sun_elevation(at), cloud)

    # --- Evaluation ---

    async def async_evaluate(self) -> None:
        """Update growth and wetness, then evaluate every zone."""
        async with self._lock:
            provider = self._provider
            snapshot = await provider.async_get_snapshot()
            now = dt_util.utcnow()
            settings = self._config.data.weather
            self._base_weather = snapshot
            weather = self._resolver.resolve(snapshot, settings, now)
            if weather.conditions is not None:
                await self._async_fill_gap(provider, now)
            # Nothing below waits, so settings and states stay the same throughout.
            self._sync_zones()
            self._update_models(weather, now)
            self._evaluate_zones(weather, now)
            self._state.async_schedule_save()
            self._log.prune()
            days = self._config.data.retention.history_days
            self.alerts.prune(now - timedelta(days=days))
            events = self._find_delays(now)
            if self._running:
                self._act_on_schedule(now)
                self.sessions.kick()
        self._notify_listeners()
        for event in events:
            await self._sink.async_emit(event)

    def _notify_listeners(self) -> None:
        for listener in list(self._listeners):
            listener()

    def _sync_zones(self) -> None:
        """Give every zone a state and forget zones that were deleted.

        A newly entered typical duration replaces the measured ones.
        """
        zones = self._state.data.zones
        known = {zone.id for zone in self._config.data.zones}
        for zone_id in known - set(zones):
            zones[zone_id] = ZoneState()
        for zone_id in set(zones) - known:
            del zones[zone_id]
        entered = {z.id: z.typical_duration_min for z in self._config.data.zones}
        for zone_id, minutes in entered.items():
            if self._entered_durations.get(zone_id, minutes) != minutes:
                zones[zone_id].recent_durations_min = []
                self._state.async_schedule_save()
        self._entered_durations = entered

    async def _async_fill_gap(self, provider: WeatherProvider, now: datetime) -> None:
        """Add hours that were missed, or the past day on a new install."""
        state = self._state.data
        hours = state.weather_hours
        if state.weather_at is None:
            start = growth.hour_start(now) - growth.LIGHT_HOURS * growth.HOUR
        elif now - state.weather_at > MAX_STEP:
            start = state.weather_at
        else:
            return
        known = {item.start for item in hours}
        missing = [h for h in growth.hour_range(start, now) if h not in known]
        if not missing:
            return
        history: list[WeatherHour] = []
        try:
            history = await provider.async_get_history(
                missing[0], missing[-1] + growth.HOUR
            )
        except Exception as err:  # fall back to averages, whatever went wrong
            _LOGGER.warning("Could not read past weather: %s", type(err).__name__)
        growth.fill_gaps(hours, missing, history)
        lows = state.recent_lows
        for item in sorted(history, key=lambda hour: hour.start):
            end = item.start + growth.HOUR
            if not lows or end > lows[-1].at:
                wetness.record_temperature(lows, end, item.temperature_c)

    def _update_models(self, weather: ResolvedWeather, now: datetime) -> None:
        """Bring wetness, the hourly weather and growth up to now."""
        config, state = self._config.data, self._state.data
        if weather.temperature_c is not None:
            wetness.record_temperature(state.recent_lows, now, weather.temperature_c)
        if weather.conditions is not None:
            last = state.weather_at or now
            if now - last > MAX_STEP:
                self._replay_wetness(last, now)
                last = growth.hour_start(now)
            self._step_wetness(weather, last, now)
            state.weather_at = now
            for zone in config.zones:
                growth.advance_growth(
                    zone,
                    state.zones[zone.id],
                    state.weather_hours,
                    now,
                    self._sun_elevation,
                )
            # Keep the hours that the next H24 and average need.
            oldest = growth.hour_start(now) - growth.LIGHT_HOURS * growth.HOUR
            state.weather_hours = [h for h in state.weather_hours if h.start >= oldest]
        if weather.rain_sensor_on:
            for zone in config.zones:
                state.zones[zone.id].surface_water_mm = wetness.MAX_WATER_MM

    def _step_wetness(
        self, weather: ResolvedWeather, start: datetime, end: datetime
    ) -> None:
        """Apply the current weather to the time since the last evaluation."""
        conditions = weather.conditions
        hours = (end - start) / growth.HOUR
        if conditions is None or hours <= 0:
            return
        rain = self._resolver.take_rain(
            weather, self._config.data.weather, hours, end
        )
        growth.record_conditions(
            self._state.data.weather_hours, start, end, conditions, rain
        )
        self._apply_wetness(conditions, start, hours, rain)

    def _replay_wetness(self, start: datetime, now: datetime) -> None:
        """Apply the recorded hours of a gap, up to the start of the current hour."""
        records = {item.start: item for item in self._state.data.weather_hours}
        for hour in growth.hour_range(start, now):
            if (record := records.get(hour)) is None:
                continue
            begin = max(start, hour)
            share = (hour + growth.HOUR - begin) / growth.HOUR
            conditions = growth.Conditions(
                temperature_c=record.temperature_c,
                humidity=record.humidity,
                wind_ms=record.wind_ms,
                cloud=record.cloud,
                solar_w=record.solar_w,
            )
            self._apply_wetness(conditions, begin, share, record.rain_mm * share)

    def _apply_wetness(
        self, conditions: growth.Conditions, start: datetime, hours: float, rain: float
    ) -> None:
        middle = start + hours / 2 * growth.HOUR
        daylight = self._sun_elevation(middle) > 0
        for zone in self._config.data.zones:
            zone_state = self._state.data.zones[zone.id]
            zone_state.surface_water_mm = wetness.step_water(
                zone_state.surface_water_mm,
                conditions,
                hours=hours,
                rain_mm=rain,
                daylight=daylight,
                exposure_factor=EXPOSURE_FACTORS[zone.turf.exposure],
                drying_scale=zone.drying_scale,
            )

    # --- Checks ---

    def _evaluate_zones(self, weather: ResolvedWeather, now: datetime) -> None:
        tz = dt_util.get_default_time_zone()
        config, state = self._config.data, self._state.data
        scheduled: dict[str, gates.GateResult] = {}
        candidates: list[scheduler.Candidate] = []
        self._light_deadlines = []
        for zone in config.zones:
            zone_state = self._effective_state(zone)
            live = self._live_blockers(zone, zone_state, weather, now)
            # Only for the schedule: a person may try again at once.
            if zone_state.passage_failed_on == dt_util.as_local(now).date():
                live.add(BlockerReason.PASSAGE_NOT_CONFIRMED)
            planned = scheduler.planned_start(zone, now, tz)
            light_deadline = self._light_deadline(zone, now)
            low_light = now < light_deadline and self._is_dark(zone, planned or now)
            scheduled[zone.id] = self._check(zone, live, now, low_light=low_light)
            self._log_evaluation(zone.id, scheduled[zone.id])
            ready = (
                planned is not None
                and self._check(zone, live, planned).ready_except_vision
            )
            if (
                ready
                and low_light
                and planned is not None
                and scheduler.is_in_lead(planned, now)
            ):
                self._light_deadlines.append(light_deadline)
            candidates.append(
                scheduler.Candidate(
                    zone_id=zone.id,
                    ratio=scheduler.due_ratio(zone, zone_state, planned or now, tz),
                    order=zone.order,
                    planned_start=planned,
                    ready_except_vision=ready,
                    low_light=low_light,
                )
            )

        chosen = scheduler.next_in_line(candidates, now)
        planned_starts = {item.zone_id: item.planned_start for item in candidates}
        self.snapshots = {
            zone.id: ZoneSnapshot(
                zone_id=zone.id,
                evaluated_at=now,
                predicted_growth_mm=state.zones[zone.id].predicted_growth_mm,
                simulated_growth_mm=state.zones[zone.id].simulated_growth_mm,
                growth_target_mm=growth_target_mm(zone.turf),
                wetness_score=wetness.wetness_score(
                    state.zones[zone.id].surface_water_mm
                ),
                scheduled=scheduled[zone.id],
                planned_start=planned_starts[zone.id],
                next_mow=scheduler.next_mow(
                    config,
                    zone,
                    self._effective_state(zone),
                    now,
                    tz,
                    blocked_today=any(
                        item.check is gates.Check.TODAY
                        for item in scheduled[zone.id].blockers
                    ),
                    growth_per_day_mm=growth.recent_growth_per_day(
                        zone,
                        state.zones[zone.id],
                        state.weather_hours,
                        now,
                        self._sun_elevation,
                    ),
                ),
                next_in_line=zone.id == chosen,
                vision_check_due=(
                    zone.id == chosen
                    and self.needs_vision(zone)
                    and not scheduler.is_vision_valid(
                        self._vision_passed_at.get(zone.id),
                        planned_starts[zone.id] or now,
                    )
                ),
                weather_fallbacks=weather.fallbacks,
            )
            for zone in config.zones
        }

    def _effective_state(self, zone: Zone) -> ZoneState:
        return records.effective_state(
            self._state.data.zones[zone.id],
            dry_run=self._config.data.switches.dry_run,
        )

    def _check(
        self,
        zone: Zone,
        live: set[BlockerReason],
        at: datetime,
        start_type: StartType = StartType.SCHEDULED,
        *,
        low_light: bool = False,
        late: bool = False,
    ) -> gates.GateResult:
        """Apply the checks of a type of start to a start at ``at``.

        ``low_light`` tells that the obstacle check waits for light, and ``late`` that
        the start may come after the latest start time.
        """
        config = self._config.data
        failing = live | scheduler.schedule_blockers(
            config,
            zone,
            self._effective_state(zone),
            at,
            dt_util.get_default_time_zone(),
        )
        if late:
            failing.discard(BlockerReason.OUTSIDE_WINDOW)
        if self._lacks_vision(zone, at):
            failing.add(
                BlockerReason.LOW_LIGHT if low_light else BlockerReason.VISION_PENDING
            )
        facts = gates.GateFacts(
            failing=frozenset(failing), dry_run=config.switches.dry_run
        )
        return gates.evaluate(facts, start_type)

    @staticmethod
    def needs_vision(zone: Zone) -> bool:
        """Return whether the zone is checked for obstacles."""
        return zone.camera_entity_id is not None and bool(zone.polygon)

    def _lacks_vision(self, zone: Zone, at: datetime) -> bool:
        """Return whether a start at ``at`` needs an obstacle check first."""
        return self.needs_vision(zone) and not scheduler.is_vision_valid(
            self._vision_passed_at.get(zone.id), at
        )

    def _light_deadline(self, zone: Zone, now: datetime) -> datetime:
        """Return until when a scheduled check waits for light."""
        tz = dt_util.get_default_time_zone()
        if (planned := scheduler.planned_start(zone, now, tz)) is None:
            return now
        return (scheduler.latest_start(zone, planned, tz) or now) - LIGHT_MARGIN

    def _is_dark(self, zone: Zone, start: datetime) -> bool:
        """Return whether it is too dark now for the check that a start needs."""
        if not self._lacks_vision(zone, start):
            return False
        now = dt_util.utcnow()
        dark_at = self._dark_at.get(zone.id)
        return self._sun_elevation(now) < zone.vision.min_sun_elevation or (
            dark_at is not None and now - dark_at < DARK_RETRY
        )

    def _find_delays(self, now: datetime) -> list[MowSenseEvent]:
        """Return the delays and sensor problems that people should know about."""
        config = self._config.data
        mowers = {mower.id: mower for mower in config.mowers}
        sensors: dict[str, dict[BlockerReason, list[str]]] = {}
        for zone in config.zones:
            battery = mowers[zone.mower_id].battery_entity_id
            sensors[zone.id] = {
                BlockerReason.OCCUPANCY_SENSOR_UNAVAILABLE: [
                    entity_id
                    for entity_id in self._occupancy_sensors(zone)
                    if self._get_state(entity_id) not in (STATE_ON, STATE_OFF)
                ],
                BlockerReason.BATTERY_SENSOR_UNAVAILABLE: [battery] if battery else [],
                BlockerReason.WEATHER_STALE: ["weather"],
            }
        results = {key: item.scheduled for key, item in self.snapshots.items()}
        return self._delays.update(config.zones, results, sensors, now)

    def _live_blockers(
        self, zone: Zone, zone_state: ZoneState, weather: ResolvedWeather, now: datetime
    ) -> set[BlockerReason]:
        """Return the failing checks that do not depend on the planned start."""
        config, state = self._config.data, self._state.data
        limits = config.weather
        today = dt_util.as_local(now).date()
        score = wetness.wetness_score(zone_state.surface_water_mm)
        frost = wetness.had_frost(state.recent_lows, now, limits.frost_limit_c)
        mower = next(item for item in config.mowers if item.id == zone.mower_id)
        checks = {
            BlockerReason.MASTER_DISABLED: not config.switches.master_enable,
            BlockerReason.VACATION_PAUSED: config.switches.vacation_pause,
            BlockerReason.AUTO_MOW_OFF: not zone.auto_mow,
            BlockerReason.START_ACTION_MISSING: not zone.start_action,
            BlockerReason.SKIPPED_TODAY: zone_state.skipped_on == today,
            BlockerReason.STOPPED_BY_PERSON: state.stopped_by_person_on == today,
            BlockerReason.OBSTACLE_BLOCKED_TODAY: (
                zone_state.obstacle_blocked_on == today
            ),
            BlockerReason.VISION_FAILED_TODAY: zone_state.vision_failed_on == today,
            BlockerReason.PARTIAL_MOW_TODAY: zone_state.partial_mow_on == today,
            BlockerReason.WET_LAWN: score >= limits.wetness_limit,
            BlockerReason.RAINING: weather.raining,
            BlockerReason.RAIN_FORECAST: weather.rain_expected,
            BlockerReason.FROST: frost,
            BlockerReason.WEATHER_STALE: weather.stale,
            BlockerReason.SESSION_ACTIVE: state.session is not None,
        }
        failing = {reason for reason, fails in checks.items() if fails}
        return failing | self._occupancy_blockers(zone) | self._mower_blockers(mower)

    def _occupancy_sensors(self, zone: Zone) -> set[str]:
        return {
            entity_id
            for rule in rules_for(self._config.data, zone.id)
            for entity_id in rule.sensor_entity_ids
        }

    def _occupancy_blockers(self, zone: Zone) -> set[BlockerReason]:
        return gates.occupancy_blockers(
            {STATE_ON: True, STATE_OFF: False}.get(self._get_state(entity_id))
            for entity_id in self._occupancy_sensors(zone)
        )

    def _mower_blockers(self, mower: Mower) -> set[BlockerReason]:
        failing = gates.battery_blockers(
            mapped=mower.battery_entity_id is not None,
            level=as_number(self._get_state(mower.battery_entity_id)),
        )
        status = self._get_state(mower.entity_id)
        if status in (None, STATE_UNAVAILABLE, STATE_UNKNOWN):
            failing.add(BlockerReason.MOWER_UNAVAILABLE)
        elif status != "docked":
            failing.add(BlockerReason.MOWER_NOT_DOCKED)
        return failing

    def _get_state(self, entity_id: str | None) -> str | None:
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    def _log_evaluation(self, zone_id: str, result: gates.GateResult) -> None:
        """Log what blocks a zone, whenever that changes."""
        reasons = tuple(item.reason for item in result.blockers)
        if self._logged.get(zone_id) == reasons:
            return
        self._logged[zone_id] = reasons
        self._log.add(
            LogKind.EVALUATION,
            reasons[0].value if reasons else "ready",
            zone_id=zone_id,
            simulated=result.dry_run,
            data={"all": [reason.value for reason in reasons]},
        )

    # --- Scheduled starts ---

    def _act_on_schedule(self, now: datetime) -> None:
        """Check the next zone for obstacles, mow it, or wait for its start."""
        self._clear_start_timer()
        if self._state.data.session is not None:
            return
        zone = next((s for s in self.snapshots.values() if s.next_in_line), None)
        moments = list(self._light_deadlines)
        if zone is None:
            pass
        elif zone.vision_check_due:
            if self._vision_task is None or self._vision_task.done():
                self._vision_task = self.run_in_background(
                    self._async_scheduled_vision(self._get_zone(zone.zone_id)),
                    "mowsense scheduled vision check",
                )
        elif zone.scheduled.ready:
            self._request_start(zone.zone_id, StartType.SCHEDULED, "schedule")
        elif zone.planned_start is not None and zone.planned_start > now:
            moments.append(zone.planned_start)
        if moments and self._state.data.session is None:
            self._cancel_start_timer = async_call_later(
                self.hass, max(timedelta(), min(moments) - now), self._on_planned_start
            )

    def _clear_start_timer(self) -> None:
        if self._cancel_start_timer:
            self._cancel_start_timer()
            self._cancel_start_timer = None

    @callback
    def _on_planned_start(self, _now: datetime) -> None:
        self._cancel_start_timer = None
        self._evaluate_soon()

    async def _async_scheduled_vision(self, zone: Zone) -> None:
        await self.async_check_vision(zone, StartType.SCHEDULED)
        self._evaluate_soon()

    # --- What sessions ask ---

    def check_start(
        self,
        zone: Zone,
        start_type: StartType,
        *,
        own_session: bool = False,
        late: bool = False,
    ) -> gates.GateResult:
        """Evaluate every check for a start now.

        ``own_session`` ignores the active session, because it is the one asking.
        ``late`` allows a start after the latest start time.
        """
        now = dt_util.utcnow()
        weather = self._resolver.resolve(
            self._base_weather, self._config.data.weather, now
        )
        live = self._live_blockers(zone, self._effective_state(zone), weather, now)
        session = self._state.data.session
        if own_session:
            live.discard(BlockerReason.SESSION_ACTIVE)
            late = session is not None and session.id == self._late_session_id
        return self._check(zone, live, now, start_type, late=late)

    def interruption(self, zone: Zone, due: Due) -> BlockerReason | None:
        """Return the rain or blockout that ends a scheduled mow."""
        config, now = self._config.data, dt_util.utcnow()
        weather = self._resolver.resolve(self._base_weather, config.weather, now)
        if weather.raining:
            return BlockerReason.RAINING
        blocked = scheduler.blocked_intervals(
            config,
            zone.id,
            now,
            now + scheduler.DAY,
            dt_util.get_default_time_zone(),
        )
        if blocked and due(blocked[0].start):
            return BlockerReason.BLOCKOUT
        return None

    async def async_check_vision(self, zone: Zone, start_type: StartType) -> bool:
        """Check for obstacles, apply the result and return whether it passed.

        Passing only satisfies the vision check. Every other check still applies.
        """
        started = dt_util.utcnow()
        light_deadline = self._light_deadline(zone, started)
        planned = self._planned_start(zone, started, start_type)
        try:
            async with asyncio.timeout(VISION_LIMIT_S):
                outcome = await self._vision.async_check(zone.id, start_type)
        except Exception as err:  # whatever went wrong, the failure policy decides
            _LOGGER.warning("The obstacle check failed: %s", type(err).__name__)
            outcome = VisionOutcome(
                status=VisionStatus.FAILED, data={"error": type(err).__name__}
            )
        current = next((z for z in self._config.data.zones if z.id == zone.id), None)
        if current is None:
            return False
        now = dt_util.utcnow()
        self._dark_at.pop(zone.id, None)
        if (
            outcome.status is VisionStatus.LOW_LIGHT
            and start_type is StartType.SCHEDULED
            and now < light_deadline
        ):
            self._dark_at[zone.id] = now  # wait for light
            return False

        passed = self._apply_vision(current, outcome, started, now)
        event = self._describe_vision(current, outcome, planned, now, passed=passed)
        await self._state.async_save()
        self._notify_listeners()
        if event:
            await self._sink.async_emit(event)
        return passed

    def _planned_start(
        self, zone: Zone, now: datetime, start_type: StartType
    ) -> datetime | None:
        if start_type is not StartType.SCHEDULED:
            return None
        return scheduler.planned_start(zone, now, dt_util.get_default_time_zone())

    def _apply_vision(
        self, zone: Zone, outcome: VisionOutcome, started: datetime, now: datetime
    ) -> bool:
        """Record the result of a check and return whether the zone may be mowed."""
        state, status = self._state.data.zones[zone.id], outcome.status
        answered = status in (VisionStatus.CLEAR, VisionStatus.OBSTACLE)
        check = state.obstacle_check = ObstacleState(
            checked_at=now,
            obstacle=status is VisionStatus.OBSTACLE if answered else None,
        )
        if result := outcome.result:
            check.confidence = result.confidence
            check.objects = list(result.objects)
            check.reasoning = result.reasoning
            check.model = result.model
        if outcome.snapshot_id:
            state.last_image_at = now
        today = dt_util.as_local(now).date()
        passed = status is VisionStatus.CLEAR or (
            not answered and zone.vision.failure_policy is FailurePolicy.FAIL_OPEN
        )
        if passed:
            self._vision_passed_at[zone.id] = started
        elif answered:
            state.obstacle_blocked_on = today
        else:
            state.vision_failed_on = today
        return passed

    def _describe_vision(
        self,
        zone: Zone,
        outcome: VisionOutcome,
        planned: datetime | None,
        now: datetime,
        *,
        passed: bool,
    ) -> MowSenseEvent | None:
        """Return what to tell people. A clear result is only logged."""
        dry_run = self._config.data.switches.dry_run
        data = {**outcome.data, "passed": passed}
        if outcome.status is VisionStatus.CLEAR:
            self._log.add(
                LogKind.EVENT,
                "vision_clear",
                zone_id=zone.id,
                simulated=dry_run,
                data=data,
            )
            return None
        if planned:
            data["planned"] = planned.isoformat()
        if not passed:
            alert = self.alerts.create(zone.id, outcome.snapshot_id, now)
            data |= {"alert_id": alert.id, "buttons": True}
        return MowSenseEvent(
            type=EventType.VISION_PROBLEM,
            code=f"vision_{outcome.status.value}",
            zone_id=zone.id,
            simulated=dry_run,
            data=data,
        )

    def session_changed(self) -> None:
        """Tell listeners soon, when the session is done with the change."""
        if self._running:
            self.hass.loop.call_soon(self._notify_listeners)

    def session_ended(self) -> None:
        """Look for the next zone."""
        if self._running:
            self._debouncer.trigger()

    # --- Commands ---

    def _get_zone(self, zone_id: str) -> Zone:
        for zone in self._config.data.zones:
            if zone.id == zone_id:
                return zone
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="unknown_zone"
        )

    def _get_zone_state(self, zone_id: str) -> ZoneState:
        self._get_zone(zone_id)
        return self._state.data.zones.setdefault(zone_id, ZoneState())

    async def _async_changed(self, zone_id: str, code: str, **data: Any) -> None:
        """Save and log what a person did to a zone, then evaluate."""
        self._log.add(LogKind.EVENT, code, zone_id=zone_id, data=data)
        await self._state.async_save()
        if self._running:
            self._debouncer.trigger()

    def _request_start(
        self, zone_id: str, start_type: StartType, origin: str, *, late: bool = False
    ) -> StartResult:
        """Begin a session if every check passes. Nothing waits in between."""
        zone = self._get_zone(zone_id)
        result = self.check_start(zone, start_type, late=late)
        warnings = tuple(item.reason for item in result.warnings)
        blockers = tuple(
            item.reason
            for item in result.blockers
            # The session of a forced start does this check itself.
            if start_type is StartType.SCHEDULED or item.check is not gates.Check.VISION
        )
        session = None if blockers else self.sessions.begin(zone, start_type)
        if session:
            self._late_session_id = session.id if late else None
            self._delays.started(zone_id)
        self._log.add(
            LogKind.EVALUATION,
            "start_rejected" if blockers else "start_accepted",
            zone_id=zone_id,
            session_id=session.id if session else None,
            simulated=result.dry_run,
            data={
                "start_type": start_type.value,
                "origin": origin,
                "blockers": [item.value for item in blockers],
                "warnings": [item.value for item in warnings],
            },
        )
        return StartResult(
            session_id=session.id if session else None,
            blockers=blockers,
            warnings=warnings,
        )

    async def async_request_start(
        self, zone_id: str, start_type: StartType, origin: str
    ) -> StartResult:
        """Mow a zone now, or say why not. ``origin`` is who asked, for the log."""
        return self._request_start(zone_id, start_type, origin)

    async def async_skip_today(self, zone_id: str) -> None:
        """Do not start the zone by schedule until tomorrow."""
        state = self._get_zone_state(zone_id)
        state.skipped_on = dt_util.as_local(dt_util.utcnow()).date()
        await self._async_changed(zone_id, "skip_today")

    async def async_reset_growth(self, zone_id: str) -> None:
        """Treat the zone as mowed now, without changing its typical duration."""
        records.reset_growth(self._get_zone_state(zone_id), dt_util.utcnow())
        await self._async_changed(zone_id, "reset_growth")

    async def async_record_full_mow(self, zone_id: str) -> None:
        """Count the latest run of the zone as a full mow."""
        records.record_full_mow(self._get_zone_state(zone_id), dt_util.utcnow())
        await self._async_changed(zone_id, "record_full_mow")

    async def async_log_product(
        self, zone_id: str, days: float = DEFAULT_PRODUCT_DAYS
    ) -> None:
        """Start the don't-mow countdown after a product was applied."""
        if not 0 < days <= 365:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_days"
            )
        state = self._get_zone_state(zone_id)
        state.product_until = dt_util.utcnow() + timedelta(days=days)
        await self._async_changed(zone_id, "log_product", days=days)

    async def async_clear_product(self, zone_id: str) -> None:
        """End the don't-mow countdown."""
        self._get_zone_state(zone_id).product_until = None
        await self._async_changed(zone_id, "clear_product")

    async def async_accept_clean(
        self, zone_id: str, alerted_at: datetime, origin: str
    ) -> StartResult:
        """Treat the latest obstacle check as passed and mow if nothing else fails.

        After the latest start of the day of the alert, the window does not matter.
        """
        zone, state = self._get_zone(zone_id), self._get_zone_state(zone_id)
        now = dt_util.utcnow()
        state.obstacle_blocked_on = state.vision_failed_on = None
        if state.obstacle_check:
            state.obstacle_check.obstacle = False
        self._vision_passed_at[zone_id] = now
        tz = dt_util.get_default_time_zone()
        latest = scheduler.latest_start(zone, alerted_at, tz)
        result = self._request_start(
            zone_id,
            StartType.SCHEDULED,
            origin,
            late=latest is not None and now > latest,
        )
        self._notify_listeners()
        await self._async_changed(zone_id, "marked_clean")
        return result

    async def async_mark_clean_reference(self, zone_id: str) -> None:
        """Save the current camera frame as a clean reference. Never starts a mow."""
        await self.checker.async_capture_reference(self._get_zone(zone_id))
        self._log.add(LogKind.EVENT, "mark_clean_reference", zone_id=zone_id)

    async def async_test_vision(
        self, zone_id: str, on_state: Callable[[str], None] | None = None
    ) -> CheckRun:
        """Run an obstacle check that changes nothing."""
        return await self.checker.async_test(self._get_zone(zone_id), on_state)

    async def async_resume_session(
        self, prompt: str | None = None
    ) -> BlockerReason | None:
        """Resume a mow that occupancy interrupted. Return what blocks it, if any.

        ``prompt`` is the ID of the question that a notification asked.
        """
        try:
            return self.sessions.async_resume(prompt)
        except ValueError:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="nothing_to_resume"
            ) from None

    async def async_assign_manual_mow(self, run_id: str, zone_id: str) -> None:
        """Say which zone was mowed by hand, during the mow or afterwards."""
        zone, state = self._get_zone(zone_id), self._get_zone_state(zone_id)
        data = self._state.data
        session = data.session
        if session and session.id == run_id and session.start_type is None:
            session.zone_id = zone_id
        elif run := next((r for r in data.unassigned_runs if r.id == run_id), None):
            data.unassigned_runs.remove(run)
            # A later mow already took care of everything before it.
            if state.last_mow is None or state.last_mow <= run.ended_at:
                records.credit_run(
                    zone,
                    state,
                    minutes=run.duration_min,
                    ended_at=run.ended_at,
                    day=dt_util.as_local(run.ended_at).date(),
                    interrupted=False,
                )
        else:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_run"
            )
        await self._async_changed(zone_id, "assign_manual_mow")

    async def async_set_switch(
        self, name: SwitchName, on: bool, zone_id: str | None = None
    ) -> None:
        """Turn a global switch or a zone's ``auto_mow`` on or off.

        Raises ValidationError if the settings do not allow it.
        """
        if name is SwitchName.AUTO_MOW:
            zone_id = self._get_zone(zone_id or "").id

        def change(config: MowSenseConfig) -> None:
            if name is SwitchName.AUTO_MOW:
                zone = next(item for item in config.zones if item.id == zone_id)
                zone.auto_mow = on
            else:
                setattr(config.switches, name.value, on)

        await self._config.async_update(change)
        data = {"switch": name.value, "on": on}
        self._log.add(LogKind.EVENT, "switch", zone_id=zone_id, data=data)

    async def async_test_passage(
        self, passage_id: str, *, open_it: bool
    ) -> ActuationResult:
        """Open or close a passage by hand. Refused during any mow."""
        config = self._config.data
        passage = next((p for p in config.passages if p.id == passage_id), None)
        if passage is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_passage"
            )
        kind = CommandKind.OPEN_PASSAGE if open_it else CommandKind.CLOSE_PASSAGE
        return await self._actuator.async_execute(
            Command(kind=kind, mower=config.mowers[0], passage=passage, reason="test"),
            guard=lambda: self._state.data.session is None,
        )


def _relevant_entities(config: MowSenseConfig) -> Iterable[str]:
    """Return the entities whose changes can affect a check."""
    weather = config.weather
    overrides = weather.overrides
    found = {
        weather.entity_id,
        overrides.temperature,
        overrides.humidity,
        overrides.wind,
        overrides.solar,
        overrides.rainfall,
        overrides.rain_state,
        *(mower.entity_id for mower in config.mowers),
        *(mower.battery_entity_id for mower in config.mowers),
        *(item for rule in config.occupancy_rules for item in rule.sensor_entity_ids),
    }
    return sorted(item for item in found if item)
