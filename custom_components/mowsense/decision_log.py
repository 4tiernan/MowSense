"""The decision log: evaluations, commands, session changes and events."""

from datetime import timedelta
from typing import Any

from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from .models import DecisionLogEntry, LogKind
from .store import ConfigStore, HistoryStore


class DecisionLog:
    """Writes log entries and drops expired ones.

    ``data`` must not contain tokens, full URLs or coordinates.
    """

    def __init__(self, config: ConfigStore, history: HistoryStore) -> None:
        """Write to the history store, with the retention from the settings."""
        self._config = config
        self._history = history

    @callback
    def add(
        self,
        kind: LogKind,
        code: str,
        *,
        zone_id: str | None = None,
        session_id: str | None = None,
        simulated: bool = False,
        data: dict[str, Any] | None = None,
    ) -> None:
        """Add an entry with the current time."""
        self._history.data.log.append(
            DecisionLogEntry(
                at=dt_util.utcnow(),
                kind=kind,
                code=code,
                zone_id=zone_id,
                session_id=session_id,
                simulated=simulated,
                data=data or {},
            )
        )
        self._history.async_schedule_save()

    @callback
    def prune(self) -> None:
        """Drop entries that are older than the history retention."""
        days = self._config.data.retention.history_days
        oldest = dt_util.utcnow() - timedelta(days=days)
        log = self._history.data.log
        if log and log[0].at < oldest:  # entries are in order of time
            self._history.data.log = [item for item in log if item.at >= oldest]
            self._history.async_schedule_save()
