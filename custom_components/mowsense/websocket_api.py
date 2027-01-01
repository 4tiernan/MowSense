"""The API of the panel (spec section 15).

Signed-in users may read. Everything else checks for an admin here, whatever the panel
shows. The commands pass on to the coordinator, ``settings.py`` and the image stores.
"""

from base64 import b64encode
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit, urlunsplit

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.util import dt as dt_util

from . import settings
from .alerts import START_LIMIT, AlertAction
from .const import DOMAIN, SwitchName
from .control.actuator import async_validate_action
from .engine import records
from .engine.turf import PRESETS, TARGET_RATIO, TARGET_WARNING_RATIO
from .models import (
    Alert,
    MowSenseConfig,
    SnapshotMeta,
    StartType,
    ValidationError,
    WeatherSource,
    Zone,
    is_http_url,
    validate_polygon,
)
from .vision import VisionError
from .vision.checker import CheckRun
from .vision.ollama import async_list_models
from .vision.references import has_same_aspect
from .weather.ha_entities import find_entity_problem

if TYPE_CHECKING:
    from . import MowSenseData

SIGNAL_LOADED: Final = "mowsense_loaded"
MAX_PAGE: Final = 200
MAX_POLYGON_POINTS: Final = 200

type Handler = Callable[
    [HomeAssistant, ActiveConnection, dict[str, Any], MowSenseData], Awaitable[Any]
]
COMMANDS: Final[dict[str, Any]] = {}
ADMIN_COMMANDS: Final[set[str]] = set()

_WEATHER_PROBLEMS: Final = {
    "entity_not_found": "does not exist",
    "no_hourly_forecast": "has no hourly forecast. Use another one or Open-Meteo",
}


@callback
def async_setup_commands(hass: HomeAssistant) -> None:
    """Register every command."""
    for handler in COMMANDS.values():
        websocket_api.async_register_command(hass, handler)


@callback
def async_announce_loaded(hass: HomeAssistant) -> None:
    """Connect open panels to an entry that was just loaded."""
    async_dispatcher_send(hass, SIGNAL_LOADED)


def _find_data(hass: HomeAssistant) -> MowSenseData | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


def _error(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)


def _command(
    name: str, fields: dict[Any, Any] | None = None, *, admin: bool = True
) -> Callable[[Handler], Handler]:
    """Add a command that answers with what its handler returns."""

    def decorate(func: Handler) -> Handler:
        async def handle(
            hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
        ) -> None:
            if (data := _find_data(hass)) is None:
                raise _error("not_loaded")
            try:
                result = await func(hass, connection, msg, data)
            except ValidationError as err:
                connection.send_error(
                    msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err)
                )
            except settings.UnknownItemError:
                connection.send_error(
                    msg["id"], websocket_api.ERR_NOT_FOUND, "This no longer exists."
                )
            else:
                connection.send_result(msg["id"], result)

        handle.__name__ = func.__name__  # names the task
        _add(name, fields, websocket_api.async_response(handle), admin=admin)
        return func

    return decorate


def _add(
    name: str, fields: dict[Any, Any] | None, handler: Any, *, admin: bool
) -> None:
    if admin:
        handler = websocket_api.require_admin(handler)
        ADMIN_COMMANDS.add(name)
    schema = {vol.Required("type"): f"{DOMAIN}/{name}", **(fields or {})}
    COMMANDS[name] = websocket_api.websocket_command(schema)(handler)


