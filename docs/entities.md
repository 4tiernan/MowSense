# Entities and services

MowSense creates one device for itself and one for each zone. Entity IDs start with the name that the zone had when you added it. This page uses `front_lawn` as the example. Renaming a zone keeps its entity IDs, and deleting it removes its entities.

On dashboards, entities follow the normal permissions of Home Assistant, so users who are not administrators can press the mow buttons there.

## For all zones

| Entity | Meaning |
|---|---|
| `switch.mowsense_dry_run` | Mows are only simulated |
| `switch.mowsense_master_enable` | Off stops every mow except Just Mow |
| `switch.mowsense_vacation_pause` | On stops every mow except Just Mow |
| `binary_sensor.mowsense_any_obstacle` | On if the latest check of any zone found an obstacle. Unknown if a zone with a camera has no valid result. The attribute `zones` lists the zones with obstacles |

## For each zone

| Entity | Meaning |
|---|---|
| `switch.front_lawn_auto_mow` | Automatic mowing. Cannot be turned on without a start action |
| `binary_sensor.front_lawn_ready_to_mow` | On when every scheduled check passes right now |
| `binary_sensor.front_lawn_obstacle_detected` | The latest obstacle check. Unknown before the first check and after a failed one |
| `sensor.front_lawn_status` | The first reason why the zone is not mowed, or `ready`. See [the list of reasons](troubleshooting.md#reasons) |
| `sensor.front_lawn_wetness_score` | Estimated wetness of the grass, from 0 to 100 |
| `sensor.front_lawn_predicted_growth_mm` | Predicted growth since the last full mow |
| `image.front_lawn_last_check` | The picture of the latest obstacle check |
| `button.front_lawn_force_mow_bypass_weather` | Mow now, without the weather and growth checks |
| `button.front_lawn_force_mow_bypass_all` | Mow now, also without the obstacle check and the don't-mow countdown |
| `button.front_lawn_just_mow` | Send only the start action. Does not open passages |
| `button.front_lawn_mark_clean_reference` | Save the current picture as a clean reference. Never starts a mow |
| `button.front_lawn_reset_growth` | Treat the zone as mowed now |

[Ways to start a mow](zones.md#ways-to-start-a-mow) lists what each button still checks. The buttons do not ask for confirmation, unlike those in the MowSense page.

With a camera and an area, `ready_to_mow` needs an obstacle check from the past 30 minutes, so it is usually off until shortly before a mow.

### Attributes

| Entity | Attributes |
|---|---|
| `status` | `failing_checks` (all reasons), `next_mow` (an estimate), `weather_fallbacks`, `dry_run`, `obstacle_check_enabled` |
| `obstacle_detected` | `confidence`, `objects`, `reasoning`, `checked_at`, `model` |
| `predicted_growth_mm` | `simulated_growth_mm`, only after a simulated mow |

## Services

Each service acts on one zone, which you choose as `device_id`. In the visual editor you can pick it from a list.

| Service | Effect |
|---|---|
| `mowsense.force_mow` | Mows now. `bypass` is `weather` (default) or `all` |
| `mowsense.just_mow` | Sends only the start action. Does not open passages |
| `mowsense.skip_today` | Does not mow by schedule until tomorrow |
| `mowsense.reset_growth` | Treats the zone as mowed now, without changing its typical duration |
| `mowsense.record_full_mow` | Counts the latest run as a full mow, and uses its duration |
| `mowsense.log_product_application` | Starts the don't-mow countdown. `days` is the duration (default 3) |
| `mowsense.clear_product_countdown` | Ends the don't-mow countdown |
| `mowsense.mark_clean_reference` | Saves the current picture as a clean reference |
| `mowsense.test_vision` | Runs an obstacle check that changes nothing. Administrators only. Can return its result as response data |

If a mow cannot start, the service fails with an error that lists the reasons.

Example: skip the front lawn when an event is on the calendar.

```yaml
triggers:
  - trigger: state
    entity_id: calendar.garden
    to: "on"
actions:
  - action: mowsense.skip_today
    data:
      device_id: 0123456789abcdef0123456789abcdef  # choose your zone in the visual editor
```
