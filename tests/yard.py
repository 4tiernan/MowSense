"""A pretended yard: a mower, a gate, a sensor and people who interfere."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.mowsense.const import SwitchName
from custom_components.mowsense.coordinator import MowSenseCoordinator, StartResult
from custom_components.mowsense.models import (
    ActiveSession,
    LogKind,
    MowSenseConfig,
    OccupancyAction,
    StartType,
    ZoneState,
)
from custom_components.mowsense.notify import MowSenseEvent
from custom_components.mowsense.store import ConfigStore, HistoryStore, StateStore
from custom_components.mowsense.vision import VisionOutcome, VisionStatus

NOON = datetime(2026, 6, 3, 2, tzinfo=UTC)  # a Wednesday, 12:00 in Sydney
MOWER, GATE, PEOPLE = "lawn_mower.robot", "cover.gate", "binary_sensor.yard"
BATTERY, CONTACT, PASSED = "sensor.battery", "binary_sensor.gate", "binary_sensor.beam"
WEATHER = {
    "temperature": 20,
    "temperature_unit": "°C",
    "humidity": 50,
    "wind_speed": 2,
    "wind_speed_unit": "m/s",
    "cloud_coverage": 0,
    "precipitation_unit": "mm",
}
# Service -> name in ``calls``
SERVICES = {
    ("lawn_mower", "dock"): "dock",
    ("lawn_mower", "pause"): "pause",
    ("lawn_mower", "start_mowing"): "resume",
    ("cover", "open_cover"): "open",
    ("cover", "close_cover"): "close",
    ("script", "mow"): "mow",
    ("script", "go"): "go",
}


class RecordingSink:
    """Keeps events instead of sending them."""

    def __init__(self) -> None:
        self.events: list[MowSenseEvent] = []

    async def async_emit(self, event: MowSenseEvent) -> None:
        self.events.append(event)


class FakeVision:
    """Returns a chosen outcome."""

    def __init__(self) -> None:
        self.status = VisionStatus.CLEAR
        self.checks: list[tuple[str, StartType]] = []
        self.during: Callable[[], Awaitable[None]] | None = None

    async def async_check(self, zone_id: str, start_type: StartType) -> VisionOutcome:
        self.checks.append((zone_id, start_type))
        if self.during:
            await self.during()
        return VisionOutcome(status=self.status)


class Yard:
    """Drives a coordinator and records every call it makes."""

    def __init__(self, hass: HomeAssistant, freezer: Any, config: MowSenseConfig):
        self.hass, self.freezer = hass, freezer
        self.initial = config
        self.calls: list[str] = []
        self.data: list[ServiceCall] = []
        self.sink, self.vision = RecordingSink(), FakeVision()
        self.condition = "sunny"
        self.gate_works = True  # the gate does what it is told, at once
        # Called while a service call is in progress, by its name in ``calls``.
        self.during: dict[str, Callable[[], Awaitable[None] | None]] = {}

    async def async_setup(self) -> None:
        hass = self.hass
        await hass.config.async_set_time_zone("Australia/Sydney")
        hass.config.latitude, hass.config.longitude = -34.0, 151.0
        self.freezer.move_to(NOON)
        for domain, service in SERVICES:
            hass.services.async_register(domain, service, self._handle)
        hass.services.async_register(
            "weather",
            "get_forecasts",
            self._forecast,
            supports_response=SupportsResponse.ONLY,
        )
        config = self.initial
        config.switches.dry_run = False
        zone = config.zones[0]
        zone.created_at = NOON - timedelta(days=1)
        rule = config.occupancy_rules[0]
        rule.action, rule.go_to_action_id = OccupancyAction.PAUSE, None
        self.config = ConfigStore(hass)
        await self.config.async_create(config)
        self.state, self.history = StateStore(hass), HistoryStore(hass)
        await self.state.async_load()
        await self.history.async_load()
        self.state.data.zones["front"] = ZoneState(predicted_growth_mm=20)
        hass.states.async_set(MOWER, "docked")
        hass.states.async_set(GATE, "closed")
        hass.states.async_set(PEOPLE, "off")
        self.set_weather()
        self.freezer.tick(600)  # the mower has been docked for a while
        self._create()
        await self.settle()

    def _create(self) -> None:
        self.coordinator = MowSenseCoordinator(
            self.hass,
            self.config,
            self.state,
            self.history,
            vision=self.vision,
            sink=self.sink,
        )
        self.coordinator.async_start()

    async def async_close(self) -> None:
        await self.coordinator.async_stop()
        await self.state.async_save()
        await self.history.async_save()

    async def restart(
        self,
        mower: str | None = None,
        gate: str | None = None,
        *,
        minutes: float = 1,
    ) -> None:
        """Restart Home Assistant. The devices may have changed meanwhile.

        Only what was saved at once survives.
        """
        await self.coordinator.async_stop()
        mower = mower or self.hass.states.get(MOWER).state
        gate = gate or self.hass.states.get(GATE).state
        self.hass.states.async_remove(MOWER)
        self.hass.states.async_remove(GATE)
        self.config, self.state = ConfigStore(self.hass), StateStore(self.hass)
        await self.config.async_load()
        await self.state.async_load()
        self.freezer.tick(minutes * 60)
        self._create()
        before = list(self.calls)
        await self.settle()
        await self.advance(1)
        assert self.calls == before  # nothing is sent while the mower is unknown
        self.hass.states.async_set(GATE, gate)
        self.hass.states.async_set(MOWER, mower)
        await self.settle()

    async def _handle(self, call: ServiceCall) -> None:
        name = SERVICES[call.domain, call.service]
        self.calls.append(name)
        self.data.append(call)
        if (action := self.during.get(name)) and (waiting := action()):
            await waiting
        if self.gate_works and name in ("open", "close"):
            self.gate("open" if name == "open" else "closed")

    async def _forecast(self, _call: ServiceCall) -> dict[str, Any]:
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        hours = [
            {"datetime": (start + timedelta(hours=i)).isoformat(), "precipitation": 0}
            for i in range(6)
        ]
        return {"weather.home": {"forecast": hours}}

    # --- What happens in the yard ---

    def set_weather(self, condition: str | None = None) -> None:
        self.condition = condition or self.condition
        self.hass.states.async_set(
            "weather.home", self.condition, WEATHER, force_update=True
        )

    def gate(self, state: str) -> None:
        self.hass.states.async_set(GATE, state)

    async def mower(self, *states: str) -> None:
        """Let the mower report some states."""
        for state in states:
            self.hass.states.async_set(MOWER, state)
            await self.settle()

    async def people(self, state: str) -> None:
        self.hass.states.async_set(PEOPLE, state)
        await self.settle()

    async def settle(self) -> None:
        await self.hass.async_block_till_done(wait_background_tasks=True)

    async def nap(self, seconds: float = 0) -> None:
        """Let time pass without waiting for calls that are still in progress."""
        self.freezer.tick(seconds)
        async_fire_time_changed(self.hass)
        for _ in range(50):
            await asyncio.sleep(0)

    async def advance(self, seconds: float = 0, *, minutes: float = 0) -> None:
        """Let time pass, in steps of at most a minute."""
        left = seconds + minutes * 60
        while left > 0:
            step = min(60, left)
            left -= step
            self.freezer.tick(step)
            async_fire_time_changed(self.hass)
            # A new report also delays an evaluation that is about to begin.
            state = self.hass.states.get("weather.home")
            age = datetime.now(UTC) - state.last_reported
            if state.state != self.condition or age > timedelta(minutes=10):
                self.set_weather()
            await self.settle()

    # --- MowSense ---

    async def change(self, mutator: Callable[[MowSenseConfig], None]) -> None:
        await self.config.async_update(mutator)
        await self.settle()

    async def switch(self, name: str, on: bool) -> None:
        zone_id = "front" if name == "auto_mow" else None
        await self.coordinator.async_set_switch(SwitchName(name), on, zone_id)
        await self.settle()

    async def start(
        self, start_type: StartType = StartType.FORCE_BYPASS_ALL
    ) -> StartResult:
        result = await self.coordinator.async_request_start("front", start_type, "test")
        await self.settle()
        return result

    async def mow(self, start_type: StartType = StartType.FORCE_BYPASS_ALL) -> None:
        """Start a mow and let the mower leave. Forget the calls so far."""
        if start_type is StartType.SCHEDULED:
            await self.switch("auto_mow", True)
            await self.advance(2)
        else:
            assert (await self.start(start_type)).accepted
        assert self.phase == "starting"
        await self.mower("mowing")
        assert self.phase == "mowing"
        self.calls.clear()

    @property
    def session(self) -> ActiveSession | None:
        return self.state.data.session

    @property
    def phase(self) -> str | None:
        return self.session.phase.value if self.session else None

    @property
    def zone(self) -> ZoneState:
        return self.state.data.zones["front"]

    @property
    def gate_state(self) -> str:
        return self.hass.states.get(GATE).state

    def take(self) -> list[str]:
        """Return the calls since the last time."""
        calls, self.calls[:] = list(self.calls), []
        return calls

    def urgent(self) -> list[str]:
        return [event.code for event in self.sink.events if event.urgent]

    def log(self, kind: LogKind) -> list[str]:
        return [item.code for item in self.history.data.log if item.kind is kind]