def _number(value: Any) -> float:
    """Accept a number, but not true or false."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise vol.Invalid("must be a number")
    return float(value)


_ID: Final = vol.All(str, vol.Length(min=1, max=100))
_PAGE: Final = {
    vol.Optional("zone_id"): _ID,
    vol.Optional("before"): _ID,
    vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=MAX_PAGE)),
}


# --- Reading ----------------------------------------------------------------------


@callback
def _subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the state of everything now and after each change.

    The subscription survives a reload of the entry.
    """
    detach: list[Callable[[], None]] = []
    waiting = False

    @callback
    def send() -> None:
        nonlocal waiting
        waiting = False
        if msg["id"] not in connection.subscriptions:
            return
        data = _find_data(hass)
        overview = _overview(hass, data) if data else None
        connection.send_event(msg["id"], {"overview": overview})

    @callback
    def send_soon() -> None:
        # Several changes at once make one event.
        nonlocal waiting
        if not waiting:
            waiting = True
            hass.loop.call_soon(send)

    @callback
    def on_config(_config: MowSenseConfig) -> None:
        connection.send_event(msg["id"], {"config_changed": True})
        send_soon()

    @callback
    def stop() -> None:
        while detach:
            detach.pop()()

    @callback
    def attach() -> None:
        stop()
        if data := _find_data(hass):
            detach.append(data.coordinator.async_add_listener(send_soon))
            detach.append(data.config.async_add_listener(on_config))

    @callback
    def reattach() -> None:
        attach()
        connection.send_event(msg["id"], {"config_changed": True})
        send_soon()

    unsubscribe = async_dispatcher_connect(hass, SIGNAL_LOADED, reattach)

    @callback
    def close() -> None:
        unsubscribe()
        stop()

    attach()
    connection.subscriptions[msg["id"]] = close
    connection.send_result(msg["id"])
    send()


_add("subscribe", None, callback(_subscribe), admin=False)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _overview(hass: HomeAssistant, data: MowSenseData) -> dict[str, Any]:
    """Return everything about zones, mows and alerts that changes by itself."""
    config, state = data.config.data, data.state.data
    session = state.session
    mower = hass.states.get(config.mowers[0].entity_id)
    unassigned = [
        {"id": r.id, "ended_at": _iso(r.ended_at), "minutes": round(r.duration_min)}
        for r in state.unassigned_runs
    ]
    return {
        "switches": config.switches.to_dict(),
        "mower_state": mower.state if mower else None,
        "session": session
        and {
            "id": session.id,
            "zone_id": session.zone_id,
            "start_type": session.start_type and session.start_type.value,
            "phase": session.phase.value,
            "simulated": session.simulated,
            "started_at": _iso(session.started_at),
            # An interrupted mow that a person can resume.
            "on_hold": session.hold is not None,
        },
        "unassigned_runs": unassigned,
        "alerts": _open_alerts(data),
        "zones": {zone.id: _zone_status(data, zone) for zone in config.zones},
    }


def _zone_status(data: MowSenseData, zone: Zone) -> dict[str, Any] | None:
    """Return what the latest evaluation found, or None before the first one."""
    snapshot = data.coordinator.snapshots.get(zone.id)
    state = data.state.data.zones.get(zone.id)
    if snapshot is None or state is None:
        return None
    today = dt_util.as_local(dt_util.utcnow()).date()
    check, run = state.obstacle_check, state.last_run
    return {
        "evaluated_at": _iso(snapshot.evaluated_at),
        "blockers": [item.reason.value for item in snapshot.scheduled.blockers],
        "next_mow": _iso(snapshot.next_mow),
        "growth_mm": round(snapshot.predicted_growth_mm, 2),
        "simulated_growth_mm": (
            None
            if snapshot.simulated_growth_mm is None
            else round(snapshot.simulated_growth_mm, 2)
        ),
        "growth_target_mm": round(snapshot.growth_target_mm, 2),
        "wetness": round(snapshot.wetness_score),
        "weather_fallbacks": snapshot.weather_fallbacks,
        "last_mow": _iso(state.last_mow),
        "last_run": run
        and {
            "ended_at": _iso(run.ended_at),
            "minutes": round(run.duration_min),
            "full": run.full,
        },
        "partial_runs": state.partial_runs,
        "typical_duration_min": round(records.typical_duration(zone, state), 1),
        "measured_duration": bool(state.recent_durations_min),
        "product_until": _iso(state.product_until),
        "skipped_today": state.skipped_on == today,
        "obstacle_check_enabled": data.coordinator.needs_vision(zone),
        "obstacle_check": check and check.to_dict(),
        "references": len(data.coordinator.checker.references.records(zone.id)),
    }


def _describe_alert(data: MowSenseData, alert: Alert) -> dict[str, Any]:
    return {
        "id": alert.id,
        "zone_id": alert.zone_id,
        "created_at": _iso(alert.created_at),
        "simulated": alert.simulated,
        "can_start": data.coordinator.alerts.may_start(alert),
    }


