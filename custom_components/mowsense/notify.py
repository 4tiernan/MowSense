"""Events that people may want to hear about, and sending them (spec section 13)."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Final, Protocol

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util

from .const import DOMAIN, NAME, BlockerReason
from .decision_log import DecisionLog
from .http import async_sign_snapshot
from .models import LogKind, NotificationRoute
from .store import ConfigStore

_LOGGER = logging.getLogger(__name__)

PANEL_URL: Final = "/mowsense"
SEND_TIMEOUT_S: Final = 30
MAX_BUTTONS: Final = 10  # iOS shows up to 10, Android the first 3


class EventType(StrEnum):
    """Types of events, named after their routes in ``NotificationSettings``."""

    VISION_PROBLEM = "vision_problem"
    MOWER_PASSAGE_PROBLEM = "mower_passage_problem"
    WHICH_ZONE = "which_zone"
    STARTED_FINISHED = "started_finished"
    DELAYED_SKIPPED = "delayed_skipped"
    SENSOR_PROBLEM = "sensor_problem"
    # Has no route of its own: the area is clear and someone must press Resume.
    RESUME_PROMPT = "resume_prompt"


@dataclass(frozen=True, slots=True, kw_only=True)
class MowSenseEvent:
    """Something that happened. ``code`` says what, as a stable name."""

    type: EventType
    code: str
    zone_id: str | None = None
    session_id: str | None = None
    urgent: bool = False
    simulated: bool = False
    data: dict[str, Any] = field(default_factory=dict)


class EventSink(Protocol):
    """Receives events. Must not raise, and must not wait for anything slow."""

    async def async_emit(self, event: MowSenseEvent) -> None:
        """Handle an event."""


class DecisionLogSink:
    """Only writes events to the decision log."""

    def __init__(self, log: DecisionLog) -> None:
        """Write to this log."""
        self._log = log

    async def async_emit(self, event: MowSenseEvent) -> None:
        """Log an event."""
        self._log.add(
            LogKind.EVENT,
            event.code,
            zone_id=event.zone_id,
            session_id=event.session_id,
            simulated=event.simulated,
            data={**event.data, "type": event.type.value, "urgent": event.urgent},
        )


# --- Buttons ----------------------------------------------------------------------

_PREFIX: Final = "MOWSENSE_"


class Button(StrEnum):
    """What a notification button does."""

    MOW_ANYWAY = "MOW"
    SKIP_TODAY = "SKIP"
    MARK_CLEAN = "CLEAN"
    RESUME = "RESUME"
    ZONE = "ZONE"


def encode_button(button: Button, target: str) -> str:
    """Return the action ID that the app sends back when the button is tapped."""
    return f"{_PREFIX}{button.value}_{target}"


def decode_button(action: Any) -> tuple[Button, str] | None:
    """Return the button and target of an action ID, or None if it is not ours."""
    if not isinstance(action, str) or not action.startswith(_PREFIX):
        return None
    name, _, target = action.removeprefix(_PREFIX).partition("_")
    if name not in Button or not target:
        return None
    return Button(name), target


# --- Texts ------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class Message:
    """A notification, before it is sent anywhere."""

    title: str
    body: str
    tag: str  # a newer message with the same tag replaces this one
    buttons: list[tuple[str, str]] = field(default_factory=list)  # action ID, title
    image_path: str | None = None


_ERRORS: Final = {
    "camera_failed": "The camera gave no picture.",
    "connection_failed": "The Ollama server could not be reached.",
    "image_unreadable": "The camera picture could not be read.",
    "invalid_answer": "The model gave no valid answer.",
    "low_light": "It is too dark.",
    "not_configured": (
        "No Ollama server and model are set up. "
        "Enter them in MowSense under Settings > Ollama."
    ),
    "timeout": "The check took too long.",
}
# Title and body by event code. ``{subject}`` is the zone, or MowSense without one.
_TEXTS: Final = {
    "mower_unavailable": ("mower unavailable", "The mower cannot be reached."),
    "mower_error": ("mower error", "The mower reports an error."),
    "left_with_passage_closed": (
        "mower left with a passage closed",
        "The mower left while {passages} was not confirmed open. MowSense pauses it "
        "and opens the passage.",
    ),
    "passage_not_open": (
        "passage did not open",
        "{passages} is not confirmed open. The mower may not get through.",
    ),
    "passage_not_closed": (
        "passage did not close",
        "{passages} is not confirmed closed.",
    ),
    "passage_not_confirmed": (
        "mow cancelled",
        "{passages} was not confirmed open in time.",
    ),
    "start_failed": ("mow not started", "The start action failed."),
    "start_not_confirmed": (
        "mow not started",
        "The mower did not report mowing in time.",
    ),
    "dock_failed": ("mower not docked", "The dock command failed."),
    "pause_failed": ("mower not paused", "The pause command failed."),
    "resume_failed": ("mow not resumed", "The resume command failed."),
    "resume_not_confirmed": (
        "mow not resumed",
        "The mower did not report mowing in time.",
    ),
    "go_to_failed": ("mower not moved", "The go-to action failed."),
    "started": ("mowing started", "The mower is mowing."),
    "delayed": ("mow delayed", "Waiting: {reason}."),
    "skipped": ("mow skipped", "Not mowed today: {reason}."),
    "start_aborted": ("mow cancelled", "The mow was not started: {reason}."),
    "sensor_problem": (
        "sensor problem",
        "{sensor} has kept this zone from being mowed for 30 minutes.",
    ),
    "area_clear": ("ready to resume", "The lawn is clear. Resume the mow?"),
    "resume_rejected": ("mow not resumed", "{reason}."),
    "alert_mow_started": (
        "mowing anyway",
        "The mow is starting without an obstacle check.",
    ),
    "alert_start_rejected": ("mow not started", "{reasons}."),
    "alert_expired": ("alert expired", "This alert is too old to start a mow."),
    "alert_skipped": ("skipped today", "It will not be mowed by schedule today."),
    "alert_not_saved": (
        "picture not saved",
        "The picture could not be saved, so nothing was changed.",
    ),
    "alert_clean_saved": (
        "picture saved",
        "The picture was saved as clean. This alert is too old to start a mow.",
    ),
    "alert_clean_started": (
        "marked as clean",
        "The picture was saved as clean, and the mow is starting.",
    ),
    "alert_clean_waiting": (
        "marked as clean",
        "The picture was saved as clean. Not mowing now: {reasons}.",
    ),
}
_REASONS: Final = {
    "restarted": "Home Assistant restarted",
    "zone_deleted": "The zone was deleted",
}


class Notifier:
    """Logs every event and sends it where the settings say."""

    def __init__(
        self, hass: HomeAssistant, config: ConfigStore, log: DecisionLog
    ) -> None:
        """Create the notifier."""
        self._hass = hass
        self._config = config
        self._log = DecisionLogSink(log)
        self._tasks: set[asyncio.Task[None]] = set()

    async def async_stop(self) -> None:
        """Give up on messages that are still being sent."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def async_emit(self, event: MowSenseEvent) -> None:
        """Log the event and begin to send it, without waiting for the phones."""
        await self._log.async_emit(event)
        try:
            route = self._route(event.type)
            if not route.persistent and not route.mobile_services:
                return
            if event.data.get("reason") == "obstacle_check":
                return  # the check itself was already reported
            self._send(route, self._compose(event), urgent=event.urgent)
        except Exception:  # a mow must go on, whatever is wrong with a message
            _LOGGER.exception("A notification could not be sent")

    def _route(self, kind: EventType) -> NotificationRoute:
        settings = self._config.data.notifications
        if kind is EventType.RESUME_PROMPT:
            return settings.mower_passage_problem
        return getattr(settings, kind.value)

    # --- Sending ---

    def _send(
        self, route: NotificationRoute, message: Message, *, urgent: bool
    ) -> None:
        if route.persistent:
            persistent_notification.async_create(
                self._hass,
                f"{message.body}\n\n[Open {NAME}]({PANEL_URL})",
                title=message.title,
                notification_id=f"{DOMAIN}_{message.tag}",
            )
        data: dict[str, Any] = {
            "tag": f"{DOMAIN}_{message.tag}",
            "url": PANEL_URL,  # iOS
            "clickAction": PANEL_URL,  # Android
        }
        if message.buttons:
            data["actions"] = [
                {"action": action, "title": title} for action, title in message.buttons
            ]
        if message.image_path:
            data["image"] = message.image_path
        if urgent:
            data |= {
                "ttl": 0,
                "priority": "high",
                "push": {"interruption-level": "time-sensitive"},
            }
        content = {"title": message.title, "message": message.body, "data": data}
        for service in route.mobile_services:
            task = self._hass.async_create_background_task(
                self._async_send_mobile(service.partition(".")[2], content),
                "mowsense notification",
            )
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

    async def _async_send_mobile(self, service: str, content: dict[str, Any]) -> None:
        try:
            async with asyncio.timeout(SEND_TIMEOUT_S):
                await self._hass.services.async_call(
                    "notify", service, content, blocking=True
                )
        except Exception as err:  # other phones and the mow are not affected
            _LOGGER.warning(
                "Could not send a notification to notify.%s: %s",
                service,
                type(err).__name__,
            )

    # --- Composing ---

    def _compose(self, event: MowSenseEvent) -> Message:
        zones = {zone.id: zone.name for zone in self._config.data.zones}
        subject = zones.get(event.zone_id or "", NAME)
        special: dict[EventType, Callable[[MowSenseEvent], Message | None]] = {
            EventType.VISION_PROBLEM: self._vision_problem,
            EventType.WHICH_ZONE: self._which_zone,
            EventType.RESUME_PROMPT: self._resume_prompt,
            EventType.STARTED_FINISHED: self._finished,
        }
        compose = special.get(event.type)
        message = (compose(event) if compose else None) or self._simple(event)
        title = f"{subject}: {message.title}"
        if event.simulated:
            title = f"Simulated: {title}"
        return Message(
            title=title,
            body=message.body,
            tag=message.tag,
            buttons=message.buttons,
            image_path=message.image_path,
        )

    def _simple(self, event: MowSenseEvent) -> Message:
        """Fill in the text of an event code."""
        data = event.data
        title, body = _TEXTS.get(
            event.code, (event.code.replace("_", " "), "See the log in MowSense.")
        )
        ids = data.get("passage_ids") or [data.get("passage_id")]
        names = {item.id: item.name for item in self._config.data.passages}
        body = body.format(
            passages=", ".join(names.get(item, "A passage") for item in ids),
            reason=self._reason(data.get("reason")),
            reasons=", ".join(self._reason(item) for item in data.get("reasons", ())),
            sensor=self._sensor(data.get("sensor")),
        )
        if "alert_id" in data:
            tag = data["alert_id"]
        elif event.type is EventType.SENSOR_PROBLEM:
            tag = f"sensor_{data.get('sensor')}"
        else:
            tag = f"{event.type.value}_{event.zone_id or DOMAIN}"
        return Message(
            title=title, body=body, tag=tag, buttons=self._alert_buttons(data)
        )

    def _reason(self, reason: Any) -> str:
        if reason in _REASONS:
            return _REASONS[reason]
        if reason in {item.value for item in BlockerReason}:
            return async_translate_state(
                self._hass, reason, "sensor", DOMAIN, "status", None
            )
        return str(reason).replace("_", " ")

    def _sensor(self, sensor: Any) -> str:
        if sensor == "weather":
            return "Missing or old weather data"
        state = self._hass.states.get(sensor) if isinstance(sensor, str) else None
        return f"The unavailable sensor {state.name if state else sensor}"

    @staticmethod
    def _alert_buttons(data: dict[str, Any]) -> list[tuple[str, str]]:
        """Return the buttons of an obstacle alert that still has them."""
        alert_id = data.get("alert_id")
        if not alert_id or not data.get("buttons"):
            return []
        buttons = [
            (Button.MOW_ANYWAY, "Mow Anyway"),
            (Button.SKIP_TODAY, "Skip Today"),
        ]
        if data.get("snapshot_id"):  # there is a picture to save
            buttons.append((Button.MARK_CLEAN, "Mark as Clean"))
        return [(encode_button(button, alert_id), text) for button, text in buttons]

    def _vision_problem(self, event: MowSenseEvent) -> Message | None:
        data = event.data
        if not event.code.startswith("vision_"):
            return None  # a reply to a button
        if event.code == "vision_obstacle":
            objects, confidence = data.get("objects"), data.get("confidence")
            share = f" ({confidence:.0%})" if confidence is not None else ""
            found = (
                f"Possible obstacle: {', '.join(objects)}"
                if objects
                else "The lawn may not be clear"
            )
            body = f"{found}{share}."
        else:
            detail = _ERRORS.get(data.get("error", ""), "The check did not work.")
            body = f"The obstacle check failed. {detail}"
        if planned := data.get("planned"):
            at = dt_util.as_local(datetime.fromisoformat(planned))
            body += f" Planned for {at:%H:%M}."
        passed = data.get("passed")
        if passed:
            body += " The zone is set to mow anyway."
        image_path = None
        if snapshot_id := data.get("snapshot_id"):
            try:
                image_path = async_sign_snapshot(self._hass, snapshot_id)
            except Exception as err:  # the text matters more than the picture
                _LOGGER.warning("No link to the picture: %s", type(err).__name__)
        return Message(
            title="obstacle check failed" if passed else "mow blocked",
            body=body,
            tag=data.get("alert_id") or f"{event.type.value}_{event.zone_id}",
            buttons=self._alert_buttons(data),
            image_path=image_path,
        )

    def _which_zone(self, event: MowSenseEvent) -> Message:
        zones = sorted(self._config.data.zones, key=lambda zone: zone.order)
        return Message(
            title="which zone was mowed?",
            body=f"The mower was started by hand and mowed for "
            f"{event.data.get('minutes', 0)} min. Choose the zone to credit.",
            tag=f"run_{event.session_id}",
            buttons=[
                (encode_button(Button.ZONE, f"{event.session_id}_{zone.id}"), zone.name)
                for zone in zones[:MAX_BUTTONS]
            ],
        )

    def _resume_prompt(self, event: MowSenseEvent) -> Message | None:
        if event.code != "area_clear":
            return None
        title, body = _TEXTS[event.code]
        buttons = []
        if prompt := event.data.get("prompt"):
            buttons = [(encode_button(Button.RESUME, prompt), "Resume")]
        return Message(
            title=title, body=body, tag=f"resume_{event.session_id}", buttons=buttons
        )

    def _finished(self, event: MowSenseEvent) -> Message | None:
        if event.code != "finished":
            return None
        data = event.data
        kind = "Full mow" if data.get("full") else "Partial mow"
        body = f"{kind}, {data.get('minutes', 0):.0f} min."
        if data.get("reason"):
            body += f" Ended early: {self._reason(data['reason'])}."
        return Message(
            title="mowing finished",
            body=body,
            tag=f"{event.type.value}_{event.zone_id}",
        )
