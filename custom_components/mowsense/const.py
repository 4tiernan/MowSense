"""Constants for MowSense. This module must not import Home Assistant."""

from enum import StrEnum
from typing import Final

DOMAIN: Final = "mowsense"
NAME: Final = "MowSense"

# Keys of the values the config flow hands to the first setup. They are copied
# into the config store once and never read as settings again.
CONF_MOWER_ENTITY_ID: Final = "mower_entity_id"
CONF_WEATHER_SOURCE: Final = "weather_source"
CONF_WEATHER_ENTITY_ID: Final = "weather_entity_id"
CONF_OLLAMA_URL: Final = "ollama_url"

STORAGE_KEY_CONFIG: Final = "mowsense.config"
STORAGE_KEY_STATE: Final = "mowsense.state"
STORAGE_KEY_HISTORY: Final = "mowsense.history"

# Image folders below <config>/mowsense/.
MEDIA_DIR: Final = "mowsense"
DIR_HISTORY: Final = "history"
DIR_REFERENCES: Final = "references"
DIR_DATASET: Final = "dataset"
DIR_LAST_CHECK: Final = "last_check"

ISSUE_CONFIG_MISSING: Final = "config_missing"

STATUS_READY: Final = "ready"  # status of a zone that nothing blocks


class SwitchName(StrEnum):
    """Switches that the command facade can set."""

    DRY_RUN = "dry_run"
    MASTER_ENABLE = "master_enable"
    VACATION_PAUSE = "vacation_pause"
    AUTO_MOW = "auto_mow"  # of one zone


class BlockerReason(StrEnum):
    """Stable names of the checks that can block a mow (spec section 8)."""

    MASTER_DISABLED = "master_disabled"
    VACATION_PAUSED = "vacation_paused"
    AUTO_MOW_OFF = "auto_mow_off"
    START_ACTION_MISSING = "start_action_missing"
    SKIPPED_TODAY = "skipped_today"
    STOPPED_BY_PERSON = "stopped_by_person"
    OBSTACLE_BLOCKED_TODAY = "obstacle_blocked_today"
    VISION_FAILED_TODAY = "vision_failed_today"
    PARTIAL_MOW_TODAY = "partial_mow_today"
    GROWTH_BELOW_TARGET = "growth_below_target"
    MIN_INTERVAL = "min_interval"
    OUTSIDE_WINDOW = "outside_window"
    BLOCKOUT = "blockout"
    WOULD_OVERRUN_BLOCKOUT = "would_overrun_blockout"
    PRODUCT_COUNTDOWN = "product_countdown"
    WET_LAWN = "wet_lawn"
    RAINING = "raining"
    RAIN_FORECAST = "rain_forecast"
    FROST = "frost"
    WEATHER_STALE = "weather_stale"
    OCCUPIED = "occupied"
    OCCUPANCY_SENSOR_UNAVAILABLE = "occupancy_sensor_unavailable"
    SESSION_ACTIVE = "session_active"
    MOWER_NOT_DOCKED = "mower_not_docked"
    MOWER_UNAVAILABLE = "mower_unavailable"
    BATTERY_LOW = "battery_low"
    BATTERY_SENSOR_UNAVAILABLE = "battery_sensor_unavailable"
    VISION_PENDING = "vision_pending"
    LOW_LIGHT = "low_light"
    PASSAGE_NOT_CONFIRMED = "passage_not_confirmed"
