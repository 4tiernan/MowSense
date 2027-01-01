"""Evaluation: timing, models, checks and snapshots."""

import asyncio
from collections.abc import Callable, Generator
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.mowsense.coordinator import (
    ChangeDebouncer,
    MowSenseCoordinator,
    ZoneSnapshot,
)
from custom_components.mowsense.models import (
    MowSenseConfig,
    WeatherHour,
    ZoneState,
)
from custom_components.mowsense.store import ConfigStore, HistoryStore, StateStore

HOUR = timedelta(hours=1)
NOON = datetime(2026, 6, 3, 2, tzinfo=UTC)  # a Wednesday, 12:00 in Sydney
WEATHER = {
    "temperature": 20,
    "temperature_unit": "°C",
    "humidity": 50,
    "wind_speed": 2,
    "wind_speed_unit": "m/s",
    "cloud_coverage": 0,
    "precipitation_unit": "mm",
}


class FakeLoop:
    """An event loop with a clock that only moves when told to."""

    def __init__(self) -> None:
        self.now = 100.0
        self.timers: list[dict[str, Any]] = []

    def time(self) -> float:
        return self.now

    def call_later(self, delay: float, action: Callable[[], None]) -> Any:
        timer = {"at": self.now + delay, "action": action}
        self.timers.append(timer)

        def cancel() -> None:
            if timer in self.timers:
                self.timers.remove(timer)

        return SimpleNamespace(cancel=cancel)

    def advance(self, seconds: float) -> None:
        self.now += seconds
        for timer in [item for item in self.timers if item["at"] <= self.now + 1e-9]:
            self.timers.remove(timer)
            timer["action"]()


def test_debounce_waits_for_quiet() -> None:
    loop, runs = FakeLoop(), []
    debouncer = ChangeDebouncer(loop, lambda: runs.append(loop.now))  # type: ignore[arg-type]
    debouncer.trigger()
    loop.advance(1)
    debouncer.trigger()
    loop.advance(1.4)
    assert runs == []
    loop.advance(0.1)
    assert runs == [pytest.approx(102.5)]
    loop.advance(10)
    assert len(runs) == 1


def test_debounce_has_a_maximum_wait() -> None:
    """A sensor that changes every 0.5 s cannot postpone evaluation beyond 5 s."""
    loop, runs = FakeLoop(), []
    debouncer = ChangeDebouncer(loop, lambda: runs.append(loop.now))  # type: ignore[arg-type]
    for _ in range(25):  # 12 s
        debouncer.trigger()
        loop.advance(0.5)
    assert runs == [pytest.approx(105), pytest.approx(110)]
    debouncer.trigger()
    debouncer.cancel()
    loop.advance(10)
    assert len(runs) == 2


@pytest.fixture
async def world(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    freezer: Any,
    config: MowSenseConfig,
) -> Any:
    """Return a coordinator for a zone that is ready to mow, at noon."""
    await hass.config.async_set_time_zone("Australia/Sydney")
    hass.config.latitude, hass.config.longitude = -34.0, 151.0
    freezer.move_to(NOON)

    class World:
        rain: float | None = 0.0
        condition = "sunny"
        weather = WEATHER
        evaluations = 0

        def set_weather(self, state: str | None = None, **changes: Any) -> None:
            self.condition = state or self.condition
            self.weather = {**self.weather, **changes}
            # Reported again even if nothing changed, which keeps it fresh.
            hass.states.async_set(
                "weather.home", self.condition, self.weather, force_update=True
            )

        async def at(self, now: datetime) -> ZoneSnapshot:
            """Move the clock, with fresh weather, and evaluate."""
            freezer.move_to(now)
            self.set_weather()
            return await self.evaluate()

        async def run(self, end: datetime) -> ZoneSnapshot:
            """Evaluate every 5 minutes until ``end``."""
            now = datetime.now(UTC)
            while now < end:
                now = min(end, now + timedelta(minutes=5))
                snapshot = await self.at(now)
            return snapshot

        async def evaluate(self) -> ZoneSnapshot:
            await self.coordinator.async_evaluate()
            return self.coordinator.snapshots["front"]

        def zone(self) -> ZoneState:
            return self.state.data.zones["front"]

    result = World()

    async def get_forecasts(call: ServiceCall) -> dict[str, Any]:
        result.evaluations += 1
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        hours = [
            {"datetime": (start + i * HOUR).isoformat(), "precipitation": result.rain}
            for i in range(6)
        ]
        return {"weather.home": {"forecast": hours}}

    hass.services.async_register(
        "weather",
        "get_forecasts",
        get_forecasts,
        supports_response=SupportsResponse.ONLY,
    )
    config.switches.dry_run = False
    zone = config.zones[0]
    zone.auto_mow = True
    zone.created_at = NOON - timedelta(days=1)
    result.config = ConfigStore(hass)
    await result.config.async_create(config)
    result.state = StateStore(hass)
    await result.state.async_load()
    result.history = HistoryStore(hass)
    await result.history.async_load()
    result.state.data.zones["front"] = ZoneState(predicted_growth_mm=19.5)
    hass.states.async_set("lawn_mower.robot", "docked")
    hass.states.async_set("binary_sensor.yard", "off")
    result.set_weather()
    result.coordinator = MowSenseCoordinator(
        hass, result.config, result.state, result.history
    )
    yield result
    await result.coordinator.async_stop()
    await result.state.async_save()


