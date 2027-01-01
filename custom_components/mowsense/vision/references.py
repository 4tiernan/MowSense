"""Clean references: raw frames of a zone without obstacles (spec section 12)."""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Final

from homeassistant.core import HomeAssistant
from PIL import Image

from ..const import DIR_REFERENCES
from ..models import Point, ReferenceMeta, Zone, new_id
from ..store import HistoryStore
from . import VisionError
from .images import ImageStore
from .preprocess import Frame, Region, make_region, open_frame

MAX_REFERENCES: Final = 4
ASPECT_TOLERANCE: Final = 0.01
_GRID: Final = (32, 32)


@dataclass(frozen=True, slots=True)
class Fingerprint:
    """A small greyscale picture of what is inside the polygon."""

    cells: tuple[float, ...]  # brightness, 0 where the polygon covers nothing
    weights: bytes  # how much of each cell the polygon covers
    brightness: float


def fingerprint(image: Image.Image, region: Region) -> Fingerprint:
    """Summarise a frame. Pixels outside the polygon have no effect at all."""
    # Black out the outside first, or shrinking would mix it in along the border.
    inside = Image.composite(
        image.convert("L"), Image.new("L", image.size, 0), region.mask
    )
    grey, weights = (
        item.crop(region.box).resize(_GRID, Image.Resampling.BOX).tobytes()
        for item in (inside, region.mask)
    )
    cells = tuple(
        255 * value / weight if weight else 0.0
        for value, weight in zip(grey, weights, strict=True)
    )
    total = sum(weights) or 1
    return Fingerprint(cells, weights, 255 * sum(grey) / total)


def distance(one: Fingerprint, other: Fingerprint) -> float:
    """Return how much two frames differ, in brightness and then in pattern."""
    weights = [min(pair) for pair in zip(one.weights, other.weights, strict=True)]
    pattern = sum(
        weight * abs((a - one.brightness) - (b - other.brightness))
        for a, b, weight in zip(one.cells, other.cells, weights, strict=True)
    )
    return abs(one.brightness - other.brightness) + pattern / (sum(weights) or 1)


def has_same_aspect(one: tuple[int, int], other: tuple[int, int]) -> bool:
    """Return whether a polygon covers the same area on frames of both sizes."""
    ratio = (one[0] * other[1]) / (one[1] * other[0])
    return abs(ratio - 1) <= ASPECT_TOLERANCE


def compare(
    frame: Frame, polygon: Sequence[Point], paths: Sequence[Path]
) -> list[tuple[float, Frame] | None]:
    """Return the distance to each reference, or None if it cannot be compared.

    Blocking: run it in an executor.
    """
    own = fingerprint(frame.image, make_region(polygon, frame.image.size))
    found: list[tuple[float, Frame] | None] = []
    for path in paths:
        try:
            other = open_frame(path.read_bytes())
        except OSError, VisionError:
            found.append(None)
            continue
        size = other.image.size
        if not has_same_aspect(frame.image.size, size):
            found.append(None)
            continue
        theirs = fingerprint(other.image, make_region(polygon, size))
        found.append((distance(own, theirs), other))
    return found


def _choose_replaced(
    data: bytes, polygon: Sequence[Point], paths: Sequence[Path]
) -> int:
    """Return which reference to replace: an unusable one or else the most similar."""
    found = compare(open_frame(data), polygon, paths)
    distances = [-1.0 if item is None else item[0] for item in found]
    return distances.index(min(distances))


class ReferenceStore(ImageStore[ReferenceMeta]):
    """The references of every zone."""

    def __init__(self, hass: HomeAssistant, history: HistoryStore) -> None:
        """Create the store."""
        super().__init__(hass, history)
        self._lock = asyncio.Lock()

    def _all(self) -> list[ReferenceMeta]:
        return self._history.data.references

    def paths(self, record: ReferenceMeta) -> list[Path]:
        """Return the one file of a reference."""
        return [self.folder(DIR_REFERENCES) / record.file]

    async def async_add(
        self,
        zone: Zone,
        data: bytes,
        *,
        suffix: str,
        size: tuple[int, int],
        at: datetime,
    ) -> None:
        """Keep a raw frame. With 4 already, it replaces the most similar unpinned one.

        Raises VisionError if all are pinned, and OSError.
        """
        async with self._lock:
            existing = self.records(zone.id)
            replaced: list[str] = []
            if len(existing) >= MAX_REFERENCES:
                loose = [item for item in existing if not item.pinned]
                if not loose:
                    raise VisionError("references_pinned")
                index = await self._hass.async_add_executor_job(
                    _choose_replaced,
                    data,
                    zone.polygon,
                    [path for item in loose for path in self.paths(item)],
                )
                replaced = [loose[index].id]
            item_id = new_id()
            record = ReferenceMeta(
                id=item_id,
                zone_id=zone.id,
                captured_at=at,
                file=f"{item_id}.{suffix}",
                width=size[0],
                height=size[1],
            )
            await self._async_add(record, [data])
            await self.async_delete(replaced)

    async def async_pin(self, item_id: str, pinned: bool) -> bool:
        """Protect a reference from being replaced. Return whether it exists."""
        if (record := self.get(item_id)) is None:
            return False
        record.pinned = pinned
        await self._history.async_save()
        return True
