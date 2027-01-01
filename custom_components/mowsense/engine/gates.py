"""The checks before a start and which start types they apply to (section 8)."""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum, StrEnum, auto
from typing import Final

from ..const import BlockerReason
from ..models import StartType

MIN_START_BATTERY: Final = 80.0


class Effect(Enum):
    """What a failing check does to a start."""

    BLOCKS = auto()
    WARNS = auto()
    IGNORED = auto()


class Check(StrEnum):
    """Groups of blockers that apply to the same start types."""

    GLOBAL_SWITCHES = "global_switches"
    AUTO_MOW = "auto_mow"
    START_ACTION = "start_action"
    TODAY = "today"
    GROWTH_AND_WINDOW = "growth_and_window"
    BLOCKOUT_AND_FROST = "blockout_and_frost"
    PRODUCT_COUNTDOWN = "product_countdown"
    RAIN_AND_DEW = "rain_and_dew"
    OCCUPANCY = "occupancy"
    SESSION = "session"
    MOWER = "mower"
    BATTERY = "battery"
    VISION = "vision"
    PASSAGES = "passages"


REASON_CHECKS: Final[dict[BlockerReason, Check]] = {
    BlockerReason.MASTER_DISABLED: Check.GLOBAL_SWITCHES,
    BlockerReason.VACATION_PAUSED: Check.GLOBAL_SWITCHES,
    BlockerReason.AUTO_MOW_OFF: Check.AUTO_MOW,
    BlockerReason.START_ACTION_MISSING: Check.START_ACTION,
    BlockerReason.SKIPPED_TODAY: Check.TODAY,
    BlockerReason.STOPPED_BY_PERSON: Check.TODAY,
    BlockerReason.OBSTACLE_BLOCKED_TODAY: Check.TODAY,
    BlockerReason.VISION_FAILED_TODAY: Check.TODAY,
    BlockerReason.PARTIAL_MOW_TODAY: Check.TODAY,
    BlockerReason.GROWTH_BELOW_TARGET: Check.GROWTH_AND_WINDOW,
    BlockerReason.MIN_INTERVAL: Check.GROWTH_AND_WINDOW,
    BlockerReason.OUTSIDE_WINDOW: Check.GROWTH_AND_WINDOW,
    BlockerReason.BLOCKOUT: Check.BLOCKOUT_AND_FROST,
    BlockerReason.WOULD_OVERRUN_BLOCKOUT: Check.BLOCKOUT_AND_FROST,
    BlockerReason.PRODUCT_COUNTDOWN: Check.PRODUCT_COUNTDOWN,
    BlockerReason.WET_LAWN: Check.RAIN_AND_DEW,
    BlockerReason.RAINING: Check.RAIN_AND_DEW,
    BlockerReason.RAIN_FORECAST: Check.RAIN_AND_DEW,
    BlockerReason.FROST: Check.BLOCKOUT_AND_FROST,
    BlockerReason.WEATHER_STALE: Check.RAIN_AND_DEW,
    BlockerReason.OCCUPIED: Check.OCCUPANCY,
    BlockerReason.OCCUPANCY_SENSOR_UNAVAILABLE: Check.OCCUPANCY,
    BlockerReason.SESSION_ACTIVE: Check.SESSION,
    BlockerReason.MOWER_NOT_DOCKED: Check.MOWER,
    BlockerReason.MOWER_UNAVAILABLE: Check.MOWER,
    BlockerReason.BATTERY_LOW: Check.BATTERY,
    BlockerReason.BATTERY_SENSOR_UNAVAILABLE: Check.BATTERY,
    BlockerReason.VISION_PENDING: Check.VISION,
    BlockerReason.LOW_LIGHT: Check.VISION,
    BlockerReason.PASSAGE_NOT_CONFIRMED: Check.PASSAGES,
}

