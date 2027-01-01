"""Events that people may want to hear about (spec section 13)."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from .decision_log import DecisionLog
from .models import LogKind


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
    """Receives events. Must not raise."""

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
