"""Obstacle checks from the camera to the verdict, with a model that is never real."""

import asyncio
import json
import time
from base64 import b64decode
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp import ClientConnectionError
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)

from custom_components.mowsense.coordinator import VISION_LIMIT_S
from custom_components.mowsense.models import (
    DatasetCategory,
    FailurePolicy,
    LogKind,
    MowSenseConfig,
    StartType,
)
from custom_components.mowsense.vision import VisionError, VisionRequest, VisionStatus
from custom_components.mowsense.vision import checker as checker_module
from custom_components.mowsense.vision import ollama as ollama_module
from custom_components.mowsense.vision.checker import CheckQueue, VisionChecker, judge
from custom_components.mowsense.vision.ollama import (
    OllamaModel,
    OllamaProvider,
    async_list_models,
    parse_answer,
)

from .lawn import (
    HOSE,
    FakeCamera,
    FakeProvider,
    add_camera,
    answer,
    decode,
    encode,
    fake_camera,
    fake_provider,
    picture,
)
from .yard import Yard

URL = "http://secret-host.local:11434"
CHAT = f"{URL}/api/chat"
GOOD = {"clear": True, "confidence": 0.93, "objects": [], "reasoning": "Grass"}
FORCE_WEATHER = StartType.FORCE_BYPASS_WEATHER


def _chat(content: Any) -> dict[str, Any]:
    text = content if isinstance(content, str) else json.dumps(content)
    return {"message": {"role": "assistant", "content": text}}


# --- Ollama ---


def _request(hass: HomeAssistant, **changes: Any) -> VisionRequest:
    values = {
        "images": (b"jpeg",),
        "zone_name": "Front lawn",
        "has_reference": True,
        "deadline": hass.loop.time() + 100,
    }
    return VisionRequest(**{**values, **changes})


async def test_ollama_request(hass: HomeAssistant, aioclient_mock: Any) -> None:
    aioclient_mock.post(CHAT, json=_chat(GOOD))
    provider = OllamaProvider(hass, f"{URL}/", "some-model")
    result = await provider.async_evaluate(_request(hass))
    assert (result.clear, result.confidence, result.objects) == (True, 0.93, ())
    assert (result.provider, result.model) == ("ollama", "some-model")
    (call,) = aioclient_mock.mock_calls
    sent = call[2]
    assert sent["model"] == "some-model"
    assert sent["stream"] is False
    assert sent["options"] == {"temperature": 0}
    assert set(sent["format"]["required"]) == set(GOOD)
    assert b64decode(sent["messages"][1]["images"][0]) == b"jpeg"
    assert "CLEAN REFERENCE" in sent["messages"][1]["content"]

    await provider.async_evaluate(_request(hass, has_reference=False))
    content = aioclient_mock.mock_calls[1][2]["messages"][1]["content"]
    assert "CLEAN REFERENCE" not in content


@pytest.mark.parametrize(
    "content",
    [
        "",
        "Looks clear to me",
        "[]",
        "null",
        {**GOOD, "clear": "yes"},
        {**GOOD, "clear": 1},
        {**GOOD, "confidence": "high"},
        {**GOOD, "confidence": True},
        {**GOOD, "confidence": 1.5},
        {**GOOD, "confidence": -0.1},
        {**GOOD, "confidence": float("nan")},
        {**GOOD, "objects": "hose"},
        {**GOOD, "objects": [1]},
        {**GOOD, "objects": None},
        {**GOOD, "reasoning": None},
        {"clear": True, "confidence": 1},
        "[" * 100_000,
    ],
)
def test_invalid_answers(content: Any) -> None:
    text = content if isinstance(content, str) else json.dumps(content)
    with pytest.raises(VisionError) as error:
        parse_answer(text)
    assert error.value.code == "invalid_answer"


def test_long_answers_are_cut() -> None:
    long = {**GOOD, "objects": ["x" * 500] * 50, "reasoning": "y" * 5000}
    parsed = parse_answer(json.dumps(long))
    assert len(parsed["objects"]) == 20
    assert {len(item) for item in parsed["objects"]} == {100}
    assert len(parsed["reasoning"]) == 1000