def _reasons(snapshot: ZoneSnapshot) -> list[str]:
    return [item.reason.value for item in snapshot.scheduled.blockers]


async def test_ready_zone(world: Any) -> None:
    snapshot = await world.evaluate()
    assert _reasons(snapshot) == []
    assert snapshot.scheduled.ready
    assert not snapshot.scheduled.dry_run
    assert snapshot.next_in_line
    assert not snapshot.vision_check_due  # the zone has no camera
    assert snapshot.planned_start == snapshot.next_mow == NOON
    assert snapshot.growth_target_mm == pytest.approx(19.5)
    assert snapshot.wetness_score == 0


@pytest.mark.parametrize(
    ("entity_id", "state", "reason"),
    [
        ("binary_sensor.yard", "on", "occupied"),
        ("binary_sensor.yard", "unavailable", "occupancy_sensor_unavailable"),
        ("lawn_mower.robot", "mowing", "mower_not_docked"),
        ("lawn_mower.robot", "unavailable", "mower_unavailable"),
        ("weather.home", "unavailable", "weather_stale"),
    ],
)
async def test_entity_blockers(
    hass: HomeAssistant, world: Any, entity_id: str, state: str, reason: str
) -> None:
    hass.states.async_set(entity_id, state)
    snapshot = await world.evaluate()
    assert _reasons(snapshot) == [reason]
    assert not snapshot.next_in_line


@pytest.mark.parametrize(
    ("battery", "expected"),
    [("79", ["battery_low"]), ("80", []), ("unknown", ["battery_sensor_unavailable"])],
)
async def test_battery(
    hass: HomeAssistant, world: Any, battery: str, expected: list[str]
) -> None:
    def change(draft: MowSenseConfig) -> None:
        draft.mowers[0].battery_entity_id = "sensor.battery"

    await world.config.async_update(change)
    hass.states.async_set("sensor.battery", battery)
    assert _reasons(await world.evaluate()) == expected


async def test_day_flags_end_at_local_midnight(world: Any) -> None:
    zone = world.zone()
    today = date(2026, 6, 3)
    zone.skipped_on = zone.obstacle_blocked_on = today
    zone.vision_failed_on = zone.partial_mow_on = today
    world.state.data.stopped_by_person_on = today
    snapshot = await world.evaluate()
    assert _reasons(snapshot) == [
        "skipped_today",
        "stopped_by_person",
        "obstacle_blocked_today",
        "vision_failed_today",
        "partial_mow_today",
    ]
    assert snapshot.next_mow == NOON + timedelta(hours=22)  # 10:00 tomorrow
    assert _reasons(await world.at(NOON + timedelta(days=1))) == []


async def test_switches_and_setup(world: Any) -> None:
    def change(draft: MowSenseConfig) -> None:
        draft.switches.master_enable = False
        draft.switches.vacation_pause = True
        draft.switches.dry_run = True
        draft.zones[0].auto_mow = False
        draft.zones[0].start_action = []

    await world.config.async_update(change)
    snapshot = await world.evaluate()
    assert _reasons(snapshot) == [
        "master_disabled",
        "vacation_paused",
        "auto_mow_off",
        "start_action_missing",
    ]
    assert snapshot.scheduled.dry_run


async def test_rain_blocks(hass: HomeAssistant, world: Any) -> None:
    world.set_weather("rainy")
    world.rain = 0.5
    assert _reasons(await world.evaluate()) == ["raining", "rain_forecast"]


async def test_rain_sensor_soaks_the_lawn(hass: HomeAssistant, world: Any) -> None:
    def change(draft: MowSenseConfig) -> None:
        draft.weather.overrides.rain_state = "binary_sensor.rain"

    await world.config.async_update(change)
    hass.states.async_set("binary_sensor.rain", "on")
    snapshot = await world.evaluate()
    assert snapshot.wetness_score == 100
    assert world.zone().surface_water_mm == 1.2
    assert _reasons(snapshot) == ["wet_lawn", "raining"]

    hass.states.async_set("binary_sensor.rain", "unavailable")
    snapshot = await world.evaluate()
    assert snapshot.weather_fallbacks == {"rain_state": "binary_sensor.rain"}
    assert _reasons(snapshot) == ["wet_lawn"]


