"""The only place that calls mower, cover and custom actions (spec section 2).

Every command passes the same gate, which enforces ``dry_run`` and its one exception:
bringing home a real session that was already running. The gate runs again right
before the call, without waiting in between, so a change cannot slip through.
"""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from copy import deepcopy
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Final

from homeassistant.components.lawn_mower import LawnMowerActivity
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.script import Script, async_validate_actions_config

from ..const import DOMAIN
from ..decision_log import DecisionLog
from ..models import (
    Action,
    ActiveSession,
    CommandKind,
    GoToAction,
    LogKind,
    Mower,
    MowSenseConfig,
    Passage,
    SessionPhase,
    Zone,
)
from ..store import ConfigStore, StateStore

_LOGGER = logging.getLogger(__name__)

# A call that takes longer continues in the background. What the devices report
# decides whether it worked.
CALL_TIMEOUT_S: Final = 10.0

_DRAIN_KINDS: Final = frozenset(
    {
        CommandKind.DOCK,
        CommandKind.PAUSE,
        CommandKind.OPEN_PASSAGE,
        CommandKind.CLOSE_PASSAGE,
    }
)
_PASSAGE_KINDS: Final = frozenset({CommandKind.OPEN_PASSAGE, CommandKind.CLOSE_PASSAGE})
_MOVING_KINDS: Final = frozenset(
    {CommandKind.START, CommandKind.RESUME, CommandKind.GO_TO}
)
# A passage may close only while the mower is known to be clear of it.
SAFE_TO_CLOSE: Final = frozenset({LawnMowerActivity.DOCKED, LawnMowerActivity.MOWING})
_RESUMABLE: Final = frozenset(
    {LawnMowerActivity.PAUSED, LawnMowerActivity.IDLE, LawnMowerActivity.MOWING}
)


class ActuationResult(StrEnum):
    """What happened to a command."""

    SENT = "sent"
    SIMULATED = "simulated"
    REFUSED = "refused"
    FAILED = "failed"


@dataclass(frozen=True, slots=True, kw_only=True)
class Command:
    """A command and its target."""

    kind: CommandKind
    mower: Mower
    zone: Zone | None = None  # required to start
    passage: Passage | None = None  # required to open or close
    go_to: GoToAction | None = None  # required to go somewhere
    reason: str = ""


@dataclass(frozen=True, slots=True)
class _Verdict:
    result: ActuationResult
    detail: str | None = None
    misuse: bool = False  # a bug in MowSense, rather than a change of circumstances


_SENT: Final = _Verdict(ActuationResult.SENT)