@pytest.mark.parametrize(
    ("mock", "code"),
    [
        ({"exc": ClientConnectionError("secret-host")}, "connection_failed"),
        ({"exc": TimeoutError()}, "timeout"),
        ({"status": 500, "text": "boom"}, "http_500"),
        ({"text": "not json"}, "invalid_answer"),
        ({"json": []}, "invalid_answer"),
        ({"json": {"message": "x"}}, "invalid_answer"),
        ({"json": _chat("x")}, "invalid_answer"),
    ],
)
async def test_ollama_fails_after_one_retry(
    hass: HomeAssistant, aioclient_mock: Any, mock: dict[str, Any], code: str
) -> None:
    aioclient_mock.post(CHAT, **mock)
    provider = OllamaProvider(hass, URL, "some-model")
    with pytest.raises(VisionError) as error:
        await provider.async_evaluate(_request(hass))
    assert error.value.code == code
    assert aioclient_mock.call_count == 2


async def test_second_attempt_succeeds(hass: HomeAssistant) -> None:
    replies = [VisionError("connection_failed"), _chat(GOOD)]
    with patch.object(ollama_module, "_async_request", side_effect=replies) as request:
        result = await OllamaProvider(hass, URL, "m").async_evaluate(_request(hass))
    assert result.clear
    assert request.call_count == 2