def _open_alerts(data: MowSenseData) -> list[dict[str, Any]]:
    """Return the alerts that still need an answer, newest first."""
    now = dt_util.utcnow()
    today = dt_util.as_local(now).date()
    zones = {zone.id for zone in data.config.data.zones}
    found = []
    for alert in reversed(data.state.data.alerts):
        age = now - alert.created_at
        if age > START_LIMIT and dt_util.as_local(alert.created_at).date() != today:
            break  # in order of time
        if alert.used or alert.zone_id not in zones:
            continue
        zones.discard(alert.zone_id)  # only the latest of each zone
        snapshots = data.coordinator.checker.snapshots
        snapshot = snapshots.get(alert.snapshot_id) if alert.snapshot_id else None
        found.append(
            {
                **_describe_alert(data, alert),
                "snapshot": snapshot and _describe_snapshot(snapshot),
            }
        )
    return found


def _describe_snapshot(item: SnapshotMeta) -> dict[str, Any]:
    return {
        "id": item.id,
        "zone_id": item.zone_id,
        "at": _iso(item.taken_at),
        "clear": item.clear,
        "confidence": item.confidence,
        "objects": item.objects,
        "reasoning": item.reasoning,
        "model": item.model,
        "feedback": item.feedback and item.feedback.value,
    }


def _public_url(url: str | None) -> str | None:
    """Return a URL without the user name and password it may contain."""
    if not url:
        return url
    parts = urlsplit(url)
    return urlunsplit(parts._replace(netloc=parts.netloc.rpartition("@")[2]))


@_command("config/get", admin=False)
async def _config_get(
    _hass: HomeAssistant, connection: ActiveConnection, _msg: Any, data: MowSenseData
) -> dict[str, Any]:
    config = data.config.data.to_dict()
    config["zones"].sort(key=lambda zone: zone["order"])
    if not connection.user.is_admin:
        config["ollama"]["url"] = _public_url(config["ollama"]["url"])
    return {
        "config": config,
        "presets": {key.value: value._asdict() for key, value in PRESETS.items()},
        "growth_target_ratio": TARGET_RATIO,
        "growth_warning_ratio": TARGET_WARNING_RATIO,
    }


def _page(items: list[Any], msg: dict[str, Any]) -> tuple[list[Any], bool]:
    """Return items from new to old, after the one with the ID ``before``."""
    zone_id, before = msg.get("zone_id"), msg.get("before")
    if before is not None:
        index = next((i for i, item in enumerate(items) if item.id == before), 0)
        items = items[:index]
    found = [item for item in items if zone_id in (None, item.zone_id)]
    limit = msg["limit"]
    return found[: -limit - 1 : -1], len(found) > limit