_B, _W, _I = Effect.BLOCKS, Effect.WARNS, Effect.IGNORED
_COLUMNS: Final = (
    StartType.SCHEDULED,
    StartType.FORCE_BYPASS_WEATHER,
    StartType.FORCE_BYPASS_ALL,
    StartType.JUST_MOW,
)
# The section 8 table, with the owner's decisions Q2 (session) and Q3 (mower) from
# docs/PLAN.md. Battery is described in section 4 and the start action in section 5.
_TABLE: Final[dict[Check, tuple[Effect, Effect, Effect, Effect]]] = {
    Check.GLOBAL_SWITCHES: (_B, _B, _B, _I),
    Check.AUTO_MOW: (_B, _I, _I, _I),
    Check.START_ACTION: (_B, _B, _B, _B),
    Check.TODAY: (_B, _I, _I, _I),
    Check.GROWTH_AND_WINDOW: (_B, _I, _I, _I),
    Check.BLOCKOUT_AND_FROST: (_B, _I, _I, _I),
    Check.PRODUCT_COUNTDOWN: (_B, _B, _W, _I),
    Check.RAIN_AND_DEW: (_B, _I, _I, _I),
    Check.OCCUPANCY: (_B, _B, _B, _I),
    Check.SESSION: (_B, _B, _B, _B),
    Check.MOWER: (_B, _B, _B, _I),
    Check.BATTERY: (_B, _I, _I, _I),
    Check.VISION: (_B, _B, _I, _I),
    Check.PASSAGES: (_B, _B, _B, _I),
}


def effect_of(reason: BlockerReason, start_type: StartType) -> Effect:
    """Return what a failing check does to a type of start."""
    return _TABLE[REASON_CHECKS[reason]][_COLUMNS.index(start_type)]


@dataclass(frozen=True, slots=True, kw_only=True)
class GateFacts:
    """Every check that currently fails, whatever the start type."""

    failing: frozenset[BlockerReason]
    dry_run: bool


@dataclass(frozen=True, slots=True)
class Blocker:
    """A failing check."""

    reason: BlockerReason

    @property
    def check(self) -> Check:
        """The group it belongs to."""
        return REASON_CHECKS[self.reason]


@dataclass(frozen=True, slots=True, kw_only=True)
class GateResult:
    """The outcome for one start type. Both lists are in the fixed section 8 order."""

    blockers: tuple[Blocker, ...]
    warnings: tuple[Blocker, ...]
    dry_run: bool  # real commands are blocked; this does not stop evaluation

    @property
    def first(self) -> Blocker | None:
        """The blocker to show as the status."""
        return self.blockers[0] if self.blockers else None

    @property
    def ready(self) -> bool:
        """Whether every check passes."""
        return not self.blockers

    @property
    def ready_except_vision(self) -> bool:
        """Whether only the vision check, if anything, still blocks."""
        return all(item.check is Check.VISION for item in self.blockers)

    def has(self, reason: BlockerReason) -> bool:
        """Return whether a reason blocks the start."""
        return any(item.reason is reason for item in self.blockers)


def evaluate(facts: GateFacts, start_type: StartType) -> GateResult:
    """Apply the section 8 table to the failing checks."""

    def select(effect: Effect) -> tuple[Blocker, ...]:
        return tuple(
            Blocker(reason)
            for reason in BlockerReason  # declared in the fixed order
            if reason in facts.failing and effect_of(reason, start_type) is effect
        )

    return GateResult(
        blockers=select(Effect.BLOCKS),
        warnings=select(Effect.WARNS),
        dry_run=facts.dry_run,
    )


def battery_blockers(*, mapped: bool, level: float | None) -> set[BlockerReason]:
    """Return the failing battery check. ``level`` is None if it is unavailable."""
    if not mapped:
        return set()
    if level is None:
        return {BlockerReason.BATTERY_SENSOR_UNAVAILABLE}
    return {BlockerReason.BATTERY_LOW} if level < MIN_START_BATTERY else set()


def occupancy_blockers(sensor_states: Iterable[bool | None]) -> set[BlockerReason]:
    """Return the failing occupancy checks. None is an unavailable sensor."""
    found = set()
    for occupied in sensor_states:
        if occupied is None:
            found.add(BlockerReason.OCCUPANCY_SENSOR_UNAVAILABLE)
        elif occupied:
            found.add(BlockerReason.OCCUPIED)
    return found
