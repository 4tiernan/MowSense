"""Translation files."""

import json
from pathlib import Path
from typing import Any

from custom_components.mowsense import const
from custom_components.mowsense.const import BlockerReason
from custom_components.mowsense.models import WeatherSource

ROOT = Path(const.__file__).parent


def _load(name: str) -> dict[str, Any]:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_strings_match_english() -> None:
    assert _load("strings.json") == _load("translations/en.json")


def test_every_blocker_is_translated() -> None:
    states = _load("strings.json")["entity"]["sensor"]["status"]["state"]
    assert {reason.value for reason in BlockerReason} <= set(states)


def test_every_weather_source_is_translated() -> None:
    options = _load("strings.json")["selector"]["weather_source"]["options"]
    assert set(options) == {source.value for source in WeatherSource}
