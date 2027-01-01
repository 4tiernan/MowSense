"""Changes that the panel makes to the settings.

Each function edits the draft that ``ConfigStore.async_update`` passes to it. A
change names only the fields that it replaces, so two pages that edit different fields
of a zone do not undo each other's work. The records check the values.
"""

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from .models import (
    Mower,
    MowSenseConfig,
    OccupancyRule,
    Passage,
    Record,
    ValidationError,
    Zone,
)

type Changes = Mapping[str, Any]

# Set by MowSense itself or by a command of their own.
_ZONE_FIXED: Final = ("mower_id", "created_at", "order", "auto_mow")
_SECTIONS: Final = ("weather", "ollama", "notifications", "retention")


class UnknownItemError(Exception):
    """The item to change does not exist."""


def find[RecordT: (Zone, Passage, OccupancyRule)](
    items: list[RecordT], item_id: str
) -> RecordT:
    """Return the item with an ID. Raises UnknownItemError."""
    for item in items:
        if item.id == item_id:
            return item
    raise UnknownItemError


def _merge[RecordT: Record](
    old: RecordT, changes: Any, path: str = "", *, fixed: tuple[str, ...] = ()
) -> RecordT:
    """Return a checked copy of a record with some fields replaced."""
    _refuse(changes, fixed, path)
    return type(old).from_dict({**old.to_dict(), **changes}, path)


def _refuse(changes: Any, fixed: tuple[str, ...], path: str = "") -> None:
    if not isinstance(changes, dict):
        raise ValidationError(path, "must be an object")
    for name in fixed:
        if name in changes:
            raise ValidationError(name, "cannot be changed here")


def _save[RecordT: (Zone, Passage, OccupancyRule)](
    items: list[RecordT],
    item_id: str | None,
    changes: Changes,
    create: Callable[[Changes], RecordT],
    fixed: tuple[str, ...] = (),
) -> str:
    """Change an item, or add one if there is no ID. Returns the ID."""
    fixed = ("id", *fixed)
    if item_id is None:
        _refuse(changes, fixed)
        items.append(new := create(changes))
        return new.id
    old = find(items, item_id)
    items[items.index(old)] = _merge(old, changes, fixed=fixed)
    return item_id


def save_zone(
    config: MowSenseConfig, zone_id: str | None, changes: Changes, now: datetime
) -> str:
    """Change or add a zone. A new one comes last and is not mowed by schedule."""

    def create(values: Changes) -> Zone:
        own = {
            "mower_id": config.mowers[0].id,
            "created_at": now.isoformat(),
            "order": max((zone.order for zone in config.zones), default=-1) + 1,
        }
        return Zone.from_dict({**values, **own})

    return _save(config.zones, zone_id, changes, create, _ZONE_FIXED)


def delete_zone(config: MowSenseConfig, zone_id: str) -> None:
    """Delete a zone, and the rules and blockouts that were only about it.

    One that loses its last zone must not apply to every zone instead.
    """
    config.zones.remove(find(config.zones, zone_id))
    for items in (config.occupancy_rules, config.blockouts):
        for item in list(items):
            if item.zone_ids is None or zone_id not in item.zone_ids:
                continue
            item.zone_ids.remove(zone_id)
            if not item.zone_ids:
                items.remove(item)  # type: ignore[arg-type]


def reorder_zones(config: MowSenseConfig, zone_ids: list[str]) -> None:
    """Set the order, which decides between zones that are equally due."""
    if sorted(zone_ids) != sorted(zone.id for zone in config.zones):
        raise ValidationError("zone_ids", "must list every zone once")
    for zone in config.zones:
        zone.order = zone_ids.index(zone.id)
    config.zones.sort(key=lambda zone: zone.order)


def save_passage(
    config: MowSenseConfig, passage_id: str | None, changes: Changes
) -> str:
    """Change or add a passage."""
    return _save(config.passages, passage_id, changes, Passage.from_dict)


def delete_passage(config: MowSenseConfig, passage_id: str) -> None:
    """Delete a passage that is on no route.

    Dropping it from a route silently would send the mower to a closed gate.
    """
    passage = find(config.passages, passage_id)
    users = [zone.name for zone in config.zones if passage_id in zone.passage_ids]
    if users:
        raise ValidationError(
            "", f"Remove this passage from the route of {', '.join(users)} first"
        )
    config.passages.remove(passage)


def save_rule(config: MowSenseConfig, rule_id: str | None, changes: Changes) -> str:
    """Change or add an occupancy rule."""
    return _save(config.occupancy_rules, rule_id, changes, OccupancyRule.from_dict)


def delete_rule(config: MowSenseConfig, rule_id: str) -> None:
    """Delete an occupancy rule."""
    config.occupancy_rules.remove(find(config.occupancy_rules, rule_id))


def update_settings(config: MowSenseConfig, changes: Changes) -> None:
    """Change everything that is not about one zone, passage or rule."""
    values = dict(changes)
    if "mower" in values:
        mower: Mower = config.mowers[0]
        config.mowers[0] = _merge(mower, values.pop("mower"), "mower", fixed=("id",))
    for name in _SECTIONS:
        if name in values:
            setattr(
                config, name, _merge(getattr(config, name), values.pop(name), name)
            )
    lists = {k: values.pop(k) for k in ("quiet_hours", "blockouts") if k in values}
    if values:
        raise ValidationError(next(iter(values)), "cannot be changed here")
    if lists:
        whole = MowSenseConfig.from_dict({**config.to_dict(), **lists})
        config.quiet_hours, config.blockouts = whole.quiet_hours, whole.blockouts
