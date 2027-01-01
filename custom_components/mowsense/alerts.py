"""What happens when people use the buttons of a notification (spec section 13)."""

import logging
from datetime import datetime, timedelta
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import Event, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .models import Alert, LogKind, MowSenseState, StartType
from .notify import Button, EventType, MowSenseEvent, decode_button
from .vision import VisionError

if TYPE_CHECKING:
    from .coordinator import MowSenseCoordinator

_LOGGER = logging.getLogger(__name__)

EVENT_TAP: Final = "mobile_app_notification_action"
START_LIMIT: Final = timedelta(hours=2)


class AlertAction(StrEnum):
    """The buttons of an obstacle alert."""

    MOW_ANYWAY = "mow_anyway"
    SKIP_TODAY = "skip_today"
    MARK_CLEAN = "mark_clean"


class AlertReply(StrEnum):
    """What using a button did. Except for the last two, people are told."""

    MOW_STARTED = "alert_mow_started"
    START_REJECTED = "alert_start_rejected"  # the alert can still be used
    EXPIRED = "alert_expired"
    SKIPPED = "alert_skipped"
    NOT_SAVED = "alert_not_saved"  # the alert can still be used
    CLEAN_SAVED = "alert_clean_saved"  # too late to start a mow
    CLEAN_STARTED = "alert_clean_started"
    CLEAN_WAITING = "alert_clean_waiting"
    USED = "alert_used"
    UNKNOWN = "alert_unknown"


_BUTTONS: Final = {
    Button.MOW_ANYWAY: AlertAction.MOW_ANYWAY,
    Button.SKIP_TODAY: AlertAction.SKIP_TODAY,
    Button.MARK_CLEAN: AlertAction.MARK_CLEAN,
}
_USABLE_AGAIN: Final = (AlertReply.START_REJECTED, AlertReply.NOT_SAVED)


