"""The actuator gate, and that nothing goes around it."""

import ast
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from custom_components.mowsense import const
from custom_components.mowsense.const import BlockerReason, SwitchName
from custom_components.mowsense.control.actuator import (
    ActuationResult,
    Command,
)
from custom_components.mowsense.models import (
    ActiveSession,
    CommandKind,
    LogKind,
    MowSenseConfig,
    PassageRun,
    SessionPhase,
    StartType,
)

from .yard import GATE, MOWER, NOON, Yard

PACKAGE = Path(const.__file__).parent
SENT, SIMULATED = ActuationResult.SENT, ActuationResult.SIMULATED
REFUSED, FAILED = ActuationResult.REFUSED, ActuationResult.FAILED
CALLS = {
    CommandKind.START: "mow",
    CommandKind.DOCK: "dock",
    CommandKind.PAUSE: "pause",
    CommandKind.RESUME: "resume",
    CommandKind.GO_TO: "go",
    CommandKind.OPEN_PASSAGE: "open",
    CommandKind.CLOSE_PASSAGE: "close",
}
DRAIN_KINDS = {
    CommandKind.DOCK,
    CommandKind.PAUSE,
    CommandKind.OPEN_PASSAGE,
    CommandKind.CLOSE_PASSAGE,
}
ALL_KINDS = pytest.mark.parametrize("kind", list(CommandKind))


def _command(yard: Yard, kind: CommandKind) -> Command:
    config = yard.config.data
    return Command(
        kind=kind,
        mower=config.mowers[0],
        zone=config.zones[0],
        passage=config.passages[0],
        go_to=config.mowers[0].go_to_actions[0],
        reason="test",
    )


@pytest.fixture
async def bare(yard: Yard) -> Yard:
    """Return a yard in which nothing acts by itself, with a paused mower."""
    await yard.coordinator.async_stop()
    yard.hass.states.async_set(MOWER, "paused")
    return yard


def _session(yard: Yard, **values: Any) -> ActiveSession:
    passage = yard.config.data.passages[0]
    defaults: dict[str, Any] = {
        "id": "now",
        "zone_id": "front",
        "start_type": StartType.SCHEDULED,
        "phase": SessionPhase.MOWING,
        "simulated": False,
        "started_at": NOON,
        "phase_since": NOON,
        "real_command": True,
        "passages": [PassageRun(passage=passage, open=True, commanded_at=NOON)],
    }
    session = ActiveSession(**defaults | values)
    yard.state.data.session = session
    return session


async def _dry_run(yard: Yard) -> None:
    def change(config: MowSenseConfig) -> None:
        config.switches.dry_run = True

    await yard.config.async_update(change)


@ALL_KINDS
async def test_sends_every_kind(bare: Yard, kind: CommandKind) -> None:
    _session(bare, real_command=False)
    if kind is CommandKind.CLOSE_PASSAGE:
        bare.hass.states.async_set(MOWER, "docked")
    execute = bare.coordinator._actuator.async_execute
    assert await execute(_command(bare, kind), session_id="now") is SENT
    assert bare.calls == [CALLS[kind]]
    target = GATE if kind.value.endswith("passage") else MOWER
    if bare.data[0].domain != "script":
        assert bare.data[0].data == {"entity_id": target}
    assert bare.session.real_command


@ALL_KINDS
async def test_dry_run_blocks_every_kind(bare: Yard, kind: CommandKind) -> None:
    """R2 and K2."""
    _session(bare, real_command=False)
    bare.hass.states.async_set(MOWER, "docked")
    await _dry_run(bare)
    execute = bare.coordinator._actuator.async_execute
    assert await execute(_command(bare, kind), session_id="now") is SIMULATED
    assert bare.calls == []
    assert not bare.session.real_command
    entry = bare.history.data.log[-1]
    assert (entry.code, entry.simulated) == (kind.value, True)


@ALL_KINDS
@pytest.mark.parametrize("dry_run", [False, True])
async def test_drain_permission(bare: Yard, kind: CommandKind, dry_run: bool) -> None:
    """R3: only what brings a session home is allowed."""
    _session(bare, phase=SessionPhase.DRAINING)
    bare.hass.states.async_set(MOWER, "docked")
    if dry_run:
        await _dry_run(bare)
    result = await bare.coordinator._actuator.async_execute(
        _command(bare, kind), session_id="now", allow_during_dry_run_drain=True
    )
    allowed = kind in DRAIN_KINDS
    assert result is (SENT if allowed else REFUSED)
    assert bare.calls == ([CALLS[kind]] if allowed else [])


