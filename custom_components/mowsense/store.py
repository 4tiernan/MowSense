"""Versioned storage for settings, state and history.

Each store holds one record from ``models.py``. To change a stored format, raise the
store's version and add a function to its migrations that converts data from the
previous version. New fields with a default need neither.
"""

import asyncio
from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY_CONFIG, STORAGE_KEY_HISTORY, STORAGE_KEY_STATE
from .models import MowSenseConfig, MowSenseHistory, MowSenseState, Record

type Migration = Callable[[dict[str, Any]], dict[str, Any]]
type ConfigListener = Callable[[MowSenseConfig], None]

SAVE_DELAY_S = 30


def migrate(
    migrations: Mapping[int, Migration],
    from_version: int,
    to_version: int,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Apply each migration in turn; ``migrations[n]`` converts version n to n + 1."""
    for version in range(from_version, to_version):
        if version not in migrations:
            raise ValueError(f"No migration from storage version {version}")
        data = migrations[version](data)
    return data


class _VersionedStore(Store[dict[str, Any]]):
    """Home Assistant store that runs our migrations."""

    def __init__(
        self,
        hass: HomeAssistant,
        version: int,
        key: str,
        migrations: Mapping[int, Migration],
    ) -> None:
        super().__init__(hass, version, key)
        self._migrations = migrations

    async def _async_migrate_func(
        self,
        old_major_version: int,
        old_minor_version: int,
        old_data: dict[str, Any],
    ) -> dict[str, Any]:
        return migrate(self._migrations, old_major_version, self.version, old_data)


class _RecordStore[RecordT: Record]:
    """Loads, validates and saves one record."""

    KEY: ClassVar[str]
    VERSION: ClassVar[int]
    MIGRATIONS: ClassVar[Mapping[int, Migration]]
    RECORD: ClassVar[type[Record]]

    def __init__(self, hass: HomeAssistant) -> None:
        self._store = _VersionedStore(hass, self.VERSION, self.KEY, self.MIGRATIONS)
        self._data: RecordT | None = None

    @property
    def data(self) -> RecordT:
        """The stored record. Only valid after loading."""
        if self._data is None:
            raise RuntimeError(f"{self.KEY} is not loaded")
        return self._data

    async def _async_read(self) -> RecordT | None:
        """Read the record, or return None if it was never saved.

        Raises ValidationError if the file does not contain a valid record.
        """
        raw = await self._store.async_load()
        return None if raw is None else self.RECORD.from_dict(raw)  # type: ignore[return-value]

    async def async_remove(self) -> None:
        """Delete the file."""
        await self._store.async_remove()
        self._data = None


class ConfigStore(_RecordStore[MowSenseConfig]):
    """All settings.

    Treat ``data`` as read-only and change it only through ``async_update``.
    """

    KEY = STORAGE_KEY_CONFIG
    VERSION = 1
    MIGRATIONS: ClassVar[Mapping[int, Migration]] = {}
    RECORD = MowSenseConfig

    def __init__(self, hass: HomeAssistant) -> None:
        """Create the store without reading it."""
        super().__init__(hass)
        self._lock = asyncio.Lock()
        self._listeners: list[ConfigListener] = []

    async def async_load(self) -> bool:
        """Load the settings. Return False if none were ever saved."""
        self._data = await self._async_read()
        return self._data is not None

    async def async_create(self, config: MowSenseConfig) -> None:
        """Save the first settings of a new install."""
        config = config.validated()
        await self._store.async_save(config.to_dict())
        self._data = config

    async def async_update(
        self, mutator: Callable[[MowSenseConfig], None]
    ) -> MowSenseConfig:
        """Change the settings: validate, save, then notify listeners.

        The mutator edits a copy. If it raises, or the result is not valid, nothing
        changes.
        """
        async with self._lock:
            draft = self.data.validated()
            mutator(draft)
            config = draft.validated()
            await self._store.async_save(config.to_dict())
            self._data = config
            for listener in list(self._listeners):
                listener(config)
            return config

    @callback
    def async_add_listener(self, listener: ConfigListener) -> Callable[[], None]:
        """Call the listener after every change. Returns a function to stop that."""
        self._listeners.append(listener)

        @callback
        def remove() -> None:
            self._listeners.remove(listener)

        return remove


class _LiveStore[RecordT: Record](_RecordStore[RecordT]):
    """Data that MowSense edits in place and then asks to save."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass)
        self._save_pending = False

    async def async_load(self) -> None:
        """Load the data, or start empty."""
        self._data = await self._async_read() or self.RECORD()  # type: ignore[assignment]

    async def async_save(self) -> None:
        """Validate and save now. Use this for changes a restart must not lose."""
        data = self.data.validated().to_dict()
        self._save_pending = False
        await self._store.async_save(data)

    @callback
    def async_schedule_save(self) -> None:
        """Save soon, combining frequent changes. Also saved when HA stops."""

        def serialize() -> dict[str, Any]:
            self._save_pending = False
            return self.data.to_dict()

        self._save_pending = True
        self._store.async_delay_save(serialize, SAVE_DELAY_S)

    async def async_flush(self) -> None:
        """Save now if a scheduled save is still waiting."""
        if self._save_pending:
            await self.async_save()


class StateStore(_LiveStore[MowSenseState]):
    """Growth, wetness, mow records, active session, skips and alerts."""

    KEY = STORAGE_KEY_STATE
    VERSION = 1
    MIGRATIONS: ClassVar[Mapping[int, Migration]] = {}
    RECORD = MowSenseState


class HistoryStore(_LiveStore[MowSenseHistory]):
    """Decision log and metadata of snapshots, references and dataset items."""

    KEY = STORAGE_KEY_HISTORY
    VERSION = 1
    MIGRATIONS: ClassVar[Mapping[int, Migration]] = {}
    RECORD = MowSenseHistory
