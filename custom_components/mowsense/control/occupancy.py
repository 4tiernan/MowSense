"""Occupancy rules during a mow (spec section 11)."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.const import STATE_OFF
from homeassistant.core import HomeAssistant

from ..models import ClearBehaviour, MowSenseConfig, OccupancyAction, OccupancyRule

# When several rules apply, the one that takes the mower furthest away wins.
_PRIORITY = (OccupancyAction.DOCK, OccupancyAction.GO_TO, OccupancyAction.PAUSE)


@dataclass(frozen=True, slots=True, kw_only=True)
class ResumeTerms:
    """When an interrupted mow may resume."""

    clear_delay: timedelta
    max_pause: timedelta
    ask: bool  # someone must press Resume


def rules_for(config: MowSenseConfig, zone_id: str) -> list[OccupancyRule]:
    """Return the rules of a zone."""
    return [
        rule
        for rule in config.occupancy_rules
        if rule.zone_ids is None or zone_id in rule.zone_ids
    ]


def active_rules(
    hass: HomeAssistant, config: MowSenseConfig, zone_id: str
) -> list[OccupancyRule]:
    """Return the rules that see someone. An unavailable sensor counts as someone."""

    def is_clear(entity_id: str) -> bool:
        state = hass.states.get(entity_id)
        return state is not None and state.state == STATE_OFF

    return [
        rule
        for rule in rules_for(config, zone_id)
        if not all(is_clear(entity_id) for entity_id in rule.sensor_entity_ids)
    ]


def strongest(rules: Collection[OccupancyRule]) -> OccupancyRule:
    """Return the rule whose action is carried out."""
    return min(rules, key=lambda rule: _PRIORITY.index(rule.action))


def resume_terms(config: MowSenseConfig, rule_ids: Collection[str]) -> ResumeTerms:
    """Combine the rules of a hold, using the most careful value of each setting."""
    rules = [rule for rule in config.occupancy_rules if rule.id in rule_ids]
    if not rules:  # deleted meanwhile, so use the defaults
        rules = [OccupancyRule(name="default", sensor_entity_ids=[])]
    return ResumeTerms(
        clear_delay=timedelta(minutes=max(rule.clear_delay_min for rule in rules)),
        max_pause=timedelta(minutes=min(rule.max_pause_min for rule in rules)),
        ask=any(rule.on_clear is ClearBehaviour.NOTIFY for rule in rules),
    )