@pytest.mark.parametrize("kind", sorted(DRAIN_KINDS))
@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(
    ("session_id", "values"),
    [
        ("other", {}),
        (None, {}),
        ("now", {"simulated": True}),
        ("now", {"real_command": False}),
        ("now", {"phase": SessionPhase.MOWING}),
        ("now", {"phase": SessionPhase.CLOSING}),
    ],
)
async def test_drain_flag_is_not_trusted(
    bare: Yard,
    caplog: pytest.LogCaptureFixture,
    *,
    kind: CommandKind,
    dry_run: bool,
    session_id: str | None,
    values: dict[str, Any],
) -> None:
    """R3: wrong session, not draining, simulated, or nothing real was sent."""
    _session(bare, **{"phase": SessionPhase.DRAINING} | values)
    bare.hass.states.async_set(MOWER, "docked")
    if dry_run:
        await _dry_run(bare)
    result = await bare.coordinator._actuator.async_execute(
        _command(bare, kind), session_id=session_id, allow_during_dry_run_drain=True
    )
    assert result is REFUSED
    assert bare.calls == []
    assert f"Refused to {kind.value}" in caplog.text


async def test_drain_is_limited_to_its_own_passages(bare: Yard) -> None:
    _session(bare, phase=SessionPhase.DRAINING, passages=[])
    bare.hass.states.async_set(MOWER, "docked")
    for kind in (CommandKind.OPEN_PASSAGE, CommandKind.CLOSE_PASSAGE):
        result = await bare.coordinator._actuator.async_execute(
            _command(bare, kind), session_id="now", allow_during_dry_run_drain=True
        )
        assert result is REFUSED


async def test_drain_permission_ends_with_the_session(bare: Yard) -> None:
    await _dry_run(bare)
    result = await bare.coordinator._actuator.async_execute(
        _command(bare, CommandKind.DOCK),
        session_id="now",
        allow_during_dry_run_drain=True,
    )
    assert result is REFUSED


@pytest.mark.parametrize("kind", [k for k in CommandKind if "passage" not in k.value])
async def test_mower_commands_need_a_session(bare: Yard, kind: CommandKind) -> None:
    execute = bare.coordinator._actuator.async_execute
    assert await execute(_command(bare, kind)) is REFUSED
    assert bare.calls == []


@pytest.mark.parametrize("state", ["returning", "paused", "error", "unavailable"])
async def test_closing_is_refused_near_the_mower(bare: Yard, state: str) -> None:
    """R6, whatever the caller thinks."""
    bare.hass.states.async_set(MOWER, state)
    _session(bare)
    command = _command(bare, CommandKind.CLOSE_PASSAGE)
    execute = bare.coordinator._actuator.async_execute
    assert await execute(command, session_id="now") is REFUSED
    assert await execute(command) is REFUSED
    assert bare.calls == []


@pytest.mark.parametrize("state", ["docked", "unavailable", "returning", "error"])
async def test_resume_is_refused_unless_stopped(bare: Yard, state: str) -> None:
    """R17: a bare resume never reaches a docked mower."""
    bare.hass.states.async_set(MOWER, state)
    _session(bare)
    command = _command(bare, CommandKind.RESUME)
    execute = bare.coordinator._actuator.async_execute
    assert await execute(command, session_id="now") is REFUSED


@ALL_KINDS
async def test_dry_run_during_the_save(bare: Yard, kind: CommandKind) -> None:
    """The gate is asked again after everything that waits."""
    _session(bare, real_command=False)
    bare.hass.states.async_set(MOWER, "docked")
    if kind is CommandKind.RESUME:
        bare.hass.states.async_set(MOWER, "paused")
    save = bare.state.async_save

    async def slow_save() -> None:
        await save()
        await _dry_run(bare)

    bare.state.async_save = slow_save  # type: ignore[method-assign]
    execute = bare.coordinator._actuator.async_execute
    assert await execute(_command(bare, kind), session_id="now") is SIMULATED
    assert bare.calls == []
    assert not bare.session.real_command


async def test_failures(bare: Yard) -> None:
    _session(bare)
    execute = bare.coordinator._actuator.async_execute
    bare.config.data.zones[0].start_action = []
    start = _command(bare, CommandKind.START)
    assert await execute(start, session_id="now") is FAILED
    bare.config.data.zones[0].start_action = [{"nonsense": 1}]
    assert await execute(start, session_id="now") is FAILED
    bare.hass.services.async_remove("lawn_mower", "dock")
    dock = _command(bare, CommandKind.DOCK)
    assert await execute(dock, session_id="now") is FAILED


@pytest.mark.parametrize("how", ["dry_run", "unload"])
async def test_waiting_start_action_is_stopped(yard: Yard, how: str) -> None:
    """A start action that waits cannot start the mower after dry_run turned on."""

    def change(config: MowSenseConfig) -> None:
        config.zones[0].start_action = [
            {"delay": {"seconds": 40}},
            {"action": "script.mow"},
        ]

    await yard.change(change)
    await yard.coordinator.async_request_start("front", StartType.JUST_MOW, "test")
    for _ in range(3):  # longer than the actuator waits
        await yard.nap(6)
    assert yard.phase == "starting"
    if how == "dry_run":
        await yard.coordinator.async_set_switch(SwitchName.DRY_RUN, True)
    else:
        await yard.coordinator.async_stop()
    await yard.advance(minutes=3)
    assert yard.calls == []


