"""Runs obstacle checks, one at a time, from the camera to a verdict.

Every step has a time limit. Whatever goes wrong, a check returns an outcome, and the
coordinator applies the zone's failure policy to it.
"""

import asyncio
import logging
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final

from homeassistant.components.camera import async_get_image
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..models import DatasetCategory, Point, SnapshotMeta, StartType, Zone, new_id
from ..store import ConfigStore, HistoryStore
from . import (
    VisionError,
    VisionOutcome,
    VisionProvider,
    VisionRequest,
    VisionResult,
    VisionStatus,
)
from .dataset import DatasetStore
from .images import SnapshotStore
from .ollama import ATTEMPTS, REQUEST_TIMEOUT_S, OllamaProvider
from .preprocess import (
    annotate,
    make_region,
    mean_brightness,
    open_frame,
    preview,
    stitch,
)
from .references import ReferenceStore, compare

_LOGGER = logging.getLogger(__name__)

CAMERA_TIMEOUT_S: Final = 10
PROVIDER_LIMIT_S: Final = ATTEMPTS * REQUEST_TIMEOUT_S + 5
# From getting the lock to the answer: the camera, the images and both attempts.
CHECK_LIMIT_S: Final = PROVIDER_LIMIT_S + 45
STORE_LIMIT_S: Final = 30
TEST_WAIT_S: Final = 300


class CheckQueue:
    """The shared lock. Checks go ahead of a waiting test, of which there is one."""

    def __init__(self) -> None:
        """Start free."""
        self._held = False
        self._checks: deque[asyncio.Future[None]] = deque()
        self._tests: deque[asyncio.Future[None]] = deque()

    @property
    def held(self) -> bool:
        """Whether someone has the lock."""
        return self._held

    @property
    def test_waiting(self) -> bool:
        """Whether a test waits for the lock."""
        return bool(self._tests)

    async def acquire(self, *, test: bool = False) -> None:
        """Wait for the lock. ``release`` must follow."""
        queue = self._tests if test else self._checks
        if not self._held:
            self._held = True
            return
        turn = asyncio.get_running_loop().create_future()
        queue.append(turn)
        try:
            await turn
        except asyncio.CancelledError:
            if turn in queue:
                queue.remove(turn)
            elif turn.done() and not turn.cancelled():
                self.release()  # it was this one's turn just now
            raise

    def release(self) -> None:
        """Hand the lock to the next one."""
        for queue in (self._checks, self._tests):
            while queue:
                turn = queue.popleft()
                if not turn.done():
                    turn.set_result(None)  # the lock stays held, by the next one
                    return
        self._held = False


@dataclass(frozen=True, slots=True, kw_only=True)
class Prepared:
    """A frame that is ready to be evaluated."""

    suffix: str
    size: tuple[int, int]
    brightness: float
    stitched: bytes | None  # None if the frame is too dark
    reference_index: int | None


def prepare(
    data: bytes,
    polygon: Sequence[Point],
    references: Sequence[Path],
    min_brightness: float,
) -> Prepared:
    """Run the image pipeline. Blocking: run it in an executor."""
    frame = open_frame(data)
    size = frame.image.size
    region = make_region(polygon, size)
    brightness = mean_brightness(frame.image, region)
    stitched = index = None
    if brightness >= min_brightness:
        found = compare(frame, polygon, references)
        usable = [(item[0], i) for i, item in enumerate(found) if item is not None]
        reference = None
        if usable:
            _, index = min(usable)
            image = found[index][1].image  # type: ignore[index]
            reference = annotate(image, make_region(polygon, image.size))
        stitched = stitch(annotate(frame.image, region), reference)
    return Prepared(
        suffix=frame.suffix,
        size=size,
        brightness=brightness,
        stitched=stitched,
        reference_index=index,
    )


def judge(result: VisionResult, threshold: float) -> VisionStatus:
    """Apply the section 12 rules: only a confident and empty "clear" passes."""
    if result.clear and not result.objects and result.confidence >= threshold:
        return VisionStatus.CLEAR
    return VisionStatus.OBSTACLE