async def test_silent_server(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each attempt is cut off, and none begins after the deadline."""
    attempts = 0

    async def never(*_args: Any, **_options: Any) -> None:
        nonlocal attempts
        attempts += 1
        await asyncio.Event().wait()

    monkeypatch.setattr(ollama_module, "_async_request", never)
    monkeypatch.setattr(ollama_module, "REQUEST_TIMEOUT_S", 0.02)
    provider = OllamaProvider(hass, URL, "m")
    with pytest.raises(VisionError, match="timeout"):
        await provider.async_evaluate(_request(hass))
    assert attempts == 2
    with pytest.raises(VisionError, match="timeout"):
        await provider.async_evaluate(_request(hass, deadline=hass.loop.time()))
    assert attempts == 2


async def test_models_and_health(hass: HomeAssistant, aioclient_mock: Any) -> None:
    names = [{"name": "sees:latest"}, {"name": "reads:7b"}]
    aioclient_mock.get(f"{URL}/api/tags", json={"models": names})

    async def show(_method: str, url: Any, data: dict[str, Any]) -> Any:
        sees = data["model"] == "sees:latest"
        known = ["completion", "vision"] if sees else ["completion"]
        return AiohttpClientMockResponse("post", url, json={"capabilities": known})

    aioclient_mock.post(f"{URL}/api/show", side_effect=show)
    assert await async_list_models(hass, URL) == [
        OllamaModel("sees:latest", True),
        OllamaModel("reads:7b", False),
    ]
    assert (await OllamaProvider(hass, URL, "sees").async_health()).ok
    health = await OllamaProvider(hass, URL, "other").async_health()
    assert (health.ok, health.error) == (False, "model_missing")

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/api/tags", json={"models": names})
    aioclient_mock.post(f"{URL}/api/show", status=404)  # an older server
    assert [item.vision for item in await async_list_models(hass, URL)] == [None, None]
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/api/tags", exc=ClientConnectionError())
    health = await OllamaProvider(hass, URL, "sees").async_health()
    assert (health.ok, health.error) == (False, "connection_failed")


# --- The result table ---


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (answer(), VisionStatus.CLEAR),
        (answer(confidence=0.7), VisionStatus.CLEAR),
        (answer(confidence=0.69), VisionStatus.OBSTACLE),
        (answer(objects=("ball",)), VisionStatus.OBSTACLE),
        (answer(clear=False), VisionStatus.OBSTACLE),
        (HOSE, VisionStatus.OBSTACLE),
    ],
)
def test_result_table(result: Any, expected: VisionStatus) -> None:
    assert judge(result, 0.7) is expected


@pytest.fixture
def camera() -> Generator[FakeCamera]:
    with fake_camera() as camera:
        yield camera


@pytest.fixture
def model() -> Generator[FakeProvider]:
    with fake_provider() as provider:
        yield provider


@pytest.fixture
async def lawn(media_root: Path, camera: FakeCamera, yard: Yard) -> Yard:
    """Return a yard whose zone really is checked for obstacles."""
    yard.coordinator._vision = yard.coordinator.checker

    def change(config: MowSenseConfig) -> None:
        add_camera(config.zones[0])
        config.ollama.url, config.ollama.model = URL, "some-model"

    await yard.change(change)
    return yard


FAILURES: dict[str, dict[str, Any]] = {
    "camera": {"frame": HomeAssistantError("Unable to get image")},
    "broken frame": {"frame": b"not an image"},
    "connection": {"chat": {"exc": ClientConnectionError()}},
    "timeout": {"chat": {"exc": TimeoutError()}},
    "server error": {"chat": {"status": 503}},
    "invalid answer": {"chat": {"json": _chat("no idea")}},
    "not configured": {"url": None},
    "dark frame": {"frame": encode(picture(inside=(20, 20, 20)))},
}


@pytest.mark.parametrize("policy", [None, *FailurePolicy])
@pytest.mark.parametrize("name", FAILURES)
async def test_failures_follow_the_policy(
    lawn: Yard,
    camera: FakeCamera,
    aioclient_mock: Any,
    name: str,
    policy: FailurePolicy | None,
) -> None:
    """R4 and K3. None leaves the default, which is to fail closed."""
    failure = FAILURES[name]
    camera.frame = failure.get("frame", camera.frame)
    aioclient_mock.post(CHAT, **failure.get("chat", {"json": _chat(GOOD)}))

    def change(config: MowSenseConfig) -> None:
        if policy:
            config.zones[0].vision.failure_policy = policy
        if "url" in failure:
            config.ollama.url = None

    await lawn.change(change)
    await lawn.start(FORCE_WEATHER)
    starts = policy is FailurePolicy.FAIL_OPEN
    assert lawn.take() == (["open", "mow"] if starts else [])
    assert (lawn.zone.vision_failed_on is None) is starts
    assert lawn.zone.obstacle_blocked_on is None
    assert lawn.zone.obstacle_check.obstacle is None  # unknown, never clear
    (event,) = [e for e in lawn.sink.events if e.type == "vision_problem"]
    assert event.data["passed"] is starts


async def test_clear_lawn_is_mowed(lawn: Yard, aioclient_mock: Any) -> None:
    aioclient_mock.post(CHAT, json=_chat(GOOD))
    await lawn.start(FORCE_WEATHER)
    assert lawn.take() == ["open", "mow"]
    assert lawn.zone.obstacle_check.obstacle is False
    assert lawn.zone.obstacle_check.model == "some-model"
    assert "vision_clear" in lawn.log(LogKind.EVENT)
    assert lawn.sink.events == [] or lawn.sink.events[0].type != "vision_problem"


async def test_obstacle_is_kept_with_its_pictures(
    lawn: Yard, camera: FakeCamera, model: FakeProvider
) -> None:
    model.answer = HOSE
    camera.frame = encode(picture(toy=True))
    await lawn.switch("auto_mow", True)
    await lawn.advance(4)
    assert lawn.calls == []
    assert lawn.zone.obstacle_blocked_on is not None
    check = lawn.zone.obstacle_check
    assert (check.obstacle, check.objects) == (True, ["garden hose"])
    checker = lawn.coordinator.checker
    (snapshot,) = checker.snapshots.records()
    assert (snapshot.clear, snapshot.objects) == (False, ["garden hose"])
    raw, stitched = await checker.snapshots.async_read(snapshot)
    assert raw == camera.frame
    assert stitched == model.requests[0].images[0]  # exactly what was evaluated
    last = checker.snapshots.last_check_path("front").read_bytes()
    assert last == stitched
    assert lawn.zone.last_image_at == check.checked_at
    (event,) = [e for e in lawn.sink.events if e.type == "vision_problem"]
    assert event.data["snapshot_id"] == snapshot.id
    await lawn.advance(minutes=60)  # no automatic recheck
    assert len(model.requests) == 1
    assert lawn.state.data.validated() == lawn.state.data
    assert lawn.history.data.validated() == lawn.history.data


async def test_a_full_disk_does_not_change_the_verdict(
    lawn: Yard, model: FakeProvider
) -> None:
    model.answer = HOSE
    with patch(
        "custom_components.mowsense.vision.images._write", side_effect=OSError
    ):
        await lawn.start(FORCE_WEATHER)
    assert lawn.calls == []
    assert lawn.zone.obstacle_check.obstacle is True
    assert lawn.coordinator.checker.snapshots.records() == []


async def test_reference_is_shown_next_to_the_frame(
    lawn: Yard, model: FakeProvider
) -> None:
    facade = lawn.coordinator
    await facade.async_mark_clean_reference("front")
    assert lawn.calls == []
    assert lawn.session is None
    (item,) = facade.checker.dataset.records()
    assert item.category is DatasetCategory.CLEAN
    await lawn.start(FORCE_WEATHER)
    assert model.requests[0].has_reference
    image = decode(model.requests[0].images[0])
    assert image.width > image.height


async def test_secrets_stay_out(
    lawn: Yard, aioclient_mock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """Neither the address nor the polygon reaches a log, and not the prompt."""

    def change(config: MowSenseConfig) -> None:
        config.zones[0].polygon[0] = (0.123456, 0.234567)

    await lawn.change(change)
    aioclient_mock.post(CHAT, exc=ClientConnectionError(f"Cannot connect to {URL}"))
    await lawn.start(FORCE_WEATHER)
    sent = aioclient_mock.mock_calls[0][2]
    prompt = " ".join(message["content"] for message in sent["messages"])
    written = json.dumps([item.to_dict() for item in lawn.history.data.log])
    ours = [r.getMessage() for r in caplog.records if "mowsense" in r.name]
    for text in (prompt, written, *ours):
        for secret in ("secret-host", "0.1234", "0.2345", "authSig"):
            assert secret not in text


# --- Time limits and cancelling ---

# The clock of the event loop stands still in these tests, until ``nap`` moves it.


async def _until(hass: HomeAssistant, condition: Any) -> None:
    """Give other threads real time."""
    for _ in range(500):
        if condition():
            return
        await hass.async_add_executor_job(time.sleep, 0.01)
    raise AssertionError("It never happened")


@pytest.mark.parametrize("part", ["camera", "model", "pictures"])
async def test_a_hanging_part_ends_the_check(
    lawn: Yard, model: FakeProvider, monkeypatch: pytest.MonkeyPatch, part: str
) -> None:
    reached = []

    async def never(*_args: Any) -> None:
        reached.append(part)
        await asyncio.Event().wait()

    checker = lawn.coordinator.checker
    if part == "camera":
        monkeypatch.setattr(checker_module, "async_get_image", never)
    elif part == "model":
        monkeypatch.setattr(model, "async_evaluate", never)
    else:
        monkeypatch.setattr(checker, "_async_prepare", never)
    await lawn.coordinator.async_request_start("front", FORCE_WEATHER, "test")
    await _until(lawn.hass, lambda: reached)
    await lawn.nap(checker_module.CHECK_LIMIT_S - 1)
    assert lawn.phase == "checking"
    await lawn.nap(2)
    await lawn.settle()
    assert lawn.calls == []
    assert lawn.session is None
    assert lawn.zone.vision_failed_on is not None
    assert not checker._queue.held


async def test_any_gate_is_limited(yard: Yard) -> None:
    """The coordinator does not rely on the gate to end."""
    yard.vision.during = asyncio.Event().wait  # type: ignore[assignment]
    await yard.change(lambda config: add_camera(config.zones[0]))
    await yard.coordinator.async_request_start("front", FORCE_WEATHER, "test")
    await yard.nap()
    assert yard.phase == "checking"
    await yard.nap(VISION_LIMIT_S + 1)
    await yard.settle()
    assert yard.calls == []
    assert yard.session is None
    assert yard.zone.vision_failed_on is not None


async def test_a_check_that_is_called_off_has_not_failed(
    lawn: Yard, model: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Home Assistant's camera helper hides that it was cancelled."""

    async def swallow(*_args: Any) -> None:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            raise HomeAssistantError("Unable to get image") from None

    monkeypatch.setattr(checker_module, "async_get_image", swallow)
    await lawn.coordinator.async_request_start("front", FORCE_WEATHER, "test")
    await lawn.nap()
    assert lawn.phase == "checking"
    await lawn.switch("vacation_pause", True)
    assert lawn.session is None
    assert lawn.zone.vision_failed_on is None
    assert lawn.zone.obstacle_check is None
    assert lawn.sink.events == []
    assert not lawn.coordinator.checker._queue.held


# --- The shared lock ---


async def _turn(
    queue: CheckQueue, order: list[str], name: str, *, test: bool = False
) -> None:
    await queue.acquire(test=test)
    order.append(name)
    await asyncio.sleep(0)
    queue.release()


async def test_checks_go_ahead_of_a_waiting_test() -> None:
    queue, order = CheckQueue(), []
    await queue.acquire()
    tasks = [asyncio.create_task(_turn(queue, order, "test", test=True))]
    await asyncio.sleep(0)
    tasks += [asyncio.create_task(_turn(queue, order, name)) for name in "ab"]
    await asyncio.sleep(0)
    assert queue.test_waiting
    queue.release()
    await asyncio.gather(*tasks)
    assert order == ["a", "b", "test"]
    assert not queue.held


async def test_cancelled_waiters_do_not_keep_the_lock() -> None:
    queue, order = CheckQueue(), []
    await queue.acquire()
    first, second = (
        asyncio.create_task(_turn(queue, order, name)) for name in ("a", "b")
    )
    await asyncio.sleep(0)
    queue.release()  # it is a's turn
    first.cancel()
    await asyncio.gather(first, second, return_exceptions=True)
    assert order == ["b"]
    assert not queue.held
    await queue.acquire()
    third = asyncio.create_task(_turn(queue, order, "c"))
    await asyncio.sleep(0)
    third.cancel()
    await asyncio.gather(third, return_exceptions=True)
    queue.release()
    assert not queue.held


async def test_waiting_is_not_a_timeout(lawn: Yard, model: FakeProvider) -> None:
    """A check that waits for longer than its own limit still gets its turn."""
    checker = lawn.coordinator.checker
    await checker._queue.acquire()
    check = asyncio.create_task(checker.async_check("front", FORCE_WEATHER))
    await lawn.nap()
    await lawn.nap(checker_module.CHECK_LIMIT_S + 60)
    assert not check.done()
    checker._queue.release()
    assert (await check).status is VisionStatus.CLEAR


async def test_vision_test_queue(lawn: Yard, model: FakeProvider) -> None:
    facade, states = lawn.coordinator, []
    model.gate = asyncio.Event()
    running = asyncio.create_task(facade.async_test_vision("front", states.append))
    await _until(lawn.hass, lambda: model.requests)
    assert states == ["running"]
    waiting = asyncio.create_task(facade.async_test_vision("front", states.append))
    await asyncio.sleep(0)
    assert states == ["running", "queued"]
    with pytest.raises(HomeAssistantError) as error:
        await facade.async_test_vision("front")
    assert error.value.translation_key == "vision_busy"
    check = asyncio.create_task(facade.checker.async_check("front", FORCE_WEATHER))
    await asyncio.sleep(0)
    model.gate.set()
    assert (await running).status is VisionStatus.CLEAR
    await asyncio.gather(check, waiting)
    assert states == ["running", "queued", "running"]
    # Only the check before a start keeps its picture; it came second.
    assert len(model.requests) == 3
    assert len(facade.checker.snapshots.records()) == 1


async def test_vision_test_gives_up_waiting(lawn: Yard) -> None:
    queue = lawn.coordinator.checker._queue
    await queue.acquire()
    test = asyncio.create_task(lawn.coordinator.async_test_vision("front"))
    await lawn.nap()
    await lawn.nap(299)
    assert not test.done()
    await lawn.nap(2)
    with pytest.raises(HomeAssistantError) as error:
        await test
    assert error.value.translation_key == "vision_busy"
    assert not queue.test_waiting
    queue.release()
    assert not queue.held


@pytest.mark.parametrize("result", [answer(), HOSE, VisionError("timeout")])
async def test_vision_test_changes_nothing(
    lawn: Yard, model: FakeProvider, result: Any
) -> None:
    model.answer = result
    zone, alerts = lawn.zone.to_dict(), list(lawn.state.data.alerts)
    run = await lawn.coordinator.async_test_vision("front")
    await lawn.settle()
    assert run.stitched == model.requests[0].images[0]
    assert run.details()["status"] == run.status.value
    assert lawn.zone.to_dict() == zone
    assert lawn.state.data.alerts == alerts
    assert lawn.coordinator._vision_passed_at == {}
    assert lawn.sink.events == []
    assert lawn.calls == []
    assert lawn.history.data.snapshots == []


# --- Light ---


def _problems(lawn: Yard) -> list[str]:
    return [e.code for e in lawn.sink.events if e.type == "vision_problem"]


async def test_dark_scheduled_check_waits(
    lawn: Yard, camera: FakeCamera, model: FakeProvider
) -> None:
    bright, camera.frame = camera.frame, encode(picture(inside=(20, 20, 20)))
    await lawn.switch("auto_mow", True)
    await lawn.advance(4)
    assert camera.shots == 1
    snapshot = lawn.coordinator.snapshots["front"]
    assert [item.reason for item in snapshot.scheduled.blockers] == ["low_light"]
    assert lawn.zone.vision_failed_on is None
    await lawn.advance(minutes=5)
    assert camera.shots == 1  # not at every evaluation
    camera.frame = bright
    await lawn.advance(minutes=6)
    assert camera.shots == 2
    assert lawn.take()[:2] == ["open", "mow"]


@pytest.mark.parametrize("policy", FailurePolicy)
@pytest.mark.parametrize("cause", ["sun", "frame"])
async def test_light_never_comes(
    lawn: Yard, camera: FakeCamera, model: FakeProvider, cause: str, policy: Any
) -> None:
    """At the latest start the failure policy applies, in time for fail open."""

    def change(config: MowSenseConfig) -> None:
        zone = config.zones[0]
        zone.auto_mow, zone.vision.failure_policy = True, policy
        if cause == "sun":
            zone.vision.min_sun_elevation = 89
        for window in zone.windows:
            window.latest_start = window.latest_start.replace(hour=12, minute=40)

    camera.frame = encode(picture(inside=(20, 20, 20)))
    await lawn.change(change)  # it is 12:10
    await lawn.advance(minutes=28)
    assert lawn.calls == []
    assert lawn.zone.vision_failed_on is None
    assert _problems(lawn) == []
    await lawn.advance(minutes=1.1)
    starts = policy is FailurePolicy.FAIL_OPEN
    assert lawn.take() == (["open", "mow"] if starts else [])
    assert (lawn.zone.vision_failed_on is None) is starts
    assert _problems(lawn) == ["vision_low_light"]
    assert model.requests == []


async def test_forced_check_does_not_wait_for_light(
    lawn: Yard, camera: FakeCamera
) -> None:
    def change(config: MowSenseConfig) -> None:
        config.zones[0].vision.min_sun_elevation = 89

    await lawn.change(change)
    await lawn.start(FORCE_WEATHER)
    assert lawn.calls == []
    assert lawn.session is None
    assert camera.shots == 0
    assert lawn.zone.vision_failed_on is not None


# --- Clean references ---


async def test_capture_errors(lawn: Yard, camera: FakeCamera) -> None:
    facade, good = lawn.coordinator, camera.frame

    async def error() -> str | None:
        with pytest.raises(HomeAssistantError) as raised:
            await facade.async_mark_clean_reference("front")
        return raised.value.translation_key

    camera.frame = HomeAssistantError("x")
    assert await error() == "camera_failed"
    camera.frame = b"x"
    assert await error() == "image_unreadable"
    camera.frame = good
    with patch.object(
        VisionChecker, "_async_add_reference", side_effect=PermissionError
    ):
        assert await error() == "image_not_saved"
    for _ in range(4):
        await facade.async_mark_clean_reference("front")
    for item in facade.checker.references.records():
        await facade.checker.references.async_pin(item.id, True)
    assert await error() == "references_pinned"
    await lawn.change(lambda config: setattr(config.zones[0], "polygon", []))
    assert await error() == "vision_not_set_up"