@_command(
    "history/list",
    {vol.Required("kind"): vol.In(["log", "snapshots"]), **_PAGE},
    admin=False,
)
async def _history_list(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    if msg["kind"] == "log":
        items, more = _page(data.history.data.log, msg)
        return {"items": [item.to_dict() for item in items], "more": more}
    items, more = _page(data.coordinator.checker.snapshots.records(), msg)
    alerts = {a.snapshot_id: a for a in data.state.data.alerts if not a.used}
    return {
        "items": [
            {
                **_describe_snapshot(item),
                "alert": (
                    _describe_alert(data, alerts[item.id])
                    if item.id in alerts
                    else None
                ),
            }
            for item in items
        ],
        "more": more,
    }


@_command(
    "references/list",
    {
        vol.Required("zone_id"): _ID,
        # Width and height of a current frame, to find references of another shape.
        vol.Optional("frame_size"): vol.All(
            [vol.All(int, vol.Range(min=1, max=100_000))], vol.Length(min=2, max=2)
        ),
    },
    admin=False,
)
async def _references_list(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> list[dict[str, Any]]:
    settings.find(data.config.data.zones, msg["zone_id"])
    frame = msg.get("frame_size")
    return [
        {
            "id": item.id,
            "at": _iso(item.captured_at),
            "width": item.width,
            "height": item.height,
            "pinned": item.pinned,
            "mismatched": (
                not has_same_aspect((frame[0], frame[1]), (item.width, item.height))
                if frame
                else None
            ),
        }
        for item in data.coordinator.checker.references.records(msg["zone_id"])
    ]


@_command("dataset/list", _PAGE, admin=False)
async def _dataset_list(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    everything = data.coordinator.checker.dataset.records()
    items, more = _page(everything, msg)
    return {
        "items": [
            {
                "id": item.id,
                "zone_id": item.zone_id,
                "at": _iso(item.added_at),
                "category": item.category.value,
                "size_bytes": item.size_bytes,
            }
            for item in items
        ],
        "more": more,
        "total_bytes": sum(item.size_bytes for item in everything),
    }


# --- Settings ---------------------------------------------------------------------


async def _async_check_actions(hass: HomeAssistant, found: dict[str, Any]) -> None:
    """Refuse actions that Home Assistant could not run. Blank ones are fine here."""
    for path, action in found.items():
        if not isinstance(action, list) or not action:
            continue  # the record checks the type
        try:
            await async_validate_action(hass, action)
        except (vol.Invalid, HomeAssistantError, RecursionError) as err:
            raise ValidationError(path, f"is not a valid action: {err}") from err


def _mower_actions(mower: Any) -> dict[str, Any]:
    if not isinstance(mower, dict):
        return {}
    found = {
        f"mower.{name}": mower.get(name)
        for name in ("dock_action", "pause_action", "resume_action")
    }
    go_to = mower.get("go_to_actions")
    for i, item in enumerate(go_to if isinstance(go_to, list) else []):
        if isinstance(item, dict):
            found[f"mower.go_to_actions[{i}].action"] = item.get("action")
    return found


def _check_weather(hass: HomeAssistant, config: MowSenseConfig, changes: Any) -> None:
    """Refuse a newly chosen weather entity without an hourly forecast."""
    if not isinstance(changes, dict):
        return
    old = config.weather
    source = changes.get("source", old.source)
    entity_id = changes.get("entity_id", old.entity_id)
    if (source, entity_id) == (old.source, old.entity_id):
        return
    if (
        source == WeatherSource.HA_ENTITY
        and isinstance(entity_id, str)
        and (problem := find_entity_problem(hass, entity_id))
    ):
        raise ValidationError("weather.entity_id", _WEATHER_PROBLEMS[problem])


@_command("config/update", {vol.Required("changes"): dict})
async def _config_update(
    hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    changes = msg["changes"]
    mower = changes.get("mower")
    await _async_check_actions(hass, _mower_actions(mower))
    if isinstance(mower, dict) and isinstance(
        template := mower.get("current_zone_template"), str
    ):
        try:
            cv.template(template)
        except vol.Invalid as err:
            raise ValidationError("mower.current_zone_template", str(err)) from err
    _check_weather(hass, data.config.data, changes.get("weather"))
    await data.config.async_update(
        lambda config: settings.update_settings(config, changes)
    )


async def _async_edit(
    data: MowSenseData, change: Callable[[MowSenseConfig], str | None]
) -> dict[str, str | None]:
    """Change the settings and return the ID of the item that was saved."""
    saved: list[str | None] = []
    await data.config.async_update(lambda config: saved.append(change(config)))
    return {"id": saved[0]}


def _saves(msg: dict[str, Any]) -> tuple[str | None, dict[str, Any]]:
    """Return the ID of the item, None for a new one, and its changes."""
    return msg.get("item_id"), msg["changes"]


# Not ``id``, which is the number of the message itself.
_SAVE_FIELDS: Final = {vol.Optional("item_id"): _ID, vol.Required("changes"): dict}
_DELETE_FIELDS: Final = {vol.Required("item_id"): _ID}


@_command("zone/save", _SAVE_FIELDS)
async def _zone_save(
    hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    zone_id, changes = _saves(msg)
    await _async_check_actions(hass, {"start_action": changes.get("start_action")})
    now = dt_util.utcnow()
    return await _async_edit(
        data, lambda config: settings.save_zone(config, zone_id, changes, now)
    )


@_command("zone/delete", _DELETE_FIELDS)
async def _zone_delete(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await data.config.async_update(
        lambda config: settings.delete_zone(config, msg["item_id"])
    )


@_command("zone/reorder", {vol.Required("zone_ids"): [_ID]})
async def _zone_reorder(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await data.config.async_update(
        lambda config: settings.reorder_zones(config, msg["zone_ids"])
    )


@_command("passage/save", _SAVE_FIELDS)
async def _passage_save(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    return await _async_edit(
        data, lambda config: settings.save_passage(config, *_saves(msg))
    )


@_command("passage/delete", _DELETE_FIELDS)
async def _passage_delete(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await data.config.async_update(
        lambda config: settings.delete_passage(config, msg["item_id"])
    )


@_command("occupancy/save", _SAVE_FIELDS)
async def _occupancy_save(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    return await _async_edit(
        data, lambda config: settings.save_rule(config, *_saves(msg))
    )


@_command("occupancy/delete", _DELETE_FIELDS)
async def _occupancy_delete(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await data.config.async_update(
        lambda config: settings.delete_rule(config, msg["item_id"])
    )


@_command("ollama/models", {vol.Optional("url"): str})
async def _ollama_models(
    hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    """List the models of a server, which need not be saved yet."""
    url = msg.get("url") or data.config.data.ollama.url
    if url is None or not is_http_url(url):
        raise ValidationError("ollama.url", "must be an http(s) URL")
    try:
        models = await async_list_models(hass, url)
    except VisionError as err:
        return {"models": [], "error": err.code}
    return {
        "models": [{"name": item.name, "vision": item.vision} for item in models],
        "error": None,
    }


# --- Control ----------------------------------------------------------------------

_STARTS: Final = {
    "force_mow_bypass_weather": StartType.FORCE_BYPASS_WEATHER,
    "force_mow_bypass_all": StartType.FORCE_BYPASS_ALL,
    "just_mow": StartType.JUST_MOW,
}
_ZONE_ACTIONS: Final = (
    *_STARTS,
    "skip_today",
    "reset_growth",
    "record_full_mow",
    "log_product",
    "clear_product",
    "assign_manual_mow",
)


@_command(
    "zone/action",
    {
        vol.Required("zone_id"): _ID,
        vol.Required("action"): vol.In(_ZONE_ACTIONS),
        vol.Optional("days"): vol.All(
            _number, vol.Range(min=0, max=365, min_included=False)
        ),
        vol.Optional("run_id"): _ID,
    },
)
async def _zone_action(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any] | None:
    """Do what a button says. A start answers whether and why not."""
    coordinator, zone_id, action = data.coordinator, msg["zone_id"], msg["action"]
    if start_type := _STARTS.get(action):
        result = await coordinator.async_request_start(zone_id, start_type, "panel")
        return {
            "accepted": result.accepted,
            "blockers": [item.value for item in result.blockers],
            "warnings": [item.value for item in result.warnings],
        }
    match action:
        case "skip_today":
            await coordinator.async_skip_today(zone_id)
        case "reset_growth":
            await coordinator.async_reset_growth(zone_id)
        case "record_full_mow":
            await coordinator.async_record_full_mow(zone_id)
        case "log_product":
            if "days" in msg:
                await coordinator.async_log_product(zone_id, msg["days"])
            else:
                await coordinator.async_log_product(zone_id)
        case "clear_product":
            await coordinator.async_clear_product(zone_id)
        case "assign_manual_mow":
            if "run_id" not in msg:
                raise ValidationError("run_id", "is required")
            await coordinator.async_assign_manual_mow(msg["run_id"], zone_id)
    return None


@_command("evaluate")
async def _evaluate(
    _hass: HomeAssistant, _connection: Any, _msg: Any, data: MowSenseData
) -> None:
    """Evaluate every zone now, just like the evaluation every 5 minutes."""
    await data.coordinator.async_evaluate()


@_command("session/resume")
async def _session_resume(
    _hass: HomeAssistant, _connection: Any, _msg: Any, data: MowSenseData
) -> dict[str, Any]:
    reason = await data.coordinator.async_resume_session()
    return {"blocker": reason.value if reason else None}


@_command(
    "switch/set",
    {
        vol.Required("switch"): vol.Coerce(SwitchName),
        vol.Required("on"): bool,
        vol.Optional("zone_id"): _ID,
    },
)
async def _switch_set(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    try:
        await data.coordinator.async_set_switch(
            msg["switch"], msg["on"], msg.get("zone_id")
        )
    except ValidationError as err:
        raise _error("auto_mow_needs_start_action") from err


@_command(
    "alert/action",
    {vol.Required("alert_id"): _ID, vol.Required("action"): vol.Coerce(AlertAction)},
)
async def _alert_action(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    reply = await data.coordinator.alerts.async_use(
        msg["alert_id"], msg["action"], "panel"
    )
    return {"reply": reply.value}


@_command("passage/test", {vol.Required("passage_id"): _ID, vol.Required("open"): bool})
async def _passage_test(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    result = await data.coordinator.async_test_passage(
        msg["passage_id"], open_it=msg["open"]
    )
    return {"result": result.value}


# --- Vision -----------------------------------------------------------------------


def _data_url(image: bytes | None) -> str | None:
    return f"data:image/jpeg;base64,{b64encode(image).decode()}" if image else None


def _describe_run(run: CheckRun) -> dict[str, Any]:
    return {
        "state": "done",
        "status": run.status.value,
        "error": run.error,
        "confidence": run.result.confidence if run.result else None,
        "objects": list(run.result.objects) if run.result else [],
        "reasoning": run.result.reasoning if run.result else "",
        "model": run.result.model if run.result else None,
        "latency_ms": run.result.latency_ms if run.result else None,
        "image": _data_url(run.stitched),
    }


@callback
def _vision_test(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Run a test and report ``queued``, ``running`` and then ``done`` or ``error``.

    Closing the subscription, or the panel, cancels the test.
    """
    if (data := _find_data(hass)) is None:
        raise _error("not_loaded")
    coordinator = data.coordinator

    def send(event: dict[str, Any]) -> None:
        connection.send_event(msg["id"], event)

    async def run() -> None:
        try:
            result = await coordinator.async_test_vision(
                msg["zone_id"], lambda state: send({"state": state})
            )
        except HomeAssistantError as err:
            send({"state": "error", "error": err.translation_key, "text": str(err)})
        else:
            send(_describe_run(result))

    connection.send_result(msg["id"])
    task = coordinator.run_in_background(run(), "mowsense vision test")
    connection.subscriptions[msg["id"]] = task.cancel


_add("vision/test", {vol.Required("zone_id"): _ID}, _vision_test, admin=True)


@_command(
    "polygon/preview",
    {
        vol.Required("camera_entity_id"): cv.entity_domain("camera"),
        vol.Optional("polygon", default=list): vol.All(
            [vol.All([_number], vol.Length(min=2, max=2))],
            vol.Length(max=MAX_POLYGON_POINTS),
        ),
    },
)
async def _polygon_preview(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    """Return a new frame, masked if a polygon is given. Nothing is saved."""
    polygon = [(x, y) for x, y in msg["polygon"]]
    if polygon:
        validate_polygon(polygon)
    image, size = await data.coordinator.checker.async_preview(
        msg["camera_entity_id"], polygon
    )
    return {"image": _data_url(image), "width": size[0], "height": size[1]}


@_command("references/capture", {vol.Required("zone_id"): _ID})
async def _references_capture(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await data.coordinator.async_mark_clean_reference(msg["zone_id"])


@_command(
    "references/pin",
    {vol.Required("reference_id"): _ID, vol.Required("pinned"): bool},
)
async def _references_pin(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    references = data.coordinator.checker.references
    if not await references.async_pin(msg["reference_id"], msg["pinned"]):
        raise settings.UnknownItemError


@_command("references/delete", {vol.Required("reference_id"): _ID})
async def _references_delete(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await _async_delete(data.coordinator.checker.references, msg["reference_id"])


@_command("history/feedback", {vol.Required("snapshot_id"): _ID})
async def _history_feedback(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> dict[str, Any]:
    """Confirm the result of a check: "Correct, clear" or "Correct, obstacle"."""
    category = await data.coordinator.checker.async_confirm(msg["snapshot_id"])
    return {"category": category.value}


@_command("dataset/delete", {vol.Required("item_id"): _ID})
async def _dataset_delete(
    _hass: HomeAssistant, _connection: Any, msg: dict[str, Any], data: MowSenseData
) -> None:
    await _async_delete(data.coordinator.checker.dataset, msg["item_id"])


async def _async_delete(store: Any, item_id: str) -> None:
    if store.get(item_id) is None:
        raise settings.UnknownItemError
    await store.async_delete({item_id})
