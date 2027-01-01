"""Obstacle checks (spec section 12): what the parts of the pipeline agree on."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from ..models import StartType


class VisionStatus(StrEnum):
    """What a check found."""

    CLEAR = "clear"
    OBSTACLE = "obstacle"
    FAILED = "failed"  # the zone's failure policy decides
    LOW_LIGHT = "low_light"  # too dark to tell; counts as failed if it cannot wait


class VisionError(Exception):
    """A check that gave no answer. ``code`` is a stable name, safe to log."""

    def __init__(self, code: str) -> None:
        """Store the code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionRequest:
    """What a provider is asked."""

    images: tuple[bytes, ...]
    zone_name: str
    has_reference: bool  # the image shows a clean reference next to the frame
    deadline: float  # event loop time after which no answer is of use


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionResult:
    """What a model answered."""

    clear: bool
    confidence: float
    objects: tuple[str, ...]
    reasoning: str
    provider: str
    model: str
    latency_ms: float


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderHealth:
    """Whether a provider can be used. ``error`` is a stable name."""

    ok: bool
    error: str | None = None


class VisionProvider(Protocol):
    """A vision model."""

    async def async_evaluate(self, request: VisionRequest) -> VisionResult:
        """Look for obstacles. Raises VisionError if there is no valid answer."""

    async def async_health(self) -> ProviderHealth:
        """Return whether the provider can be reached and is set up."""


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionOutcome:
    """The result of a check, before the zone's failure policy is applied."""

    status: VisionStatus
    data: dict[str, Any] = field(default_factory=dict)  # details for the log
    result: VisionResult | None = None  # None if the model gave no answer
    snapshot_id: str | None = None  # None if there is no evaluated image


class VisionGate(Protocol):
    """Checks a zone for obstacles before a start."""

    async def async_check(self, zone_id: str, start_type: StartType) -> VisionOutcome:
        """Check the zone now. Always returns within a limited time."""