# --- Nothing goes around the actuator ---

ACTUATOR = "control/actuator.py"
SCRIPT_MODULES = {"homeassistant.helpers.script", "homeassistant.helpers.service"}


def _bypasses(source: str) -> list[str]:
    """Return what in a module could call a mower, a cover or a custom action."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr in ("async_call", "call"):
            found.append(node.attr)
        elif isinstance(node, ast.Import):
            found += [item.name for item in node.names if item.name in SCRIPT_MODULES]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names = {f"{node.module}.{item.name}" for item in node.names}
            found += sorted(({node.module} | names) & SCRIPT_MODULES)
        elif isinstance(node, ast.Constant) and node.value in (
            *("async_call", "start_mowing", "open_cover", "close_cover"),
            *("toggle", "set_cover_position", "async_start_mowing"),
        ):
            found.append(node.value)
    return found


def _called(source: str) -> list[list[str]]:
    """Return the domain and name, as written, of every service called."""
    return [
        [ast.unparse(arg) for arg in node.args[:2]]
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "async_call"
    ]


def _imported_from(source: str, module: str) -> list[str]:
    return [
        item.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module == module
        for item in node.names
    ]


def test_only_the_actuator_calls_services() -> None:
    sources = {
        path.relative_to(PACKAGE).as_posix(): path.read_text(encoding="utf-8")
        for path in PACKAGE.rglob("*.py")
    }
    assert _bypasses(sources.pop(ACTUATOR))  # so the search does find such calls
    weather = sources.pop("weather/ha_entities.py")
    assert _bypasses(weather) == ["async_call"]
    assert _called(weather) in (
        [["WEATHER_DOMAIN", "SERVICE_GET_FORECASTS"]],
        [["'weather'", "'get_forecasts'"]],
    )
    notify = sources.pop("notify.py")
    assert _bypasses(notify) == ["async_call"]
    assert _called(notify) == [["'notify'", "service"]]
    # Registering a service for admins calls nothing; any other import is a bypass.
    registering = sources.pop("services.py")
    assert _bypasses(registering) == ["homeassistant.helpers.service"]
    assert _imported_from(registering, "homeassistant.helpers.service") == [
        "async_register_admin_service"
    ]
    found = {name: _bypasses(text) for name, text in sources.items()}
    assert {name: items for name, items in found.items() if items} == {}


def test_only_sessions_ask_for_the_drain_permission() -> None:
    users = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if "allow_during_dry_run_drain" in path.read_text(encoding="utf-8")
    }
    assert users == {ACTUATOR, "control/session.py"}


@pytest.mark.parametrize(
    "source",
    [
        "hass.services.async_call('cover', 'x')",
        "call = hass.services.async_call",
        "getattr(hass.services, 'async_call')('cover', 'x')",
        "from homeassistant.helpers.script import Script",
        "from homeassistant.helpers import script",
        "import homeassistant.helpers.service",
        "entity.async_start_mowing()\nname = 'start_mowing'",
    ],
)
def test_the_search_finds_a_bypass(source: str) -> None:
    assert _bypasses(source)


async def test_simulated_mow_calls_nothing(yard: Yard) -> None:
    """R2: a whole mow in a dry run, with every call in Home Assistant watched."""
    called = []
    yard.hass.bus.async_listen("call_service", lambda e: called.append(e.data))
    await yard.switch("auto_mow", True)
    await yard.switch("dry_run", True)
    growth = yard.zone.predicted_growth_mm
    await yard.advance(2)
    assert yard.phase == "mowing"
    assert yard.session.simulated
    await yard.advance(minutes=63)
    assert yard.session is None
    assert {item["domain"] for item in called} == {"weather"}
    assert yard.calls == []

    commands = [e for e in yard.history.data.log if e.kind is LogKind.COMMAND]
    assert [item.code for item in commands] == [
        *("open_passage", "start", "close_passage", "open_passage", "close_passage")
    ]
    assert all(item.simulated for item in commands)
    events = {event.code: event for event in yard.sink.events}
    assert events["started"].simulated
    assert events["finished"].simulated

    # Only the simulated values changed, and they decide while the dry run lasts.
    assert yard.zone.predicted_growth_mm >= growth
    assert yard.zone.last_mow is None
    assert yard.zone.last_run is None
    assert yard.zone.simulated_growth_mm < 1
    assert yard.zone.simulated_last_mow > NOON + timedelta(hours=1)
    await yard.advance(minutes=10)
    assert yard.session is None
    assert yard.coordinator.snapshots["front"].scheduled.has(BlockerReason.MIN_INTERVAL)

    await yard.switch("dry_run", False)
    assert yard.zone.simulated_growth_mm is None
    assert yard.zone.simulated_last_mow is None