async def test_frost_blocks_for_three_hours(world: Any) -> None:
    world.set_weather(temperature=2)
    assert _reasons(await world.evaluate()) == ["frost"]
    world.set_weather(temperature=8)
    assert "frost" in _reasons(await world.at(NOON + HOUR))
    assert "frost" in _reasons(await world.at(NOON + 3 * HOUR))
    late = await world.at(NOON + 3 * HOUR + timedelta(seconds=1))
    assert "frost" not in _reasons(late)


# --- The vision check and the next zone ---


def _add_camera(draft: MowSenseConfig) -> None:
    draft.zones[0].camera_entity_id = "camera.front"


async def test_vision_check_timing(world: Any) -> None:
    await world.config.async_update(_add_camera)
    ten = NOON + timedelta(hours=22)
    snapshot = await world.at(ten - timedelta(minutes=16))
    assert not snapshot.vision_check_due
    assert snapshot.planned_start == ten

    snapshot = await world.at(ten - timedelta(minutes=15))
    assert snapshot.next_in_line
    assert snapshot.vision_check_due
    # As of now the window has not opened yet, so the zone itself is not ready.
    assert _reasons(snapshot) == ["outside_window", "vision_pending"]

    world.coordinator._vision_passed_at["front"] = ten - timedelta(minutes=14)
    snapshot = await world.at(ten)
    assert snapshot.next_in_line
    assert not snapshot.vision_check_due
    assert _reasons(snapshot) == []

    snapshot = await world.at(ten + timedelta(minutes=17))  # older than 30 minutes
    assert snapshot.vision_check_due
    assert _reasons(snapshot) == ["vision_pending"]


async def test_no_vision_check_while_another_check_fails(
    hass: HomeAssistant, world: Any
) -> None:
    await world.config.async_update(_add_camera)
    assert (await world.evaluate()).vision_check_due
    hass.states.async_set("binary_sensor.yard", "on")
    assert not (await world.evaluate()).vision_check_due


async def test_blocked_zone_is_passed_over(world: Any) -> None:
    def add_zone(draft: MowSenseConfig) -> None:
        back = draft.validated().zones[0]
        back.id, back.name, back.order = "back", "Back lawn", 1
        draft.zones.append(back)

    await world.config.async_update(add_zone)
    world.state.data.zones["back"] = ZoneState(predicted_growth_mm=39)

    async def chosen() -> list[str]:
        await world.evaluate()
        zones = world.coordinator.snapshots.values()
        return [item.zone_id for item in zones if item.next_in_line]

    assert await chosen() == ["back"]
    world.state.data.zones["back"].skipped_on = date(2026, 6, 3)
    assert await chosen() == ["front"]
    world.state.data.zones["front"].predicted_growth_mm = 1
    assert await chosen() == []


# --- Growth and wetness over time ---


async def test_wetness_dries_with_time(world: Any) -> None:
    world.zone().surface_water_mm = 1.0
    await world.evaluate()
    # Without sun the lawn dries at 0.15 * VPD * (1 + 0.3 * wind) mm/h.
    # 20 °C and 50 %: VPD = 1.169141 kPa, so 0.280594 mm/h.
    with patch.object(MowSenseCoordinator, "_sun_elevation", return_value=0):
        await world.run(NOON + HOUR)
    assert world.zone().surface_water_mm == pytest.approx(0.719406, abs=1e-5)


async def test_growth_is_added_hourly(world: Any) -> None:
    world.zone().predicted_growth_mm = 0
    with patch.object(MowSenseCoordinator, "_sun_elevation", return_value=-30):
        await world.evaluate()
        await world.run(NOON + timedelta(minutes=55))
        assert world.zone().predicted_growth_mm == 0
        await world.run(NOON + 3 * HOUR)
    # 20 °C, soil at 12.5 mm and no light: 4.5 / 24 * 0.1 mm/h for 3 h.
    assert world.zone().predicted_growth_mm == pytest.approx(0.05625)
    assert world.zone().updated_at == NOON + 3 * HOUR
    assert len(world.state.data.weather_hours) == 3


async def test_gap_is_filled_from_the_average(world: Any) -> None:
    """After 10 h without Home Assistant, growth continues as in the last hours."""
    world.zone().predicted_growth_mm = 0
    with patch.object(MowSenseCoordinator, "_sun_elevation", return_value=-30):
        await world.evaluate()
        await world.run(NOON + 2 * HOUR)
        world.set_weather(temperature=40)  # no growth; must not apply to the gap
        await world.at(NOON + 12 * HOUR)
    assert world.zone().predicted_growth_mm == pytest.approx(12 * 0.01875)
    assert world.zone().updated_at == NOON + 12 * HOUR


