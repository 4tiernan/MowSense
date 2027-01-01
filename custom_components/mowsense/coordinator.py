"""Evaluates every zone, both on a timer and when something relevant changes."""

import asyncio
import logging
from collections.abc import Callable, Iterable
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
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.sun import get_astral_observer
from homeassistant.util import dt as dt_util

from .const import BlockerReason
from .engine import gates, growth, scheduler, wetness
from .engine.turf import EXPOSURE_FACTORS, growth_target_mm
from .models import (
    Mower,
    MowSenseConfig,
    StartType,
    WeatherHour,
    WeatherSettings,
    WeatherSource,
    Zone,
    ZoneState,
)
from .store import ConfigStore, StateStore
from .weather import WeatherProvider, as_number
from .weather.ha_entities import HaWeatherProvider
from .weather.open_meteo import OpenMeteoProvider
from .weather.resolver import ResolvedWeather, WeatherResolver

_LOGGER = logging.getLogger(__name__)

EVALUATION_INTERVAL: Final = timedelta(minutes=5)
DEBOUNCE_S: Final = 1.5
DEBOUNCE_MAX_S: Final = 5.0
# A longer time without weather is a gap, which is filled from history or averages.
MAX_STEP: Final = timedelta(hours=1)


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
    growth_target_mm: float
    wetness_score: float
    scheduled: gates.GateResult  # every scheduled check, as of now
    planned_start: datetime | None
    next_mow: datetime | None
    next_in_line: bool  # would be checked for obstacles, then mowed
    vision_check_due: bool
    weather_fallbacks: dict[str, str] = field(default_factory=dict)


class MowSenseCoordinator:
    """Keeps growth and wetness up to date and evaluates the checks of each zone."""

    def __init__(
        self, hass: HomeAssistant, config: ConfigStore, state: StateStore
    ) -> None:
        """Create the coordinator without starting it."""
        self.hass = hass
        self.snapshots: dict[str, ZoneSnapshot] = {}
        self._config = config
        self._state = state
        self._provider = self._create_provider(config.data.weather)
        self._provider_key = self._key(config.data.weather)
        self._resolver = WeatherResolver(hass, self._estimate_solar)
        self._debouncer = ChangeDebouncer(hass.loop, self._evaluate_soon)
        self._lock = asyncio.Lock()
        self._listeners: list[Callable[[], None]] = []
        self._unsubscribe: list[Callable[[], None]] = []
        self._unsubscribe_states: Callable[[], None] | None = None
        self._tasks: set[asyncio.Task[None]] = set()
        # When each zone last passed its vision check. Filled once mows can start.
        self._vision_passed_at: dict[str, datetime] = {}

    # --- Lifecycle ---

    @callback
    def async_start(self) -> None:
        """Follow time, settings and entities, and evaluate once now."""
        self._unsubscribe = [
            async_track_time_interval(
                self.hass, self._on_interval, EVALUATION_INTERVAL
            ),
            self._config.async_add_listener(self._on_config_change),
        ]
        self._track_entities()
        self._evaluate_soon()

    async def async_stop(self, _event: Event | None = None) -> None:
        """Stop following changes and wait for a running evaluation to end."""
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
        task = self.hass.async_create_background_task(
            self.async_evaluate(), "mowsense evaluation"
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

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
            weather = self._resolver.resolve(snapshot, settings, now)
            if weather.conditions is not None:
                await self._async_fill_gap(provider, now)
            # Nothing below waits, so settings and states stay the same throughout.
            self._sync_zones()
            self._update_models(weather, now)
            self._evaluate_zones(weather, now)
            self._state.async_schedule_save()
        for listener in list(self._listeners):
            listener()

    def _sync_zones(self) -> None:
        """Give every zone a state and forget zones that were deleted."""
        zones = self._state.data.zones
        known = {zone.id for zone in self._config.data.zones}
        for zone_id in known - set(zones):
            zones[zone_id] = ZoneState()
        for zone_id in set(zones) - known:
            del zones[zone_id]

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
        rain = self._resolver.take_rain(weather, self._config.data.weather, hours)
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
        for zone in config.zones:
            zone_state = state.zones[zone.id]
            live = self._live_blockers(zone, zone_state, weather, now)
            scheduled[zone.id] = self._check(zone, live, now)
            planned = scheduler.planned_start(zone, now, tz)
            candidates.append(
                scheduler.Candidate(
                    zone_id=zone.id,
                    ratio=scheduler.due_ratio(zone, zone_state, planned or now, tz),
                    order=zone.order,
                    planned_start=planned,
                    ready_except_vision=(
                        planned is not None
                        and self._check(zone, live, planned).ready_except_vision
                    ),
                )
            )

        chosen = scheduler.next_in_line(candidates, now)
        planned_starts = {item.zone_id: item.planned_start for item in candidates}
        self.snapshots = {
            zone.id: ZoneSnapshot(
                zone_id=zone.id,
                evaluated_at=now,
                predicted_growth_mm=state.zones[zone.id].predicted_growth_mm,
                growth_target_mm=growth_target_mm(zone.turf),
                wetness_score=wetness.wetness_score(
                    state.zones[zone.id].surface_water_mm
                ),
                scheduled=scheduled[zone.id],
                planned_start=planned_starts[zone.id],
                next_mow=scheduler.next_mow(
                    config,
                    zone,
                    state.zones[zone.id],
                    now,
                    tz,
                    blocked_today=any(
                        item.check is gates.Check.TODAY
                        for item in scheduled[zone.id].blockers
                    ),
                ),
                next_in_line=zone.id == chosen,
                vision_check_due=(
                    zone.id == chosen
                    and self._needs_vision(zone)
                    and not scheduler.is_vision_valid(
                        self._vision_passed_at.get(zone.id),
                        planned_starts[zone.id] or now,
                    )
                ),
                weather_fallbacks=weather.fallbacks,
            )
            for zone in config.zones
        }

    def _check(
        self, zone: Zone, live: set[BlockerReason], at: datetime
    ) -> gates.GateResult:
        """Apply every scheduled check to a start at ``at``."""
        config = self._config.data
        failing = live | scheduler.schedule_blockers(
            config,
            zone,
            self._state.data.zones[zone.id],
            at,
            dt_util.get_default_time_zone(),
        )
        if self._needs_vision(zone) and not scheduler.is_vision_valid(
            self._vision_passed_at.get(zone.id), at
        ):
            failing.add(BlockerReason.VISION_PENDING)
        facts = gates.GateFacts(
            failing=frozenset(failing), dry_run=config.switches.dry_run
        )
        return gates.evaluate(facts, StartType.SCHEDULED)

    @staticmethod
    def _needs_vision(zone: Zone) -> bool:
        return zone.camera_entity_id is not None and bool(zone.polygon)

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

    def _occupancy_blockers(self, zone: Zone) -> set[BlockerReason]:
        sensors = {
            entity_id
            for rule in self._config.data.occupancy_rules
            if rule.zone_ids is None or zone.id in rule.zone_ids
            for entity_id in rule.sensor_entity_ids
        }
        return gates.occupancy_blockers(
            {STATE_ON: True, STATE_OFF: False}.get(self._get_state(entity_id))
            for entity_id in sensors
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
