# MowSense v1 Specification

Status: Approved

This document is the source of truth for v1 features, defaults and math. Items marked **[assumed]** were not decided in the interview; they are collected in [section 17](#17-open-assumptions).

> AI obstacle detection is a convenience check, not a safety-rated stop. Never rely on it to protect people, pets or property.

## 1. Scope

MowSense is a Home Assistant custom integration that decides when to mow each lawn zone, checks for obstacles with a local vision model, operates gates on the mower's route, and explains its decisions.

| Item | Decision |
|---|---|
| Domain / name | `mowsense` / MowSense |
| Mowers | One mower, many zones |
| Frontend | Lit + TypeScript, bundled; built JS is committed (section 16) |
| Weather | HA entities by default, Open-Meteo optional |
| Vision | Local Ollama behind `VisionProvider` |
| Distribution | Custom repository in the Home Assistant Marketplace (named HACS before 2026.11), MIT license |

Not in v1: multiple mowers, post-fertilizer growth surge, notification snooze, a second vision check at start time, and external YOLO/anomaly detectors.

The mower is stored as a record with its own ID, and zones refer to that ID. Supporting more mowers later then needs no change to zone storage.

## 2. Architecture

```text
custom_components/mowsense/
  __init__.py  manifest.json  const.py  config_flow.py
  coordinator.py        # periodic evaluation, event listeners
  settings.py           # changes to the configuration
  models.py  store.py   # typed records, versioned Store and migrations
  engine/               # pure Python, no HA imports
    growth.py  wetness.py  gates.py  scheduler.py  turf.py  records.py
  weather/              # WeatherProvider: ha_entities.py, open_meteo.py; resolver.py
  vision/               # VisionProvider: ollama.py; checker.py, preprocess.py, images.py,
                        # references.py, dataset.py
  control/              # actuator.py, session.py, passages.py, occupancy.py
  notify.py  alerts.py  delays.py  decision_log.py
  websocket_api.py  http.py  services.py  services.yaml
  entity.py  devices.py
  sensor.py  binary_sensor.py  switch.py  button.py  image.py
  strings.json  translations/en.json
  brand/                # icon and logo
  frontend/             # built bundle
frontend/               # Lit source
tests/  docs/
```

- `engine/` is pure: it takes values and returns decisions, so the math and gate rules can be tested without HA.
- **Every** real service call (mower, cover, custom action) goes through `control/actuator.py`. This is the only place `dry_run` is enforced (see below).
- Image processing, disk access and dataset writes run through `hass.async_add_executor_job()`.
- Evaluation runs every 5 minutes, and when a relevant entity, switch or setting changes. Change-triggered evaluations are debounced by 1.5 s, with a maximum wait of 5 s so a chattering sensor cannot postpone them forever.
- The debounce covers scheduling only. Mower state, passage and occupancy events for an active session are handled immediately.
- All times use `homeassistant.util.dt`. A "day" is a local calendar day.
- Values are stored in metric and displayed in the user's HA units.

### `dry_run` enforcement

While `dry_run` is on, the actuator logs every call as simulated and sends nothing. There is one exception: finishing a real session that was already running.

- Only the session teardown code in `control/session.py` may pass `allow_during_dry_run_drain=True`. The default is `False`.
- The flag is set only when teardown was caused by `dry_run` turning on, `master_enable` turning off or `vacation_pause` turning on mid-mow.
- The actuator does not trust the flag alone. It also checks that the call belongs to the current session, that the session is real, that it is in `DRAINING`, and that the action is allowed.
- A session is real once it has sent any real command, including opening a passage. A drain can therefore close a passage that was opened before the mower started. Simulated sessions are always refused.
- Allowed actions: dock the mower, close its passages, reopen its passages for the return trip, and pause the mower if a passage will not reopen **[assumed]**. Start, resume and `go_to_x` actions are never allowed.
- The permission ends when the session ends. Any other use is refused and logged as an error.

## 3. Setup and storage

The config flow allows a single entry and asks for the mower entity, weather source and optional Ollama URL. Everything else is configured in the sidebar panel.

### One source of truth

`mowsense.config` is the only runtime source for every setting, including the mower, weather source, Ollama URL and switches. No setting lives in both `entry.data` and `mowsense.config`.

1. The config flow passes its initial values through `entry.data`.
2. On first setup, if `mowsense.config` does not exist, it is created from those values and saved.
3. `entry.data` is then emptied and never read for settings again. If setup is interrupted, this step is safely repeated.

The Settings page writes only to `mowsense.config`. So does **Reconfigure** in Home Assistant, which asks for the values of the config flow again and needs MowSense to be running. There is no options flow. If `mowsense.config` is missing while `entry.data` is empty, setup stops with a repair issue instead of continuing with defaults.

Removing the integration deletes its stores, history and references, so a reinstall starts clean. Dataset images are left on disk **[assumed]**.

### Defaults and storage

A new install starts with `dry_run` **on**, `master_enable` on, `vacation_pause` off, and every zone's `auto_mow` **off**.

| Data | Location |
|---|---|
| Settings, switches, zones, polygons, passages, rules | `Store` `mowsense.config` |
| Growth, wetness, `last_mow`, recent durations, active session, skips, alerts | `Store` `mowsense.state` |
| Decision log; snapshot, reference and dataset metadata | `Store` `mowsense.history` |
| Image files only | `<config>/mowsense/{history,references,dataset,last_check}/` |

Each store has a version and a migration function. Logs must not contain tokens, full URLs or coordinates.

### Main records

- **Mower**: id, `lawn_mower` entity, optional battery sensor, recharge threshold, start confirmation time, optional current-zone sensor/template, optional dock, pause and resume overrides, named `go_to_x` actions.
- **Zone**: id, name, mower id, order, turf settings, window, scales, start action, camera and polygon, vision settings, passage ids, typical duration.
- **Passage**: id, `cover` entity, optional open contact with invert toggle, optional mower-passed sensor, timings, charging behaviour, open-when-unavailable option.
- **Occupancy rule**: id, sensors, zones or global, action, resume behaviour.

## 4. Mower control

### Start action

Every zone must have its own start action, and it starts **blank**. `lawn_mower.start_mowing` has no zone argument, so MowSense never guesses. Without a start action, `auto_mow` cannot be turned on and that zone's mow buttons are unavailable.

Actions use HA's action syntax with templates. Available variables: `zone_id`, `zone_name`, `mower_entity_id`, `reason`.

Dock, pause and resume default to `lawn_mower.dock`, `lawn_mower.pause` and `lawn_mower.start_mowing`. Each can be overridden.

### Start confirmation

After a start action, the mower must report `mowing` within 120 s. This is adjustable for mowers that undock slowly or wait for an RTK fix. Otherwise the session fails, opened passages are closed if the mower is still docked, and an urgent alert is sent. MowSense does not retry automatically.

### Battery

If a battery sensor is mapped, a scheduled start needs at least 80% charge. Force and Just Mow starts ignore this. If the sensor is unavailable, scheduled starts are blocked with `battery_sensor_unavailable` **[assumed]**.

## 5. Scheduling

### When a zone is due

1. Not before the **minimum interval** since `last_mow` (default 2 days).
2. Due when predicted growth reaches the **growth target**.
3. Always due at the **maximum interval** since `last_mow` (default 14 days), whatever the growth. `0` disables it; any other value must exceed the minimum interval.

The GUI notes that dormant winter turf may need a longer maximum interval, or `0`.

`last_mow` changes only on a full mow, **Record as Full Mow** or `reset_growth`. A partial run never changes it. Until a zone has a `last_mow`, the maximum interval counts from the day the zone was created and the minimum interval does not apply.

Because a partial run leaves the zone due, a zone can run again the same day only if MowSense itself interrupted the run, such as for rain. Otherwise it waits for its next allowed day **[assumed]**.

### Windows

- Each zone has a preferred start and latest start for each weekday. Default: 10:00–15:00 on every day.
- Quiet hours default to 18:00–08:00. Blockouts can be global or per zone, and can cross midnight.
- Dew, rain or other temporary blocks delay the start inside the window. After the latest start, the zone moves to its next allowed day.
- A start is held if `now + typical duration` would run into a blockout.

### Several zones due

Zones run one at a time, highest `growth / target` first, with the GUI order as tie-breaker. Zones due by maximum interval use a ratio of at least 1.0. A blocked zone is passed over so the next can run.

Between zones, the mower must be docked and pass the battery check.

### When the vision check runs

A scheduled vision check runs only for the next zone in line, and only when **every other scheduled check passes**. This avoids wasted Ollama calls, and a wet lawn or blockout can never lead to a full-day obstacle block.

1. The planned start is the preferred start, or now if that has passed.
2. From 15 minutes before the planned start, all non-vision checks are evaluated. Time-based checks (window, intervals, blockouts, don't-mow countdown) are evaluated for the planned start. Live checks (`auto_mow`, global switches, skips, growth, wetness, rain, frost, occupancy, battery, mower state) use current values.
3. If any fails, no snapshot is taken. MowSense keeps evaluating until the latest start.
4. Once all pass, the check runs. The mow starts at the planned start, or as soon as the result arrives if that time has passed.
5. All checks are evaluated again immediately before starting.

A vision result is valid for 30 minutes. If the start slips further, a new check runs once the other checks pass again.

### Don't-mow countdown

Logging a product application starts a per-zone countdown, default **3 days**, adjustable each time. It can be cleared manually. It does not change predicted growth.

## 6. Growth model

Calculated hourly for each zone and added to `predicted_growth_mm`:

```text
growth_hour = (G_peak / 24) * f_temp * f_light * f_water * growth_scale
```

**Temperature**, with base, optimal and maximum temperatures `Tb`, `To`, `Tm`:

```text
f_temp = 0                                       if T <= Tb or T >= Tm
f_temp = ((Tm - T) / (Tm - To))
         * ((T - Tb) / (To - Tb)) ^ ((To - Tb) / (Tm - To))
```

`Tb < To < Tm` is required. The panel and the API reject presets or custom values that break this.

**Light**, where `H24` is solar energy over the past 24 h (MJ/m²) and `exposure` is 1.0 for full sun, 0.7 for part shade and 0.4 for shade:

```text
f_light = clamp(H24 * exposure / 12, 0.1, 1.0)
```

If solar radiation is unavailable, estimate it in W/m² from sun elevation `e` and cloud fraction `n`:

```text
Rs = max(0, 910 * sin(e) - 30) * (1 - 0.75 * n^3.4)
```

Convert W/m² to MJ/m² per hour before using `Rs` in `H24` or `ET_hour`:

```text
Rs_MJ_per_hour = Rs * 0.0036
```

**Water**, using a 25 mm soil bucket `S` that gains rain and loses evapotranspiration:

```text
S       = clamp(S + rain_mm - ET_hour, 0, 25)
ET_hour = 0.65 * (delta / (delta + gamma)) * (Rs_MJ_per_hour / 2.45)
f_water = clamp(S / 12.5, 0.2, 1.0)
```

`delta` is the slope of the saturation vapour pressure curve and `gamma` is 0.066 kPa/°C. Open-Meteo's own evapotranspiration replaces `ET_hour` when that source is used. A zone marked **irrigated** uses `f_water = 1`. `S` starts at 12.5 mm.

### Turf presets

These are starting estimates, not measured values for a specific lawn. All are editable.

| Preset | Tb / To / Tm (°C) | Peak mm/day | Target cut height (mm) |
|---|---|---|---|
| Kentucky bluegrass | 4 / 20 / 33 | 4.0 | 65 |
| Perennial ryegrass | 4 / 20 / 33 | 5.5 | 55 |
| Tall fescue | 5 / 22 / 35 | 5.5 | 75 |
| Fine fescue | 4 / 18 / 31 | 3.0 | 65 |
| Cool-season mix | 4 / 20 / 33 | 4.5 | 65 |
| Couch / Bermuda | 12 / 31 / 42 | 5.0 | 30 |
| Zoysia | 12 / 30 / 41 | 2.5 | 40 |
| Buffalo / St Augustine | 12 / 30 / 40 | 4.5 | 60 |
| Kikuyu | 9 / 27 / 39 | 7.0 | 45 |
| Centipede | 13 / 30 / 40 | 2.0 | 45 |

The growth target defaults to `0.3 * target cut height`. The GUI warns above `0.5 * target cut height`, because one cut would then remove more than a third of the leaf.

## 7. Wetness, rain and frost

Each zone tracks water on the grass, `W`, from 0 to 1.2 mm:

```text
wetness_score = 100 * min(1, W / 0.6)

rain:   W = min(1.2, W + rain_mm)

dew:    dew_add = 0.07 * clamp((Tdew - Tsurface) / 2, 0, 1)      # mm per hour
        if W < 0.5: W = min(0.5, W + dew_add * dt)

drying: dry_rate = (0.15 * VPD * (1 + 0.3 * wind) + 0.0006 * Rs * exposure) * drying_scale
        W = max(0, W - dry_rate * dt)
```

`dt` is the step length in hours, and steps are applied in the order shown. Dew can only add water: when rain has left `W` at 0.5 mm or more, dew leaves it unchanged.

`VPD` is in kPa, `wind` in m/s and `Rs` in W/m². At night, `Tsurface = T - 3 * (1 - n) * clamp(1 - wind / 4, 0, 1)`; by day it equals air temperature. An active rain sensor sets `W` to its maximum.

| Check | Blocks when (default) |
|---|---|
| Wetness | Score is 40 or higher |
| Forecast rain | Probability is 60% or more, **or** amount is 1 mm or more, within 3 h |
| Current rain | Rain sensor is on, or the weather source reports rain |
| Frost | 2 °C or below now, or at any time in the past 3 h |

### Weather sources

HA mode uses a `weather.*` entity for conditions and forecast. Open-Meteo is opt-in, and setup explains that it sends the home coordinates, rounded to two decimals, to a third party.

The forecast comes from `weather.get_forecasts` with `type: hourly`. Setup rejects a weather entity without hourly forecast support and suggests Open-Meteo.

**Forecast rain** uses the best data available for each forecast hour. A missing value is never read as 0.

| Available | Rule |
|---|---|
| Probability and amount | Either threshold blocks |
| Only one of them | That threshold blocks |
| Neither | Conditions `rainy`, `pouring`, `lightning-rainy`, `snowy`, `snowy-rainy` and `hail` block |

Probability is the highest hourly value in the next 3 h, and amount is the total.

**Rainfall** for the wetness and soil models comes from the local rainfall sensor, then the forecast amount for the current hour. If neither exists, a rain condition counts as 1 mm/h **[assumed]**.

A local rainfall sensor in mm/h is a rate. One in mm is a total, and a setting says which kind: **rain in the last 24 h** (default) or a growing total that may reset. In a 24 h total, a fall is old rain leaving, never a reset. New rain is the largest of 0, the rise since the last reading, and the total minus all rain first seen in the past 25 h.

**Cloud fraction** `n` comes from `cloud_coverage / 100`. If that is missing, it is estimated from the condition:

| Condition | `n` |
|---|---|
| `sunny`, `clear-night` | 0.0 |
| `windy` | 0.2 |
| `partlycloudy` | 0.4 |
| `windy-variant` | 0.6 |
| `cloudy`, `lightning` | 0.9 |
| `fog`, `rainy`, `pouring`, `lightning-rainy`, `snowy`, `snowy-rainy`, `hail` | 1.0 |
| `exceptional` or unknown | 0.5 |

### Missing data

- **Local override sensors** can replace temperature, humidity, wind, solar, rainfall and rain state. If one is `unavailable`, `unknown` or not a number, MowSense uses the base weather value instead and does not block mowing. For solar, it uses the `Rs` estimate. The fallback is shown in `status` attributes.
- **Base weather** that is missing or older than 2 h blocks scheduled mowing with `weather_stale`, even if local sensors still work. Temperature and humidity are required. Missing wind counts as 0, which gives the slowest drying.
- **Growth gaps** are backfilled from the source's history where available, and otherwise use the average of the last 24 h.

## 8. Checks by start type

| Check | Scheduled | Force: Bypass Weather/Growth | Force: Bypass All Checks | Just Mow |
|---|---|---|---|---|
| `dry_run` blocks real commands | Yes | Yes | Yes | Yes |
| `master_enable`, `vacation_pause` | Yes | Yes | Yes | – |
| Start action is set | Yes | Yes | Yes | Yes |
| `auto_mow` | Yes | – | – | – |
| Growth, intervals, window | Yes | – | – | – |
| Skipped, stopped or blocked for today | Yes | – (this run only) | – (this run only) | – |
| Dew, rain, forecast | Yes | – | – | – |
| Blockouts, frost | Yes | – | – | – |
| Don't-mow countdown | Yes | Yes | Warns only | – |
| AI obstacle check, low light | Yes | Yes | – | – |
| Occupancy | Yes | Yes | Yes | – |
| Passage sequence | Yes | Yes | Yes | – |
| Mower docked and available | Yes | Yes | Yes | – |
| Battery | Yes | – | – | – |
| Another session is active or draining | Yes | Yes | Yes | Yes |

- **Force starts** run as soon as their remaining checks pass. Bypass Weather/Growth takes its snapshot immediately, without the 15-minute lead. If it is too dark, the zone's failure policy applies at once.
- **Skips survive a forced run.** A force start ignores `skipped_today`, "respect it for the day" and an obstacle block for that single run only. The flags are not cleared, so scheduled runs stay blocked for the rest of the day.
- **Just Mow** sends the start action and nothing else. It is rejected with `session_active` while any session is active or draining. MowSense tracks the run for growth but sends no further commands, so it will not open a gate for the return trip. The panel warns about this.
- An AI "clear" result only satisfies the AI check. It can never stand in for another check, including `auto_mow`.

`status` shows the first failing check in a fixed order, and its attributes list them all.

### Blocker reasons

Each failing check has a stable name, used in `status`, the decision log and translations:

| Group | Reasons |
|---|---|
| Switches | `master_disabled`, `vacation_paused`, `auto_mow_off` |
| Setup | `start_action_missing` |
| Today | `skipped_today`, `stopped_by_person`, `obstacle_blocked_today`, `vision_failed_today`, `partial_mow_today` |
| Schedule | `growth_below_target`, `min_interval`, `outside_window`, `blockout`, `would_overrun_blockout`, `product_countdown` |
| Weather | `wet_lawn`, `raining`, `rain_forecast`, `frost`, `weather_stale` |
| Occupancy | `occupied`, `occupancy_sensor_unavailable` |
| Mower | `session_active`, `mower_not_docked`, `mower_unavailable`, `battery_low`, `battery_sensor_unavailable` |
| Vision | `vision_pending`, `low_light` |
| Passages | `passage_not_confirmed` |

`dry_run` is shown as a separate attribute, because it does not stop evaluation.

## 9. Mow sessions

```text
IDLE -> CHECKING -> OPENING -> STARTING -> MOWING -> RETURNING -> CLOSING -> IDLE
                                             |  ^
                                             v  |
                            PAUSED / RECHARGING / WAITING_DOCKED
```

- `WAITING_DOCKED`: an occupancy rule docked the mower and the session may resume (section 11).
- `DRAINING`: a global switch changed mid-mow, and the session is only being brought home (section 2). It can be entered from any active state.

### Completion and growth

- **Full mow**: docked after at least 70% of the zone's typical duration. Growth resets to 0 and `last_mow` is updated.
- **Partial mow**: growth is multiplied by `1 - mowed_time / typical_duration`. `last_mow` does not change.
- **Recharge**: if the mower docks by itself below 70%, the session waits up to 3 h for it to resume, and the runs count as one mow.
- Paused and docked time does not count as mowing.
- Typical duration is entered by the user (default 60 min), and then becomes the median of up to the last five full mows. Entering a new value clears those samples.

### When the typical duration is too long

If a zone really takes 30 minutes but is set to 60, every run ends at 50%. It would never count as full and the median would never correct itself.

- **Record as Full Mow** in the panel marks the zone's latest run as full. It resets growth to 0, sets `last_mow` to the end of that run and adds its duration to the median. With no run to refer to, it uses the current time and adds no duration. It is also available as the `record_full_mow` service.
- `reset_growth` also resets growth and sets `last_mow` to now, but never affects the median.
- The Zones page reminds users to set an accurate typical duration, and explains that runs below 70% count as partial.
- After three partial runs in a row that MowSense did not interrupt, the Zones page suggests checking the duration.

### Interruptions

| Event mid-mow | Scheduled | Force starts |
|---|---|---|
| Rain or blockout begins | Dock, credit partial mow | No action |
| Occupancy | Follow the rule | Follow the rule |
| Person docks or pauses the mower | Respect it for the day | Respect it for the day |
| Master off, vacation on, or `dry_run` on | Dock, then apply | Dock, then apply |

- **Respect it for the day**: if the mower stops and MowSense did not command it, and it is not a recharge or a mower error, nothing else starts automatically until tomorrow. Passages are still managed until the mower is home: they close only once it is docked plus the 2 min delay.
- **Recharge or manual dock**: many mowers report both the same way. A return below 70% counts as a recharge if the battery was below the **recharge threshold** when the return began. The threshold is set on the mower, default 30%. Without a working battery sensor, every such return counts as a recharge. The GUI states that detecting a manual dock requires a battery sensor.
- **Ending a recharge early**: if the 3 h limit, rain or a blockout ends a session while the mower is charging, MowSense sends the dock command to cancel the mower's own pending resume, then closes the passages **[assumed]**.
- **Dock, then apply**: the session enters `DRAINING` and no new session can start. MowSense docks the mower and completes the passage sequence, then the switch takes full effect.
- Just Mow and manually started runs are not controlled by MowSense, so they have nothing to drain. `dry_run` applies to them at once.

### Manually started mows

`mowing` without a MowSense start is a manual mow. MowSense records it but does not control it.

1. If only one zone exists, credit that zone.
2. Otherwise use the current-zone sensor or template, if mapped.
3. Otherwise ask with a notification. Nothing is reset until someone answers.

The 70%, partial-mow and `last_mow` rules apply.

### Restart

On startup MowSense restores the session and compares it with real states. If the mower is out, tracking continues and passages follow section 10. If it is docked, the session is finalised and passages are closed, unless it was recharging or waiting to resume, in which case it continues. Nothing is sent while the mower's state is unknown, and a drain in progress also continues. A restart alone never starts a mow.

### dry_run

Scheduling, vision checks, logging and notifications (labelled "Simulated") run in full. Simulated mows last the typical duration and update a **separate simulated growth counter and `last_mow`**. Turning `dry_run` off discards them, along with any simulated session. Real values are unaffected.

## 10. Passages

A zone lists the passages on its route in order.

1. **Before departure**: open every passage and confirm each is open. The timeout is 60 s, adjustable per passage.
2. **If not confirmed**: abort the start, close any passage that was opened, and send an urgent alert.
3. **After transit**: close when the mower-passed sensor triggers. Without one, close 5 min after the mower reports `mowing`.
4. **Return**: reopen as soon as the mower reports `returning`, `paused` or `error`.
5. **If reopening is not confirmed**: pause the mower and send an urgent alert.
6. **After docking**: close once the mower has been docked for 2 min, unless it is recharging. Leaving the dock cancels the timer.

**Confirming open.** A mapped contact sensor decides, otherwise the cover state does. Contact sensors follow the HA `door`/`opening` convention: `on` means open. Each passage has an **invert** toggle for sensors wired the other way. An unavailable contact never confirms open.

**Safe closing.** A passage is never closed while the mower is `returning`, `paused`, in `error` or `unavailable`. This applies to every session, including one ended by "respect it for the day" or a drain. After a resume, the transit timer starts again. A passage that fails to close triggers an urgent alert.

### While recharging

A mower can leave the dock by itself after charging, and polling may report that too late to open a closed door. Each passage therefore has a charging setting:

| Setting | Behaviour |
|---|---|
| Keep open (default) | Stays open during `RECHARGING`, for up to 3 h |
| Open before departure | Closes after docking, then opens when the battery reaches a set level (default 80% **[assumed]**). Needs a battery sensor; while the sensor is unavailable, the passage is kept open |
| Stay closed | Closes after docking. The panel warns clearly that the mower may hit a closed passage |

- The panel notes how long a gate may stand open, and that the pre-open level must be below the level at which the mower resumes.
- If the mower leaves while a passage is not confirmed open, MowSense pauses it, sends an urgent alert, opens the passage and then resumes the mower. This is a last resort, not a protection against collision.

### Mower unavailable

After the mower has been `unavailable` for 2 min, MowSense sends an urgent alert. Passages stay as they are by default.

Each passage has an **open when mower is unavailable** option, **off** by default. It suits enclosed mower tunnels. The panel advises against it for perimeter and pet gates.

## 11. Occupancy

A rule links one or more `binary_sensor.*` entities to specific zones or all zones.

- **Before a start**: the rule blocks the start while active.
- **During a mow**: the rule runs its action: `pause`, `dock` or a named `go_to_x`.
- **When clear**: each rule chooses auto-resume (default) or notify with a Resume button.
- Defaults: clear for 10 min before resuming, and a maximum pause of 30 min, after which the mower docks and the zone is rescheduled.
- Auto-resume for a scheduled mow also requires no active blockout or rain.
- An `unavailable` or `unknown` sensor counts as occupied. Its reason is `occupancy_sensor_unavailable`, so it can be told apart from real occupancy, and it can send an alert (section 13).

**How auto-resume works** depends on where the mower is when the area clears:

- **Paused in the yard**: send the resume command.
- **Docked**: run `OPENING -> STARTING` again with the zone's start action, including passage and start confirmation. A bare resume command is never sent to a docked mower.

With the `dock` action, the session stays in `WAITING_DOCKED` and passages close after the usual 2 min. If the area is not clear in time for the 30 min limit, the session ends as a partial mow and the zone is rescheduled. Mowing time before and after the wait counts as one mow.

Resuming does not run a new vision check **[assumed]**.

## 12. Vision

The vision check runs only for zones with a camera and a polygon. Other zones skip it, and their status says so.

### Provider interface

```python
class VisionProvider(Protocol):
    async def async_evaluate(self, request: VisionRequest) -> VisionResult: ...
    async def async_health(self) -> ProviderHealth: ...
```

`VisionRequest` carries the images, zone context and deadline. `VisionResult` carries `clear`, `confidence`, `objects`, `reasoning`, provider, model and latency. v2 can add a cascading provider without changing callers.

### Image pipeline (Pillow)

1. Get the camera snapshot, apply EXIF rotation and reject unreadable images.
2. Test for low light.
3. Dim everything outside the polygon to 35% brightness and draw a crisp polygon border.
4. Crop to the polygon plus a 5% margin.
5. Pick the closest clean reference (see below), then process it the same way with the zone's current polygon.
6. Stitch `CLEAN REFERENCE` (left) and `CURRENT FRAME` (right) with labels, at most 1600 px wide.

Polygons are stored normalised from 0.0 to 1.0, with at least 3 points and no self-intersection. Coordinates are never included in the prompt.

### Ollama

- Setup lists the server's installed models and asks the user to pick a vision-capable one. No model is hard-coded; docs list tested suggestions.
- Requests use `/api/chat` with a JSON schema in `format` and temperature 0.
- Timeout is 60 s with one retry.
- The system prompt tells the model to:
    - compare the current frame with the reference and report only things that could obstruct or be damaged by a mower;
    - ignore permanent fixtures, edging, sprinklers, drain grates and normal shadows;
    - judge only the area inside the border, and list only obstacles in `objects`.

```json
{"clear": true, "confidence": 0.93, "objects": [], "reasoning": "..."}
```

**One request at a time.** All checks share one lock, and the 60 s timeout starts only when a check holds it. Waiting never counts as a failure.

- Scheduled and forced checks go ahead of waiting tests. A test that is already running is allowed to finish.
- If Test Vision Now is pressed while the lock is held, the panel shows `queued` and then `running`. Only one test can wait; another returns `busy`.
- A test that waits longer than 5 minutes ends with `busy` and can be tried again.

### Result

| Result | Outcome |
|---|---|
| `clear`, no objects, confidence at or above the threshold | Check passes |
| `clear` with lower confidence, or with objects listed | Treated as obstacle |
| Not `clear` | Obstacle |
| Timeout, camera error or invalid JSON after retry | Zone failure policy |

- **Obstacle**: the zone is blocked for the day, an alert is sent, and MowSense waits for a person. There is no automatic recheck.
- **Failure policy**: `fail_closed` (default) blocks the zone for the day and alerts. `fail_open` continues and alerts.
- **Low light**: the sun is too low, or the mean brightness inside the polygon is too dark. A scheduled check waits for light until the latest start, then applies the failure policy.

These settings are adjustable per zone:

| Setting | Default |
|---|---|
| Confidence threshold | 0.70 |
| Minimum sun elevation | 5° |
| Minimum mean polygon brightness | 40/255 |

### Clean references

- 2–4 per zone. Below 2, the panel shows a setup warning. With none, the current frame is sent alone.
- `references/` stores the **raw, unannotated** camera frame, never a dimmed, cropped or stitched one. Redrawing the polygon therefore does not invalidate references.
- **Matching** compares small greyscale thumbnails and mean brightness **only inside the polygon**. Cars, bins and shadows outside it have no effect.
- References with a different aspect ratio from the current frame are skipped and flagged in the panel.
- When 4 exist, a new one replaces the most similar unpinned reference, which keeps lighting varied.
- The `mark_clean_reference` button captures a new reference. It never starts a mow.
- References can be reviewed, pinned and deleted in the panel, since a wrongly marked frame can hide a real obstacle.

### Dataset and retention

| Feedback | Folder |
|---|---|
| "Correct, clear" or a manual clean capture | `clean/` |
| "Correct, obstacle" | `obstacle/` |
| Mark as Clean on an alert | `false_positive/` |

Each item has three parts: the raw frame, the stitched image and its metadata record. Deleting an item, by hand or through the size cap, removes all three. Files left behind by an interrupted deletion are cleaned up at startup.

`image.<zone>_last_check` serves its own copy from `last_check/`, so deleting history or dataset items never breaks it.

History is kept for 30 days. The dataset is capped at 1 GB, with the oldest removed first. Both limits are adjustable, and references are never removed automatically.

## 13. Notifications

Each event type can be sent to an HA persistent notification, one or more mobile app services, both, or neither.

| Event | Default |
|---|---|
| Obstacle or failed check | On |
| Mower or passage problem | On, urgent |
| Which zone was mowed? | On |
| Started / finished | Off |
| Delayed or skipped | Off |
| Sensor problem is blocking mowing | On **[assumed]** |

The sensor alert covers unavailable occupancy and battery sensors and stale weather. It is sent when one of them has blocked an otherwise due zone for 30 min, at most once a day per sensor.

New installs use persistent notifications until a mobile service is chosen.

Example:

```text
Title: Front lawn: mow blocked
Body:  Possible obstacle: garden hose (91%). Planned for 10:00.
Image: the exact stitched image that was evaluated
```

### Obstacle alert buttons

| Button | Effect |
|---|---|
| Mow Anyway | Runs Bypass All Checks for the zone, for this run only |
| Skip Today | Confirms the skip and disables the other buttons for this alert |
| Mark as Clean | Saves the frame as a reference and to `false_positive/`, treats this check as passed, and mows if all other checks pass |

- Mow Anyway and Mark as Clean can start a mow for **2 hours** after the alert. Later, Mark as Clean only saves the frame, and Mow Anyway replies that it has expired.
- Within those 2 hours Mark as Clean may start after the latest start time, but blockouts and every other scheduled check still apply, including weather and `auto_mow`.
- Each alert has a random single-use ID, so an old or repeated tap cannot act on a newer alert.
- Persistent notifications cannot hold buttons, so they link to the same actions in the panel.
- Mobile images use a signed, expiring URL for that exact snapshot.

## 14. Entities and services

**Global**

| Entity | Notes |
|---|---|
| `switch` `dry_run`, `vacation_pause`, `master_enable` | |
| `binary_sensor.mowsense_any_obstacle` | Attribute: zones with obstacles |

`any_obstacle` is:

1. `on` if any zone's `obstacle_detected` is `on`;
2. otherwise `unknown` if at least one camera-enabled zone is `unknown`;
3. otherwise `off`.

**Per zone**

| Entity | Notes |
|---|---|
| `switch` `auto_mow` | |
| `binary_sensor` `obstacle_detected` | Confidence, objects, reasoning, checked at, model |
| `binary_sensor` `ready_to_mow` | On when every scheduled check passes |
| `sensor` `status` (diagnostic) | Why not mowing; attributes: all failing checks, next mow |
| `sensor` `wetness_score`, `predicted_growth_mm` | |
| `image` `last_check` | Latest stitched image |
| `button` `force_mow_bypass_weather`, `force_mow_bypass_all`, `just_mow` | |
| `button` `mark_clean_reference`, `reset_growth` | |

`obstacle_detected` is `unknown` before the first check and after a failed one, never `off`. A result stays until the next check, except that Mark as Clean sets it to `off`.

**Services**: `force_mow`, `just_mow`, `skip_today`, `reset_growth`, `record_full_mow`, `log_product_application`, `clear_product_countdown`, `mark_clean_reference`, `test_vision`. Each targets a zone. Every signed-in user may call them, except `test_vision`, which is admin-only.

## 15. Sidebar panel

All users can view. Only admins can change settings or use the panel's controls, enforced in the WebSocket API as well as the UI. Entities placed on dashboards follow normal HA permissions.

Every WebSocket and HTTP endpoint that runs Test Vision Now, or that changes snapshots, references or dataset items, checks for an admin user on the server. Viewing snapshots requires a signed-in user or a signed URL.

| Page | Contents |
|---|---|
| Overview | Zone status, next mow, why not, controls, dry-run banner, time of the last evaluation with a button to evaluate now |
| Zones | Turf, **Target cut height (mm)**, schedule, scales, typical duration with setup hint, Record as Full Mow, start action, don't-mow countdown |
| Camera | Current picture with polygon drawing, mask preview, references, Test Vision Now |
| Passages | Cover mapping, sensors and invert toggle, timings, charging and unavailable behaviour with warnings, test open/close |
| Occupancy | Rules |
| Schedule | Windows and blockouts in a week view |
| History | Decision log and annotated snapshots with feedback buttons |
| Settings | Mower, recharge threshold, start confirmation, weather, Ollama, notifications, retention |

- Test Vision Now runs the full pipeline and shows the result. It never starts a mow or changes obstacle state.
- Just Mow and Bypass All Checks ask for confirmation in the panel.
- The passage test obeys `dry_run`.

## 16. Quality and release

### Required tests

- An AI "clear" result never starts a zone with `auto_mow` off.
- `dry_run` blocks every actuator call outside a drain.
- `allow_during_dry_run_drain` is refused for the wrong session, a session not in `DRAINING`, a simulated session, and any start, resume or `go_to_x` action.
- Camera and Ollama failures follow the zone's policy, and the default is fail closed.
- No start before passages are confirmed open; timeout aborts and notifies.
- Passages reopen on `returning`, `paused` and `error`, and never close in those states.
- Polygons stay correct when the camera resolution changes.
- Every cell in the section 8 table.
- A single Force Mow ignores `skipped_today`, and the flag is still set afterwards.
- No vision check runs while another scheduled check fails.
- Dew leaves `W` unchanged when it is above 0.5 mm.
- Partial runs leave `last_mow` unchanged; full mows, Record as Full Mow and `reset_growth` update it.
- An unavailable override sensor falls back to base weather; stale base weather still blocks.
- Forecasts without probability, amount or cloud cover use the documented fallbacks.
- Reference matching gives the same result when only pixels outside the polygon change.
- Passages stay open while recharging by default, and contact inversion works.
- Auto-resume from the dock runs the full start sequence.
- Settings are read only from `mowsense.config` after first setup.
- Growth and wetness against fixed examples, including DST changes.
- Expired and repeated notification taps.
- Restart during each session state.
- `strings.json` and `translations/en.json` match.

### Tooling

`pytest`, `ruff check .`, `zensical build --strict`, and a frontend type check, build, unit tests and browser tests of the panel in Chrome. GitHub Actions runs these plus hassfest and Marketplace validation, and deploys the Zensical docs to GitHub Pages. Python dependencies are Pillow (shipped with HA) and HA's own HTTP client.

Docs state clearly that the project was vibe-coded with Claude Code, and repeat the AI safety note above.

### Local test instance

Changes are tried in a real Home Assistant with simulated devices before they are merged into `main`. It runs in WSL on the development PC and reads MowSense directly from the repo, so nothing is installed or copied after a change.

**Set it up once (Windows)**

1. Install WSL with a distribution named `Ubuntu`, or set `MOWSENSE_WSL_DISTRO` to the name of yours. Install Node.js 22.12 or newer on Windows.
2. From the repo folder in PowerShell, install the development tools: `wsl -d Ubuntu -- bash scripts/check.sh setup`.
3. Run `scripts\dev.cmd`. It builds the panel, installs Home Assistant the first time, and starts it.
4. Open <http://localhost:8123> and create an account. It exists only in this instance.
5. Add MowSense under **Settings > Devices & services > Add integration**, with **Sim mower** as the mower and **Sim weather** as the weather entity.
6. Add a zone, and choose **Sim mow front** or **Sim mow back** as the button of its start action.

**Use it**

| Command | Effect |
|---|---|
| `scripts\dev.cmd` | Rebuilds the panel and starts Home Assistant, replacing the one that is running. Run it after every change |
| Ctrl+C | Stops it |
| `scripts\dev.cmd reset` | Stops it and deletes its account, settings and history, to test the first setup again |

**Simulated devices** (`dev/mowsense_sim`)

| Device | Behaviour |
|---|---|
| Mower | Goes home after 10 minutes, or at 20% battery. The battery charges in the dock |
| Zone buttons | Start the mower in the front or back zone. A sensor shows which one |
| Gate | Takes 10 seconds to move and has an open contact |
| Camera | Draws a lawn, with a ball on it while **Sim toy on the lawn** is on |
| Occupancy sensor | On while **Sim people in the yard** is on |
| Weather | Mild and sunny with an hourly forecast, or rain while **Sim rain** is on |

**Rules**

- It uses the Home Assistant version that the tests are pinned to.
- The real mower is never added to it, so that two copies of MowSense cannot control the same mower.
- Its data stays in `~/.mowsense-dev` inside WSL, outside the repo. `dev/` and the scripts are not part of the integration.
- It does not replace the check on real hardware.

### Frontend packaging

- The compiled Lit bundle is **committed** under `custom_components/mowsense/frontend/`. The Marketplace installs from a release or from `main` therefore always includes a working panel.
- `hacs.json` does not use `zip_release`.
- When CI passes on `main`, GitHub Actions publishes the version in `manifest.json` as a release, with its part of `CHANGELOG.md`, unless it already exists. The Marketplace shows these version numbers, and offers an update only when there is a new one.
- CI rebuilds the bundle from the lockfile and fails if it differs from the committed files.
- The panel JS URL includes a hash of the bundle's contents (`?v=<hash>`), so browsers load the new version after an update.

### Build order

1. Scaffold, CI, storage and models
2. Growth, wetness, checks and scheduler, with tests
3. Actuator, sessions, passages and occupancy
4. Entities and services
5. Vision pipeline and notifications
6. Panel
7. Documentation and release packaging

### Verify while building

- Minimum HA version, to be fixed when scaffolding from the APIs used.
- Signed snapshot URLs display on both iOS and Android companion apps.
- Which Ollama vision models reliably follow the JSON schema.
- Whether a dock command cancels the mower's own pending resume while it is charging.

## 17. Open assumptions

The original assumptions have been decided and moved into the sections above. These are new choices made while applying those decisions, most consequential first.

1. **Drain permissions** (section 2): besides docking and closing passages, a drain may reopen a passage for the return trip and pause the mower if it will not open. Otherwise a returning mower could meet a closed gate.
2. **Resume after occupancy** (section 11): no new vision check runs, although people may have left something on the lawn.
3. **Partial runs** (section 5): a zone repeats the same day only if MowSense interrupted it. Otherwise, a zone with a wrong typical duration could mow repeatedly in one day.
4. **Ending a recharge early** (section 9): MowSense sends a dock command to cancel the mower's own resume. Some mowers may ignore it.
5. **Sensor problem alert** (section 13): on by default.
6. **Unavailable battery sensor** (section 4): blocks scheduled starts.
7. **Pre-open battery level** (section 10): 80% by default.
8. **Rain without amounts** (section 7): counts as 1 mm/h.
9. **Removing the integration** (section 3): deletes everything except dataset images.
