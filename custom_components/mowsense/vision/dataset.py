"""The dataset: frames that people judged, for training later (spec section 12)."""

from datetime import datetime
from pathlib import Path
from typing import Final

from ..const import DIR_DATASET
from ..models import DatasetCategory, DatasetMeta, new_id
from .images import ImageStore

BYTES_PER_MB: Final = 1024 * 1024


class DatasetStore(ImageStore[DatasetMeta]):
    """Items of three parts: the raw frame, the stitched image and their record."""

    def _all(self) -> list[DatasetMeta]:
        return self._history.data.dataset

    def paths(self, record: DatasetMeta) -> list[Path]:
        """Return the raw frame and the stitched image."""
        folder = self.folder(DIR_DATASET, record.category.value)
        return [folder / record.raw_file, folder / record.stitched_file]

    async def async_add(
        self,
        zone_id: str,
        category: DatasetCategory,
        *,
        raw: bytes,
        stitched: bytes,
        suffix: str,
        at: datetime,
        max_mb: int,
    ) -> None:
        """Add an item, then make room if needed. Raises OSError."""
        item_id = new_id()
        record = DatasetMeta(
            id=item_id,
            zone_id=zone_id,
            added_at=at,
            category=category,
            raw_file=f"{item_id}.{suffix}",
            stitched_file=f"{item_id}_stitched.jpg",
            size_bytes=len(raw) + len(stitched),
        )
        await self._async_add(record, [raw, stitched])
        await self.async_enforce_cap(max_mb)

    async def async_enforce_cap(self, max_mb: int) -> None:
        """Delete the oldest items until the rest fits."""
        records = sorted(self.records(), key=lambda item: item.added_at)
        excess = sum(item.size_bytes for item in records) - max_mb * BYTES_PER_MB
        deleted = set()
        for item in records:
            if excess <= 0:
                break
            excess -= item.size_bytes
            deleted.add(item.id)
        await self.async_delete(deleted)
