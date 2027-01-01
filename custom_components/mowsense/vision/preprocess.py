"""The image pipeline of spec section 12. Blocking: run it in an executor."""

from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from typing import Final

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps, ImageStat

from ..models import Point
from . import VisionError

DIMMED: Final = 0.35  # brightness outside the polygon
MARGIN: Final = 0.05  # around the polygon, as a share of its size
MAX_WIDTH: Final = 1600
JPEG_QUALITY: Final = 90
REFERENCE_LABEL: Final = "CLEAN REFERENCE"
CURRENT_LABEL: Final = "CURRENT FRAME"
BORDER_COLOUR: Final = (255, 214, 0)

_FORMATS: Final = ("JPEG", "PNG", "WEBP", "GIF", "BMP")
_SUFFIXES: Final = {"JPEG": "jpg", "MPO": "jpg"}
_LABEL_HEIGHT: Final = 34
_LABEL_SIZE: Final = 22
_MIN_PANEL_WIDTH: Final = 240  # so that the label fits
_GAP: Final = 8


@dataclass(frozen=True, slots=True)
class Frame:
    """A decoded camera frame, turned the right way up."""

    image: Image.Image
    suffix: str  # file name extension of the original data


@dataclass(frozen=True, slots=True)
class Region:
    """A zone's polygon on frames of one size."""

    points: list[tuple[float, float]]  # in pixels
    mask: Image.Image  # 255 inside the polygon and 0 outside
    box: tuple[int, int, int, int]


def open_frame(data: bytes) -> Frame:
    """Decode an image and apply its EXIF rotation."""
    try:
        with Image.open(BytesIO(data), formats=_FORMATS) as source:
            kind = source.format or "JPEG"
            image = ImageOps.exif_transpose(source).convert("RGB")
    except Exception as err:  # Pillow raises many types for broken files
        raise VisionError("image_unreadable") from err
    return Frame(image, _SUFFIXES.get(kind, kind.lower()))


def make_region(polygon: Sequence[Point], size: tuple[int, int]) -> Region:
    """Scale a normalised polygon to the size of a frame."""
    width, height = size
    points = [(x * (width - 1), y * (height - 1)) for x, y in polygon]
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    box = mask.getbbox()
    if box is None:
        raise VisionError("polygon_empty")
    return Region(points, mask, box)


def mean_brightness(image: Image.Image, region: Region) -> float:
    """Return the mean brightness inside the polygon, from 0 to 255."""
    return ImageStat.Stat(image.convert("L"), region.mask).mean[0]


def annotate(image: Image.Image, region: Region) -> Image.Image:
    """Dim everything outside the polygon, draw its border and crop to it."""
    dimmed = ImageEnhance.Brightness(image).enhance(DIMMED)
    result = Image.composite(image, dimmed, region.mask)
    ImageDraw.Draw(result).line(
        [*region.points, *region.points[:2]],  # the second point closes the corner
        fill=BORDER_COLOUR,
        width=max(2, round(min(image.size) / 300)),
        joint="curve",
    )
    left, top, right, bottom = region.box
    across, down = round((right - left) * MARGIN), round((bottom - top) * MARGIN)
    return result.crop(
        (
            max(0, left - across),
            max(0, top - down),
            min(image.width, right + across),
            min(image.height, bottom + down),
        )
    )


def preview(data: bytes, polygon: Sequence[Point]) -> tuple[bytes, tuple[int, int]]:
    """Return a frame as JPEG, masked if there is a polygon, and its original size."""
    image = open_frame(data).image
    size = image.size
    if polygon:
        image = annotate(image, make_region(polygon, size))
    image.thumbnail((MAX_WIDTH, MAX_WIDTH))
    output = BytesIO()
    image.save(output, "JPEG", quality=JPEG_QUALITY)
    return output.getvalue(), size


def stitch(current: Image.Image, reference: Image.Image | None) -> bytes:
    """Put the clean reference and the current frame side by side, with labels."""
    panels = [(CURRENT_LABEL, current)]
    if reference is not None:
        panels.insert(0, (REFERENCE_LABEL, reference))
    limit = (MAX_WIDTH - _GAP * (len(panels) - 1)) // len(panels)
    height = max(
        1,
        int(min(min(p.height, limit * p.height / p.width) for _, p in panels)),
    )
    widths = [
        min(limit, max(1, round(p.width * height / p.height))) for _, p in panels
    ]
    slots = [max(width, _MIN_PANEL_WIDTH) for width in widths]
    canvas = Image.new(
        "RGB", (sum(slots) + _GAP * (len(slots) - 1), height + _LABEL_HEIGHT)
    )
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(_LABEL_SIZE)
    left = 0
    for (label, panel), width, slot in zip(panels, widths, slots, strict=True):
        draw.text((left + 6, 4), label, fill=(255, 255, 255), font=font)
        resized = panel.resize((width, height), Image.Resampling.LANCZOS)
        canvas.paste(resized, (left, _LABEL_HEIGHT))
        left += slot + _GAP
    output = BytesIO()
    canvas.save(output, "JPEG", quality=JPEG_QUALITY)
    return output.getvalue()
