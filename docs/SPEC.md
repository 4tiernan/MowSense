# MowSense v1 Specification

Status: draft, awaiting approval. No code is written until it is approved.

This document is the source of truth for v1 features, defaults and math. Items marked **[assumed]** were not decided in the interview; they are collected in [section 17](#17-assumptions-to-confirm).

> AI obstacle detection is a convenience check, not a safety-rated stop. Never rely on it to protect people, pets or property.

## 1. Scope

MowSense is a Home Assistant custom integration that decides when to mow each lawn zone, checks for obstacles with a local vision model, operates gates on the mower's route, and explains its decisions.

| Item | Decision |
|---|---|
| Domain / name | `mowsense` / MowSense |
| Mowers | One mower, many zones |
| Frontend | Lit + TypeScript, bundled; built JS ships in releases |
| Weather | HA entities by default, Open-Meteo optional |
| Vision | Local Ollama behind `VisionProvider` |
| Distribution | HACS custom repository, MIT license |

Not in v1: multiple mowers, post-fertilizer growth surge, notification snooze, a second vision check at start time, and external YOLO/anomaly detectors.

The mower is stored as a record with its own ID, and zones refer to that ID. Supporting more mowers later then needs no change to zone storage.

## 2. Architecture

```text
custom_components/mowsense/
  __init__.py  manifest.json  const.py  config_flow.py
  coordinator.py        # periodic evaluation, event listeners
  models.py  store.py   # typed records, versioned Store and migrations
  engine/               # pure Python, no HA imports
    growth.py  wetness.py  gates.py  scheduler.py  turf.py
  weather/              # WeatherProvider: ha_entities.py, open_meteo.py
  vision/               # VisionProvider: ollama.py; preprocess.py, references.py, dataset.py
  control/              # actuator.py, session.py, passages.py, occupancy.py
  notify.py  websocket_api.py  http.py
  sensor.py  binary_sensor.py  switch.py  button.py  image.py
  strings.json  translations/en.json
  frontend/             # built bundle
frontend/               # Lit source
tests/  docs/
```

- `engine/` is pure: it takes values and returns decisions, so the math and gate rules can be tested without HA.
- **Every** real service call (mower, cover, custom action) goes through `control/actuator.py`. This is the only place `dry_run` is enforced.
- Image processing, disk access and dataset writes run through `hass.async_add_executor_job()`.
- Evaluation runs every 5 minutes, and immediately when a relevant entity, switch or setting changes.
- All times use `homeassistant.util.dt`. A "day" is a local calendar day.
- Values are stored in metric and displayed in the user's HA units.

## 3. Setup and storage

The config flow allows a single entry and asks for the mower entity, weather source and optional Ollama URL. Everything else is configured in the sidebar panel.

A new install starts with `dry_run` **on**, `master_enable` on, `vacation_pause` off, and every zone's `auto_mow` **off**.

| Data | Location |
|---|---|
| Settings, zones, polygons, passages, rules | `Store` `mowsense.config` |
| Growth, wetness, active session, skips, alerts | `Store` `mowsense.state` |
| Decision log, snapshot and reference metadata | `Store` `mowsense.history` |
| Image files only | `<config>/mowsense/{history,references,dataset}/` |

Each store has a version and a migration function. Logs must not contain tokens, full URLs or coordinates.

### Main records

- **Mower**: id, `lawn_mower` entity, optional battery sensor, optional current-zone sensor/template, optional dock, pause and resume overrides, named `go_to_x` actions.
- **Zone**: id, name, mower id, order, turf settings, window, scales, start action, camera and polygon, vision settings, passage ids, typical duration.
- **Passage**: id, `cover` entity, optional open contact, optional mower-passed sensor, timings.
- **Occupancy rule**: id, sensors, zones or global, action, resume behaviour.

## 4. Mower control

### Start action

Every zone must have its own start action, and it starts **blank**. `lawn_mower.start_mowing` has no zone argument, so MowSense never guesses. Without a start action, `auto_mow` cannot be turned on and that zone's mow buttons are unavailable.

Actions use HA's action syntax with templates. Available variables: `zone_id`, `zone_name`, `mower_entity_id`, `reason`.

Dock, pause and resume default to `lawn_mower.dock`, `lawn_mower.pause` and `lawn_mower.start_mowing`. Each can be overridden.

### Start confirmation

After a start action, the mower must report `mowing` within 120 s **[assumed]**. Otherwise the session fails, opened passages are closed if the mower is still docked, and an urgent alert is sent. MowSense does not retry automatically.

### Battery

If a battery sensor is mapped, a scheduled start needs at least 80% charge. Force and Just Mow starts ignore this.

## 5. Scheduling

### When a zone is due

1. Not before the **minimum interval** since the last mow (default 2 days **[assumed]**).
2. Due when predicted growth reaches the **growth target**.
3. Always due at the **maximum interval** (default 10 days **[assumed]**), whatever the growth.

### Windows

- Each zone has a preferred start and latest start for each weekday. Default: 10:00–15:00 on every day.
- Quiet hours default to 18:00–08:00. Blockouts can be global or per zone, and can cross midnight.
- Dew, rain or other temporary blocks delay the start inside the window. After the latest start, the zone moves to its next allowed day.
- A start is held if `now + typical duration` would run into a blockout.

### Several zones due

Zones run one at a time, highest `growth / target` first, with the GUI order as tie-breaker. Zones due by maximum interval use a ratio of at least 1.0. A blocked zone is passed over so the next can run.

Between zones, the mower must be docked and pass the battery check. The next zone's vision check runs 15 minutes before its expected start. If that start cannot be predicted because the mower is charging, the check runs once the mower is ready and the start follows the result.

A vision result is valid for 30 minutes **[assumed]**. If the start slips further, a new snapshot is taken.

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

**Light**, where `H24` is solar energy over the past 24 h (MJ/m²) and `exposure` is 1.0 for full sun, 0.7 for part shade and 0.4 for shade:

```text
f_light = clamp(H24 * exposure / 12, 0.1, 1.0)
```

If solar radiation is unavailable, estimate it in W/m² from sun elevation `e` and cloud fraction `n`:

```text
Rs = max(0, 910 * sin(e) - 30) * (1 - 0.75 * n^3.4)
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

| Preset | Tb / To / Tm (°C) | Peak mm/day | Height mm |
|---|---|---|---|
| Kentucky bluegrass | 4 / 20 / 33 | 4.0 | 65 |
| Perennial ryegrass | 4 / 20 / 33 | 5.5 | 55 |
| Tall fescue | 5 / 22 / 35 | 5.5 | 75 |
| Fine fescue | 4 / 18 / 31 | 3.0 | 65 |
| Cool-season mix | 4 / 20 / 33 | 4.5 | 65 |
| Bermuda / couch | 12 / 31 / 42 | 5.0 | 30 |
| Zoysia | 12 / 30 / 41 | 2.5 | 40 |
| St. Augustine / buffalo | 12 / 30 / 40 | 4.5 | 60 |
| Kikuyu | 9 / 27 / 39 | 7.0 | 45 |
| Centipede | 13 / 30 / 40 | 2.0 | 45 |

The growth target defaults to `0.3 * height` **[assumed]**. The GUI warns above `0.5 * height`, because one cut would then remove more than a third of the leaf.

## 7. Wetness, rain and frost

Each zone tracks water on the grass, `W`, from 0 to 1.2 mm:

```text
wetness_score = 100 * min(1, W / 0.6)

rain:   W += rain_mm
dew:    W += 0.07 mm/h * clamp((Tdew - Tsurface) / 2, 0, 1)   # raises W to 0.5 mm at most
drying: W -= (0.15 * VPD * (1 + 0.3 * wind) + 0.0006 * Rs * exposure) * drying_scale
```

`VPD` is in kPa, `wind` in m/s and `Rs` in W/m². At night, `Tsurface = T - 3 * (1 - n) * clamp(1 - wind / 4, 0, 1)`; by day it equals air temperature. An active rain sensor sets `W` to its maximum.

| Check | Blocks when (default) |
|---|---|
| Wetness | Score is 40 or higher |
| Forecast rain | Probability is 60% or more, **or** amount is 1 mm or more, within 3 h |
| Current rain | Rain sensor is on, or the weather source reports rain |
| Frost | 2 °C or below now, or at any time in the past 3 h |

**Weather sources.** HA mode uses a `weather.*` entity for conditions and forecast. Local sensors can override individual values: temperature, humidity, wind, solar, rainfall and rain state. Open-Meteo is opt-in, and setup explains that it sends the home coordinates, rounded to two decimals, to a third party.

**Missing weather.** Data older than 2 h blocks scheduled mowing **[assumed]**. Growth gaps are backfilled from the source's history where available, and otherwise use the average of the last 24 h.

## 8. Checks by start type

| Check | Scheduled | Force: Bypass Weather/Growth | Force: Bypass All Checks | Just Mow |
|---|---|---|---|---|
| `dry_run` blocks real commands | Yes | Yes | Yes | Yes |
| `master_enable`, `vacation_pause` | Yes | Yes | Yes | – |
| `auto_mow` | Yes | – | – | – |
| Growth, intervals, window | Yes | – | – | – |
| Skipped or stopped for today | Yes | – | – | – |
| Dew, rain, forecast | Yes | – | – | – |
| Blockouts, frost | Yes | – | – | – |
| Don't-mow countdown | Yes | Yes | Warns only | – |
| AI obstacle check, low light | Yes | Yes | – | – |
| Occupancy | Yes | Yes | Yes | – |
| Passage sequence | Yes | Yes | Yes | – |
| Another session is active | Yes | Yes | Yes | – |

- **Force starts** run as soon as their remaining checks pass. Bypass Weather/Growth takes its snapshot immediately, without the 15-minute lead. If it is too dark, the zone's failure policy applies at once **[assumed]**.
- **Just Mow** sends the start action and nothing else. MowSense tracks the run for growth but sends no further commands, so it will not open a gate for the return trip. The panel warns about this.
- An AI "clear" result only satisfies the AI check. It can never stand in for another check, including `auto_mow`.

`status` shows the first failing check in a fixed order, and its attributes list them all.

## 9. Mow sessions

```text
IDLE -> CHECKING -> OPENING -> STARTING -> MOWING -> RETURNING -> CLOSING -> IDLE
                                             |  ^
                                             v  |
                                     PAUSED / RECHARGING
```

### Completion and growth

- **Full mow**: docked after at least 70% of the zone's typical duration. Growth resets to 0.
- **Partial mow**: growth is multiplied by `1 - mowed_time / typical_duration`.
- **Recharge**: if the mower docks by itself below 70%, the session waits up to 3 h for it to resume, and the runs count as one mow.
- Paused and docked time does not count as mowing.
- Typical duration is entered by the user (default 60 min) and then becomes the median of the last five full mows.

### Interruptions

| Event mid-mow | Scheduled | Force starts |
|---|---|---|
| Rain or blockout begins | Dock, credit partial mow | No action |
| Occupancy | Follow the rule | Follow the rule |
| Person docks or pauses the mower | Respect it for the day | Respect it for the day |
| Master off, vacation on, or `dry_run` on | Dock, then apply | Dock, then apply |

- **Respect it for the day**: if the mower stops and MowSense did not command it, and it is not a recharge or a mower error, the session ends. Nothing else starts automatically until tomorrow. Because many mowers report a manual dock and a low-battery return identically, a return counts as a recharge only if the mapped battery is below 30% **[assumed]**. Without a battery sensor, it is treated as a recharge.
- **Dock, then apply**: no new session can start. MowSense docks the mower and completes the passage sequence, then the switch takes full effect. This is the only case where real commands are sent while `dry_run` is on, and only for the session already running.

### Manually started mows

`mowing` without a MowSense start is a manual mow. MowSense records it but does not control it.

1. If only one zone exists, credit that zone.
2. Otherwise use the current-zone sensor or template, if mapped.
3. Otherwise ask with a notification. Nothing is reset until someone answers.

The 70% and partial-mow rules apply.

### Restart

On startup MowSense restores the session and compares it with real states. If the mower is out, tracking continues and passages follow section 10. If it is docked, the session is finalised and passages are closed. A restart alone never starts a mow.

### dry_run

Scheduling, vision checks, logging and notifications (labelled "Simulated") run in full. Simulated mows last the typical duration and reset a **separate simulated growth counter**. Turning `dry_run` off discards it, and real growth is unaffected.

## 10. Passages

A zone lists the passages on its route in order.

1. **Before departure**: open every passage and confirm each is open by contact sensor if mapped, otherwise by cover state. The timeout is 60 s **[assumed]**.
2. **If not confirmed**: abort the start, close any passage that was opened, and send an urgent alert.
3. **After transit**: close when the mower-passed sensor triggers. Without one, close 5 min after the mower reports `mowing`.
4. **Return**: reopen as soon as the mower reports `returning`, `paused` or `error`, or is `unavailable` for 2 min **[assumed]**.
5. **If reopening is not confirmed**: pause the mower and send an urgent alert.
6. **After docking**: close once docked, plus a 2 min delay.

A passage is never closed while the mower is `returning`, `paused`, in `error` or `unavailable`. After a resume, the transit timer starts again.

If the mower leaves the dock by itself to resume after a recharge, MowSense pauses it, opens and confirms the passages, then resumes it **[assumed]**.

A passage that fails to close triggers an urgent alert.

## 11. Occupancy

A rule links one or more `binary_sensor.*` entities to specific zones or all zones.

- **Before a start**: the rule blocks the start while active.
- **During a mow**: the rule runs its action: `pause`, `dock` or a named `go_to_x`.
- **When clear**: each rule chooses auto-resume (default) or notify with a Resume button.
- Defaults: clear for 10 min before resuming, and a maximum pause of 30 min, after which the mower docks and the zone is rescheduled.
- Auto-resume for a scheduled mow also requires no active blockout or rain.
- An `unavailable` sensor counts as occupied **[assumed]**.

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
5. Pick the closest clean reference by comparing small greyscale thumbnails and brightness, then process it the same way.
6. Stitch `CLEAN REFERENCE` (left) and `CURRENT FRAME` (right) with labels, at most 1600 px wide.

Polygons are stored normalised from 0.0 to 1.0, with at least 3 points and no self-intersection. Coordinates are never included in the prompt.

### Ollama

- Setup lists the server's installed models and asks the user to pick a vision-capable one. No model is hard-coded; docs list tested suggestions.
- Requests use `/api/chat` with a JSON schema in `format` and temperature 0.
- Timeout is 60 s with one retry. Only one request runs at a time.

```json
{"clear": true, "confidence": 0.93, "objects": [], "reasoning": "..."}
```

### Result

| Result | Outcome |
|---|---|
| `clear`, no objects, confidence at or above 0.70 | Check passes |
| `clear` with lower confidence, or with objects listed | Treated as obstacle |
| Not `clear` | Obstacle |
| Timeout, camera error or invalid JSON after retry | Zone failure policy |

- **Obstacle**: the zone is blocked for the day, an alert is sent, and MowSense waits for a person. There is no automatic recheck.
- **Failure policy**: `fail_closed` (default) blocks the zone for the day and alerts. `fail_open` continues and alerts.
- **Low light**: sun below 5° or mean polygon brightness below 40/255 **[assumed]**. A scheduled check waits for light until the latest start, then applies the failure policy.

### Clean references

- 2–4 per zone. Below 2, the panel shows a setup warning. With none, the current frame is sent alone.
- When 4 exist, a new one replaces the most similar unpinned reference, which keeps lighting varied.
- The `mark_clean_reference` button captures a new reference. It never starts a mow.
- References can be reviewed, pinned and deleted in the panel, since a wrongly marked frame can hide a real obstacle.

### Dataset and retention

| Feedback | Folder |
|---|---|
| "Correct, clear" or a manual clean capture | `clean/` |
| "Correct, obstacle" | `obstacle/` |
| Mark as Clean on an alert | `false_positive/` |

Each item keeps the raw frame, the stitched image and metadata. History is kept for 30 days. The dataset is capped at 1 GB, with the oldest removed first. Both limits are adjustable, and references are never removed automatically.

## 13. Notifications

Each event type can be sent to an HA persistent notification, one or more mobile app services, both, or neither.

| Event | Default |
|---|---|
| Obstacle or failed check | On |
| Mower or passage problem | On, urgent |
| Which zone was mowed? | On |
| Started / finished | Off |
| Delayed or skipped | Off |

These defaults are **[assumed]**. New installs use persistent notifications until a mobile service is chosen.

Example:

```text
Title: Front lawn: mow blocked
Body:  Possible obstacle: garden hose (91%). Planned for 10:00.
Image: the exact stitched image that was evaluated
```

### Obstacle alert buttons

| Button | Effect |
|---|---|
| Mow Anyway | Runs Bypass All Checks for the zone |
| Skip Today | Confirms the skip and disables the other buttons for this alert |
| Mark as Clean | Saves the frame as a reference and to `false_positive/`, treats this check as passed, and mows if all other checks pass |

- Mow Anyway and Mark as Clean can start a mow for **2 hours** after the alert. Later, Mark as Clean only saves the frame, and Mow Anyway replies that it has expired.
- Within those 2 hours Mark as Clean may start after the latest start time, but blockouts and every other scheduled check still apply, including `auto_mow` **[assumed]**.
- Each alert has a random single-use ID, so an old or repeated tap cannot act on a newer alert.
- Persistent notifications cannot hold buttons, so they link to the same actions in the panel.
- Mobile images use a signed, expiring URL for that exact snapshot.

## 14. Entities and services

**Global**

| Entity | Notes |
|---|---|
| `switch` `dry_run`, `vacation_pause`, `master_enable` | |
| `binary_sensor` `any_obstacle` | Attribute: zones with obstacles |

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

`obstacle_detected` is `unknown` before the first check and after a failed one, never "off".

**Services**: `force_mow`, `just_mow`, `skip_today`, `reset_growth`, `log_product_application`, `clear_product_countdown`, `mark_clean_reference`, `test_vision`. Each targets a zone.

## 15. Sidebar panel

All users can view. Only admins can change settings or use the panel's controls, enforced in the WebSocket API as well as the UI. Entities placed on dashboards follow normal HA permissions.

| Page | Contents |
|---|---|
| Overview | Zone status, next mow, why not, controls, dry-run banner |
| Zones | Turf, schedule, scales, start action, don't-mow countdown |
| Camera | Polygon drawing, mask preview, references, Test Vision Now |
| Passages | Cover mapping, sensors, timings, test open/close |
| Occupancy | Rules |
| Schedule | Windows and blockouts in a week view |
| History | Decision log and annotated snapshots with feedback buttons |
| Settings | Mower, weather, Ollama, notifications, retention |

- Test Vision Now runs the full pipeline and shows the result. It never starts a mow or changes obstacle state.
- Just Mow and Bypass All Checks ask for confirmation in the panel.
- The passage test obeys `dry_run`.

## 16. Quality and release

### Required tests

- An AI "clear" result never starts a zone with `auto_mow` off.
- `dry_run` blocks every actuator call, except finishing a session that was already running.
- Camera and Ollama failures follow the zone's policy, and the default is fail closed.
- No start before passages are confirmed open; timeout aborts and notifies.
- Passages reopen on `returning`, `paused` and `error`, and never close in those states.
- Polygons stay correct when the camera resolution changes.
- Every cell in the section 8 table.
- Growth and wetness against fixed examples, including DST changes.
- Expired and repeated notification taps.
- Restart during each session state.
- `strings.json` and `translations/en.json` match.

### Tooling

`pytest`, `ruff check .`, `mkdocs build --strict`, and a frontend type check and build. GitHub Actions runs these plus hassfest and HACS validation, builds the release bundle, and deploys MkDocs Material to GitHub Pages. Python dependencies are Pillow (shipped with HA) and HA's own HTTP client.

Docs state clearly that the project was vibe-coded with Claude Code, and repeat the AI safety note above.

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

## 17. Assumptions to confirm

Choices made without an interview answer. The most consequential come first.

1. With no battery sensor, a manual dock is treated as a recharge, so "respect it for the day" cannot be detected. The reading that marks a recharge is below 30%.
2. Mark as Clean may start after the latest start time within its 2 hours, but still respects blockouts, weather and `auto_mow`.
3. Bypass Weather/Growth in the dark applies the failure policy immediately, so it is normally refused at night for camera zones.
4. The maximum interval applies all year, so dormant winter lawns are still mowed unless it is raised or `auto_mow` is turned off.
5. The mower is briefly paused to open passages when it resumes by itself after a recharge.
6. An unavailable occupancy sensor counts as occupied, and weather data older than 2 h blocks scheduled mowing.
7. An `unavailable` mower causes its passages to open after 2 min.
8. Default notification types are as listed in section 13.
9. Default numbers: intervals of 2 and 10 days, growth target of 30% of height, start confirmation of 120 s, passage timeout of 60 s, vision validity of 30 min, and low-light brightness of 40/255.