async def test_gap_is_filled_from_history(world: Any) -> None:
    world.zone().predicted_growth_mm = 0
    world.zone().surface_water_mm = 0

    async def history(start: datetime, end: datetime) -> list[WeatherHour]:
        assert (start, end) == (NOON + HOUR, NOON + 5 * HOUR)
        return [
            WeatherHour(
                start=NOON + i * HOUR,
                covered_s=3600,
                temperature_c=1 if i == 3 else 20,
                humidity=100,
                wind_ms=0,
                cloud=1,
                solar_w=0,
                rain_mm=0.2 if i == 4 else 0,
            )
            for i in range(1, 5)
        ]

    with patch.object(MowSenseCoordinator, "_sun_elevation", return_value=-30):
        await world.evaluate()
        await world.run(NOON + HOUR)
        provider = world.coordinator._provider
        with patch.object(provider, "async_get_history", history):
            snapshot = await world.at(NOON + 5 * HOUR)
    # 20 °C in four of the five hours; the cold one is below the base temperature.
    assert world.zone().predicted_growth_mm == pytest.approx(4 * 0.01875)
    # Saturated air under cloud neither adds dew nor dries the rain.
    assert world.zone().surface_water_mm == pytest.approx(0.2)
    assert "frost" in _reasons(snapshot)


async def test_stale_weather_stops_the_models(
    hass: HomeAssistant, freezer: Any, world: Any
) -> None:
    await world.evaluate()
    world.zone().surface_water_mm = 0.5
    freezer.move_to(NOON + 2 * HOUR + timedelta(seconds=1))
    snapshot = await world.evaluate()  # without a new weather report
    assert "weather_stale" in _reasons(snapshot)
    assert world.zone().surface_water_mm == 0.5
    assert world.state.data.weather_at == NOON


async def test_old_hours_are_dropped_and_state_is_valid(world: Any) -> None:
    await world.evaluate()
    await world.run(NOON + timedelta(hours=30, minutes=10))
    hours = world.state.data.weather_hours
    assert hours[0].start == NOON + 6 * HOUR
    assert len(hours) == 25  # 24 full hours and the current one
    assert world.state.data.validated() == world.state.data


async def test_zone_states_follow_the_settings(world: Any) -> None:
    world.state.data.zones["deleted"] = ZoneState()
    await world.evaluate()
    assert set(world.state.data.zones) == {"front"}


# --- Triggers ---


async def _settle(hass: HomeAssistant) -> None:
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.fixture
def _without_starts() -> Generator[None]:
    """Only evaluate. test_start.py covers what the schedule starts."""
    with patch.object(MowSenseCoordinator, "_act_on_schedule"):
        yield


@pytest.mark.usefixtures("_without_starts")
async def test_triggers(hass: HomeAssistant, freezer: Any, world: Any) -> None:
    """It evaluates at the start, every 5 minutes, and soon after a change."""
    updates: list[int] = []
    world.coordinator.async_add_listener(lambda: updates.append(1))
    world.coordinator.async_start()
    await _settle(hass)
    assert len(updates) == 1

    async def after(seconds: float) -> int:
        freezer.tick(seconds)
        async_fire_time_changed(hass)
        await _settle(hass)
        return len(updates)

    hass.states.async_set("binary_sensor.yard", "on")
    await _settle(hass)
    assert len(updates) == 1
    assert await after(2) == 2
    assert _reasons(world.coordinator.snapshots["front"]) == ["occupied"]

    hass.states.async_set("sensor.unrelated", "1")
    await _settle(hass)
    assert await after(2) == 2

    await world.config.async_update(_add_camera)
    assert await after(2) == 3
    assert await after(300) == 4

    await world.coordinator.async_stop()
    hass.states.async_set("binary_sensor.yard", "off")
    assert await after(300) == 4


@pytest.mark.usefixtures("_without_starts")
async def test_changed_weather_source_is_used(hass: HomeAssistant, world: Any) -> None:
    world.coordinator.async_start()
    await _settle(hass)

    def change(draft: MowSenseConfig) -> None:
        draft.weather.entity_id = "weather.other"

    await world.config.async_update(change)
    assert _reasons(await world.evaluate()) == ["weather_stale"]


async def test_evaluations_do_not_overlap(world: Any) -> None:
    await asyncio.gather(*(world.coordinator.async_evaluate() for _ in range(3)))
    assert world.evaluations == 3
    assert world.coordinator.snapshots["front"].scheduled.ready