class AlertDesk:
    """Creates obstacle alerts and lets each of them be used once."""

    def __init__(self, coordinator: MowSenseCoordinator) -> None:
        """Act through the coordinator's commands."""
        self._coordinator = coordinator

    @property
    def _state(self) -> MowSenseState:
        return self._coordinator.state.data

    def create(self, zone_id: str, snapshot_id: str | None, now: datetime) -> Alert:
        """Add an alert. The caller saves it."""
        alert = Alert(
            zone_id=zone_id,
            created_at=now,
            snapshot_id=snapshot_id,
            simulated=self._coordinator.config.data.switches.dry_run,
        )
        self._state.alerts.append(alert)
        return alert

    def prune(self, oldest: datetime) -> None:
        """Forget alerts of which the picture is gone too."""
        if any(item.created_at < oldest for item in self._state.alerts):
            self._state.alerts = [
                item for item in self._state.alerts if item.created_at >= oldest
            ]

    def _may_start(self, alert: Alert) -> bool:
        """Return whether the alert may still start a mow.

        Not after 2 hours or a newer check of the zone, and an alert of a dry run
        never starts a real mow.
        """
        if dt_util.utcnow() - alert.created_at > START_LIMIT:
            return False
        if alert.simulated and not self._coordinator.config.data.switches.dry_run:
            return False
        zone = self._state.zones.get(alert.zone_id)
        check = zone.obstacle_check if zone else None
        return check is None or check.checked_at <= alert.created_at

    async def async_use(
        self, alert_id: str, action: AlertAction, origin: str
    ) -> AlertReply:
        """Do what a button says, unless the alert was already used."""
        alert = next((item for item in self._state.alerts if item.id == alert_id), None)
        zones = {zone.id for zone in self._coordinator.config.data.zones}
        if alert is None or alert.zone_id not in zones:
            return AlertReply.UNKNOWN
        if alert.used:
            self._coordinator.log.add(
                LogKind.EVENT, AlertReply.USED.value, zone_id=alert.zone_id
            )
            return AlertReply.USED
        alert.used = True  # before anything waits, so a second tap does nothing
        reasons: list[str] = []
        reply = AlertReply.NOT_SAVED
        try:
            match action:
                case AlertAction.MOW_ANYWAY:
                    reply, reasons = await self._async_mow(alert, origin)
                case AlertAction.SKIP_TODAY:
                    reply = await self._async_skip(alert)
                case AlertAction.MARK_CLEAN:
                    reply, reasons = await self._async_mark_clean(alert, origin)
        finally:
            alert.used = reply not in _USABLE_AGAIN
        await self._coordinator.state.async_save()
        await self._coordinator.sink.async_emit(
            MowSenseEvent(
                type=EventType.VISION_PROBLEM,
                code=reply.value,
                zone_id=alert.zone_id,
                simulated=alert.simulated,
                data={
                    "alert_id": alert.id,
                    "snapshot_id": alert.snapshot_id,
                    "reasons": reasons,
                    "buttons": not alert.used,
                },
            )
        )
        return reply

    async def _async_mow(
        self, alert: Alert, origin: str
    ) -> tuple[AlertReply, list[str]]:
        if not self._may_start(alert):
            return AlertReply.EXPIRED, []
        result = await self._coordinator.async_request_start(
            alert.zone_id, StartType.FORCE_BYPASS_ALL, origin
        )
        if result.accepted:
            return AlertReply.MOW_STARTED, []
        return AlertReply.START_REJECTED, [item.value for item in result.blockers]

    async def _async_skip(self, alert: Alert) -> AlertReply:
        now = dt_util.as_local(dt_util.utcnow())
        if now.date() != dt_util.as_local(alert.created_at).date():
            return AlertReply.EXPIRED  # it was about another day
        await self._coordinator.async_skip_today(alert.zone_id)
        return AlertReply.SKIPPED

    async def _async_mark_clean(
        self, alert: Alert, origin: str
    ) -> tuple[AlertReply, list[str]]:
        try:
            await self._coordinator.checker.async_save_as_clean(alert.snapshot_id)
        except (VisionError, OSError) as err:
            _LOGGER.warning("Could not save a clean picture: %s", type(err).__name__)
            return AlertReply.NOT_SAVED, []
        if not self._may_start(alert):  # checked after saving, which takes time
            return AlertReply.CLEAN_SAVED, []
        result = await self._coordinator.async_accept_clean(
            alert.zone_id, alert.created_at, origin
        )
        if result.accepted:
            return AlertReply.CLEAN_STARTED, []
        return AlertReply.CLEAN_WAITING, [item.value for item in result.blockers]

    # --- Taps on a phone ---

    @callback
    def async_on_tap(self, event: Event[Any]) -> None:
        """Handle a tap on any notification. Most are not ours."""
        if decoded := decode_button(event.data.get("action")):
            self._coordinator.run_in_background(
                self._async_tap(*decoded), "mowsense notification tap"
            )

    async def _async_tap(self, button: Button, target: str) -> None:
        if action := _BUTTONS.get(button):
            await self.async_use(target, action, "notification")
            return
        try:
            if button is Button.RESUME:
                await self._async_resume(target)
            else:
                run_id, _, zone_id = target.partition("_")
                await self._coordinator.async_assign_manual_mow(run_id, zone_id)
        except ServiceValidationError as err:  # an old or repeated tap
            self._coordinator.log.add(
                LogKind.EVENT, "tap_ignored", data={"reason": err.translation_key}
            )

    async def _async_resume(self, prompt: str) -> None:
        reason = await self._coordinator.async_resume_session(prompt)
        if reason is None:
            return
        session = self._state.session
        await self._coordinator.sink.async_emit(
            MowSenseEvent(
                type=EventType.RESUME_PROMPT,
                code="resume_rejected",
                zone_id=session.zone_id if session else None,
                session_id=session.id if session else None,
                data={"reason": reason.value},
            )
        )
