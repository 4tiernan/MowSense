"""Typed records stored by MowSense. This module must not import Home Assistant.

Every record converts to and from plain JSON data. ``from_dict`` is strict: unknown
keys, wrong types and out-of-range values raise ``ValidationError`` with the path of
the offending field. Missing keys take the field's default, so a new field with a
default needs no storage migration. Values are metric; datetimes carry a timezone.
"""

import math
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import MISSING, dataclass, field, fields, is_dataclass
from datetime import date, datetime, time
from enum import Enum, StrEnum
from functools import lru_cache
from itertools import combinations
from types import NoneType, UnionType
from typing import Any, Self, Union, get_args, get_origin, get_type_hints
from urllib.parse import urlsplit
from uuid import uuid4

type Point = tuple[float, float]
type Action = list[dict[str, Any]]  # a Home Assistant action sequence

_ENTITY_ID = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+")
_FILE_NAME = re.compile(r"[A-Za-z0-9_-]+(\.[A-Za-z0-9]+)+")


class ValidationError(ValueError):
    """A value does not fit its record. ``path`` names the field."""

    def __init__(self, path: str, message: str) -> None:
        """Store the field path next to the message."""
        super().__init__(f"{path}: {message}" if path else message)
        self.path = path
        self.message = message


def new_id() -> str:
    """Return a new unique record ID."""
    return uuid4().hex


# --- Field helpers ----------------------------------------------------------------


def _checked(check: Callable[[Any], str | None], default: Any, factory: Any) -> Any:
    metadata = {"check": check}
    if factory is not MISSING:
        return field(default_factory=factory, metadata=metadata)
    return field(default=default, metadata=metadata)


def _number(
    minimum: float,
    maximum: float,
    default: Any = MISSING,
    *,
    above_minimum: bool = False,
) -> Any:
    """Field for a number between two limits; ``above_minimum`` excludes the lower."""

    def check(value: float) -> str | None:
        if minimum <= value <= maximum and not (above_minimum and value == minimum):
            return None
        lower = "more than" if above_minimum else "at least"
        return f"must be {lower} {minimum:g} and at most {maximum:g}"

    return _checked(check, default, MISSING)


def _text(default: Any = MISSING) -> Any:
    """Field for text that must not be blank."""
    return _checked(
        lambda value: None if value.strip() else "must not be blank", default, MISSING
    )


def _identifier() -> Any:
    """Field for a record's own ID."""
    return _checked(
        lambda value: None if value.strip() else "must not be blank", MISSING, new_id
    )


def _entity(*domains: str, default: Any = MISSING, factory: Any = MISSING) -> Any:
    """Field for an entity ID, or several, optionally limited to some domains."""

    def check(value: str | list[str]) -> str | None:
        for entity_id in [value] if isinstance(value, str) else value:
            if not _ENTITY_ID.fullmatch(entity_id):
                return f"'{entity_id}' is not an entity ID"
            if domains and entity_id.partition(".")[0] not in domains:
                return f"'{entity_id}' is not a {' or '.join(domains)} entity"
        return None

    return _checked(check, default, factory)


def _file_name() -> Any:
    """Field for a bare file name, which can never point outside its folder."""
    return _checked(
        lambda value: None if _FILE_NAME.fullmatch(value) else "is not a file name",
        MISSING,
        MISSING,
    )


# --- Conversion -------------------------------------------------------------------


