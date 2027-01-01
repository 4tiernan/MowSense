"""Where notifications go and what they say, delays and sensor problems."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component

from custom_components.mowsense.const import BlockerReason
from custom_components.mowsense.decision_log import DecisionLog
from custom_components.mowsense.models import MowSenseConfig, NotificationRoute
from custom_components.mowsense.notify import (
    _TEXTS,
    EventType,
    MowSenseEvent,
    Notifier,
)

from .yard import BATTERY, PEOPLE, Yard

PHONE = "notify.mobile_app_phone"


def _notifications(hass: HomeAssistant) -> dict[str, Any]:
    return persistent_notification._async_get_or_create_notifications(hass)


class Phone:
    """Receives what is sent to a mobile app service."""

    def __init__(self, yard: Yard) -> None:
        self.yard = yard
        self.received: list[dict[str, Any]] = []
        self.gate: asyncio.Event | None = None
        yard.hass.services.async_register("notify", "mobile_app_phone", self._receive)
        log = DecisionLog(yard.config, yard.history)
        self.notifier = Notifier(yard.hass, yard.config, log)

    async def _receive(self, call: ServiceCall) -> None:
        if self.gate:
            await self.gate.wait()
        self.received.append(dict(call.data))

    async def route(self, kind: str, **values: Any) -> None:
        def change(config: MowSenseConfig) -> None:
            route = NotificationRoute(**values)
            setattr(config.notifications, kind, route)

        await self.yard.change(change)

    async def emit(self, kind: EventType, code: str, **values: Any) -> dict[str, Any]:
        event = MowSenseEvent(type=kind, code=code, zone_id="front", **values)
        await self.notifier.async_emit(event)
        await self.yard.settle()
        return self.received[-1] if self.received else {}


@pytest.fixture
async def phone(yard: Yard) -> Phone:
    assert await async_setup_component(yard.hass, "http", {})
    phone = Phone(yard)
    await phone.route("vision_problem", mobile_services=[PHONE])
    return phone


OBSTACLE = {
    "objects": ["garden hose"],
    "confidence": 0.91,
    "alert_id": "a1",
    "snapshot_id": "s1",
    "buttons": True,
    "passed": False,
    "planned": "2026-06-03T00:00:00+00:00",
}


async def test_obstacle_alert(phone: Phone) -> None:
    """The example of section 13."""
    sent = await phone.emit(EventType.VISION_PROBLEM, "vision_obstacle", data=OBSTACLE)
    assert sent["title"] == "Front lawn: mow blocked"
    assert sent["message"] == (
        "Possible obstacle: garden hose (91%). Planned for 10:00."
    )
    data = sent["data"]
    assert data["image"].startswith("/api/mowsense/snapshot/s1?authSig=")
    assert data["actions"] == [
        {"action": "MOWSENSE_MOW_a1", "title": "Mow Anyway"},
        {"action": "MOWSENSE_SKIP_a1", "title": "Skip Today"},
        {"action": "MOWSENSE_CLEAN_a1", "title": "Mark as Clean"},
    ]
    assert "push" not in data
    written = str([item.to_dict() for item in phone.yard.history.data.log])
    assert "authSig" not in written
    assert _notifications(phone.yard.hass) == {}

    reply = await phone.emit(
        EventType.VISION_PROBLEM, "alert_skipped", data={"alert_id": "a1"}
    )
    assert reply["data"]["tag"] == data["tag"]  # takes the place of the alert
    assert "actions" not in reply["data"]


async def test_uncertain_and_failed_checks(phone: Phone) -> None:
    unsure = {**OBSTACLE, "objects": [], "confidence": 0.5, "planned": None}
    sent = await phone.emit(EventType.VISION_PROBLEM, "vision_obstacle", data=unsure)
    assert sent["message"] == "The lawn may not be clear (50%)."
    failed = {"error": "timeout", "alert_id": "a2", "buttons": True, "passed": False}
    sent = await phone.emit(EventType.VISION_PROBLEM, "vision_failed", data=failed)
    assert sent["message"].startswith("The obstacle check failed. The check took")
    titles = [item["title"] for item in sent["data"]["actions"]]
    assert titles == ["Mow Anyway", "Skip Today"]  # there is no picture to save
    assert "image" not in sent["data"]
    passed = {"error": "low_light", "passed": True}
    sent = await phone.emit(EventType.VISION_PROBLEM, "vision_low_light", data=passed)
    assert "mow anyway" in sent["message"]
    assert "actions" not in sent["data"]


async def test_simulated_label(phone: Phone) -> None:
    sent = await phone.emit(
        EventType.VISION_PROBLEM, "vision_obstacle", data=OBSTACLE, simulated=True
    )
    assert sent["title"].startswith("Simulated: ")


async def test_routes(phone: Phone) -> None:
    hass = phone.yard.hass
    await phone.emit(EventType.MOWER_PASSAGE_PROBLEM, "mower_error", urgent=True)
    assert phone.received == []  # new installs use persistent notifications
    (shown,) = _notifications(hass).values()
    assert shown["title"] == "Front lawn: mower error"
    assert "(/mowsense)" in shown["message"]
    await phone.emit(EventType.STARTED_FINISHED, "started")  # off by default
    assert len(_notifications(hass)) == 1

    await phone.route("mower_passage_problem", persistent=True, mobile_services=[PHONE])
    sent = await phone.emit(
        EventType.MOWER_PASSAGE_PROBLEM,
        "passage_not_closed",
        urgent=True,
        data={"passage_id": "gate"},
    )
    assert sent["message"] == "Side gate is not confirmed closed."
    assert sent["data"]["push"] == {"interruption-level": "time-sensitive"}
    assert sent["data"]["priority"] == "high"


async def test_every_text_can_be_filled_in(phone: Phone) -> None:
    for kind in EventType:
        if kind is not EventType.RESUME_PROMPT:
            await phone.route(kind.value, mobile_services=[PHONE])
    for code in [*_TEXTS, "something_new"]:
        await phone.emit(EventType.DELAYED_SKIPPED, code, data={"reason": "raining"})
    assert len(phone.received) == len(_TEXTS) + 1
    assert all("{" not in item["message"] for item in phone.received)
    sent = await phone.emit(
        EventType.STARTED_FINISHED,
        "finished",
        data={"full": False, "minutes": 12.4, "reason": "raining"},
    )
    assert sent["message"].startswith("Partial mow, 12 min. Ended early:")
    count = len(phone.received)
    await phone.emit(
        EventType.DELAYED_SKIPPED, "start_aborted", data={"reason": "obstacle_check"}
    )
    assert len(phone.received) == count  # the check was reported already


async def test_prompts(phone: Phone) -> None:
    await phone.route("which_zone", mobile_services=[PHONE])
    await phone.route("mower_passage_problem", mobile_services=[PHONE])
    sent = await phone.emit(
        EventType.WHICH_ZONE, "which_zone", session_id="run", data={"minutes": 42}
    )
    assert sent["data"]["actions"] == [
        {"action": "MOWSENSE_ZONE_run_front", "title": "Front lawn"}
    ]
    sent = await phone.emit(
        EventType.RESUME_PROMPT, "area_clear", session_id="s", data={"prompt": "s_1"}
    )
    assert sent["data"]["actions"] == [
        {"action": "MOWSENSE_RESUME_s_1", "title": "Resume"}
    ]


async def test_slow_and_missing_phones(
    phone: Phone, caplog: pytest.LogCaptureFixture
) -> None:
    """The mow does not wait for a phone, and a broken one does not stop another."""
    await phone.route("vision_problem", mobile_services=["notify.gone", PHONE])
    phone.gate = asyncio.Event()
    event = MowSenseEvent(type=EventType.VISION_PROBLEM, code="vision_failed")
    await phone.notifier.async_emit(event)
    assert phone.received == []
    phone.gate.set()
    await phone.yard.settle()
    assert len(phone.received) == 1
    assert "notify.gone" in caplog.text


# --- Delays and sensor problems ---


def _events(yard: Yard, kind: EventType) -> list[tuple[str, dict[str, Any]]]:
    return [(e.code, e.data) for e in yard.sink.events if e.type is kind]


async def test_delayed_then_skipped(yard: Yard) -> None:
    yard.set_weather("rainy")
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=30)
    ((code, data),) = _events(yard, EventType.DELAYED_SKIPPED)
    assert code == "delayed"
    assert data["reason"] in (BlockerReason.WET_LAWN, BlockerReason.RAINING)
    await yard.advance(minutes=160)  # after 15:00
    codes = [code for code, _ in _events(yard, EventType.DELAYED_SKIPPED)]
    assert codes == ["delayed", "skipped"]
    await yard.advance(minutes=60)
    assert len(_events(yard, EventType.DELAYED_SKIPPED)) == 2


async def test_delay_that_ends_is_not_skipped(yard: Yard) -> None:
    await yard.people("on")
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=10)
    await yard.people("off")
    await yard.advance(2)
    assert yard.calls[:2] == ["open", "mow"]
    await yard.mower("mowing")
    await yard.advance(minutes=60)
    await yard.mower("returning", "docked")
    await yard.advance(minutes=150)
    codes = [code for code, _ in _events(yard, EventType.DELAYED_SKIPPED)]
    assert codes == ["delayed"]


async def test_zone_that_is_not_due_is_not_delayed(yard: Yard) -> None:
    yard.zone.predicted_growth_mm = 1
    await yard.people("unavailable")
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=60)
    assert _events(yard, EventType.DELAYED_SKIPPED) == []
    assert _events(yard, EventType.SENSOR_PROBLEM) == []


async def test_sensor_problem(yard: Yard) -> None:
    await yard.people("unavailable")
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=28)
    assert _events(yard, EventType.SENSOR_PROBLEM) == []
    await yard.advance(minutes=8)
    alert = ("sensor_problem", {"sensor": PEOPLE})
    assert _events(yard, EventType.SENSOR_PROBLEM) == [alert]
    await yard.restart()
    await yard.advance(minutes=60)
    assert _events(yard, EventType.SENSOR_PROBLEM) == [alert]  # once a day
    assert yard.state.data.validated() == yard.state.data

    yard.freezer.tick(timedelta(hours=22))  # the next day, at about noon
    await yard.advance(minutes=45)
    assert _events(yard, EventType.SENSOR_PROBLEM) == [alert, alert]


async def test_sensor_that_comes_back_starts_over(yard: Yard) -> None:
    await yard.switch("auto_mow", True)

    def change(config: MowSenseConfig) -> None:
        config.mowers[0].battery_entity_id = BATTERY

    await yard.people("unavailable")
    await yard.change(change)
    await yard.advance(minutes=25)
    await yard.people("on")  # now people are the reason
    await yard.advance(minutes=5)
    await yard.people("unavailable")
    await yard.advance(minutes=25)
    assert _events(yard, EventType.SENSOR_PROBLEM) == []
    await yard.advance(minutes=10)
    sensors = {data["sensor"] for _, data in _events(yard, EventType.SENSOR_PROBLEM)}
    assert sensors == {PEOPLE, BATTERY}


async def test_stale_weather(yard: Yard) -> None:
    """A lawn that was last known to be wet does not hide the real problem."""
    yard.hass.states.async_set("weather.home", "unavailable")
    yard.condition = "unavailable"
    yard.zone.surface_water_mm = 1.0
    await yard.switch("auto_mow", True)
    await yard.advance(minutes=45)
    sensors = {data["sensor"] for _, data in _events(yard, EventType.SENSOR_PROBLEM)}
    assert "weather" in sensors
