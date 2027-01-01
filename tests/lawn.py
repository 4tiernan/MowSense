"""Synthetic pictures of a lawn, a camera that takes them and a model that answers."""

import asyncio
from collections.abc import Generator
from contextlib import contextmanager
from io import BytesIO
from typing import Any
from unittest.mock import patch

from homeassistant.components.camera import Image as CameraImage
from PIL import Image, ImageDraw

from custom_components.mowsense.models import Point, Zone
from custom_components.mowsense.vision import (
    ProviderHealth,
    VisionRequest,
    VisionResult,
)
from custom_components.mowsense.vision.checker import VisionChecker

# The middle of the picture.
SQUARE: list[Point] = [(0.25, 0.25), (0.75, 0.25), (0.75, 0.75), (0.25, 0.75)]
GREEN = (90, 160, 80)


def picture(
    size: tuple[int, int] = (400, 300),
    *,
    inside: tuple[int, int, int] = GREEN,
    outside: tuple[int, int, int] = GREEN,
    toy: bool = False,
) -> Image.Image:
    """Draw a lawn. ``inside`` is the colour of the square."""
    width, height = size
    image = Image.new("RGB", size, outside)
    draw = ImageDraw.Draw(image)
    draw.rectangle(
        (width // 4, height // 4, width * 3 // 4, height * 3 // 4), fill=inside
    )
    if toy:
        draw.rectangle(
            (width // 2, height // 2, width * 5 // 8, height * 5 // 8), fill=(200, 0, 0)
        )
    return image


def encode(image: Image.Image, kind: str = "PNG", **options: Any) -> bytes:
    """Return the file contents of a picture."""
    output = BytesIO()
    image.save(output, kind, **options)
    return output.getvalue()


def decode(data: bytes) -> Image.Image:
    """Open the file contents of a picture."""
    return Image.open(BytesIO(data)).convert("RGB")


def answer(**changes: Any) -> VisionResult:
    """Return the answer for a clear lawn, with changes."""
    values = {
        "clear": True,
        "confidence": 0.93,
        "objects": (),
        "reasoning": "Only grass",
        "provider": "fake",
        "model": "some-model",
        "latency_ms": 5.0,
    }
    return VisionResult(**{**values, **changes})


HOSE = answer(clear=False, confidence=0.91, objects=("garden hose",))


class FakeProvider:
    """Answers at once, or when ``gate`` is set. An exception is raised."""

    def __init__(self) -> None:
        self.answer: VisionResult | Exception = answer()
        self.requests: list[VisionRequest] = []
        self.gate: asyncio.Event | None = None
        self.asked = asyncio.Event()

    async def async_evaluate(self, request: VisionRequest) -> VisionResult:
        self.requests.append(request)
        self.asked.set()
        if self.gate:
            await self.gate.wait()
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    async def async_health(self) -> ProviderHealth:
        return ProviderHealth(ok=True)


class FakeCamera:
    """Returns a chosen frame. An exception is raised."""

    def __init__(self) -> None:
        self.frame: bytes | Exception = encode(picture())
        self.shots = 0

    async def async_get_image(self, *_args: Any) -> CameraImage:
        self.shots += 1
        if isinstance(self.frame, Exception):
            raise self.frame
        return CameraImage("image/png", self.frame)


@contextmanager
def fake_camera() -> Generator[FakeCamera]:
    """Replace the camera of every zone."""
    camera = FakeCamera()
    with patch(
        "custom_components.mowsense.vision.checker.async_get_image",
        camera.async_get_image,
    ):
        yield camera


@contextmanager
def fake_provider() -> Generator[FakeProvider]:
    """Replace the model."""
    provider = FakeProvider()
    with patch.object(VisionChecker, "_provider", return_value=provider):
        yield provider


def add_camera(zone: Zone) -> None:
    """Set a zone up for obstacle checks."""
    zone.camera_entity_id, zone.polygon = "camera.front", list(SQUARE)
