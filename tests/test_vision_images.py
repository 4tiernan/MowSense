"""The image pipeline, reference matching and the image stores."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from PIL import Image

from custom_components.mowsense.models import (
    DatasetCategory,
    MowSenseConfig,
    SnapshotMeta,
    Zone,
)
from custom_components.mowsense.store import HistoryStore
from custom_components.mowsense.vision import VisionError
from custom_components.mowsense.vision.checker import prepare
from custom_components.mowsense.vision.dataset import BYTES_PER_MB, DatasetStore
from custom_components.mowsense.vision.images import SnapshotStore
from custom_components.mowsense.vision.preprocess import (
    BORDER_COLOUR,
    MAX_WIDTH,
    annotate,
    make_region,
    mean_brightness,
    open_frame,
    stitch,
)
from custom_components.mowsense.vision.references import (
    ReferenceStore,
    distance,
    fingerprint,
    has_same_aspect,
)

from .lawn import SQUARE, add_camera, decode, encode, picture

NOW = datetime(2026, 6, 3, 2, tzinfo=UTC)
SIZES = [(400, 300), (1600, 1200), (200, 150)]


def _close(pixel: Any, colour: Any, tolerance: int = 6) -> bool:
    return all(abs(a - b) <= tolerance for a, b in zip(pixel, colour, strict=True))


# --- Pipeline ---


@pytest.mark.parametrize("size", SIZES)
def test_polygon_follows_the_resolution(size: tuple[int, int]) -> None:
    """R7 and K5: the same area is selected whatever the camera resolution is."""
    image = picture(size, inside=(200, 200, 200), outside=(0, 0, 0))
    region = make_region(SQUARE, size)
    assert mean_brightness(image, region) == pytest.approx(200, abs=4)
    shares = [side / full for side, full in zip(region.box, size * 2, strict=True)]
    assert shares == pytest.approx([0.25, 0.25, 0.75, 0.75], abs=0.01)
    cropped = annotate(image, region)
    assert cropped.width / size[0] == pytest.approx(0.55, abs=0.02)
    assert cropped.height / size[1] == pytest.approx(0.55, abs=0.02)


def test_outside_is_dimmed_and_the_border_is_drawn() -> None:
    image = Image.new("RGB", (400, 300), (200, 100, 40))
    result = annotate(image, make_region(SQUARE, image.size))
    middle = (result.width // 2, result.height // 2)
    assert _close(result.getpixel(middle), (200, 100, 40))
    assert _close(result.getpixel((1, 1)), (70, 35, 14))  # 35 %
    assert _close(result.getpixel((10, result.height // 2)), BORDER_COLOUR)
    assert image.getpixel((0, 0)) == (200, 100, 40)  # the original is untouched


def test_crop_stays_inside_the_frame() -> None:
    image = picture()
    whole = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    assert annotate(image, make_region(whole, image.size)).size == image.size


def test_exif_rotation_and_formats() -> None:
    image = picture((400, 300))
    exif = Image.Exif()
    exif[0x0112] = 6  # turned by 90 degrees
    frame = open_frame(encode(image, "JPEG", exif=exif))
    assert frame.image.size == (300, 400)
    assert frame.suffix == "jpg"
    assert open_frame(encode(image)).suffix == "png"


@pytest.mark.parametrize(
    "data", [b"", b"no image", encode(picture())[:200], encode(picture(), "TIFF")]
)
def test_unreadable_images(data: bytes) -> None:
    with pytest.raises(VisionError) as error:
        open_frame(data)
    assert error.value.code == "image_unreadable"


@pytest.mark.parametrize("size", [*SIZES, (4000, 300), (300, 3000), (20, 20)])
def test_stitched_width(size: tuple[int, int]) -> None:
    alone = decode(stitch(picture(size), None))
    both = decode(stitch(picture(size), picture((800, 600))))
    assert alone.width <= MAX_WIDTH
    assert both.width <= MAX_WIDTH
    assert both.width > 400


def test_stitched_order() -> None:
    red, blue = (Image.new("RGB", (400, 300), name) for name in ("red", "blue"))
    result = decode(stitch(blue, red))
    middle = result.height // 2
    assert _close(result.getpixel((result.width // 4, middle)), (255, 0, 0))
    assert _close(result.getpixel((result.width * 3 // 4, middle)), (0, 0, 255))


def test_prepare_low_light() -> None:
    """Only the polygon counts: bright surroundings do not help."""
    dark = encode(picture(inside=(30, 30, 30), outside=(255, 255, 255)))
    prepared = prepare(dark, SQUARE, [], 40)
    assert prepared.stitched is None
    assert prepared.brightness == pytest.approx(30, abs=6)
    bright = encode(picture(inside=(60, 60, 60), outside=(0, 0, 0)))
    assert prepare(bright, SQUARE, [], 40).stitched is not None


# --- Matching ---


def test_outside_pixels_do_not_matter(tmp_path: Path) -> None:
    """R15: the same reference with the same distances, whatever is outside."""
    shades = [(60, 90, 50), (90, 160, 80), (150, 220, 140)]
    region = make_region(SQUARE, (400, 300))

    def prints(outside: tuple[int, int, int]) -> list[Any]:
        found = []
        for shade in shades:
            image = Image.new("RGB", (400, 300), outside)
            image.paste(picture(inside=shade, toy=True), mask=region.mask)
            found.append(fingerprint(image, region))
        return found

    assert prints((0, 0, 0)) == prints((255, 255, 255)) == prints((9, 99, 200))

    paths = []
    for index, shade in enumerate(shades):
        paths.append(tmp_path / f"{index}.png")
        paths[-1].write_bytes(encode(picture(inside=shade, outside=(0, 0, 0))))
    for outside in ((0, 0, 0), (255, 255, 255), (150, 220, 140)):
        frame = encode(picture(inside=(95, 165, 85), outside=outside))
        assert prepare(frame, SQUARE, paths, 0).reference_index == 1


def test_distance_sees_brightness_and_pattern() -> None:
    region = make_region(SQUARE, (400, 300))
    plain = fingerprint(picture(), region)
    assert distance(plain, plain) == 0
    darker = fingerprint(picture(inside=(45, 80, 40)), region)
    toy = fingerprint(picture(toy=True), region)
    assert distance(plain, toy) > 1
    assert distance(plain, darker) > distance(plain, toy)
    assert distance(plain, toy) == pytest.approx(distance(toy, plain))


def test_references_that_cannot_be_compared(tmp_path: Path) -> None:
    """Another resolution is fine; another shape, or a broken file, is skipped."""
    wide, broken, small = (tmp_path / name for name in ("w.png", "b.png", "s.png"))
    wide.write_bytes(encode(picture((640, 360))))
    broken.write_bytes(b"x")
    small.write_bytes(encode(picture((200, 150), inside=(10, 10, 10))))
    frame = encode(picture())
    missing = tmp_path / "gone.png"
    prepared = prepare(frame, SQUARE, [wide, broken, missing, small], 0)
    assert prepared.reference_index == 3
    assert prepare(frame, SQUARE, [wide, broken], 0).reference_index is None
    assert has_same_aspect((1920, 1080), (1280, 720))
    assert not has_same_aspect((1920, 1080), (640, 480))


# --- Stores ---


@pytest.fixture
async def history(hass: HomeAssistant, hass_storage: dict[str, Any]) -> HistoryStore:
    store = HistoryStore(hass)
    await store.async_load()
    return store


@pytest.fixture
def zone(config: MowSenseConfig) -> Zone:
    add_camera(config.zones[0])
    return config.zones[0]


def _names(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


async def test_references_are_raw_and_replaced(
    hass: HomeAssistant, media_root: Path, history: HistoryStore, zone: Zone
) -> None:
    store = ReferenceStore(hass, history)

    async def add(grey: int) -> bytes:
        data = encode(picture(inside=(grey, grey, grey)))
        await store.async_add(zone, data, suffix="png", size=(400, 300), at=NOW)
        return data

    frames = [await add(grey) for grey in (40, 90, 140, 190)]
    first = store.records("front")[0]
    assert await store.async_read(first) == [frames[0]]  # byte for byte
    assert (first.width, first.height) == (400, 300)

    ids = [item.id for item in store.records()]
    assert await store.async_pin(ids[1], True)
    await add(100)  # most like the second, which is pinned, and then the third
    left = [item.id for item in store.records()]
    assert left[:3] == [ids[0], ids[1], ids[3]]
    assert len(left) == 4
    assert len(_names(media_root)) == 4

    for item_id in left:
        await store.async_pin(item_id, True)
    with pytest.raises(VisionError) as error:
        await add(120)
    assert error.value.code == "references_pinned"
    assert not await store.async_pin("nonsense", True)
    assert [item.id for item in store.records()] == left
    assert history.data.validated() == history.data


async def test_dataset_cap_removes_the_oldest(
    hass: HomeAssistant, media_root: Path, history: HistoryStore
) -> None:
    store = DatasetStore(hass, history)

    async def add(days: int, category: DatasetCategory) -> None:
        await store.async_add(
            "front",
            category,
            raw=b"r" * (BYTES_PER_MB // 2 - 10),
            stitched=b"s" * 10,
            suffix="jpg",
            at=NOW + timedelta(days=days),
            max_mb=1,
        )

    for day, category in enumerate(DatasetCategory):
        await add(day, category)
    assert [item.category for item in store.records()] == ["obstacle", "false_positive"]
    folders = {name.split("/")[1] for name in _names(media_root)}
    assert folders == {"obstacle", "false_positive"}
    assert len(_names(media_root)) == 4  # both files of the oldest are gone


async def test_interrupted_deletion_is_finished(
    hass: HomeAssistant, media_root: Path, history: HistoryStore
) -> None:
    """Files from an earlier install, which have no record, are left alone."""
    store = DatasetStore(hass, history)
    for _ in range(2):
        await store.async_add(
            "front",
            DatasetCategory.CLEAN,
            raw=b"r",
            stitched=b"s",
            suffix="jpg",
            at=NOW,
            max_mb=1,
        )
    earlier = media_root / "dataset" / "clean" / "earlier.jpg"
    earlier.write_bytes(b"x")
    gone, kept = store.records()

    with patch(
        "custom_components.mowsense.vision.images._remove", side_effect=PermissionError
    ):
        await store.async_delete({gone.id})
    assert store.records() == [kept]
    assert len(_names(media_root)) == 5
    await history.async_load()  # what was saved before the "restart"
    await store.async_finish_deletions()
    assert [item.id for item in history.data.dataset] == [kept.id]
    assert _names(media_root) == {
        "dataset/clean/earlier.jpg",
        f"dataset/clean/{kept.raw_file}",
        f"dataset/clean/{kept.stitched_file}",
    }


def _snapshot(name: str, days_ago: int, zone_id: str = "front") -> SnapshotMeta:
    return SnapshotMeta(
        id=name,
        zone_id=zone_id,
        taken_at=NOW - timedelta(days=days_ago),
        raw_file=f"{name}.png",
        stitched_file=f"{name}_stitched.jpg",
    )


async def test_last_check_survives(
    hass: HomeAssistant, media_root: Path, history: HistoryStore
) -> None:
    store = SnapshotStore(hass, history)
    await store.async_add(_snapshot("old", 31), b"raw", b"old")
    await store.async_add(_snapshot("new", 1), b"raw", b"new")
    await store.async_expire(NOW, 30)
    assert [item.id for item in store.records()] == ["new"]
    assert _names(media_root) == {
        "history/new.png",
        "history/new_stitched.jpg",
        "last_check/front.jpg",
    }
    await store.async_delete({"new"})
    assert _names(media_root) == {"last_check/front.jpg"}
    assert store.last_check_path("front").read_bytes() == b"new"


async def test_zone_ids_cannot_leave_the_folder(
    hass: HomeAssistant, media_root: Path, history: HistoryStore
) -> None:
    store = SnapshotStore(hass, history)
    for zone_id in ("../../evil", "a/b", ".."):
        path = store.last_check_path(zone_id)
        assert path.resolve().parent == (media_root / "last_check").resolve()


async def test_failed_write_leaves_nothing(
    hass: HomeAssistant, media_root: Path, history: HistoryStore
) -> None:
    store = SnapshotStore(hass, history)
    (media_root / "history" / "x_stitched.jpg").mkdir(parents=True)
    with pytest.raises(IsADirectoryError):
        await store.async_add(_snapshot("x", 0), b"raw", b"stitched")
    assert store.records() == []
    assert _names(media_root / "history") == set()
