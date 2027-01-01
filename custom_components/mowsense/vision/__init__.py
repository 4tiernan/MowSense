"""Obstacle checks (spec section 12)."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from ..models import StartType


class VisionStatus(StrEnum):
    """What a check found."""

    CLEAR = "clear"
    OBSTACLE = "obstacle"
    FAILED = "failed"  # the zone's failure policy decides


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionOutcome:
    """The result of a check, before the zone's failure policy is applied."""

    status: VisionStatus
    data: dict[str, Any] = field(default_factory=dict)  # details for the log


class VisionGate(Protocol):
    """Checks a zone for obstacles before a start."""

    async def async_check(self, zone_id: str, start_type: StartType) -> VisionOutcome:
        """Check the zone now."""


class UnavailableVisionGate:
    """Stands in until the vision pipeline exists. Every check fails."""

    async def async_check(self, zone_id: str, start_type: StartType) -> VisionOutcome:
        """Report a failure."""
        return VisionOutcome(
            status=VisionStatus.FAILED, data={"error": "vision_unavailable"}
        )