def _encode(value: Any) -> Any:
    if is_dataclass(value):
        return {f.name: _encode(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _encode(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_encode(item) for item in value]
    return value


def _join(path: str, name: str) -> str:
    return f"{path}.{name}" if path else name


def _decode_json(value: Any, path: str) -> Any:
    """Copy free-form JSON data, such as a Home Assistant action."""
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise ValidationError(path, "keys must be text")
        return {k: _decode_json(item, _join(path, k)) for k, item in value.items()}
    if isinstance(value, list):
        return [_decode_json(item, f"{path}[{i}]") for i, item in enumerate(value)]
    if isinstance(value, float) and not math.isfinite(value):
        raise ValidationError(path, "must be a finite number")
    if value is None or isinstance(value, (str, int, float)):
        return value
    raise ValidationError(path, "must be plain JSON data")


def _decode_scalar(kind: type, value: Any, path: str) -> Any:
    if kind is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(path, "must be a number")
        if not math.isfinite(value):
            raise ValidationError(path, "must be a finite number")
        return float(value)
    if kind is int and isinstance(value, bool):
        raise ValidationError(path, "must be a whole number")
    if not isinstance(value, kind):
        names = {bool: "true or false", int: "a whole number", str: "text"}
        raise ValidationError(path, f"must be {names[kind]}")
    return value


def _decode_temporal(kind: type, value: Any, path: str) -> Any:
    if not isinstance(value, str):
        raise ValidationError(path, f"must be an ISO {kind.__name__}")
    try:
        result = kind.fromisoformat(value)
    except ValueError:
        raise ValidationError(path, f"must be an ISO {kind.__name__}") from None
    if issubclass(kind, datetime) and result.tzinfo is None:
        raise ValidationError(path, "must have a timezone")
    if kind is time and result.tzinfo is not None:
        raise ValidationError(path, "must not have a timezone")
    return result


def _decode_sequence(kind: Any, value: Any, path: str) -> Any:
    if not isinstance(value, list):
        raise ValidationError(path, "must be a list")
    args = get_args(kind)
    if get_origin(kind) is list:
        return [_decode(args[0], item, f"{path}[{i}]") for i, item in enumerate(value)]
    if len(value) != len(args):
        raise ValidationError(path, f"must have {len(args)} items")
    return tuple(
        _decode(arg, item, f"{path}[{i}]")
        for i, (arg, item) in enumerate(zip(args, value, strict=True))
    )


def _decode(kind: Any, value: Any, path: str) -> Any:
    """Convert JSON data to ``kind``, a type used by a record field."""
    kind = getattr(kind, "__value__", kind)  # resolve "type X = ..." aliases
    origin = get_origin(kind)
    if kind is Any:
        return _decode_json(value, path)
    if origin in (Union, UnionType):
        if value is None:
            return None
        (inner,) = (arg for arg in get_args(kind) if arg is not NoneType)
        return _decode(inner, value, path)
    if origin in (list, tuple):
        return _decode_sequence(kind, value, path)
    if origin is dict:
        if not isinstance(value, dict) or not all(isinstance(k, str) for k in value):
            raise ValidationError(path, "must be an object")
        item_kind = get_args(kind)[1]
        return {k: _decode(item_kind, v, _join(path, k)) for k, v in value.items()}
    if issubclass(kind, Record):
        return kind.from_dict(value, path)
    if issubclass(kind, Enum):
        try:
            return kind(value)
        except ValueError:
            allowed = ", ".join(member.value for member in kind)
            raise ValidationError(path, f"must be one of: {allowed}") from None
    if issubclass(kind, (date, time)):  # a datetime is a date
        return _decode_temporal(kind, value, path)
    return _decode_scalar(kind, value, path)


@lru_cache
def _field_types(record: type) -> dict[str, Any]:
    return get_type_hints(record)


class Record:
    """Base of all stored records, which are dataclasses."""

    def to_dict(self) -> dict[str, Any]:
        """Return the record as JSON data that shares nothing with it."""
        return _encode(self)

    @classmethod
    def from_dict(cls, data: Any, path: str = "") -> Self:
        """Build and validate a record from JSON data."""
        if not isinstance(data, dict):
            raise ValidationError(path, "must be an object")
        own = {f.name: f for f in fields(cls)}  # type: ignore[arg-type]
        for key in data:
            if key not in own:
                raise ValidationError(_join(path, str(key)), "is not a known field")
        types = _field_types(cls)
        values = {}
        for name, spec in own.items():
            field_path = _join(path, name)
            if name not in data:
                if spec.default is MISSING and spec.default_factory is MISSING:
                    raise ValidationError(field_path, "is required")
                continue
            value = values[name] = _decode(types[name], data[name], field_path)
            check = spec.metadata.get("check")
            if check and value is not None and (message := check(value)):
                raise ValidationError(field_path, message)
        record = cls(**values)
        record._validate(path)
        return record

    def validated(self) -> Self:
        """Return a checked, independent copy."""
        return type(self).from_dict(self.to_dict())

    def _validate(self, path: str) -> None:
        """Check rules that involve more than one field."""


# --- Shared rules -----------------------------------------------------------------


def _orientation(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _in_box(a: Point, b: Point, c: Point) -> bool:
    return min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and (
        min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    )


def _segments_touch(a: Point, b: Point, c: Point, d: Point) -> bool:
    sides = (
        _orientation(a, b, c),
        _orientation(a, b, d),
        _orientation(c, d, a),
        _orientation(c, d, b),
    )
    if sides[0] * sides[1] < 0 and sides[2] * sides[3] < 0:
        return True  # they cross away from their end points
    return (
        (sides[0] == 0 and _in_box(a, b, c))
        or (sides[1] == 0 and _in_box(a, b, d))
        or (sides[2] == 0 and _in_box(c, d, a))
        or (sides[3] == 0 and _in_box(c, d, b))
    )


def validate_polygon(points: Sequence[Point], path: str = "polygon") -> None:
    """Check a normalised polygon: range, point count and self-intersection."""
    for index, point in enumerate(points):
        if not all(0.0 <= value <= 1.0 for value in point):
            raise ValidationError(f"{path}[{index}]", "must be between 0.0 and 1.0")
    if len(points) < 3:
        raise ValidationError(path, "must have at least 3 points")
    if len(set(points)) != len(points):
        raise ValidationError(path, "must not repeat a point")

    count = len(points)
    edges = [(points[i], points[(i + 1) % count]) for i in range(count)]
    for (i, (a, b)), (j, (c, d)) in combinations(enumerate(edges), 2):
        if j == i + 1:  # shares b, so only folding back onto itself is wrong
            crosses = _orientation(a, b, d) == 0 and _folds_back(a, b, d)
        elif i == 0 and j == count - 1:  # shares a
            crosses = _orientation(c, a, b) == 0 and _folds_back(c, a, b)
        else:
            crosses = _segments_touch(a, b, c, d)
        if crosses:
            raise ValidationError(path, "must not cross or touch itself")


def _folds_back(a: Point, b: Point, c: Point) -> bool:
    """Return whether the collinear path a-b-c turns back at b."""
    return (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) < 0


def _require_unique(values: Iterable[Any], path: str, what: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise ValidationError(path, f"has a duplicate {what}")
        seen.add(value)


def _require_known(
    ids: Iterable[str] | None, known: set[str], path: str, what: str
) -> None:
    for item in ids or ():
        if item not in known:
            raise ValidationError(path, f"refers to an unknown {what}")


# --- Settings (mowsense.config) ---------------------------------------------------


class TurfPreset(StrEnum):
    """Grass types of spec section 6."""

    KENTUCKY_BLUEGRASS = "kentucky_bluegrass"
    PERENNIAL_RYEGRASS = "perennial_ryegrass"
    TALL_FESCUE = "tall_fescue"
    FINE_FESCUE = "fine_fescue"
    COOL_SEASON_MIX = "cool_season_mix"
    BERMUDA = "bermuda"
    ZOYSIA = "zoysia"
    ST_AUGUSTINE = "st_augustine"
    KIKUYU = "kikuyu"
    CENTIPEDE = "centipede"
    CUSTOM = "custom"


class Exposure(StrEnum):
    """How much sun a zone gets."""

    FULL_SUN = "full_sun"
    PART_SHADE = "part_shade"
    SHADE = "shade"


class FailurePolicy(StrEnum):
    """What a failed vision check means for the zone."""

    FAIL_CLOSED = "fail_closed"
    FAIL_OPEN = "fail_open"


class WeatherSource(StrEnum):
    """Where base weather comes from."""

    HA_ENTITY = "ha_entity"
    OPEN_METEO = "open_meteo"


class RainfallKind(StrEnum):
    """What a rainfall sensor in mm, cm or inches adds up."""

    LAST_24H = "last_24h"
    GROWING_TOTAL = "growing_total"


class ChargingBehaviour(StrEnum):
    """What a passage does while the mower recharges."""

    KEEP_OPEN = "keep_open"
    OPEN_BEFORE_DEPARTURE = "open_before_departure"
    STAY_CLOSED = "stay_closed"


class OccupancyAction(StrEnum):
    """What an occupancy rule does during a mow."""

    PAUSE = "pause"
    DOCK = "dock"
    GO_TO = "go_to"


class ClearBehaviour(StrEnum):
    """What happens when an occupied area is clear again."""

    AUTO_RESUME = "auto_resume"
    NOTIFY = "notify"


@dataclass(slots=True, kw_only=True)
class GoToAction(Record):
    """A named action that sends the mower somewhere."""

    id: str = _identifier()
    name: str = _text()
    action: Action

    def _validate(self, path: str) -> None:
        if not self.action:
            raise ValidationError(_join(path, "action"), "must not be empty")


@dataclass(slots=True, kw_only=True)
class Mower(Record):
    """A robot mower. Blank override actions mean the lawn_mower defaults."""

    id: str = _identifier()
    entity_id: str = _entity("lawn_mower")
    battery_entity_id: str | None = _entity("sensor", default=None)
    recharge_threshold: float = _number(0, 100, 30.0)
    start_confirm_timeout_s: int = _number(1, 3600, 120)
    current_zone_entity_id: str | None = _entity(default=None)
    current_zone_template: str | None = _text(None)
    dock_action: Action = field(default_factory=list)
    pause_action: Action = field(default_factory=list)
    resume_action: Action = field(default_factory=list)
    go_to_actions: list[GoToAction] = field(default_factory=list)

    def _validate(self, path: str) -> None:
        if self.current_zone_entity_id and self.current_zone_template:
            raise ValidationError(
                _join(path, "current_zone_template"),
                "cannot be combined with a current-zone sensor",
            )
        _require_unique(
            (item.id for item in self.go_to_actions), _join(path, "go_to_actions"), "ID"
        )


@dataclass(slots=True, kw_only=True)
class TurfSettings(Record):
    """Growth parameters of a zone, usually copied from a preset."""

    preset: TurfPreset
    t_base: float = _number(-20, 60)
    t_opt: float = _number(-20, 60)
    t_max: float = _number(-20, 60)
    peak_mm_per_day: float = _number(0, 50, above_minimum=True)
    target_cut_height_mm: float = _number(0, 300, above_minimum=True)
    # None means 0.3 * target cut height.
    growth_target_mm: float | None = _number(0, 300, None, above_minimum=True)
    exposure: Exposure = Exposure.FULL_SUN
    irrigated: bool = False

    def _validate(self, path: str) -> None:
        if not self.t_base < self.t_opt:
            raise ValidationError(_join(path, "t_opt"), "must be above t_base")
        if not self.t_opt < self.t_max:
            raise ValidationError(_join(path, "t_max"), "must be above t_opt")


@dataclass(slots=True, kw_only=True)
class MowWindow(Record):
    """When a mow may start on one weekday."""

    start: time = time(10, 0)
    latest_start: time = time(15, 0)

    def _validate(self, path: str) -> None:
        if self.latest_start < self.start:
            raise ValidationError(
                _join(path, "latest_start"), "must not be before the preferred start"
            )


@dataclass(slots=True, kw_only=True)
class QuietHours(Record):
    """Daily hours without mowing. An end at or before the start is the next day."""

    start: time = time(18, 0)
    end: time = time(8, 0)


@dataclass(slots=True, kw_only=True)
class Blockout(Record):
    """Weekly hours without mowing. An end at or before the start is the next day."""

    id: str = _identifier()
    name: str = _text()
    # Days on which the blockout begins; Monday is 0.
    weekdays: list[int]
    start: time
    end: time
    zone_ids: list[str] | None = None  # None means every zone

    def _validate(self, path: str) -> None:
        weekdays = _join(path, "weekdays")
        if not self.weekdays or not all(0 <= day <= 6 for day in self.weekdays):
            raise ValidationError(weekdays, "must list days from 0 to 6")
        _require_unique(self.weekdays, weekdays, "day")
        if self.zone_ids is not None and not self.zone_ids:
            raise ValidationError(_join(path, "zone_ids"), "must not be empty")


@dataclass(slots=True, kw_only=True)
class VisionSettings(Record):
    """Obstacle check settings of a zone."""

    failure_policy: FailurePolicy = FailurePolicy.FAIL_CLOSED
    confidence_threshold: float = _number(0, 1, 0.70)
    min_sun_elevation: float = _number(-90, 90, 5.0)
    min_brightness: float = _number(0, 255, 40.0)


def _default_windows() -> list[MowWindow | None]:
    return [MowWindow() for _ in range(7)]


@dataclass(slots=True, kw_only=True)
class Zone(Record):
    """A lawn zone."""

    id: str = _identifier()
    name: str = _text()
    mower_id: str
    created_at: datetime
    order: int = 0
    auto_mow: bool = False
    turf: TurfSettings
    # One entry per weekday from Monday; None means no mowing on that day.
    windows: list[MowWindow | None] = field(default_factory=_default_windows)
    min_interval_days: int = _number(0, 365, 2)
    max_interval_days: int = _number(0, 365, 14)  # 0 disables it
    growth_scale: float = _number(0, 10, 1.0, above_minimum=True)
    drying_scale: float = _number(0, 10, 1.0, above_minimum=True)
    typical_duration_min: float = _number(0, 1440, 60.0, above_minimum=True)
    start_action: Action = field(default_factory=list)  # blank until the user sets it
    camera_entity_id: str | None = _entity("camera", default=None)
    polygon: list[Point] = field(default_factory=list)
    vision: VisionSettings = field(default_factory=VisionSettings)
    passage_ids: list[str] = field(default_factory=list)  # in route order

    def _validate(self, path: str) -> None:
        if self.auto_mow and not self.start_action:
            raise ValidationError(
                _join(path, "auto_mow"), "cannot be on without a start action"
            )
        if len(self.windows) != 7:
            raise ValidationError(_join(path, "windows"), "must have 7 entries")
        if 0 < self.max_interval_days <= self.min_interval_days:
            raise ValidationError(
                _join(path, "max_interval_days"),
                "must be 0 or more than the minimum interval",
            )
        if self.polygon:
            validate_polygon(self.polygon, _join(path, "polygon"))
        _require_unique(self.passage_ids, _join(path, "passage_ids"), "passage")


@dataclass(slots=True, kw_only=True)
class Passage(Record):
    """A gate or door on the mower's route."""

    id: str = _identifier()
    name: str = _text()
    cover_entity_id: str = _entity("cover")
    contact_entity_id: str | None = _entity("binary_sensor", default=None)
    contact_inverted: bool = False
    mower_passed_entity_id: str | None = _entity("binary_sensor", default=None)
    open_timeout_s: int = _number(1, 3600, 60)
    transit_close_delay_s: int = _number(0, 7200, 300)
    docked_close_delay_s: int = _number(0, 7200, 120)
    charging: ChargingBehaviour = ChargingBehaviour.KEEP_OPEN
    pre_open_battery: float = _number(0, 100, 80.0)
    open_when_unavailable: bool = False


@dataclass(slots=True, kw_only=True)
class OccupancyRule(Record):
    """Keeps the mower away while sensors report people."""

    id: str = _identifier()
    name: str = _text()
    sensor_entity_ids: list[str] = _entity("binary_sensor")
    zone_ids: list[str] | None = None  # None means every zone
    action: OccupancyAction = OccupancyAction.PAUSE
    go_to_action_id: str | None = None
    on_clear: ClearBehaviour = ClearBehaviour.AUTO_RESUME
    clear_delay_min: float = _number(0, 1440, 10.0)
    max_pause_min: float = _number(0, 1440, 30.0, above_minimum=True)

    def _validate(self, path: str) -> None:
        if not self.sensor_entity_ids:
            raise ValidationError(
                _join(path, "sensor_entity_ids"), "must not be empty"
            )
        if self.zone_ids is not None and not self.zone_ids:
            raise ValidationError(_join(path, "zone_ids"), "must not be empty")
        if (self.action is OccupancyAction.GO_TO) != (self.go_to_action_id is not None):
            raise ValidationError(
                _join(path, "go_to_action_id"),
                "is required for the go_to action and not allowed otherwise",
            )


@dataclass(slots=True, kw_only=True)
class WeatherOverrides(Record):
    """Local sensors that replace single weather values."""

    temperature: str | None = _entity("sensor", default=None)
    humidity: str | None = _entity("sensor", default=None)
    wind: str | None = _entity("sensor", default=None)
    solar: str | None = _entity("sensor", default=None)
    rainfall: str | None = _entity("sensor", default=None)
    rainfall_kind: RainfallKind = RainfallKind.LAST_24H  # not used for a rate
    rain_state: str | None = _entity("binary_sensor", default=None)


@dataclass(slots=True, kw_only=True)
class WeatherSettings(Record):
    """Weather source and the limits that block mowing."""

    source: WeatherSource
    entity_id: str | None = _entity("weather", default=None)
    overrides: WeatherOverrides = field(default_factory=WeatherOverrides)
    wetness_limit: float = _number(0, 100, 40.0)
    rain_probability_limit: float = _number(0, 100, 60.0)
    rain_amount_limit_mm: float = _number(0, 1000, 1.0)
    frost_limit_c: float = _number(-50, 50, 2.0)

    def _validate(self, path: str) -> None:
        if self.source is WeatherSource.HA_ENTITY and self.entity_id is None:
            raise ValidationError(_join(path, "entity_id"), "is required")


@dataclass(slots=True, kw_only=True)
class OllamaSettings(Record):
    """The local vision model server."""

    url: str | None = _checked(
        lambda value: None if is_http_url(value) else "must be an http(s) URL",
        None,
        MISSING,
    )
    model: str | None = _text(None)


def is_http_url(value: str) -> bool:
    """Return whether the text is a usable http or https URL."""
    try:
        parts = urlsplit(value)
        _ = parts.port  # raises ValueError when it is not a valid port
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


@dataclass(slots=True, kw_only=True)
class NotificationRoute(Record):
    """Where one type of event is sent."""

    persistent: bool = False
    mobile_services: list[str] = _entity("notify", factory=list)


def _persistent_route() -> NotificationRoute:
    return NotificationRoute(persistent=True)


@dataclass(slots=True, kw_only=True)
class NotificationSettings(Record):
    """Routes for each event type of spec section 13."""

    vision_problem: NotificationRoute = field(default_factory=_persistent_route)
    mower_passage_problem: NotificationRoute = field(default_factory=_persistent_route)
    which_zone: NotificationRoute = field(default_factory=_persistent_route)
    started_finished: NotificationRoute = field(default_factory=NotificationRoute)
    delayed_skipped: NotificationRoute = field(default_factory=NotificationRoute)
    sensor_problem: NotificationRoute = field(default_factory=_persistent_route)


@dataclass(slots=True, kw_only=True)
class RetentionSettings(Record):
    """How long history and how much dataset is kept."""

    history_days: int = _number(1, 3650, 30)
    dataset_max_mb: int = _number(1, 1_000_000, 1024)


@dataclass(slots=True, kw_only=True)
class GlobalSwitches(Record):
    """Switches that apply to every zone."""

    dry_run: bool = True
    master_enable: bool = True
    vacation_pause: bool = False


@dataclass(slots=True, kw_only=True)
class MowSenseConfig(Record):
    """All settings. The only runtime source for every one of them."""

    switches: GlobalSwitches = field(default_factory=GlobalSwitches)
    mowers: list[Mower]
    zones: list[Zone] = field(default_factory=list)
    passages: list[Passage] = field(default_factory=list)
    occupancy_rules: list[OccupancyRule] = field(default_factory=list)
    quiet_hours: QuietHours | None = field(default_factory=QuietHours)
    blockouts: list[Blockout] = field(default_factory=list)
    weather: WeatherSettings
    ollama: OllamaSettings = field(default_factory=OllamaSettings)
    notifications: NotificationSettings = field(default_factory=NotificationSettings)
    retention: RetentionSettings = field(default_factory=RetentionSettings)

    def _validate(self, path: str) -> None:
        if not self.mowers:
            raise ValidationError(_join(path, "mowers"), "must not be empty")
        for name in ("mowers", "zones", "passages", "occupancy_rules", "blockouts"):
            _require_unique(
                (item.id for item in getattr(self, name)), _join(path, name), "ID"
            )
        mower_ids = {mower.id for mower in self.mowers}
        zone_ids = {zone.id for zone in self.zones}
        passage_ids = {passage.id for passage in self.passages}
        go_to_ids = {item.id for mower in self.mowers for item in mower.go_to_actions}

        for i, zone in enumerate(self.zones):
            at = _join(path, f"zones[{i}]")
            _require_known([zone.mower_id], mower_ids, f"{at}.mower_id", "mower")
            _require_known(
                zone.passage_ids, passage_ids, f"{at}.passage_ids", "passage"
            )
        for i, rule in enumerate(self.occupancy_rules):
            at = _join(path, f"occupancy_rules[{i}]")
            _require_known(rule.zone_ids, zone_ids, f"{at}.zone_ids", "zone")
            if rule.go_to_action_id is not None:
                _require_known(
                    [rule.go_to_action_id],
                    go_to_ids,
                    f"{at}.go_to_action_id",
                    "go_to action",
                )
        for i, blockout in enumerate(self.blockouts):
            at = _join(path, f"blockouts[{i}]")
            _require_known(blockout.zone_ids, zone_ids, f"{at}.zone_ids", "zone")


# --- State (mowsense.state) -------------------------------------------------------


class StartType(StrEnum):
    """The ways MowSense can start a mow (columns of spec section 8)."""

    SCHEDULED = "scheduled"
    FORCE_BYPASS_WEATHER = "force_bypass_weather"
    FORCE_BYPASS_ALL = "force_bypass_all"
    JUST_MOW = "just_mow"


class SessionPhase(StrEnum):
    """States of a mow session (spec section 9). No session means idle."""

    CHECKING = "checking"
    OPENING = "opening"
    STARTING = "starting"
    MOWING = "mowing"
    RETURNING = "returning"
    CLOSING = "closing"
    PAUSED = "paused"
    RECHARGING = "recharging"
    WAITING_DOCKED = "waiting_docked"
    DRAINING = "draining"


class CommandKind(StrEnum):
    """Everything the actuator can do."""

    START = "start"
    DOCK = "dock"
    PAUSE = "pause"
    RESUME = "resume"
    GO_TO = "go_to"
    OPEN_PASSAGE = "open_passage"
    CLOSE_PASSAGE = "close_passage"


class GateHold(StrEnum):
    """Which way a mower was going when MowSense paused it at a closed passage."""

    OUTBOUND = "outbound"
    HOMEBOUND = "homebound"


@dataclass(slots=True, kw_only=True)
class PassageRun(Record):
    """What a session did with one passage.

    It keeps its own copy of the settings, so that deleting a passage during a mow
    cannot leave it open.
    """

    passage: Passage
    open: bool | None = None  # the last command; None forces a new one
    commanded_at: datetime | None = None  # None if it was never operated
    confirmed: bool = False  # the last command was seen to have worked
    alerted: bool = False  # people were told that it did not
    reversed: bool = False  # the last command undid an earlier one
    passed_at: datetime | None = None  # when the mower-passed sensor triggered


@dataclass(slots=True, kw_only=True)
class OccupancyHold(Record):
    """A mow interrupted by occupancy rules, which may resume."""

    since: datetime
    rule_ids: list[str]  # every rule that was active during the hold
    action: OccupancyAction
    go_to_action_id: str | None = None
    clear_since: datetime | None = None
    prompted: bool = False  # people were asked to press Resume
    resume_failed: bool = False


@dataclass(slots=True, kw_only=True)
class ActiveSession(Record):
    """The current mow, kept so that it survives a restart."""

    id: str = _identifier()
    zone_id: str | None = None  # unknown for some manually started mows
    start_type: StartType | None  # None when MowSense did not start the mow
    phase: SessionPhase
    simulated: bool
    started_at: datetime
    phase_since: datetime
    # Whether any real command was sent, which is what a drain may clean up after.
    real_command: bool = False
    passages: list[PassageRun] = field(default_factory=list)  # in route order
    # A mower command that is decided but not sent yet.
    pending: CommandKind | None = None
    start_sent_at: datetime | None = None  # until the mower reports mowing
    dock_sent_at: datetime | None = None
    resume_sent_at: datetime | None = None  # until the mower reports mowing
    docked_since: datetime | None = None
    mowed_s: float = _number(0, math.inf, 0.0)  # before the current stretch of mowing
    mowing_since: datetime | None = None
    mowing_seen_at: datetime | None = None
    low_battery_return: bool | None = None  # None until the mower returns
    hold: OccupancyHold | None = None
    gate_hold: GateHold | None = None
    stopped_by_person: bool = False
    mower_error: bool = False  # since the mower last mowed
    end_reason: str | None = None  # why MowSense is ending the mow early
    interrupted: bool = False  # MowSense ended it, so the zone may run again today
    started: bool = False  # the mower has mowed
    start_failed: bool = False
    credited: bool = False  # the run is already in the zone's records
    simulated_mower: str | None = None  # the pretended mower state


@dataclass(slots=True, kw_only=True)
class UnassignedRun(Record):
    """A finished manual mow of which the zone is not known yet."""

    id: str
    ended_at: datetime
    duration_min: float = _number(0, math.inf)


@dataclass(slots=True, kw_only=True)
class LastRun(Record):
    """The latest finished run of a zone, used by Record as Full Mow."""

    ended_at: datetime
    duration_min: float = _number(0, math.inf)
    full: bool


@dataclass(slots=True, kw_only=True)
class ObstacleState(Record):
    """The latest obstacle check of a zone. It stays until the next one."""

    checked_at: datetime
    obstacle: bool | None  # None after a failed check
    confidence: float | None = _number(0, 1, None)
    objects: list[str] = field(default_factory=list)
    reasoning: str = ""
    model: str | None = None


@dataclass(slots=True, kw_only=True)
class ZoneState(Record):
    """Calculated and recorded values of one zone."""

    updated_at: datetime | None = None  # end of the last hour added to growth and soil
    predicted_growth_mm: float = _number(0, math.inf, 0.0)
    soil_water_mm: float = _number(0, 25, 12.5)
    surface_water_mm: float = _number(0, 1.2, 0.0)
    last_mow: datetime | None = None
    last_run: LastRun | None = None
    recent_durations_min: list[float] = field(default_factory=list)  # full mows only
    simulated_growth_mm: float | None = _number(0, math.inf, None)
    simulated_last_mow: datetime | None = None
    product_until: datetime | None = None
    # Local days on which the zone is blocked until tomorrow.
    skipped_on: date | None = None
    obstacle_blocked_on: date | None = None
    vision_failed_on: date | None = None
    partial_mow_on: date | None = None
    passage_failed_on: date | None = None
    obstacle_check: ObstacleState | None = None  # None before the first check
    last_image_at: datetime | None = None  # when the last_check image was made
    # Partial runs in a row that MowSense did not interrupt.
    partial_runs: int = _number(0, math.inf, 0)

    def _validate(self, path: str) -> None:
        at = _join(path, "recent_durations_min")
        if len(self.recent_durations_min) > 5:
            raise ValidationError(at, "must have at most 5 entries")
        if any(value <= 0 for value in self.recent_durations_min):
            raise ValidationError(at, "must be positive")


@dataclass(slots=True, kw_only=True)
class WeatherHour(Record):
    """Average weather of one UTC hour. The latest one may still be filling up."""

    start: datetime
    covered_s: float = _number(0, 3600)  # how much of the hour was observed
    temperature_c: float
    humidity: float = _number(0, 100)
    wind_ms: float = _number(0, math.inf)
    cloud: float = _number(0, 1)
    solar_w: float = _number(0, math.inf)
    rain_mm: float = _number(0, math.inf)
    et_mm: float | None = None  # only from a source with its own evapotranspiration


@dataclass(slots=True, kw_only=True)
class TemperatureReading(Record):
    """A temperature kept for the frost check."""

    at: datetime
    temperature_c: float


@dataclass(slots=True, kw_only=True)
class Alert(Record):
    """An obstacle alert whose buttons can be used once."""

    id: str = _identifier()
    zone_id: str
    created_at: datetime
    snapshot_id: str | None = None
    simulated: bool = False
    used: bool = False


@dataclass(slots=True, kw_only=True)
class MowSenseState(Record):
    """Everything that changes while MowSense runs."""

    zones: dict[str, ZoneState] = field(default_factory=dict)
    session: ActiveSession | None = None
    unassigned_runs: list[UnassignedRun] = field(default_factory=list)
    stopped_by_person_on: date | None = None
    alerts: list[Alert] = field(default_factory=list)
    # The day on which people were last told that a sensor blocks mowing.
    sensor_alerts: dict[str, date] = field(default_factory=dict)
    weather_at: datetime | None = None  # when wetness was last calculated
    weather_hours: list[WeatherHour] = field(default_factory=list)  # oldest first
    recent_lows: list[TemperatureReading] = field(default_factory=list)


# --- History (mowsense.history) ---------------------------------------------------


class LogKind(StrEnum):
    """Types of decision log entries."""

    EVALUATION = "evaluation"
    COMMAND = "command"
    SESSION = "session"
    EVENT = "event"


class DatasetCategory(StrEnum):
    """Dataset folders of spec section 12."""

    CLEAN = "clean"
    OBSTACLE = "obstacle"
    FALSE_POSITIVE = "false_positive"


@dataclass(slots=True, kw_only=True)
class DecisionLogEntry(Record):
    """One decision, command or session change."""

    id: str = _identifier()
    at: datetime
    kind: LogKind
    code: str = _text()  # a stable name, such as a blocker reason or command
    zone_id: str | None = None
    session_id: str | None = None
    simulated: bool = False
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True, kw_only=True)
class SnapshotMeta(Record):
    """An evaluated camera frame and its result."""

    id: str = _identifier()
    zone_id: str
    taken_at: datetime
    raw_file: str = _file_name()
    stitched_file: str = _file_name()
    clear: bool | None = None  # None after a failed check
    confidence: float | None = _number(0, 1, None)
    objects: list[str] = field(default_factory=list)
    reasoning: str = ""
    provider: str | None = None
    model: str | None = None
    latency_ms: float | None = _number(0, math.inf, None)
    feedback: DatasetCategory | None = None  # what people said about the result
    deleting: bool = False  # set first, so an interrupted deletion can be finished


@dataclass(slots=True, kw_only=True)
class ReferenceMeta(Record):
    """A raw clean frame of a zone."""

    id: str = _identifier()
    zone_id: str
    captured_at: datetime
    file: str = _file_name()
    width: int = _number(1, 100_000)
    height: int = _number(1, 100_000)
    pinned: bool = False
    deleting: bool = False


@dataclass(slots=True, kw_only=True)
class DatasetMeta(Record):
    """The metadata part of a dataset item, next to its two images."""

    id: str = _identifier()
    zone_id: str
    added_at: datetime
    category: DatasetCategory
    raw_file: str = _file_name()
    stitched_file: str = _file_name()
    size_bytes: int = _number(0, math.inf)
    deleting: bool = False  # set first, so an interrupted deletion can be finished


@dataclass(slots=True, kw_only=True)
class MowSenseHistory(Record):
    """Decision log and image metadata."""

    log: list[DecisionLogEntry] = field(default_factory=list)
    snapshots: list[SnapshotMeta] = field(default_factory=list)
    references: list[ReferenceMeta] = field(default_factory=list)
    dataset: list[DatasetMeta] = field(default_factory=list)
