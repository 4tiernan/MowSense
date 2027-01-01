"""R8: the checks by start type."""

import pytest

from custom_components.mowsense.const import BlockerReason
from custom_components.mowsense.engine.gates import (
    GateFacts,
    battery_blockers,
    evaluate,
    occupancy_blockers,
)
from custom_components.mowsense.models import StartType

# Columns: Scheduled, Bypass Weather/Growth, Bypass All Checks, Just Mow.
# B = blocks, W = warns only, - = ignored. Written out from docs/SPEC.md section 8 with
# the owner's decisions in docs/PLAN.md: Q2 for session_active, Q3 for the mower rows.
TABLE = """
master_disabled               B B B -
vacation_paused               B B B -
auto_mow_off                  B - - -
start_action_missing          B B B B
skipped_today                 B - - -
stopped_by_person             B - - -
obstacle_blocked_today        B - - -
vision_failed_today           B - - -
partial_mow_today             B - - -
growth_below_target           B - - -
min_interval                  B - - -
outside_window                B - - -
blockout                      B - - -
would_overrun_blockout        B - - -
product_countdown             B B W -
wet_lawn                      B - - -
raining                       B - - -
rain_forecast                 B - - -
frost                         B - - -
weather_stale                 B - - -
occupied                      B B B -
occupancy_sensor_unavailable  B B B -
session_active                B B B B
mower_not_docked              B B B -
mower_unavailable             B B B -
battery_low                   B - - -
battery_sensor_unavailable    B - - -
vision_pending                B B - -
low_light                     B B - -
passage_not_confirmed         B B B -
"""
COLUMNS = ("scheduled", "force_bypass_weather", "force_bypass_all", "just_mow")
ROWS = [line.split() for line in TABLE.strip().splitlines()]
CELLS = [
    (row[0], column, cell)
    for row in ROWS
    for column, cell in zip(COLUMNS, row[1:], strict=True)
]


def _facts(*reasons: str, dry_run: bool = False) -> GateFacts:
    return GateFacts(
        failing=frozenset(BlockerReason(reason) for reason in reasons), dry_run=dry_run
    )


def test_table_is_complete_and_in_the_fixed_order() -> None:
    assert [row[0] for row in ROWS] == [reason.value for reason in BlockerReason]
    assert set(COLUMNS) == {start_type.value for start_type in StartType}


@pytest.mark.parametrize(("reason", "start_type", "cell"), CELLS)
def test_cell(reason: str, start_type: str, cell: str) -> None:
    result = evaluate(_facts(reason), StartType(start_type))
    assert [item.reason for item in result.blockers] == [reason] * (cell == "B")
    assert [item.reason for item in result.warnings] == [reason] * (cell == "W")
    assert result.ready is (cell != "B")


@pytest.mark.parametrize("start_type", COLUMNS)
def test_dry_run_is_reported_without_blocking(start_type: str) -> None:
    for dry_run in (True, False):
        result = evaluate(_facts(dry_run=dry_run), StartType(start_type))
        assert result.dry_run is dry_run
        assert result.ready


def test_blockers_are_ordered() -> None:
    facts = _facts("vision_pending", "frost", "auto_mow_off", "battery_low")
    result = evaluate(facts, StartType.SCHEDULED)
    assert [item.reason for item in result.blockers] == [
        "auto_mow_off",
        "frost",
        "battery_low",
        "vision_pending",
    ]
    assert result.first is not None
    assert result.first.reason == "auto_mow_off"
    assert result.has(BlockerReason.FROST)
    assert not result.has(BlockerReason.RAINING)


def test_ready_except_vision() -> None:
    only_vision = evaluate(_facts("vision_pending", "low_light"), StartType.SCHEDULED)
    assert only_vision.ready_except_vision
    assert not only_vision.ready
    more = evaluate(_facts("vision_pending", "auto_mow_off"), StartType.SCHEDULED)
    assert not more.ready_except_vision
    nothing = evaluate(_facts(), StartType.SCHEDULED)
    assert nothing.ready
    assert nothing.ready_except_vision
    assert nothing.first is None


@pytest.mark.parametrize(
    ("mapped", "level", "expected"),
    [
        (False, None, set()),
        (True, None, {"battery_sensor_unavailable"}),
        (True, 79.9, {"battery_low"}),
        (True, 80, set()),
    ],
)
def test_battery(mapped: bool, level: float | None, expected: set[str]) -> None:
    assert battery_blockers(mapped=mapped, level=level) == expected


def test_occupancy() -> None:
    assert occupancy_blockers([]) == set()
    assert occupancy_blockers([False, False]) == set()
    assert occupancy_blockers([False, True]) == {"occupied"}
    assert occupancy_blockers([None]) == {"occupancy_sensor_unavailable"}
    assert occupancy_blockers([None, True]) == {
        "occupied",
        "occupancy_sensor_unavailable",
    }
