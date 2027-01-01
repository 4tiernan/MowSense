"""The user documentation uses the names of the code."""

import json
import re
from pathlib import Path

import pytest

from custom_components.mowsense.const import DOMAIN
from custom_components.mowsense.engine.turf import PRESETS
from custom_components.mowsense.services import SERVICES

from .test_entities import GLOBAL_ENTITIES, ZONE_ENTITIES

ROOT = Path(__file__).parent.parent
STRINGS = ROOT / "custom_components" / DOMAIN / "strings.json"
MANIFEST = ROOT / "custom_components" / DOMAIN / "manifest.json"


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _rows(text: str) -> list[list[str]]:
    """Return the cells of every table row."""
    lines = [line for line in text.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]


def test_every_reason_is_explained() -> None:
    section = _read("docs/troubleshooting.md").partition("## Reasons")[2]
    rows = _rows(section.partition("\n## ")[0])[2:]
    states = json.loads(STRINGS.read_text(encoding="utf-8"))["entity"]["sensor"]
    names = dict(states["status"]["state"])
    del names["ready"]
    assert [(row[0].strip("`"), row[1]) for row in rows] == list(names.items())


def test_entities_and_services_are_listed() -> None:
    names = [row[0].strip("`") for row in _rows(_read("docs/entities.md"))]
    pattern = re.compile(r"\w+\.(mowsense|front_lawn)_\w+")
    entities = [name for name in names if pattern.fullmatch(name)]
    assert sorted(entities) == sorted(GLOBAL_ENTITIES | ZONE_ENTITIES)
    services = [name for name in names if name.startswith(f"{DOMAIN}.")]
    assert services == [f"{DOMAIN}.{name}" for name in SERVICES]


def test_grass_types_have_their_values() -> None:
    rows = _rows(_read("docs/weather.md"))[2 : 2 + len(PRESETS)]
    for (_, *cells), values in zip(rows, PRESETS.values(), strict=True):
        temperatures = [float(item) for item in cells[0].split("/")]
        assert [*temperatures, float(cells[1]), float(cells[2])] == list(values)


@pytest.mark.parametrize("name", ["README.md", "docs/index.md"])
def test_notices(name: str) -> None:
    text = _read(name)
    assert "vibe-coded with Claude Code" in text
    assert "convenience layer, not a safety-rated stop" in text
    assert "has not been tested on a real mower" in text


@pytest.mark.parametrize("name", ["README.md", "CHANGELOG.md"])
def test_links_to_the_site(name: str) -> None:
    """Every link to the published documentation has a page."""
    site = "https://4tiernan.github.io/MowSense/"
    assert json.loads(MANIFEST.read_text(encoding="utf-8"))["documentation"] == site
    pages = re.findall(re.escape(site) + r"([\w-]+)/", _read(name))
    assert pages
    for page in pages:
        assert (ROOT / "docs" / f"{page}.md").is_file(), page


def test_versions_match() -> None:
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    assert json.loads(_read("frontend/package.json"))["version"] == version
    assert f'\nversion = "{version}"\n' in _read("pyproject.toml")
    assert f"\n## {version}" in _read("CHANGELOG.md")
    minimum = json.loads(_read("hacs.json"))["homeassistant"]
    assert f"Home Assistant {minimum}" in _read("README.md")
    assert f"Home Assistant **{minimum}**" in _read("docs/installation.md")
