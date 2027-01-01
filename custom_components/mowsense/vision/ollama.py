"""The Ollama provider (spec section 12)."""

import asyncio
import json
from base64 import b64encode
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any, Final

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import ProviderHealth, VisionError, VisionRequest, VisionResult

NAME: Final = "ollama"
REQUEST_TIMEOUT_S: Final = 60.0
ATTEMPTS: Final = 2
LIST_TIMEOUT_S: Final = 10.0
MAX_OBJECTS: Final = 20
MAX_OBJECT_LENGTH: Final = 100
MAX_REASONING_LENGTH: Final = 1000

SCHEMA: Final = {
    "type": "object",
    "properties": {
        "clear": {"type": "boolean"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "objects": {"type": "array", "items": {"type": "string"}},
        "reasoning": {"type": "string"},
    },
    "required": ["clear", "confidence", "objects", "reasoning"],
}

SYSTEM_PROMPT: Final = """\
You check a lawn for obstacles before a robot mower starts.
Report only things that could obstruct the mower or be damaged by it, such as toys, \
hoses, tools, furniture, clothing, animals or people.
Ignore permanent fixtures, edging, sprinklers, drain grates and normal shadows.
Judge only the area inside the coloured border. Everything outside it is dimmed and \
does not matter.
Answer in JSON:
- "clear": true only if there is no obstacle inside the border.
- "confidence": how sure you are of your answer, from 0 to 1.
- "objects": the obstacles, each in a few words. List nothing else, and leave it empty \
if there are none.
- "reasoning": one short sentence."""
WITH_REFERENCE: Final = (
    'The left half, "CLEAN REFERENCE", shows the lawn without obstacles. The right '
    'half, "CURRENT FRAME", shows it now. Compare them and report obstacles that are '
    "in the current frame."
)
WITHOUT_REFERENCE: Final = (
    'The image, "CURRENT FRAME", shows the lawn now. There is no reference image.'
)


@dataclass(frozen=True, slots=True)
class OllamaModel:
    """An installed model. ``vision`` is None if the server does not say."""

    name: str
    vision: bool | None


def parse_answer(content: Any) -> dict[str, Any]:
    """Return the fields of a model's answer. Raises VisionError if it is not valid."""
    try:
        answer = json.loads(content)
        clear, confidence = answer["clear"], answer["confidence"]
        objects, reasoning = answer["objects"], answer["reasoning"]
    except (ValueError, TypeError, KeyError, RecursionError) as err:
        raise VisionError("invalid_answer") from err
    valid = (
        isinstance(clear, bool)
        and isinstance(confidence, (int, float))
        and not isinstance(confidence, bool)
        and 0 <= confidence <= 1
        and isinstance(objects, list)
        and all(isinstance(item, str) for item in objects)
        and isinstance(reasoning, str)
    )
    if not valid:
        raise VisionError("invalid_answer")
    return {
        "clear": clear,
        "confidence": float(confidence),
        "objects": tuple(item[:MAX_OBJECT_LENGTH] for item in objects[:MAX_OBJECTS]),
        "reasoning": reasoning[:MAX_REASONING_LENGTH],
    }


async def _async_request(
    hass: HomeAssistant, method: str, url: str, path: str, **options: Any
) -> dict[str, Any]:
    """Call the API. Raises VisionError, whose code never contains the address."""
    session = async_get_clientsession(hass)
    try:
        async with session.request(
            method, f"{url.rstrip('/')}{path}", **options
        ) as response:
            if response.status != HTTPStatus.OK:
                raise VisionError(f"http_{response.status}")
            body = await response.json()
    except TimeoutError:
        raise
    except ClientError as err:
        raise VisionError("connection_failed") from err
    except ValueError as err:
        raise VisionError("invalid_answer") from err
    if not isinstance(body, dict):
        raise VisionError("invalid_answer")
    return body


async def async_list_models(hass: HomeAssistant, url: str) -> list[OllamaModel]:
    """Return the installed models. Raises VisionError."""

    async def describe(name: str) -> OllamaModel:
        try:
            details = await _async_request(
                hass, "post", url, "/api/show", json={"model": name}
            )
        except VisionError:
            return OllamaModel(name, None)
        known = details.get("capabilities")
        return OllamaModel(name, "vision" in known if isinstance(known, list) else None)

    try:
        async with asyncio.timeout(LIST_TIMEOUT_S):
            body = await _async_request(hass, "get", url, "/api/tags")
            models = body.get("models")
            if not isinstance(models, list):
                raise VisionError("invalid_answer")
            names = [item.get("name") for item in models if isinstance(item, dict)]
            return list(
                await asyncio.gather(
                    *(describe(name) for name in names if isinstance(name, str))
                )
            )
    except TimeoutError:
        raise VisionError("timeout") from None


class OllamaProvider:
    """Asks a model on a local Ollama server."""

    def __init__(self, hass: HomeAssistant, url: str, model: str) -> None:
        """Use this server and model."""
        self._hass = hass
        self._url = url
        self._model = model

    async def async_evaluate(self, request: VisionRequest) -> VisionResult:
        """Ask the model, and once more if that fails."""
        question = WITH_REFERENCE if request.has_reference else WITHOUT_REFERENCE
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Lawn: {request.zone_name}. {question}",
                    "images": [b64encode(image).decode() for image in request.images],
                },
            ],
            "format": SCHEMA,
            "stream": False,
            "options": {"temperature": 0},
        }
        loop = asyncio.get_running_loop()
        error = VisionError("timeout")
        for _ in range(ATTEMPTS):
            started = loop.time()
            limit = min(started + REQUEST_TIMEOUT_S, request.deadline)
            if limit <= started:
                break
            try:
                async with asyncio.timeout_at(limit):
                    body = await _async_request(
                        self._hass, "post", self._url, "/api/chat", json=payload
                    )
                message = body.get("message")
                content = message.get("content") if isinstance(message, dict) else None
                return VisionResult(
                    **parse_answer(content),
                    provider=NAME,
                    model=self._model,
                    latency_ms=round((loop.time() - started) * 1000),
                )
            except TimeoutError:
                error = VisionError("timeout")
            except VisionError as err:
                error = err
        raise error

    async def async_health(self) -> ProviderHealth:
        """Check that the server answers and has the model."""
        try:
            models = await async_list_models(self._hass, self._url)
        except VisionError as err:
            return ProviderHealth(ok=False, error=err.code)
        names = {item.name for item in models}
        if not {self._model, f"{self._model}:latest"} & names:
            return ProviderHealth(ok=False, error="model_missing")
        return ProviderHealth(ok=True)
