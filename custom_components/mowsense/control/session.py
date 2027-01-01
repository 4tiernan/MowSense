"""The mow session: one mow from its checks until everything is closed (section 9).

Reports from the mower change the session at once, in the ``_mower_...`` methods. They
only decide. ``_advance`` then sends one command at a time and looks at the session
again after each, so whatever changed during a call is taken into account. Everything
it needs is stored in the session, which is how a mow survives a restart.
"""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, Final, Protocol

from homeassistant.components.lawn_mower import LawnMowerActivity
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import TemplateError
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
)
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util

from ..const import BlockerReason
from ..decision_log import DecisionLog
from ..engine import gates, records
from ..engine.growth import is_full_mow
from ..models import (
    ActiveSession,
    CommandKind,
    GateHold,
    LogKind,
    Mower,
    MowSenseConfig,
    OccupancyAction,
    OccupancyHold,
    OccupancyRule,
    Passage,
    PassageRun,
    SessionPhase,
    StartType,
    UnassignedRun,
    Zone,
)
from ..notify import EventSink, EventType, MowSenseEvent
from ..store import ConfigStore, StateStore
from ..weather import as_number
from . import occupancy, passages
from .actuator import ActuationResult, Actuator, Command

_LOGGER = logging.getLogger(__name__)

RECHARGE_LIMIT: Final = timedelta(hours=3)
RETRY_DELAY: Final = timedelta(seconds=60)
ERROR_RETRY_S: Final = 60.0
# How long a mower may still report "mowing" from before a pause and a resume.
RESUME_SETTLE: Final = timedelta(seconds=30)
MAX_STEPS: Final = 50
MAX_UNASSIGNED_RUNS: Final = 10

MOWING: Final = LawnMowerActivity.MOWING
DOCKED: Final = LawnMowerActivity.DOCKED
RETURNING: Final = LawnMowerActivity.RETURNING
PAUSED: Final = LawnMowerActivity.PAUSED
ERROR: Final = LawnMowerActivity.ERROR

# Starts that MowSense stays in control of. Just Mow and manual mows are not.
CONTROLLED: Final = frozenset(
    {
        StartType.SCHEDULED,
        StartType.FORCE_BYPASS_WEATHER,
        StartType.FORCE_BYPASS_ALL,
    }
)
_BEFORE_MOWING: Final = frozenset(
    {SessionPhase.CHECKING, SessionPhase.OPENING, SessionPhase.STARTING}
)


class StartRules(Protocol):
    """What a session asks the coordinator."""

    def check_start(
        self, zone: Zone, start_type: StartType, *, own_session: bool = False
    ) -> gates.GateResult:
        """Evaluate every check for a start now."""

    def interruption(self, zone: Zone, due: passages.Due) -> BlockerReason | None:
        """Return the rain or blockout that ends a scheduled mow."""

    def needs_vision(self, zone: Zone) -> bool:
        """Return whether the zone is checked for obstacles."""

    async def async_check_vision(self, zone: Zone, start_type: StartType) -> bool:
        """Check for obstacles, apply the result and return whether it passed."""

    def session_changed(self) -> None:
        """Hear that the session moved on."""

    def session_ended(self) -> None:
        """React to the end of a session."""