class Actuator:
    """Sends commands, or only logs them during a dry run."""

    def __init__(
        self,
        hass: HomeAssistant,
        config: ConfigStore,
        state: StateStore,
        log: DecisionLog,
    ) -> None:
        """Create the actuator."""
        self._hass = hass
        self._config = config
        self._state = state
        self._log = log
        self._dry_run = config.data.switches.dry_run
        self._moving: set[asyncio.Task[None]] = set()
        self._unsubscribe: Callable[[], None] | None = config.async_add_listener(
            self._on_config_change
        )

    @callback
    def async_stop(self) -> None:
        """Stop actions that could still start the mower."""
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
        self.async_abort_actions()

    @callback
    def _on_config_change(self, config: MowSenseConfig) -> None:
        turned_on = config.switches.dry_run and not self._dry_run
        self._dry_run = config.switches.dry_run
        if turned_on:
            self.async_abort_actions()

    @callback
    def async_abort_actions(self) -> None:
        """Stop start, resume and go-to actions that are still running.

        A custom action can wait before it moves the mower, so stopping the session
        is not enough.
        """
        for task in self._moving:
            task.cancel()

    async def async_execute(
        self,
        command: Command,
        *,
        session_id: str | None = None,
        allow_during_dry_run_drain: bool = False,
        guard: Callable[[], bool] | None = None,
    ) -> ActuationResult:
        """Send a command if it is allowed.

        ``guard`` is asked last, right before the call, whether the command still
        makes sense. ``SENT`` means that the call was made, not that it worked.
        """

        def check() -> _Verdict:
            if guard and not guard():
                return _Verdict(ActuationResult.REFUSED, "no_longer_applies")
            return self._authorise(command, session_id, allow_during_dry_run_drain)

        verdict = check()
        if verdict.result is ActuationResult.SENT:
            verdict = await self._async_send(command, session_id, check)
        if verdict.misuse:
            _LOGGER.error("Refused to %s: %s", command.kind.value, verdict.detail)
        self._log_command(command, session_id, verdict)
        return verdict.result

    # --- The gate ---

    def _session(self, session_id: str | None) -> ActiveSession | None:
        session = self._state.data.session
        return session if session and session.id == session_id else None

    def _authorise(
        self, command: Command, session_id: str | None, drain: bool
    ) -> _Verdict:
        """Decide whether a command may be sent. Must not wait for anything."""

        def refuse(detail: str) -> _Verdict:
            return _Verdict(ActuationResult.REFUSED, detail, misuse=True)

        kind = command.kind
        session = self._session(session_id)
        if session_id is not None and session is None:
            return refuse("session_not_current")
        if session is None and kind not in _PASSAGE_KINDS:
            return refuse("session_required")
        if drain:
            if session is None:
                return refuse("session_required")
            if session.simulated:
                return refuse("session_simulated")
            if not session.real_command:
                return refuse("session_not_real")
            if session.phase is not SessionPhase.DRAINING:
                return refuse("session_not_draining")
        if session and session.phase is SessionPhase.DRAINING:
            if kind not in _DRAIN_KINDS:
                return refuse("not_allowed_while_draining")
            if kind in _PASSAGE_KINDS and not any(
                command.passage is not None and run.passage.id == command.passage.id
                for run in session.passages
            ):
                return refuse("passage_not_in_session")

        if session and session.simulated:
            return _Verdict(ActuationResult.SIMULATED)
        if self._config.data.switches.dry_run and not drain:
            return _Verdict(ActuationResult.SIMULATED)

        # Rules that hold whatever the caller thinks.
        state = self._hass.states.get(command.mower.entity_id)
        mower_state = state.state if state else None
        if kind is CommandKind.CLOSE_PASSAGE and mower_state not in SAFE_TO_CLOSE:
            return _Verdict(ActuationResult.REFUSED, "mower_may_be_in_passage")
        if kind is CommandKind.RESUME and mower_state not in _RESUMABLE:
            return _Verdict(ActuationResult.REFUSED, "mower_not_resumable")
        return _SENT

    # --- Sending ---

    async def _async_send(
        self, command: Command, session_id: str | None, check: Callable[[], _Verdict]
    ) -> _Verdict:
        action = _custom_action(command)
        script: Script | None = None
        if action is not None:
            if not action:
                return _Verdict(ActuationResult.FAILED, "no_action")
            try:
                script = await self._async_create_script(command.kind, action)
            except Exception as err:  # whatever is wrong with the user's action
                return _Verdict(ActuationResult.FAILED, type(err).__name__)

        # Save first, so that a crash cannot hide that something may have moved.
        session = self._session(session_id)
        first = session is not None and not session.real_command
        if session is not None:
            session.real_command = True
            await self._state.async_save()

        # No waiting between this check and the call.
        if (verdict := check()).result is not ActuationResult.SENT:
            if session is not None and first:
                session.real_command = False
            return verdict

        task = self._hass.async_create_task(
            self._async_run_script(script, command)
            if script
            else self._async_call_default(command),
            f"mowsense {command.kind.value}",
        )
        if command.kind in _MOVING_KINDS:
            self._moving.add(task)
            task.add_done_callback(self._moving.discard)
        done, _ = await asyncio.wait({task}, timeout=CALL_TIMEOUT_S)
        if not done:
            task.add_done_callback(_log_late_failure)
            return _SENT
        if task.cancelled():
            return _Verdict(ActuationResult.FAILED, "aborted")
        if (error := task.exception()) is not None:
            return _Verdict(ActuationResult.FAILED, type(error).__name__)
        return _SENT

    async def _async_create_script(self, kind: CommandKind, action: Action) -> Script:
        sequence = await async_validate_action(self._hass, action)
        return Script(self._hass, sequence, f"MowSense {kind.value}", DOMAIN)

    async def _async_run_script(self, script: Script, command: Command) -> None:
        zone = command.zone
        variables = {
            "zone_id": zone.id if zone else None,
            "zone_name": zone.name if zone else None,
            "mower_entity_id": command.mower.entity_id,
            "reason": command.reason,
        }
        try:
            await script.async_run(variables, Context())
        finally:
            await script.async_unload()

    def _async_call_default(self, command: Command) -> Coroutine[Any, Any, Any]:
        service, entity_id = {
            CommandKind.DOCK: ("dock", command.mower.entity_id),
            CommandKind.PAUSE: ("pause", command.mower.entity_id),
            CommandKind.RESUME: ("start_mowing", command.mower.entity_id),
            CommandKind.OPEN_PASSAGE: ("open_cover", _cover(command)),
            CommandKind.CLOSE_PASSAGE: ("close_cover", _cover(command)),
        }[command.kind]
        return self._hass.services.async_call(
            "cover" if command.kind in _PASSAGE_KINDS else "lawn_mower",
            service,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )

    def _log_command(
        self, command: Command, session_id: str | None, verdict: _Verdict
    ) -> None:
        data = {"result": verdict.result.value, "reason": command.reason}
        if verdict.detail:
            data["detail"] = verdict.detail
        if command.passage:
            data["passage_id"] = command.passage.id
        self._log.add(
            LogKind.COMMAND,
            command.kind.value,
            zone_id=command.zone.id if command.zone else None,
            session_id=session_id,
            simulated=verdict.result is ActuationResult.SIMULATED,
            data=data,
        )


def _cover(command: Command) -> str | None:
    return command.passage.cover_entity_id if command.passage else None


async def async_validate_action(hass: HomeAssistant, action: Action) -> Action:
    """Return the action as Home Assistant runs it. Raises if it cannot."""
    return await async_validate_actions_config(
        hass, cv.SCRIPT_SCHEMA(deepcopy(action))
    )


def _custom_action(command: Command) -> Action | None:
    """Return the user's action, or None to use the default service.

    Starting and going somewhere have no default, so they fail without an action.
    """
    match command.kind:
        case CommandKind.START:
            return command.zone.start_action if command.zone else []
        case CommandKind.GO_TO:
            return command.go_to.action if command.go_to else []
        case CommandKind.DOCK:
            return command.mower.dock_action or None
        case CommandKind.PAUSE:
            return command.mower.pause_action or None
        case CommandKind.RESUME:
            return command.mower.resume_action or None
        case _:
            return None


def _log_late_failure(task: asyncio.Task[None]) -> None:
    if not task.cancelled() and (error := task.exception()) is not None:
        _LOGGER.error("%s failed: %s", task.get_name(), type(error).__name__)
