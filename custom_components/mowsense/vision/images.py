"""Image files, kept in step with their records in the history store.

Files are written before their record. To delete an item, its record is marked first and
goes last, so a deletion that was interrupted is finished at the next startup. Files
without a record are never touched.
"""

import logging
from collections.abc import Collection
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from re import fullmatch

from homeassistant.core import HomeAssistant

from ..const import DIR_HISTORY, DIR_LAST_CHECK, MEDIA_DIR
from ..models import DatasetMeta, ReferenceMeta, SnapshotMeta
from ..store import HistoryStore

_LOGGER = logging.getLogger(__name__)


def _write(files: dict[Path, bytes]) -> None:
    """Write all files or none. A file is never seen half written."""
    done: list[Path] = []
    try:
        for path, data in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(f"{path.name}.part")
            done.append(part)
            part.write_bytes(data)
            part.replace(path)
            done.append(path)
    except OSError:
        _remove(done)
        raise


def _remove(paths: Collection[Path]) -> None:
    for path in paths:
        path.unlink(missing_ok=True)


def _read(paths: Collection[Path]) -> list[bytes]:
    return [path.read_bytes() for path in paths]


class ImageStore[RecordT: (SnapshotMeta, ReferenceMeta, DatasetMeta)]:
    """The items of one kind: records and files."""

    def __init__(self, hass: HomeAssistant, history: HistoryStore) -> None:
        """Keep the records in the history store."""
        self._hass = hass
        self._history = history

    def _all(self) -> list[RecordT]:
        """Return the stored list itself."""
        raise NotImplementedError

    def paths(self, record: RecordT) -> list[Path]:
        """Return the files of an item."""
        raise NotImplementedError

    def folder(self, *names: str) -> Path:
        """Return a folder for images."""
        return Path(self._hass.config.path(MEDIA_DIR, *names))

    def records(self, zone_id: str | None = None) -> list[RecordT]:
        """Return the items, oldest first."""
        return [
            item
            for item in self._all()
            if not item.deleting and zone_id in (None, item.zone_id)
        ]

    def get(self, item_id: str) -> RecordT | None:
        """Return an item that exists."""
        return next((item for item in self.records() if item.id == item_id), None)

    async def async_read(self, record: RecordT) -> list[bytes]:
        """Return the contents of the files. Raises OSError."""
        return await self._hass.async_add_executor_job(_read, self.paths(record))

    async def _async_write(self, files: dict[Path, bytes]) -> None:
        await self._hass.async_add_executor_job(_write, files)

    async def _async_add(self, record: RecordT, contents: list[bytes]) -> None:
        """Write the files of a new item and save its record. Raises OSError."""
        await self._async_write(dict(zip(self.paths(record), contents, strict=True)))
        self._all().append(record)
        await self._history.async_save()

    async def async_delete(self, item_ids: Collection[str]) -> None:
        """Delete items with all their files."""
        records = [item for item in self._all() if item.id in item_ids]
        if not records:
            return
        for item in records:
            item.deleting = True
        await self._history.async_save()
        files = [path for item in records for path in self.paths(item)]
        try:
            await self._hass.async_add_executor_job(_remove, files)
        except OSError as err:  # tried again at the next startup
            _LOGGER.warning("Could not delete images: %s", type(err).__name__)
            return
        items = self._all()
        items[:] = [item for item in items if item not in records]
        self._history.async_schedule_save()

    async def async_finish_deletions(self) -> None:
        """Finish deletions that were interrupted."""
        await self.async_delete({item.id for item in self._all() if item.deleting})


class SnapshotStore(ImageStore[SnapshotMeta]):
    """Evaluated frames, and a separate copy of the latest one of each zone."""

    def _all(self) -> list[SnapshotMeta]:
        return self._history.data.snapshots

    def paths(self, record: SnapshotMeta) -> list[Path]:
        """Return the raw frame and the stitched image."""
        folder = self.folder(DIR_HISTORY)
        return [folder / record.raw_file, folder / record.stitched_file]

    def last_check_path(self, zone_id: str) -> Path:
        """Return where the latest stitched image of a zone is."""
        safe = fullmatch(r"[A-Za-z0-9_-]{1,64}", zone_id)
        name = zone_id if safe else sha256(zone_id.encode()).hexdigest()
        return self.folder(DIR_LAST_CHECK) / f"{name}.jpg"

    async def async_add(
        self, record: SnapshotMeta, raw: bytes, stitched: bytes
    ) -> None:
        """Keep a frame. Raises OSError."""
        await self._async_write({self.last_check_path(record.zone_id): stitched})
        await self._async_add(record, [raw, stitched])

    async def async_expire(self, now: datetime, days: int) -> None:
        """Delete frames that are older than the history retention."""
        oldest = now - timedelta(days=days)
        await self.async_delete(
            {item.id for item in self._all() if item.taken_at < oldest}
        )