class SessionManager:
    """Runs the one active session."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        config: ConfigStore,
        state: StateStore,
        actuator: Actuator,
        rules: StartRules,
        sink: EventSink,
        log: DecisionLog,
    ) -> None:
        """Create the manager without starting it."""
        self._hass = hass
        self._config = config
        self._state = state
        self._actuator = actuator
        self._rules = rules
        self._sink = sink
        self._log = log
        self._running = False
        self._task: asyncio.Task[None] | None = None
        self._again = False
        self._timer: Callable[[], None] | None = None
        self._wake_at: datetime | None = None
        self._unsubscribe: list[Callable[[], None]] = []
        self._unsubscribe_states: Callable[[], None] | None = None
        self._events: list[MowSenseEvent] = []
        # The real mower: what it reports, and its last report that was not unknown.
        self._mower: str | None = None
        self._known_mower: str | None = None
        self._unavailable_since: datetime | None = None
        self._unavailable_alerted = False
        # About the current session, and not needed after a restart.
        self._vision_task: asyncio.Task[None] | None = None
        self._vision_passed = False
        self._resume_requested = False
        self._alerted: set[CommandKind] = set()
        self._retry_at: datetime | None = None
        self._saved: dict[str, Any] | None = None
        self._dirty = False

    # --- Lifecycle ---

    @property
    def session(self) -> ActiveSession | None:
        """The active session."""
        return self._state.data.session

    @callback
    def async_start(self) -> None:
        """Restore the session and follow the mower."""
        self._running = True
        self._unsubscribe = [self._config.async_add_listener(self._on_config_change)]
        self._follow_entities()
        if (session := self.session) is not None:
            self._restore(session, dt_util.utcnow())
        self._apply_switches()
        self._on_mower(self._read_mower())
        self.kick()

    async def async_stop(self) -> None:
        """Stop without ending the session."""
        self._running = False
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        if self._unsubscribe_states:
            self._unsubscribe_states()
            self._unsubscribe_states = None
        self._cancel_timer()
        tasks = [task for task in (self._vision_task, self._task) if task]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._vision_task = self._task = None

    def _restore(self, session: ActiveSession, now: datetime) -> None:
        """Prepare a stored session, which must not start a mow by itself."""
        if session.docked_since:
            session.docked_since = now  # it may have left meanwhile
        for run in session.passages:
            if not run.confirmed:  # the command may not have been sent
                run.open = None
        if session.pending is CommandKind.RESUME:
            session.pending = None
        session.resume_sent_at = None
        if session.hold:
            session.hold.clear_since = None
        if session.phase in _BEFORE_MOWING and session.start_sent_at is None:
            if session.hold:
                self._set_phase(session, SessionPhase.WAITING_DOCKED)
            else:
                self._abort(session, "restarted")

    @callback
    def _follow_entities(self) -> None:
        if self._unsubscribe_states:
            self._unsubscribe_states()
        config = self._config.data
        known = {passage.id: passage for passage in config.passages}
        if self.session:  # a deleted passage may still be in use
            known |= {r.passage.id: r.passage for r in self.session.passages}
        found = {
            *(mower.entity_id for mower in config.mowers),
            *(mower.battery_entity_id for mower in config.mowers),
            *(mower.current_zone_entity_id for mower in config.mowers),
            *(s for rule in config.occupancy_rules for s in rule.sensor_entity_ids),
            *(item.cover_entity_id for item in known.values()),
            *(item.contact_entity_id for item in known.values()),
            *(item.mower_passed_entity_id for item in known.values()),
        }
        self._unsubscribe_states = async_track_state_change_event(
            self._hass, sorted(item for item in found if item), self._on_state_change
        )

    @callback
    def _on_config_change(self, _config: MowSenseConfig) -> None:
        self._follow_entities()
        self._apply_switches()
        mower = self._read_mower()
        if mower != self._mower:  # another entity was chosen
            self._on_mower(mower)
        self.kick()

    @callback
    def _on_state_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id, new = event.data["entity_id"], event.data["new_state"]
        old = event.data["old_state"]
        if entity_id == self._mower_settings.entity_id:
            mower = _known(new)
            if mower != self._mower:
                self._on_mower(mower)
        elif new and new.state == STATE_ON and (old is None or old.state != STATE_ON):
            self._note_passed(entity_id)
        self.kick()

    def _note_passed(self, entity_id: str) -> None:
        session = self.session
        if session and session.phase in (SessionPhase.STARTING, SessionPhase.MOWING):
            for run in session.passages:
                if run.passage.mower_passed_entity_id == entity_id:
                    run.passed_at = dt_util.utcnow()

    # --- Running ---

    @callback
    def kick(self) -> None:
        """Look at the session again soon."""
        if not self._running:
            return
        self._again = True
        if self._task is None or self._task.done():
            self._task = self._hass.async_create_task(
                self._async_run(), "mowsense session", eager_start=False
            )

    async def _async_run(self) -> None:
        while self._again and self._running:
            self._again = False
            self._cancel_timer()
            try:
                await self._async_step()
            except Exception:  # a session must never be left alone
                _LOGGER.exception("The mow session could not be continued")
                self._wake_at = dt_util.utcnow() + timedelta(seconds=ERROR_RETRY_S)
            if self._wake_at is not None and self._running:
                delay = (self._wake_at - dt_util.utcnow()).total_seconds()
                self._timer = async_call_later(
                    self._hass, max(0.0, delay), self._on_timer
                )

    async def _async_step(self) -> None:
        session = self.session
        if session and self._mower_state(session) == MOWING and session.mowing_since:
            session.mowing_seen_at = dt_util.utcnow()
            self._state.async_schedule_save()
        for _ in range(MAX_STEPS):
            self._wake_at = None
            if not await self._advance():
                break
        else:
            self._wake_at = dt_util.utcnow() + timedelta(seconds=5)
        session = self.session
        current = session.to_dict() if session else None
        if current:
            current.pop("mowing_seen_at")
        if current != self._saved or self._dirty:
            self._saved, self._dirty = current, False
            await self._state.async_save()
        while self._events:
            await self._sink.async_emit(self._events.pop(0))

    @callback
    def _on_timer(self, _now: datetime) -> None:
        self._timer = None
        self.kick()

    def _cancel_timer(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None

    def _due(self, at: datetime) -> bool:
        """Return whether a moment has come, and wake up when it does."""
        if dt_util.utcnow() >= at:
            return True
        self._wake_at = min(at, self._wake_at or at)
        return False

    # --- Reading ---

    @property
    def _mower_settings(self) -> Mower:
        return self._config.data.mowers[0]  # v1 has one mower

    def _read_mower(self) -> str | None:
        return _known(self._hass.states.get(self._mower_settings.entity_id))

    def _mower_state(self, session: ActiveSession) -> str | None:
        return session.simulated_mower if session.simulated else self._mower

    def _battery(self) -> float | None:
        entity_id = self._mower_settings.battery_entity_id
        state = self._hass.states.get(entity_id) if entity_id else None
        return as_number(state.state) if state else None

    def _is_low(self, *, without_sensor: bool) -> bool:
        level = self._battery()
        if level is None:
            return without_sensor
        return level < self._mower_settings.recharge_threshold

    def _zone(self, zone_id: str | None) -> Zone | None:
        zones = self._config.data.zones
        return next((zone for zone in zones if zone.id == zone_id), None)

    def _active_rules(self, session: ActiveSession) -> list[OccupancyRule]:
        if session.start_type not in CONTROLLED or session.zone_id is None:
            return []
        return occupancy.active_rules(self._hass, self._config.data, session.zone_id)

    def _current_zone_id(self) -> str | None:
        """Return the zone of a manual mow, or None if it is not known."""
        zones = self._config.data.zones
        if len(zones) == 1:
            return zones[0].id
        mower, value = self._mower_settings, None
        if mower.current_zone_entity_id:
            state = self._hass.states.get(mower.current_zone_entity_id)
            value = state.state if state else None
        elif mower.current_zone_template:
            try:
                value = str(
                    Template(mower.current_zone_template, self._hass).async_render(
                        parse_result=False
                    )
                )
            except TemplateError:
                _LOGGER.warning("The current-zone template could not be read")
        if value is None:
            return None
        value = value.strip().casefold()
        for zone in zones:
            if value in (zone.id.casefold(), zone.name.strip().casefold()):
                return zone.id
        return None

    def _mowed_minutes(self, session: ActiveSession, now: datetime) -> float:
        seconds = session.mowed_s
        if session.mowing_since:
            seconds += max(0.0, (now - session.mowing_since).total_seconds())
        return seconds / 60

    def _is_full(self, session: ActiveSession, now: datetime) -> bool:
        """Return whether the zone counts as mowed. Without a zone, assume it does."""
        if (zone := self._zone(session.zone_id)) is None:
            return True
        return is_full_mow(
            self._mowed_minutes(session, now),
            records.typical_duration(zone, self._state.data.zones[zone.id]),
        )

    # --- Changing the session ---

    def _set_phase(self, session: ActiveSession, phase: SessionPhase) -> None:
        if session.phase is phase:
            return
        session.phase = phase
        session.phase_since = dt_util.utcnow()
        self._log_session(session, phase.value)

    def _log_session(self, session: ActiveSession, code: str, **data: Any) -> None:
        self._log.add(
            LogKind.SESSION,
            code,
            zone_id=session.zone_id,
            session_id=session.id,
            simulated=session.simulated,
            data=data,
        )
        self._rules.session_changed()

    def _emit(
        self,
        session: ActiveSession | None,
        kind: EventType,
        code: str,
        *,
        urgent: bool = False,
        **data: Any,
    ) -> None:
        self._events.append(
            MowSenseEvent(
                type=kind,
                code=code,
                zone_id=session.zone_id if session else None,
                session_id=session.id if session else None,
                urgent=urgent,
                simulated=session.simulated if session else False,
                data=data,
            )
        )

    def _problem(self, session: ActiveSession | None, code: str, **data: Any) -> None:
        self._emit(session, EventType.MOWER_PASSAGE_PROBLEM, code, urgent=True, **data)

    def _open_session(self, session: ActiveSession) -> None:
        self._cancel_vision()
        self._vision_passed = self._resume_requested = False
        self._alerted = set()
        self._retry_at = None
        self._state.data.session = session
        self._log_session(session, session.phase.value)

    def _end(self, session: ActiveSession, reason: str) -> None:
        """Forget the session. Nothing may be left open."""
        self._cancel_vision()
        self._log_session(session, "ended", reason=reason)
        self._state.data.session = None
        self._dirty = True
        self._rules.session_ended()
        if self._mower == MOWING:
            self._start_manual(dt_util.utcnow())

    @callback
    def begin(self, zone: Zone, start_type: StartType) -> ActiveSession:
        """Start a session after its checks passed. There must be none yet."""
        if self.session is not None:
            raise RuntimeError("Another session is active")
        now = dt_util.utcnow()
        mower = self._hass.states.get(self._mower_settings.entity_id)
        docked_since = mower.last_changed if mower and mower.state == DOCKED else None
        dry_run = self._config.data.switches.dry_run
        session = ActiveSession(
            zone_id=zone.id,
            start_type=start_type,
            phase=SessionPhase.CHECKING,
            simulated=dry_run,
            started_at=now,
            phase_since=now,
            docked_since=docked_since,
            simulated_mower=DOCKED.value if dry_run else None,
        )
        self._open_session(session)
        self.kick()
        return session

    def _start_manual(self, now: datetime) -> None:
        """Record a mow that MowSense did not start."""
        session = ActiveSession(
            zone_id=self._current_zone_id(),
            start_type=None,
            phase=SessionPhase.MOWING,
            simulated=False,
            started_at=now,
            phase_since=now,
            mowing_since=now,
            mowing_seen_at=now,
            started=True,
        )
        self._open_session(session)

    def _become_manual(self, session: ActiveSession, now: datetime) -> None:
        """Hand the mow to the person who started the mower during the session.

        MowSense only keeps taking care of the passages it opened.
        """
        self._cancel_vision()
        session.mowing_since = None
        if session.mowed_s:
            self._credit(session, now)
        session.start_type = None
        session.zone_id = self._current_zone_id()
        session.mowed_s = 0.0
        session.mowing_since = session.mowing_seen_at = now
        session.hold = session.gate_hold = session.pending = None
        session.start_sent_at = session.resume_sent_at = None
        session.end_reason = session.low_battery_return = None
        session.stopped_by_person = session.mower_error = False
        session.credited = session.interrupted = session.start_failed = False
        session.started = True
        session.passages = [run for run in session.passages if run.commanded_at]
        self._set_phase(session, SessionPhase.MOWING)
        self._check_departure(session)

    def _credit(self, session: ActiveSession, now: datetime) -> None:
        """Add the run to the records of its zone, once."""
        if session.credited:
            return
        session.credited = self._dirty = True
        minutes = self._mowed_minutes(session, now)
        if session.start_type is None and session.zone_id is None:
            session.zone_id = self._current_zone_id()
        day = dt_util.as_local(now).date()
        if (zone := self._zone(session.zone_id)) is None:
            if session.start_type is None and minutes > 0:
                runs = self._state.data.unassigned_runs
                runs.append(
                    UnassignedRun(id=session.id, ended_at=now, duration_min=minutes)
                )
                del runs[:-MAX_UNASSIGNED_RUNS]
                self._emit(
                    session, EventType.WHICH_ZONE, "which_zone", minutes=round(minutes)
                )
            return
        state = self._state.data.zones[zone.id]
        if minutes <= 0:
            if session.start_failed and not session.simulated:
                state.partial_mow_on = day  # do not try again today
            return
        if session.simulated:
            full = records.credit_simulated_run(
                zone, state, minutes=minutes, ended_at=now
            )
        else:
            full = records.credit_run(
                zone,
                state,
                minutes=minutes,
                ended_at=now,
                day=day,
                interrupted=session.interrupted,
            )
        self._emit(
            session,
            EventType.STARTED_FINISHED,
            "finished",
            full=full,
            minutes=round(minutes, 1),
            reason=session.end_reason,
        )

    def _finish(self, session: ActiveSession, now: datetime) -> None:
        """Record the run and close the passages behind the mower."""
        self._credit(session, now)
        session.hold = session.gate_hold = session.resume_sent_at = None
        self._set_phase(session, SessionPhase.CLOSING)

    def _abort(self, session: ActiveSession, reason: str) -> None:
        """Give up a start for an ordinary reason."""
        self._cancel_vision()
        session.end_reason, session.interrupted = reason, True
        self._emit(session, EventType.DELAYED_SKIPPED, "start_aborted", reason=reason)
        self._finish(session, dt_util.utcnow())

    def _fail(self, session: ActiveSession, code: str, **data: Any) -> None:
        """Give up a start that went wrong, without trying again."""
        self._actuator.async_abort_actions()
        session.end_reason = code
        self._problem(session, code, **data)
        self._finish(session, dt_util.utcnow())

    def _interrupt(
        self, session: ActiveSession, reason: str, *, interrupted: bool = True
    ) -> None:
        """Bring the mower home before it is done."""
        if session.phase in _BEFORE_MOWING and session.start_sent_at is None:
            self._abort(session, reason)
            return
        session.end_reason, session.interrupted = reason, interrupted
        session.hold = session.resume_sent_at = None
        if session.phase is SessionPhase.WAITING_DOCKED:
            self._finish(session, dt_util.utcnow())
            return
        self._request_dock(session)
        if session.phase is SessionPhase.RECHARGING:
            self._finish(session, dt_util.utcnow())
        else:
            self._set_phase(session, SessionPhase.RETURNING)

    def _request_dock(self, session: ActiveSession) -> None:
        """Dock now, or once the passage that the mower waits for is open."""
        self._retry_at = None
        if session.gate_hold:
            session.gate_hold = GateHold.HOMEBOUND
            if session.pending is not CommandKind.PAUSE:
                session.pending = None
        else:
            session.pending = CommandKind.DOCK

    def _note_stopped_by_person(self, session: ActiveSession) -> None:
        """Respect it for the day: nothing else starts by itself until tomorrow."""
        if session.start_type not in CONTROLLED or session.stopped_by_person:
            return
        session.stopped_by_person = self._dirty = True
        session.hold = None
        if not session.simulated:
            today = dt_util.as_local(dt_util.utcnow()).date()
            self._state.data.stopped_by_person_on = today
        self._log_session(session, BlockerReason.STOPPED_BY_PERSON.value)

    # --- Global switches ---

    def _apply_switches(self) -> None:
        """End what the global switches do not allow any more."""
        switches = self._config.data.switches
        session = self.session
        if not switches.dry_run:
            for state in self._state.data.zones.values():
                if state.simulated_growth_mm is not None:
                    records.discard_simulation(state)
                    self._dirty = True
            if session and session.simulated:
                self._end(session, "dry_run_off")
                return
        if session is None:
            return
        if switches.dry_run and not session.simulated:
            cause = "dry_run"
        elif session.start_type not in CONTROLLED:
            return  # the other switches do not apply, and passages close as usual
        elif not switches.master_enable:
            cause = BlockerReason.MASTER_DISABLED.value
        elif switches.vacation_pause:
            cause = BlockerReason.VACATION_PAUSED.value
        else:
            return
        if not session.simulated:
            self._drain(session, cause)
        elif session.end_reason is None and session.phase is not SessionPhase.CLOSING:
            self._interrupt(session, cause)

    def _drain(self, session: ActiveSession, cause: str) -> None:
        """Only bring the session home from now on (spec section 2)."""
        controlled = session.start_type in CONTROLLED
        if session.phase is SessionPhase.DRAINING or not (
            controlled or session.passages
        ):
            return
        self._cancel_vision()
        self._actuator.async_abort_actions()
        if not session.real_command:
            self._end(session, cause)
            return
        now = dt_util.utcnow()
        phase, started = session.phase, session.start_sent_at is not None
        out = started or phase in (
            SessionPhase.MOWING,
            SessionPhase.PAUSED,
            SessionPhase.RETURNING,
            SessionPhase.RECHARGING,
        )
        session.hold = session.resume_sent_at = None
        if controlled and phase is not SessionPhase.CLOSING:
            session.end_reason, session.interrupted = cause, True
            if out:
                self._request_dock(session)
            if self._mower == DOCKED and not started:
                self._credit(session, now)
        elif session.gate_hold:
            session.gate_hold = GateHold.HOMEBOUND
        self._set_phase(session, SessionPhase.DRAINING)

    # --- Reports from the mower ---

    def _on_mower(self, new: str | None) -> None:
        """Handle a change of the real mower. ``new`` is None if it is unknown."""
        now = dt_util.utcnow()
        previous, self._mower = self._mower, new
        known, self._known_mower = self._known_mower, new or self._known_mower
        if new is None:
            self._unavailable_since = self._unavailable_since or now
        else:
            self._unavailable_since = None
            self._unavailable_alerted = False
        session = self.session
        if session is None or session.simulated:
            if new != MOWING:
                return
            if session:  # a real mow replaces a simulated one
                self._end(session, "manual_mow")  # which records the manual mow
            else:
                self._start_manual(now)
            return
        self._report(session, previous, known, new, now)

    def _pretend(self, session: ActiveSession, new: str) -> None:
        """Change the pretended mower of a simulated session."""
        previous, session.simulated_mower = session.simulated_mower, str(new)
        if previous != new:
            self._report(session, previous, previous, str(new), dt_util.utcnow())

    def _report(
        self,
        session: ActiveSession,
        previous: str | None,
        known: str | None,
        new: str | None,
        now: datetime,
    ) -> None:
        """Apply a report. ``known`` is None for the first one after a restart."""
        self._track_mowing(session, previous, new, now)
        if new is None:
            session.docked_since = None
            return
        if new != DOCKED:
            session.docked_since = None
        elif previous != DOCKED or session.docked_since is None:
            session.docked_since = now

        if new != DOCKED and (
            session.phase in (SessionPhase.CHECKING, SessionPhase.OPENING)
            or (session.phase is SessionPhase.STARTING and not session.start_sent_at)
        ):
            # Someone was faster, or the mower is not ready after all.
            if session.start_type not in CONTROLLED:
                return
            if new == MOWING:
                self._become_manual(session, now)
            else:
                self._abort(session, BlockerReason.MOWER_NOT_DOCKED.value)
            return
        changed = known != new
        if new == MOWING:
            self._mower_mows(session, changed, now, restarted=known is None)
        elif new == DOCKED:
            self._mower_docked(session, now, restarted=known is None)
        elif new == RETURNING:
            self._mower_returns(session, changed, now)
        else:
            self._mower_stops(session, new, changed)

    def _track_mowing(
        self,
        session: ActiveSession,
        previous: str | None,
        new: str | None,
        now: datetime,
    ) -> None:
        """Count the time during which the mower reports mowing."""
        if new == MOWING:
            going_somewhere = (
                session.hold and session.hold.action is OccupancyAction.GO_TO
            )
            if not going_somewhere:
                session.mowing_since = session.mowing_since or now
                session.mowing_seen_at = now
        elif new is None:
            if previous == MOWING:
                session.mowing_seen_at = now
        elif session.mowing_since:
            # Without a report of the end, only count what was seen.
            end = now if previous == MOWING else session.mowing_seen_at or now
            self._stop_counting(session, end)

    @staticmethod
    def _stop_counting(session: ActiveSession, end: datetime) -> None:
        if session.mowing_since:
            seconds = (end - session.mowing_since).total_seconds()
            session.mowed_s += max(0.0, seconds)
            session.mowing_since = None

    def _mower_mows(
        self, session: ActiveSession, changed: bool, now: datetime, *, restarted: bool
    ) -> None:
        match session.phase:
            case SessionPhase.STARTING:
                self._confirm_start(session)
            case SessionPhase.CLOSING:
                if session.start_failed and session.start_sent_at:
                    session.mowed_s, session.credited = 0.0, False
                    session.end_reason = None
                    self._confirm_start(session)  # late, but it is our mow
                else:
                    self._become_manual(session, now)
            case SessionPhase.RECHARGING:
                session.low_battery_return = None
                self._set_phase(session, SessionPhase.MOWING)
                self._check_departure(session)
            case SessionPhase.WAITING_DOCKED:
                if rules := self._active_rules(session):
                    self._hold(session, rules, force_dock=True)
                else:
                    session.hold = None
                    self._set_phase(session, SessionPhase.MOWING)
                    self._check_departure(session)
            case SessionPhase.DRAINING if changed:
                session.start_sent_at = None
                session.started = True
                if session.start_type in CONTROLLED:
                    session.gate_hold = None
                    session.pending = None
                    self._request_dock(session)
            case SessionPhase.RETURNING | SessionPhase.PAUSED if changed:
                self._mower_mows_again(session, now, restarted=restarted)

    def _mower_mows_again(
        self, session: ActiveSession, now: datetime, *, restarted: bool
    ) -> None:
        """The mower mows although it was on its way home or paused."""
        if session.end_reason:
            if restarted:  # the dock command may not have arrived
                self._request_dock(session)
            else:
                self._become_manual(session, now)
            return
        leaving = session.gate_hold is GateHold.OUTBOUND
        session.gate_hold = None
        if session.pending is CommandKind.PAUSE:
            session.pending = None
        hold = session.hold
        if hold and hold.action is OccupancyAction.GO_TO and not session.resume_sent_at:
            return  # it is driving there
        if hold and (rules := self._active_rules(session)):
            session.resume_sent_at = None
            self._hold(session, rules)
            return
        self._resumed(session)
        if leaving:  # the passage it was paused for may still be closed
            self._check_departure(session)

    def _resumed(self, session: ActiveSession) -> None:
        now = dt_util.utcnow()
        session.hold = session.resume_sent_at = session.low_battery_return = None
        session.stopped_by_person = session.mower_error = False
        session.mowing_since = session.mowing_since or now
        session.mowing_seen_at = now
        self._set_phase(session, SessionPhase.MOWING)

    def _confirm_start(self, session: ActiveSession) -> None:
        session.start_sent_at = session.hold = session.low_battery_return = None
        session.start_failed = session.mower_error = False
        self._set_phase(session, SessionPhase.MOWING)
        if not session.started:
            session.started = True
            self._emit(session, EventType.STARTED_FINISHED, "started")
        self._check_departure(session)

    def _check_departure(self, session: ActiveSession) -> None:
        """Pause a mower that left while a passage is not confirmed open."""
        closed = [run for run in session.passages if not self._is_open(session, run)]
        if not closed:
            return
        for run in closed:
            run.open = None  # open it again, whatever was sent before
        session.gate_hold = GateHold.OUTBOUND
        session.pending = CommandKind.PAUSE
        self._set_phase(session, SessionPhase.PAUSED)
        self._problem(
            session,
            "left_with_passage_closed",
            passage_ids=[run.passage.id for run in closed],
        )

    def _mower_docked(
        self, session: ActiveSession, now: datetime, *, restarted: bool
    ) -> None:
        if session.pending is not CommandKind.DOCK:
            session.pending = None
        if session.phase is SessionPhase.DRAINING:
            session.gate_hold = None
            if session.start_sent_at is None:
                self._credit(session, now)
            return
        if session.phase not in (
            SessionPhase.MOWING,
            SessionPhase.PAUSED,
            SessionPhase.RETURNING,
        ):
            return
        session.gate_hold = session.resume_sent_at = None
        if session.low_battery_return is None:
            session.low_battery_return = self._is_low(without_sensor=True)
        if session.hold and not session.end_reason:
            if session.hold.action is not OccupancyAction.PAUSE:
                self._set_phase(session, SessionPhase.WAITING_DOCKED)
                return
            self._note_stopped_by_person(session)
        if (
            session.end_reason
            or session.stopped_by_person
            or restarted
            or self._is_full(session, now)
        ):
            self._finish(session, now)
        elif session.low_battery_return:
            self._set_phase(session, SessionPhase.RECHARGING)
        else:
            if not session.mower_error:
                self._note_stopped_by_person(session)
            self._finish(session, now)

    def _mower_returns(
        self, session: ActiveSession, changed: bool, now: datetime
    ) -> None:
        phase = session.phase
        if phase not in (
            SessionPhase.MOWING,
            SessionPhase.PAUSED,
            SessionPhase.RETURNING,
            SessionPhase.DRAINING,
        ):
            return
        if changed:
            session.gate_hold = None  # someone sent it on, so check again
            if session.pending is CommandKind.PAUSE:
                session.pending = None
            for run in session.passages:
                if run.alerted:
                    run.open = None
        if phase in (SessionPhase.RETURNING, SessionPhase.DRAINING):
            return
        hold = session.hold
        if hold and hold.action is OccupancyAction.GO_TO:
            return
        session.resume_sent_at = None
        session.low_battery_return = self._is_low(without_sensor=True)
        if phase is SessionPhase.PAUSED:
            if not session.mower_error:
                self._note_stopped_by_person(session)
        elif not session.low_battery_return and not self._is_full(session, now):
            self._note_stopped_by_person(session)
        session.hold = None
        self._set_phase(session, SessionPhase.RETURNING)

    def _mower_stops(self, session: ActiveSession, new: str, changed: bool) -> None:
        """The mower is paused, idle or in an error."""
        if new == ERROR and changed:
            session.mower_error = True
            self._problem(session, "mower_error")
        commanded = bool(session.end_reason or session.hold or session.gate_hold)
        if session.phase is SessionPhase.RETURNING and commanded:
            return
        if session.phase not in (SessionPhase.MOWING, SessionPhase.RETURNING):
            return
        if new == PAUSED and not self._is_low(without_sensor=False):
            self._note_stopped_by_person(session)
        self._set_phase(session, SessionPhase.PAUSED)

    # --- Moving on ---

    async def _advance(self) -> bool:
        """Take one step. Return whether the session must be looked at again."""
        self._watch_mower()
        session = self.session
        if session is None:
            return False
        if session.simulated:
            if self._pretend_progress(session):
                return True
        elif self._known_mower is None:
            return False  # nothing is sent until the mower has reported
        if session.phase is SessionPhase.DRAINING and not session.real_command:
            self._end(session, session.end_reason or "drained")
            return True
        controlled = session.start_type in CONTROLLED
        if (
            controlled
            and self._zone(session.zone_id) is None
            and session.end_reason is None
            and session.phase not in (SessionPhase.CLOSING, SessionPhase.DRAINING)
        ):
            self._interrupt(session, "zone_deleted")
            return True
        if session.start_type is None and session.zone_id is None:
            session.zone_id = self._current_zone_id()
        if session.pending and await self._async_send_pending(session):
            return True
        if session.passages and await self._async_advance_passages(session):
            return True
        if session is not self.session:
            return True
        match session.phase:
            case SessionPhase.CHECKING:
                return self._advance_checking(session)
            case SessionPhase.OPENING:
                return self._advance_opening(session)
            case SessionPhase.STARTING:
                return await self._async_advance_starting(session)
            case SessionPhase.CLOSING | SessionPhase.DRAINING:
                return self._advance_closing(session)
            case _ if controlled or session.resume_sent_at:
                return self._advance_mowing(session)
            case SessionPhase.RECHARGING:
                if self._due(session.phase_since + RECHARGE_LIMIT):
                    self._finish(session, dt_util.utcnow())
                    return True
        return False

    def _watch_mower(self) -> None:
        since = self._unavailable_since
        if since is None or self._unavailable_alerted:
            return
        if self._due(since + passages.UNAVAILABLE_AFTER):
            self._unavailable_alerted = True
            session = self.session
            self._problem(
                session if session and not session.simulated else None,
                BlockerReason.MOWER_UNAVAILABLE.value,
            )

    def _pretend_progress(self, session: ActiveSession) -> bool:
        """Move the pretended mower: home after the typical duration, then docked."""
        if session.simulated_mower == RETURNING:
            if not all(self._is_open(session, run) for run in session.passages):
                return False
            self._pretend(session, DOCKED)
            return True
        zone = self._zone(session.zone_id)
        if (
            zone is None
            or session.phase is not SessionPhase.MOWING
            or session.mowing_since is None
        ):
            return False
        typical = records.typical_duration(zone, self._state.data.zones[zone.id])
        left = timedelta(minutes=typical, seconds=-session.mowed_s)
        if not self._due(session.mowing_since + left):
            return False
        self._pretend(session, RETURNING)
        return True

    # --- Commands ---

    async def _async_execute(
        self,
        session: ActiveSession,
        kind: CommandKind,
        guard: Callable[[], bool],
        *,
        passage: Passage | None = None,
    ) -> ActuationResult:
        """Send a command of the session, as a drain if it is one."""
        mower = self._mower_settings
        go_to_id = session.hold.go_to_action_id if session.hold else None
        reason = session.end_reason
        if session.hold and kind is not CommandKind.START:
            reason = "occupied"
        command = Command(
            kind=kind,
            mower=mower,
            zone=self._zone(session.zone_id),
            passage=passage,
            go_to=next((i for i in mower.go_to_actions if i.id == go_to_id), None),
            reason=reason or str(session.start_type or "manual"),
        )
        draining = session.phase is SessionPhase.DRAINING
        return await self._actuator.async_execute(
            command,
            session_id=session.id,
            allow_during_dry_run_drain=draining,
            guard=lambda: self.session is session and guard(),
        )

    async def _async_send_pending(self, session: ActiveSession) -> bool:
        """Send the mower command that was decided. Return whether to go on."""
        kind = session.pending
        mower = self._mower_state(session)
        if kind is None or mower is None:
            return False
        if kind is CommandKind.DOCK and session.gate_hold:
            return False
        if self._retry_at and not self._due(self._retry_at):
            return False
        self._retry_at = None
        now = dt_util.utcnow()
        session.pending = None
        if kind is CommandKind.DOCK:
            session.dock_sent_at = now
        elif kind is CommandKind.RESUME:
            session.resume_sent_at = now

        def still_wanted() -> bool:
            if session.pending is not None:  # something newer was decided
                return False
            if kind is CommandKind.DOCK:
                return True
            if self._mower_state(session) in (None, DOCKED):
                return False
            if kind is CommandKind.RESUME:
                return (
                    session.phase is SessionPhase.PAUSED
                    and session.gate_hold is None
                    and not self._active_rules(session)
                )
            return session.hold is not None or session.gate_hold is not None

        result = await self._async_execute(session, kind, still_wanted)
        if session is not self.session or session.pending is not None:
            return True
        if result is ActuationResult.SIMULATED:
            if session.simulated:
                if mower != DOCKED:
                    self._pretend(session, _PRETENDED[kind])
            else:
                self._send_again_as_drain(session, kind)
        elif result is ActuationResult.FAILED:
            self._command_failed(session, kind)
        elif result is ActuationResult.REFUSED and kind is CommandKind.RESUME:
            session.resume_sent_at = None
            if session.hold:
                session.hold.clear_since = None  # wait until it is clear again
            elif rules := self._active_rules(session):
                self._hold(session, rules)
            elif session.phase is SessionPhase.PAUSED:
                self._resume_failed(session)
        return True

    def _send_again_as_drain(self, session: ActiveSession, kind: CommandKind) -> None:
        """Keep a command that ``dry_run`` stopped, if bringing the mower home needs it.

        ``dry_run`` turned on right before the call, so the session drains by now.
        """
        self._apply_switches()
        if (
            session is self.session
            and session.phase is SessionPhase.DRAINING
            and session.pending is None
            and (
                kind is CommandKind.DOCK
                or (kind is CommandKind.PAUSE and session.gate_hold)
            )
        ):
            session.pending = kind

    def _command_failed(self, session: ActiveSession, kind: CommandKind) -> None:
        if kind not in self._alerted:
            self._alerted.add(kind)
            self._problem(session, f"{kind.value}_failed")
        if kind is CommandKind.RESUME:
            self._resume_failed(session)
        elif kind is CommandKind.GO_TO and session.hold:
            # Stopping is better than mowing on among people.
            session.hold.action = OccupancyAction.PAUSE
            session.pending = CommandKind.PAUSE
        elif self._mower_state(session) != DOCKED and (
            kind is CommandKind.DOCK or session.hold or session.gate_hold
        ):
            session.pending = kind
            self._retry_at = dt_util.utcnow() + RETRY_DELAY

    def _resume_failed(self, session: ActiveSession) -> None:
        session.resume_sent_at = None
        if session.hold:
            session.hold.resume_failed = True

    # --- Passages ---

    def _route_state(self, session: ActiveSession) -> passages.RouteState:
        return passages.RouteState(
            phase=session.phase,
            mower=self._mower_state(session),
            unavailable_since=self._unavailable_since,
            mowing_since=session.mowing_since,
            docked_since=session.docked_since,
            dock_sent_at=session.dock_sent_at,
            start_sent_at=session.start_sent_at,
            battery=self._battery(),
            may_close_in_transit=session.start_type in CONTROLLED,
        )

    def _is_settled(self, session: ActiveSession) -> bool:
        return passages.is_settled(self._route_state(session), self._due)

    def _wants_open(self, session: ActiveSession, run: PassageRun) -> bool | None:
        return passages.wants_open(
            run, self._route_state(session), lambda at: dt_util.utcnow() >= at
        )

    def _has_worked(self, session: ActiveSession, run: PassageRun) -> bool:
        if session.simulated:
            return run.open is not None
        return passages.has_worked(self._hass, run, self._due)

    def _is_open(self, session: ActiveSession, run: PassageRun) -> bool:
        return run.open is True and self._has_worked(session, run)

    async def _async_advance_passages(self, session: ActiveSession) -> bool:
        for run in list(session.passages):
            want = passages.wants_open(run, self._route_state(session), self._due)
            if want is None or (not want and run.commanded_at is None):
                continue
            if run.open is not want:
                return await self._async_command_passage(session, run, want)
            if self._has_worked(session, run):
                run.confirmed = True
                run.alerted = False
            elif run.confirmed:
                if want:  # someone closed it, but the mower still needs it
                    return await self._async_command_passage(session, run, want)
            elif not run.alerted and run.commanded_at:
                timeout = timedelta(seconds=run.passage.open_timeout_s)
                if self._due(run.commanded_at + timeout):
                    run.alerted = True
                    self._passage_failed(session, run)
                    return True
        if session.gate_hold and all(
            self._is_open(session, run) for run in session.passages
        ):
            self._leave_gate(session)
            return True
        return False

    async def _async_command_passage(
        self, session: ActiveSession, run: PassageRun, want: bool
    ) -> bool:
        before = replace(run)
        passages.give_command(run, is_open=want)
        result = await self._async_execute(
            session,
            CommandKind.OPEN_PASSAGE if want else CommandKind.CLOSE_PASSAGE,
            lambda: self._wants_open(session, run) is want,
            passage=run.passage,
        )
        not_sent = result is ActuationResult.REFUSED or (
            result is ActuationResult.SIMULATED and not session.simulated
        )
        if not_sent:
            run.open, run.commanded_at = before.open, before.commanded_at
            run.confirmed, run.alerted = before.confirmed, before.alerted
            run.reversed = before.reversed
            self._apply_switches()
        return True

    def _passage_failed(self, session: ActiveSession, run: PassageRun) -> None:
        """Handle a passage that did not do what it was told in time."""
        passage_id = run.passage.id
        if not run.open:
            self._problem(session, "passage_not_closed", passage_id=passage_id)
            return
        if session.phase is SessionPhase.OPENING or (
            session.phase is SessionPhase.STARTING and not session.start_sent_at
        ):
            zone = self._state.data.zones.get(session.zone_id or "")
            if zone:
                zone.passage_failed_on = dt_util.as_local(dt_util.utcnow()).date()
            self._fail(
                session,
                BlockerReason.PASSAGE_NOT_CONFIRMED.value,
                passage_id=passage_id,
            )
            return
        mower = self._mower_state(session)
        if mower == DOCKED and session.phase in (
            SessionPhase.CLOSING,
            SessionPhase.DRAINING,
            SessionPhase.WAITING_DOCKED,
        ):
            return  # the mower got home, and the passage is about to be closed
        self._problem(session, "passage_not_open", passage_id=passage_id)
        coming_home = mower == RETURNING or (
            mower == MOWING
            and session.start_type in CONTROLLED
            and session.phase in (SessionPhase.RETURNING, SessionPhase.DRAINING)
        )
        if coming_home and not session.gate_hold:
            session.gate_hold = GateHold.HOMEBOUND
            session.pending = CommandKind.PAUSE
            self._retry_at = None

    def _leave_gate(self, session: ActiveSession) -> None:
        """Send the mower on, now that the passages are open."""
        outbound = session.gate_hold is GateHold.OUTBOUND
        session.gate_hold = None
        self._retry_at = None
        never_paused = session.pending is CommandKind.PAUSE
        if outbound and session.phase is not SessionPhase.DRAINING:
            if rules := self._active_rules(session):
                self._hold(session, rules)  # resumes when the area is clear
            elif never_paused:
                session.pending = None
                self._resumed(session)
            else:
                session.pending = CommandKind.RESUME
        else:
            session.pending = CommandKind.DOCK

    # --- Each phase ---

    def _advance_checking(self, session: ActiveSession) -> bool:
        zone = self._zone(session.zone_id)
        if zone is None or session.start_type is None:
            return False
        # A scheduled mow was checked before its session began.
        if (
            session.start_type is StartType.FORCE_BYPASS_WEATHER
            and self._rules.needs_vision(zone)
            and not self._vision_passed
        ):
            if self._vision_task is None:
                self._vision_task = self._hass.async_create_background_task(
                    self._async_check_vision(session, zone, session.start_type),
                    "mowsense vision check",
                )
            return False
        self._open_route(session, zone)
        return True

    async def _async_check_vision(
        self, session: ActiveSession, zone: Zone, start_type: StartType
    ) -> None:
        passed = False
        try:
            passed = await self._rules.async_check_vision(zone, start_type)
        except Exception:  # without a result there is no start
            _LOGGER.exception("The obstacle check failed")
        if session is not self.session or session.phase is not SessionPhase.CHECKING:
            return
        self._vision_task = None
        if passed:
            self._vision_passed = True
        else:
            self._abort(session, "obstacle_check")
        self.kick()

    def _cancel_vision(self) -> None:
        task, self._vision_task = self._vision_task, None
        if task and task is not asyncio.current_task():
            task.cancel()

    def _open_route(self, session: ActiveSession, zone: Zone) -> None:
        """Go and open every passage of the zone, or start if there are none."""
        if session.start_type in CONTROLLED:
            used = {run.passage.id: run for run in session.passages}
            known = {item.id: item for item in self._config.data.passages}
            for run in session.passages:
                run.passage = known.get(run.passage.id, run.passage)
                run.passed_at = None
                run.alerted = False
            session.passages += [
                PassageRun(passage=known[item])
                for item in zone.passage_ids
                if item not in used
            ]
        self._follow_entities()
        self._set_phase(
            session,
            SessionPhase.OPENING if session.passages else SessionPhase.STARTING,
        )

    def _advance_opening(self, session: ActiveSession) -> bool:
        if not all(self._is_open(session, run) for run in session.passages):
            return False
        self._set_phase(session, SessionPhase.STARTING)
        return True

    def _start_blocker(self, session: ActiveSession, zone: Zone) -> str | None:
        """Evaluate all checks again, right before the start."""
        if session.start_type is None:
            return "manual"
        if session.hold is None:
            first = self._rules.check_start(
                zone, session.start_type, own_session=True
            ).first
            return first.reason.value if first else None
        # Continuing a mow: its schedule no longer matters (section 11).
        if self._active_rules(session):
            return BlockerReason.OCCUPIED.value
        if not session.simulated and self._mower != DOCKED:
            return BlockerReason.MOWER_NOT_DOCKED.value
        if session.start_type is StartType.SCHEDULED:
            return self._rules.interruption(zone, self._due)
        return None

    async def _async_advance_starting(self, session: ActiveSession) -> bool:
        if session.start_sent_at:
            timeout = timedelta(seconds=self._mower_settings.start_confirm_timeout_s)
            if not self._due(session.start_sent_at + timeout):
                return False
            session.start_failed = True
            self._fail(session, "start_not_confirmed")
            return True
        zone = self._zone(session.zone_id)
        if zone is None or not all(
            self._is_open(session, run) for run in session.passages
        ):
            return False
        if blocker := self._start_blocker(session, zone):
            if session.hold:
                session.hold.clear_since = None
                self._set_phase(session, SessionPhase.WAITING_DOCKED)
            else:
                self._abort(session, blocker)
            return True

        def still_ready() -> bool:
            return (
                session.phase is SessionPhase.STARTING
                and all(self._is_open(session, run) for run in session.passages)
                and self._start_blocker(session, zone) is None
            )

        session.start_sent_at = dt_util.utcnow()
        result = await self._async_execute(session, CommandKind.START, still_ready)
        if session is not self.session or session.phase is not SessionPhase.STARTING:
            if result in (ActuationResult.REFUSED, ActuationResult.SIMULATED):
                session.start_sent_at = None  # it was not sent after all
            return True
        if result is ActuationResult.SIMULATED and session.simulated:
            self._pretend(session, MOWING)
        elif result is ActuationResult.FAILED:
            session.start_failed = True
            self._fail(session, "start_failed")
        elif result is not ActuationResult.SENT:
            session.start_sent_at = None
            if session.start_type not in CONTROLLED:
                self._end(session, "dry_run")
        elif self._mower == MOWING:  # only Just Mow starts a mower that is out
            self._confirm_start(session)
        return True

    def _advance_mowing(self, session: ActiveSession) -> bool:
        """Watch for interruptions of a controlled mow, and for its resumption."""
        if session.start_type in CONTROLLED:
            zone = self._zone(session.zone_id)
            if session.end_reason:
                return self._check_home(session)
            if zone is None or session.stopped_by_person:
                return False
            phase = session.phase
            home = phase is SessionPhase.RETURNING and session.hold is None
            if (
                session.start_type is StartType.SCHEDULED
                and not home
                and (reason := self._rules.interruption(zone, self._due))
            ):
                self._interrupt(session, reason.value)
                return True
            if phase is SessionPhase.RECHARGING:
                if self._due(session.phase_since + RECHARGE_LIMIT):
                    # Not an interruption: the zone must not start over today.
                    self._interrupt(session, "recharge_limit", interrupted=False)
                    return True
                return False
            if phase is SessionPhase.MOWING:
                if rules := self._active_rules(session):
                    self._hold(session, rules)
                    return True
                return False
            if session.hold and self._advance_hold(session, session.hold, zone):
                return True
        return self._check_resume(session)

    def _check_home(self, session: ActiveSession) -> bool:
        """Finish a mow that was ended before the mower had left the dock."""
        if session.pending or not self._is_settled(session):
            return False
        self._finish(session, dt_util.utcnow())
        return True

    def _check_resume(self, session: ActiveSession) -> bool:
        if (sent := session.resume_sent_at) is None:
            return False
        if self._mower_state(session) == MOWING:
            if self._due(sent + RESUME_SETTLE):  # it never reported the pause
                self._resumed(session)
                return True
            return False
        timeout = timedelta(seconds=self._mower_settings.start_confirm_timeout_s)
        if self._due(sent + timeout):
            self._resume_failed(session)
            self._problem(session, "resume_not_confirmed")
            return True
        return False

    def _advance_closing(self, session: ActiveSession) -> bool:
        """End the session once the mower is home and the passages are closed."""
        draining = session.phase is SessionPhase.DRAINING
        if session.pending:
            return False
        if session.passages or draining:
            if not self._is_settled(session):
                return False
            if any(
                run.commanded_at
                and (run.open is not False or not (run.confirmed or run.alerted))
                for run in session.passages
            ):
                return False
        if draining:
            self._credit(session, dt_util.utcnow())
        self._end(session, session.end_reason or "finished")
        return True

    # --- Occupancy ---

    def _hold(
        self,
        session: ActiveSession,
        rules: list[OccupancyRule],
        *,
        force_dock: bool = False,
    ) -> None:
        """Carry out the action of the rules that became active."""
        now = dt_util.utcnow()
        rule = occupancy.strongest(rules)
        action = OccupancyAction.DOCK if force_dock else rule.action
        rule_ids = [item.id for item in rules]
        if session.hold:
            old = session.hold.rule_ids
            rule_ids = old + [item for item in rule_ids if item not in old]
        session.hold = OccupancyHold(
            since=session.hold.since if session.hold else now,
            rule_ids=rule_ids,
            action=action,
            go_to_action_id=(
                rule.go_to_action_id if action is OccupancyAction.GO_TO else None
            ),
        )
        session.resume_sent_at = None
        self._resume_requested = False
        self._retry_at = None
        self._log_session(session, "occupied", rules=rule_ids, action=action.value)
        match action:
            case OccupancyAction.DOCK:
                session.pending = CommandKind.DOCK
                self._set_phase(session, SessionPhase.RETURNING)
            case OccupancyAction.GO_TO:
                self._stop_counting(session, now)
                session.pending = CommandKind.GO_TO
                self._set_phase(session, SessionPhase.PAUSED)
            case OccupancyAction.PAUSE:
                session.pending = CommandKind.PAUSE
                self._set_phase(session, SessionPhase.PAUSED)

    def _advance_hold(
        self, session: ActiveSession, hold: OccupancyHold, zone: Zone
    ) -> bool:
        terms = occupancy.resume_terms(self._config.data, hold.rule_ids)
        if self._due(hold.since + terms.max_pause):
            self._interrupt(session, "occupancy_limit")
            return True
        if rules := self._active_rules(session):
            hold.clear_since = None
            hold.prompted = self._resume_requested = False
            if session.pending is CommandKind.RESUME:
                session.pending = None
            hold.rule_ids += [r.id for r in rules if r.id not in hold.rule_ids]
            if (
                occupancy.strongest(rules).action is OccupancyAction.DOCK
                and hold.action is not OccupancyAction.DOCK
                and session.phase is SessionPhase.PAUSED
            ):
                self._hold(session, rules)
                return True
            return False
        hold.clear_since = hold.clear_since or dt_util.utcnow()
        if session.pending or session.resume_sent_at:
            return False
        if session.phase is SessionPhase.RETURNING:
            return False  # decide once it is docked
        if not self._resume_requested:
            clear = self._due(hold.clear_since + terms.clear_delay)
            if not clear or hold.resume_failed:
                return False
            if terms.ask:
                if not hold.prompted:
                    hold.prompted = True
                    self._emit(
                        session,
                        EventType.RESUME_PROMPT,
                        "area_clear",
                        prompt=_prompt_id(session, hold),
                    )
                return False
        self._resume_requested = False
        hold.resume_failed = False
        if session.phase is SessionPhase.WAITING_DOCKED:
            self._open_route(session, zone)
        else:
            session.pending = CommandKind.RESUME
        return True

    @callback
    def async_resume(self, prompt: str | None = None) -> BlockerReason | None:
        """Resume a mow that waits for a person. Return what blocks it, if anything.

        ``prompt`` is the ID of a question that was answered. Only the latest counts.
        """
        session = self.session
        if (
            session is None
            or session.hold is None
            or session.phase not in (SessionPhase.PAUSED, SessionPhase.WAITING_DOCKED)
        ):
            raise ValueError("No mow is waiting to resume")
        if prompt is not None and prompt != _prompt_id(session, session.hold):
            raise ValueError("This question was about another interruption")
        if self._active_rules(session):
            return BlockerReason.OCCUPIED
        self._resume_requested = True
        self.kick()
        return None


_PRETENDED: Final = {
    CommandKind.DOCK: RETURNING,
    CommandKind.PAUSE: PAUSED,
    CommandKind.RESUME: MOWING,
    CommandKind.GO_TO: PAUSED,
}


def _prompt_id(session: ActiveSession, hold: OccupancyHold) -> str:
    return f"{session.id}_{int(hold.since.timestamp())}"


def _known(state: State | None) -> str | None:
    """Return a state, or None if it is unknown or unavailable."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    return state.state