@dataclass(slots=True)
class CheckRun:
    """One pass through the pipeline."""

    status: VisionStatus = VisionStatus.FAILED
    error: str | None = None
    raw: bytes | None = None
    prepared: Prepared | None = None
    result: VisionResult | None = None

    @property
    def stitched(self) -> bytes | None:
        """The image that was evaluated, if any."""
        return self.prepared.stitched if self.prepared else None

    def details(self) -> dict[str, Any]:
        """Return the verdict as plain data."""
        details: dict[str, Any] = {"status": self.status.value}
        if self.error:
            details["error"] = self.error
        if self.result:
            details |= {
                "confidence": self.result.confidence,
                "objects": list(self.result.objects),
                "provider": self.result.provider,
                "model": self.result.model,
                "latency_ms": self.result.latency_ms,
            }
        return details


class VisionChecker:
    """Implements ``VisionGate`` and everything else that needs the camera."""

    def __init__(
        self,
        hass: HomeAssistant,
        config: ConfigStore,
        history: HistoryStore,
        sun_elevation: Callable[[datetime], float],
    ) -> None:
        """Create the checker and its image stores."""
        self._hass = hass
        self._config = config
        self._sun_elevation = sun_elevation
        self._queue = CheckQueue()
        self.snapshots = SnapshotStore(hass, history)
        self.references = ReferenceStore(hass, history)
        self.dataset = DatasetStore(hass, history)

    # --- Checks ---

    def _provider(self) -> VisionProvider:
        settings = self._config.data.ollama
        if not settings.url or not settings.model:
            raise VisionError("not_configured")
        return OllamaProvider(self._hass, settings.url, settings.model)

    async def async_check(self, zone_id: str, _start_type: StartType) -> VisionOutcome:
        """Check a zone before a start and keep the evaluated image."""
        zone = next((z for z in self._config.data.zones if z.id == zone_id), None)
        if zone is None:
            return VisionOutcome(
                status=VisionStatus.FAILED, data={"error": "unknown_zone"}
            )
        run = CheckRun()
        if self._is_sun_low(zone):
            run.status, run.error = VisionStatus.LOW_LIGHT, "low_light"
        else:
            await self._queue.acquire()
            try:
                await self._async_run(zone, run)
            finally:
                self._queue.release()
        snapshot_id = await self._async_keep(zone, run)
        data = run.details()
        if snapshot_id:
            data["snapshot_id"] = snapshot_id
        return VisionOutcome(
            status=run.status, data=data, result=run.result, snapshot_id=snapshot_id
        )

    async def async_test(
        self, zone: Zone, on_state: Callable[[str], None] | None = None
    ) -> CheckRun:
        """Run the whole pipeline without keeping or changing anything.

        ``on_state`` hears ``queued`` and ``running``. Raises HomeAssistantError if the
        zone has no camera or the test has to be tried again later.
        """
        self._require_setup(zone)
        report = on_state or (lambda _state: None)
        if self._queue.test_waiting:
            raise _error("vision_busy")
        if self._is_sun_low(zone):
            return CheckRun(status=VisionStatus.LOW_LIGHT, error="low_light")
        if self._queue.held:
            report("queued")
        run = CheckRun()
        try:
            async with asyncio.timeout(TEST_WAIT_S):
                await self._queue.acquire(test=True)
        except TimeoutError:
            raise _error("vision_busy") from None
        try:
            report("running")
            await self._async_run(zone, run)
        finally:
            self._queue.release()
        return run

    def _is_sun_low(self, zone: Zone) -> bool:
        return self._sun_elevation(dt_util.utcnow()) < zone.vision.min_sun_elevation

    async def _async_run(self, zone: Zone, run: CheckRun) -> None:
        """Fill in the run. Only being cancelled can stop this from returning."""
        try:
            async with asyncio.timeout(CHECK_LIMIT_S):
                provider = self._provider()
                run.raw = await self._async_get_frame(zone.camera_entity_id)
                run.prepared = await self._async_prepare(
                    zone, run.raw, zone.vision.min_brightness
                )
                if run.prepared.stitched is None:
                    run.status, run.error = VisionStatus.LOW_LIGHT, "low_light"
                    return
                deadline = asyncio.get_running_loop().time() + PROVIDER_LIMIT_S
                run.result = await provider.async_evaluate(
                    VisionRequest(
                        images=(run.prepared.stitched,),
                        zone_name=zone.name,
                        has_reference=run.prepared.reference_index is not None,
                        deadline=deadline,
                    )
                )
                run.status = judge(run.result, zone.vision.confidence_threshold)
        except VisionError as err:
            run.error = err.code
        except TimeoutError:
            run.error = "timeout"
        except Exception as err:  # never leave a check without an outcome
            _LOGGER.warning("An obstacle check failed: %s", type(err).__name__)
            run.error = "unexpected"

    async def _async_get_frame(self, camera_entity_id: str | None) -> bytes:
        try:
            image = await async_get_image(
                self._hass, camera_entity_id or "", CAMERA_TIMEOUT_S
            )
        except HomeAssistantError as err:
            # The camera helper turns a cancellation into this error. Ours must win,
            # or a check that was called off would count as failed.
            task = asyncio.current_task()
            if task and task.cancelling():
                raise asyncio.CancelledError from err
            raise VisionError("camera_failed") from err
        return image.content

    async def _async_prepare(
        self, zone: Zone, raw: bytes, min_brightness: float
    ) -> Prepared:
        references = self.references.records(zone.id)
        paths = [path for item in references for path in self.references.paths(item)]
        return await self._hass.async_add_executor_job(
            prepare, raw, zone.polygon, paths, min_brightness
        )

    async def _async_keep(self, zone: Zone, run: CheckRun) -> str | None:
        """Keep the evaluated image. Failing to do so does not change the verdict."""
        if run.raw is None or run.prepared is None or run.stitched is None:
            return None
        item_id, result = new_id(), run.result
        record = SnapshotMeta(
            id=item_id,
            zone_id=zone.id,
            taken_at=dt_util.utcnow(),
            raw_file=f"{item_id}.{run.prepared.suffix}",
            stitched_file=f"{item_id}_stitched.jpg",
            clear=None if result is None else run.status is VisionStatus.CLEAR,
        )
        if result:
            record.confidence = result.confidence
            record.objects = list(result.objects)
            record.reasoning = result.reasoning
            record.provider, record.model = result.provider, result.model
            record.latency_ms = result.latency_ms
        try:
            async with asyncio.timeout(STORE_LIMIT_S):
                await self.snapshots.async_add(record, run.raw, run.stitched)
        except Exception as err:
            _LOGGER.warning("Could not keep a snapshot: %s", type(err).__name__)
            return None
        return item_id

    async def async_preview(
        self, camera_entity_id: str, polygon: Sequence[Point]
    ) -> tuple[bytes, tuple[int, int]]:
        """Return a new frame and the size of the original, for drawing a polygon.

        With a polygon, the picture is masked as the model would see it. Nothing is
        kept. Raises HomeAssistantError.
        """
        try:
            raw = await self._async_get_frame(camera_entity_id)
            return await self._hass.async_add_executor_job(preview, raw, polygon)
        except VisionError as err:
            known = ("camera_failed", "image_unreadable", "polygon_empty")
            raise _error(err.code if err.code in known else "camera_failed") from err

    # --- Clean frames ---

    @staticmethod
    def _require_setup(zone: Zone) -> None:
        if zone.camera_entity_id is None or not zone.polygon:
            raise _error("vision_not_set_up")

    async def async_capture_reference(self, zone: Zone) -> None:
        """Save the current frame as a clean reference. Raises HomeAssistantError."""
        self._require_setup(zone)
        try:
            raw = await self._async_get_frame(zone.camera_entity_id)
            prepared = await self._async_prepare(zone, raw, 0)
            await self._async_add_reference(zone, raw, prepared.suffix, prepared.size)
            await self._async_add_to_dataset(
                zone.id,
                DatasetCategory.CLEAN,
                [raw, prepared.stitched or b""],
                prepared.suffix,
            )
        except VisionError as err:
            known = ("camera_failed", "image_unreadable", "references_pinned")
            code = err.code if err.code in known else "image_not_saved"
            raise _error(code) from err
        except OSError as err:
            raise _error("image_not_saved") from err

    async def async_save_as_clean(self, snapshot_id: str | None) -> bool:
        """Save an evaluated frame that turned out to be clean.

        Returns whether it became a reference too, which pinned ones can prevent.
        Raises VisionError or OSError if it could not be saved.
        """
        snapshot = self.snapshots.get(snapshot_id) if snapshot_id else None
        zones = self._config.data.zones
        zone = next((z for z in zones if snapshot and z.id == snapshot.zone_id), None)
        if snapshot is None or zone is None:
            raise VisionError("image_missing")
        contents = await self.snapshots.async_read(snapshot)
        frame = await self._hass.async_add_executor_job(open_frame, contents[0])
        earlier, snapshot.feedback = snapshot.feedback, DatasetCategory.FALSE_POSITIVE
        try:
            await self._async_add_to_dataset(
                zone.id, DatasetCategory.FALSE_POSITIVE, contents, frame.suffix
            )
        except OSError:
            snapshot.feedback = earlier
            raise
        try:
            await self._async_add_reference(
                zone, contents[0], frame.suffix, frame.image.size
            )
        except VisionError as err:
            if err.code != "references_pinned":
                raise
            return False
        return True

    async def async_confirm(self, snapshot_id: str) -> DatasetCategory:
        """Save an evaluated frame whose result was correct. Raises HomeAssistantError.

        Each snapshot takes one answer, so that the dataset gets no copies.
        """
        snapshot = self.snapshots.get(snapshot_id)
        if snapshot is None:
            raise _error("unknown_snapshot")
        if snapshot.clear is None:
            raise _error("no_result")
        if snapshot.feedback is not None:
            raise _error("feedback_given")
        category = DatasetCategory.CLEAN if snapshot.clear else DatasetCategory.OBSTACLE
        snapshot.feedback = category  # before anything waits
        try:
            contents = await self.snapshots.async_read(snapshot)
            await self._async_add_to_dataset(
                snapshot.zone_id,
                category,
                contents,
                snapshot.raw_file.rpartition(".")[2],
            )
        except OSError as err:
            snapshot.feedback = None
            raise _error("image_not_saved") from err
        return category

    async def _async_add_reference(
        self, zone: Zone, raw: bytes, suffix: str, size: tuple[int, int]
    ) -> None:
        await self.references.async_add(
            zone, raw, suffix=suffix, size=size, at=dt_util.utcnow()
        )

    async def _async_add_to_dataset(
        self,
        zone_id: str,
        category: DatasetCategory,
        contents: list[bytes],
        suffix: str,
    ) -> None:
        raw, stitched = contents
        await self.dataset.async_add(
            zone_id,
            category,
            raw=raw,
            stitched=stitched,
            suffix=suffix,
            at=dt_util.utcnow(),
            max_mb=self._config.data.retention.dataset_max_mb,
        )

    # --- Housekeeping ---

    async def async_finish_deletions(self) -> None:
        """Delete what a restart left behind half deleted."""
        for store in (self.snapshots, self.references, self.dataset):
            await store.async_finish_deletions()

    async def async_apply_retention(self) -> None:
        """Delete images that are too old or too many. References always stay."""
        limits = self._config.data.retention
        await self.snapshots.async_expire(dt_util.utcnow(), limits.history_days)
        await self.dataset.async_enforce_cap(limits.dataset_max_mb)


def _error(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)
