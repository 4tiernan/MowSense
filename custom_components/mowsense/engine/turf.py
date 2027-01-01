"""Turf presets and the growth target (spec section 6)."""

from typing import Final, NamedTuple

from ..models import Exposure, TurfPreset, TurfSettings

TARGET_RATIO: Final = 0.3
TARGET_WARNING_RATIO: Final = 0.5


class PresetValues(NamedTuple):
    """Starting estimates for a grass type."""

    t_base: float
    t_opt: float
    t_max: float
    peak_mm_per_day: float
    target_cut_height_mm: float


PRESETS: Final[dict[TurfPreset, PresetValues]] = {
    TurfPreset.KENTUCKY_BLUEGRASS: PresetValues(4, 20, 33, 4.0, 65),
    TurfPreset.PERENNIAL_RYEGRASS: PresetValues(4, 20, 33, 5.5, 55),
    TurfPreset.TALL_FESCUE: PresetValues(5, 22, 35, 5.5, 75),
    TurfPreset.FINE_FESCUE: PresetValues(4, 18, 31, 3.0, 65),
    TurfPreset.COOL_SEASON_MIX: PresetValues(4, 20, 33, 4.5, 65),
    TurfPreset.BERMUDA: PresetValues(12, 31, 42, 5.0, 30),
    TurfPreset.ZOYSIA: PresetValues(12, 30, 41, 2.5, 40),
    TurfPreset.ST_AUGUSTINE: PresetValues(12, 30, 40, 4.5, 60),
    TurfPreset.KIKUYU: PresetValues(9, 27, 39, 7.0, 45),
    TurfPreset.CENTIPEDE: PresetValues(13, 30, 40, 2.0, 45),
}

# Share of full sunlight that reaches the grass.
EXPOSURE_FACTORS: Final[dict[Exposure, float]] = {
    Exposure.FULL_SUN: 1.0,
    Exposure.PART_SHADE: 0.7,
    Exposure.SHADE: 0.4,
}


def turf_from_preset(preset: TurfPreset) -> TurfSettings:
    """Return editable settings for a preset. ``CUSTOM`` has no values of its own."""
    return TurfSettings(preset=preset, **PRESETS[preset]._asdict())


def growth_target_mm(turf: TurfSettings) -> float:
    """Return the growth at which a zone is due."""
    if turf.growth_target_mm is not None:
        return turf.growth_target_mm
    return TARGET_RATIO * turf.target_cut_height_mm


def growth_target_too_high(turf: TurfSettings) -> bool:
    """Return whether one cut would remove more than a third of the leaf."""
    return growth_target_mm(turf) > TARGET_WARNING_RATIO * turf.target_cut_height_mm
