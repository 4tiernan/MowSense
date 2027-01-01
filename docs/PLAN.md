# MowSense v1 Build Plan

This plan expands the build order in section 16 of `docs/SPEC.md` (the source of truth; "§" below means a section of it) into deliverables and checks. If the plan and the spec disagree, the spec wins, except for the [owner's decisions](#owners-decisions) recorded here.

## How to use this plan

- Implement only the first step that still has unticked, non-manual items. Add nothing that is not in the spec.
- Tick an item only when it exists and its check passes. Items marked **(manual)** need real devices, GitHub or the owner: leave them unticked and report them. They do not block the next step.
- If you must depart from an interface below, update this file in the same commit, so later steps see the real one.
- Every step ends with the [common checks](#common-checks) passing and one local commit. Do not push. Stage files by explicit path, because `docs/SPEC.md` may carry an uncommitted edit by the owner.
- Each required test has one owning step, labelled **R1–R22** in the order of the §16 "Required tests" list. Key Invariants from `CLAUDE.md` are labelled **K1–K5**.

## Owner's decisions

Decided by the owner on 2027-01-01. They take precedence over the corresponding wording in `docs/SPEC.md`, which is unchanged. Do not settle new questions of this kind silently: stop and report them.

| # | Question | Decision | Replaces | Used in |
|---|---|---|---|---|
| Q1 | When does a session count as real, so that a drain may act on it? | Once it has sent **any real command, including opening a passage**. A drain may therefore close a passage that was opened before the mower started. Simulated sessions are still refused. | §2, "the session made a real start" | Step 3 |
| Q2 | What does Just Mow do while another session is active? | It is **rejected with `session_active`** while any session is active or draining. | §8 table, "Another session is active" for Just Mow | Step 2 (table), step 3 |
| Q3 | Which starts check that the mower is docked and available? | Scheduled and **both Force types** require it (`mower_not_docked`, `mower_unavailable`). Just Mow does not check. | §8 table, which has no such row | Step 2 (table), step 3 |

## Development environment

Probed on 2027-01-01:

| Item | Finding |
|---|---|
| Windows host | Python 3.13.6, uv 0.14.0, Node 22.13.1 and npm. No docker, `gh`, global ruff or mkdocs |
| WSL2 `Ubuntu` | Ubuntu 24.04, x86_64, network access, git, curl, rsync, Python 3.12.3 |
| Missing in WSL | uv, Python 3.14, `ensurepip` (so `python3 -m venv` fails), Node, gcc, ffmpeg. `sudo` needs a password, so `apt` is not available to agents |
| `npm` in WSL | Resolves to the Windows copy under `/mnt/c`. Do not use it |
| HA test harness | `pytest-homeassistant-custom-component` 0.13.375, the newest, pins `homeassistant==2026.10.4` with Pillow 12.3.0. The newest HA is 2026.12.4, with Pillow 13.0.0; it is not tested |
| Dependency resolution | `uv.lock` installs and runs on Python 3.14.11. The test package leaves some of HA's own requirements unpinned, and newer ones break its fixtures, so `pyproject.toml` constrains them to the versions in HA's `package_constraints.txt`. Update those constraints together with the test package |

The setup needs no `sudo` and writes nothing outside the repo:

- `scripts/check.sh` downloads the standalone Linux uv 0.14.0 to `.tools/`, checks its checksum, and points uv's Python, cache and environment (`.venv-wsl`) at git-ignored folders in the repo. It creates whatever is missing.
- Run all Python checks in WSL. Importing `custom_components.mowsense.engine` also imports the package's `__init__.py`, so even the pure tests need HA installed.
- Run all frontend commands on the Windows host. Set `npm_config_cache` as shown below to keep npm's cache in the repo.
- The first install takes about 6 minutes, because `/mnt/c` is slow; use a long timeout or the background. After that, the step 1 tests take about 40 seconds and lint and docs a few seconds.
- `.gitattributes` keeps scripts and the built bundle on LF, since the host has `core.autocrlf=true`.
- To add a Python dependency, edit `pyproject.toml`, then run `scripts/check.sh lock`. For npm, run `npm install` from inside `frontend/`; `npm --prefix frontend install` fails on Windows.

### Common checks

Correct these commands here and in `CLAUDE.md` if they change.

| Check | Run from the repo root in Git Bash |
|---|---|
| Tests | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh test [pytest args]` |
| Lint | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh lint` (runs `ruff check .`) |
| Docs | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh docs` (runs `mkdocs build --strict`) |
| Frontend | `export npm_config_cache="$PWD/.tools/npm-cache"`, `npm --prefix frontend ci`, then `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` |
| Bundle is current | `git diff --exit-code -- custom_components/mowsense/frontend` after a build |

`scripts/check.sh lint --fix` applies automatic fixes. hassfest and HACS validation run only in GitHub Actions, since docker is not available locally.

## Module boundaries and shared interfaces

Paths are relative to `custom_components/mowsense/` and follow the §2 tree, plus a few modules marked "added". Names are binding between steps; private details are not.

| Interface | Owner | Contract |
|---|---|---|
| `models.py` | Step 1 | Typed records for everything in §3, with `to_dict`/`from_dict` and validation that raises `ValidationError` with a field path; `validated()` returns a checked copy. Creating a record directly does not validate it. New fields with a default need no migration. Holds the shared enums, including `StartType` and `SessionPhase`. No HA imports |
| `store.py` | Step 1 | `ConfigStore`, `StateStore`, `HistoryStore`. `ConfigStore.async_update(mutator)` validates, saves and notifies listeners; it is the only way to change settings. The mutator edits a copy, and `data` is read-only. For state and history, edit `data` in place, then call `async_save()` (now, validated) or `async_schedule_save()` (within 30 s). All three are in `entry.runtime_data` (`MowSenseData`) |
| `engine/` | Step 2 | Pure functions on values and timezone-aware datetimes. No HA imports, I/O or clock reads. Compare and subtract datetimes in UTC, because Python ignores DST between two local times |
| `engine/gates.py` | Step 2 | `evaluate(facts, start_type) -> GateResult` with ordered `Blocker` items (§8 names, from `BlockerReason` in `const.py`), `first`, `ready`, `ready_except_vision`, `has(reason)`, `warnings` and `dry_run`. `GateFacts` holds the set of failing `BlockerReason`s and `dry_run`; the coordinator collects it. `StartType` (from `models.py`): `SCHEDULED`, `FORCE_BYPASS_WEATHER`, `FORCE_BYPASS_ALL`, `JUST_MOW` |
| `weather/` | Step 2 | `WeatherProvider` protocol: `async_get_snapshot()` (current values, hourly forecast, timestamp) and `async_get_history(start, end)`, which returns `WeatherHour` records. All values are metric and in UTC |
| `coordinator.py` | Step 2, extended in 3 | `MowSenseCoordinator`: evaluation, debounce and a per-zone `ZoneSnapshot` (in `snapshots`) for entities and the panel; `async_add_listener` reports each evaluation. `next_in_line` and `vision_check_due` tell step 3 what to check or start. `_vision_passed_at` holds passed vision checks and stays empty until step 3. From step 3 it also holds the command facade below |
| Command facade | Step 3 | Coordinator methods used by entities, services, notification taps and the panel alike: `async_request_start(zone_id, start_type, origin)`, `async_skip_today`, `async_reset_growth`, `async_record_full_mow`, `async_log_product`, `async_clear_product`, `async_resume_session`, `async_assign_manual_mow`, `async_set_switch`, `async_test_passage` |
| `control/actuator.py` | Step 3 | `async_execute(command, *, session_id=None, allow_during_dry_run_drain=False) -> ActuationResult` (`SENT`, `SIMULATED`, `REFUSED`, `FAILED`). `command` has a kind (`START`, `DOCK`, `PAUSE`, `RESUME`, `GO_TO`, `OPEN_PASSAGE`, `CLOSE_PASSAGE`) and a target. Nothing else calls a mower, cover or custom action |
| `VisionGate` in `vision/__init__.py` | Step 3 defines, step 5 implements | `async_check(zone_id, start_type) -> VisionOutcome`. Until step 5, `UnavailableVisionGate` reports a failure, so the zone's failure policy applies |
| `VisionProvider` in `vision/__init__.py` | Step 5 | Exactly as in §12. Only `vision/checker.py` calls it |
| `EventSink` in `notify.py` | Step 3 defines, step 5 implements | `async_emit(MowSenseEvent)` with type, zone, urgency, `simulated` and data. Step 3 supplies an implementation that only writes the decision log |
| `http.py` | Step 5, extended in 6 | Step 5: snapshot view and signed URLs. Step 6: static bundle and panel registration |
| `websocket_api.py` | Step 6 | The whole panel API (listed in step 6). It calls the facade and `ConfigStore` and holds no business logic |

## Step 1: Scaffold, CI, storage and models

**Goal:** an installable integration that sets up, stores versioned settings and has every check running. Covers §1, §2 (layout), §3, §16 (tooling, packaging) and the setup rules in §7.

### Deliverables

- [x] `.gitignore`, `.gitattributes`, `pyproject.toml` with test, lint and docs dependency groups, `uv.lock`, pytest and ruff settings.
- [x] `scripts/check.sh` and a working WSL environment as described above. Update the verification commands in `CLAUDE.md`.
- [x] `manifest.json`, `const.py`, `hacs.json` (no `zip_release`). Minimum HA version: **2026.10.0**, the release series that the newest test package runs (2026.10.4). Nothing older can be tested here, and no API used so far needs anything newer.
- [x] `models.py`: mower, zone, passage, occupancy rule, blockouts, windows, notification and retention settings, active session, decision log entry, snapshot/reference/dataset metadata. Includes all spec defaults and validation: turf temperature order, interval rules, polygon range, point count and self-intersection.
- [x] `store.py`: the three stores with versions, migration functions and the APIs above.
- [x] `config_flow.py`: single entry; mower, weather source and optional Ollama URL. Rejects weather entities without hourly forecasts and explains what Open-Meteo sends.
- [x] `__init__.py`: one-time import from `entry.data`, repair issue when the config is missing, unload, and removal that keeps dataset images.
- [x] `strings.json` and `translations/en.json`, including all §8 blocker names.
- [x] `frontend/`: `package.json`, lockfile, strict TypeScript, bundler and a minimal `mowsense-panel` element, built to a committed bundle in `custom_components/mowsense/frontend/`.
- [x] `mkdocs.yml` (Material, task lists enabled) and a short `docs/index.md`, with this plan and the spec building under `--strict`.
- [x] `.github/workflows/`: tests, ruff, docs build, frontend type check and build with bundle comparison, hassfest and HACS validation; Pages deployment from `main`. Written but not yet run on GitHub (see the manual check below).

### Checks

- [x] **R18** Settings are read only from `mowsense.config` after first setup, including an interrupted first setup and the missing-config repair issue.
- [x] **R22** `strings.json` and `translations/en.json` match.
- [x] New-install defaults match §3, and a zone without a start action cannot enable `auto_mow`.
- [x] Store round trips, migrations and model validation, including out-of-range polygon coordinates.
- [x] Config flow: success, second entry refused, weather entity without hourly forecast refused.
- [x] Removal deletes stores, history and references, and keeps dataset images.
- [x] Verify while building: minimum HA version fixed from the APIs used.
- [x] Common checks pass.
- [ ] **(manual)** All GitHub Actions jobs pass once the owner pushes. hassfest 2026.10.4 was run by hand on step 1 and passed. HACS validation is expected to fail until the repo has a README (step 7), a brand icon (not in any step yet), and a GitHub description and topics (owner). Pages must be set to deploy from GitHub Actions.

**Deferred:** registering the sidebar panel (step 6), entities (step 4), image processing (step 5).

## Step 2: Growth, wetness, checks and scheduler

**Goal:** MowSense can work out, without acting, which zone is due and why each zone is or is not ready. Covers §5, §6, §7, §8 and the evaluation timing in §2.

### Deliverables

- [x] `engine/turf.py`: presets and growth target rules.
- [x] `engine/growth.py`: temperature, light, water and soil models, hourly accumulation, gap filling, full and partial mow credit, median duration.
- [x] `engine/wetness.py`: rain, dew, drying and score.
- [x] `engine/gates.py`: every §8 check and blocker, with the check-by-start-type table held as data. Vision, passage and session facts are inputs.
- [x] `engine/scheduler.py`: due rules, windows, quiet hours, blockouts across midnight, overrun hold, zone order, same-day repeat rule, and the "vision may run now" decision with its 15-minute lead and 30-minute validity.
- [x] `weather/ha_entities.py` and `weather/open_meteo.py`: the two providers. Open-Meteo uses HA's HTTP client and rounded coordinates.
- [x] `weather/resolver.py` (added): local override sensors, forecast, rainfall and cloud fallbacks, staleness, unit conversion to metric, and fallback details for `status`.
- [x] `coordinator.py`: 5-minute and change-triggered evaluation with debounce, hourly growth and wetness updates, persistence, `ZoneSnapshot`. It starts nothing yet.

### Checks

- [x] **R8** Every cell of the §8 table, generated from a table written out separately in the test. Rows enacted elsewhere (`dry_run`, passages) are also tested in step 3.
- [x] **R11** Dew leaves `W` unchanged when it is above 0.5 mm.
- [x] **R13** An unavailable override sensor falls back to base weather; stale base weather still blocks.
- [x] **R14** Forecasts without probability, amount or cloud cover use the documented fallbacks.
- [x] **R19** Growth and wetness against fixed examples, including both DST changes.
- [x] Due rules: minimum and maximum interval, `0` disabling the maximum, a zone never mowed, several zones due, a blocked zone passed over.
- [x] Debounce: 1.5 s, with the 5 s limit under a constantly changing sensor.
- [x] A test that no module in `engine/` imports `homeassistant`.
- [x] Common checks pass.

**Deferred:** starting mows, skip and stop flags being set, and the simulated growth counter (step 3). Forecast alerts are sent from step 5.

## Step 3: Actuator, sessions, passages and occupancy

**Goal:** MowSense can run a complete mow safely, including interruptions, `dry_run` and restarts. Covers §2 (`dry_run` enforcement), §4, §9, §10 and §11, with the owner's decisions Q1, Q2 and Q3.

### Deliverables

- [ ] `control/actuator.py`: the only route for real service calls, with the §2 drain checks (a session is real once it has sent any real command, Q1), templated start and override actions, and `go_to_x`.
- [ ] `control/session.py`: the §9 state machine, start confirmation, completion and partial credit, recharge, interruptions, "respect it for the day", draining, manual mow detection, simulated sessions and restart recovery. Only its teardown code may pass `allow_during_dry_run_drain=True`.
- [ ] `control/passages.py`: open and confirm, transit close, reopen on return, safe closing, charging settings, mower-unavailable option, contact inversion, and the passage test (which also obeys safe closing).
- [ ] `control/occupancy.py`: rules, resume behaviour, time limits, unavailable sensors.
- [ ] `coordinator.py`: the scheduled start loop, immediate handling of session events, and the command facade.
- [ ] `VisionGate` with `UnavailableVisionGate`, and `EventSink` with the decision-log implementation.
- [ ] Decision log entries for evaluations, commands (real, simulated or refused) and session changes, with expiry by the history retention setting.
- [ ] Separate simulated growth and `last_mow`, discarded when `dry_run` turns off.

### Checks

- [ ] **R1 / K1** With a fake vision gate returning "clear", a zone with `auto_mow` off never starts.
- [ ] **R2 / K2** `dry_run` blocks every command kind outside a drain, while evaluation, logs and events continue; turned on mid-mow, the real session docks and its passages finish first.
- [ ] **R3** The drain flag is refused for the wrong session, a session not in `DRAINING`, a simulated session, and any start, resume or `go_to_x`.
- [ ] **R5 / K4** No start before passages are confirmed open; timeout aborts, closes opened passages and emits an urgent event.
- [ ] **R6** Passages reopen on `returning`, `paused` and `error`, and never close in those states.
- [ ] **R9** A single Force Mow ignores `skipped_today`, and the flag is still set afterwards.
- [ ] **R10** No vision check runs while another scheduled check fails.
- [ ] **R12** Partial runs leave `last_mow` unchanged; full mows, Record as Full Mow and `reset_growth` update it.
- [ ] **R16** Passages stay open while recharging by default, and contact inversion works.
- [ ] **R17** Auto-resume from the dock runs the full start sequence.
- [ ] **R21** Restart during each session state, including `DRAINING` and an unknown mower state.
- [ ] A drain from each active state, including after a passage has really opened but before the mower starts: the passage is closed (Q1).
- [ ] Every row of the §9 interruption table, for scheduled and forced runs; Just Mow sends only the start action.
- [ ] Just Mow is rejected with `session_active` while a session is active or draining (Q2). Both Force types are rejected unless the mower is docked and available (Q3).
- [ ] A test that no module outside `control/actuator.py` calls mower, cover or custom actions.
- [ ] Common checks pass.
- [ ] **(manual)** Verify while building: whether a dock command cancels the mower's own pending resume while charging.

**Deferred:** HA entities and services (step 4), the real vision check and sending notifications (step 5). Asking which zone was mowed only emits an event here.

## Step 4: Entities and services

**Goal:** everything from steps 2 and 3 can be seen and controlled from HA. Covers §14.

### Deliverables

- [ ] `entity.py` (added): shared base, device grouping, and adding or removing entities as zones change.
- [ ] `switch.py`: three global switches and `auto_mow` per zone.
- [ ] `sensor.py`: `status` with all failing checks, next mow, weather fallbacks and `dry_run`; `wetness_score`; `predicted_growth_mm`.
- [ ] `binary_sensor.py`: `ready_to_mow`, `obstacle_detected` and `mowsense_any_obstacle`, read from stored obstacle state that is `unknown` until step 5 fills it.
- [ ] `button.py`: all six buttons. Mow buttons are unavailable without a start action.
- [ ] `services.py` (added) and `services.yaml`: the nine services. `test_vision` is admin-only.
- [ ] Names, descriptions and status texts in both translation files.

### Checks

- [ ] Each entity reports the right state and attributes from a known `ZoneSnapshot`, and updates when it changes.
- [ ] `mowsense_any_obstacle` follows its three rules.
- [ ] `auto_mow` cannot be turned on without a start action.
- [ ] Each button and service calls the matching facade method; invalid zones are rejected; a non-admin cannot call `test_vision`.
- [ ] Adding, renaming and deleting a zone updates its entities and keeps unique IDs stable.
- [ ] Common checks pass.

**Deferred:** `mark_clean_reference` and `test_vision` are registered but raise a "not available yet" error until step 5. `image.<zone>_last_check` also comes in step 5.

## Step 5: Vision pipeline and notifications

**Goal:** obstacle checks run against Ollama, and people are told about problems and can act on them. Covers §12, §13, the vision parts of §14 and the HTTP access rules in §15.

### Deliverables

- [ ] `vision/__init__.py`: `VisionProvider`, `VisionRequest`, `VisionResult` and `ProviderHealth`.
- [ ] `vision/ollama.py`: model listing, `/api/chat` with a JSON schema, prompt, timeout, retry and health.
- [ ] `vision/preprocess.py`: the §12 image pipeline and low-light measurement. Synchronous Pillow code, always run in an executor.
- [ ] `vision/references.py`: raw reference storage, matching inside the polygon, replacement and pinning.
- [ ] `vision/dataset.py`: three-part items, size cap, retention and startup cleanup.
- [ ] `vision/checker.py` (added): implements `VisionGate`; shared lock, priority and test queue, result rules, failure policy and low-light waiting.
- [ ] `notify.py`: implements `EventSink`; per-event routing, mobile and persistent notifications, "Simulated" labels, and the 30-minute sensor alert.
- [ ] Alert buttons: single-use IDs, 2-hour limit, Mow Anyway, Skip Today, Mark as Clean; also the resume and "which zone?" prompts.
- [ ] `http.py`: snapshot view for signed-in users or signed URLs.
- [ ] `image.py`, real obstacle state, and working `mark_clean_reference` and `test_vision` in place of the step 4 errors.

### Checks

- [ ] **R4 / K3** Camera and Ollama failures follow the zone's policy, and the default is fail closed.
- [ ] **R7 / K5** Polygons stay correct when the camera resolution changes.
- [ ] **R15** Reference matching gives the same result when only pixels outside the polygon change.
- [ ] **R20** Expired and repeated notification taps.
- [ ] Every row of the §12 result table; low light for scheduled and forced checks.
- [ ] Lock: scheduled checks go ahead of waiting tests, waiting is not a timeout, and a second waiting test returns `busy`.
- [ ] Mark as Clean still obeys `auto_mow`, weather and blockouts; Test Vision Now changes no obstacle state.
- [ ] Deleting an item removes all three parts, `last_check` survives, and startup cleanup leaves files from an earlier install alone.
- [ ] Logs contain no tokens, full URLs or coordinates, and the prompt contains no polygon coordinates.
- [ ] Common checks pass.
- [ ] **(manual)** Verify while building: signed snapshot URLs display in the iOS and Android companion apps.
- [ ] **(manual)** Verify while building: which Ollama vision models reliably follow the JSON schema.

**Deferred:** polygon drawing, mask preview and reference review screens (step 6). Until then, persistent notifications link to the panel's address.

## Step 6: Panel

**Goal:** everything can be set up and operated from the sidebar. Covers §15 and the GUI notes and warnings in §5, §6, §9, §10 and §12.

### Deliverables

- [ ] `websocket_api.py`, with every command under `mowsense/`. Reading is open to signed-in users; everything else checks for an admin on the server.

    | Group | Commands |
    |---|---|
    | Read | `subscribe`, `config/get`, `history/list`, `references/list`, `dataset/list` |
    | Settings (admin) | `config/update`, `zone/save`, `zone/delete`, `zone/reorder`, `passage/save`, `passage/delete`, `occupancy/save`, `occupancy/delete`, `ollama/models` |
    | Control (admin) | `zone/action`, `switch/set`, `alert/action`, `passage/test` |
    | Vision (admin) | `vision/test`, `polygon/preview`, `references/capture`, `references/pin`, `references/delete`, `history/feedback`, `dataset/delete` |

- [ ] `http.py`: static bundle with a content hash in its URL, and sidebar registration for all users.
- [ ] `frontend/src/`: app shell, typed API client, unit conversion and one module for each of the eight §15 pages.
- [ ] Overview, Zones, Schedule and Occupancy pages, including start action editing and the partial-run hint.
- [ ] Camera page: polygon editor, mask preview, references, Test Vision Now with `queued` and `running`.
- [ ] Passages, History and Settings pages, including feedback buttons and alert actions.
- [ ] Every GUI warning the spec asks for: Just Mow gates, winter interval, growth target, recharge and manual docks, charging settings, mower-unavailable option, too few references, mismatched references.
- [ ] Confirmation for Just Mow and Bypass All Checks; controls hidden or disabled for non-admins.
- [ ] Rebuilt bundle committed.

### Checks

- [ ] Each WebSocket command: success, invalid input, and refusal for a non-admin where required.
- [ ] Each HTTP endpoint: access rules for anonymous, signed-in and signed requests.
- [ ] Invalid turf values and polygons are rejected by the API, not only the UI.
- [ ] The panel URL hash changes when the bundle changes.
- [ ] The passage test obeys `dry_run`.
- [ ] Frontend type check and build pass, and the committed bundle matches.
- [ ] Common checks pass.
- [ ] **(manual)** Walk through all eight pages in a real HA instance as an admin and as a normal user, on desktop and mobile.

**Deferred:** user documentation and screenshots (step 7).

## Step 7: Documentation and release packaging

**Goal:** someone else can install, set up and understand MowSense. Covers §16 (tooling, packaging) and the safety note at the top of the spec.

### Deliverables

- [ ] `README.md`: what it does, HACS installation, the vibe-coded with Claude Code notice and the AI safety note.
- [ ] `docs/` user pages: installation, first setup (including leaving `dry_run`), zones and start actions, growth and weather, passages, occupancy, vision and Ollama, notifications, entities and services, troubleshooting by blocker reason. Both notices appear here too.
- [ ] Ollama model suggestions, listing only models that were actually tested. If none were, say so.
- [ ] Known limits: mowers that ignore the dock command while charging, and passages with slow polling.
- [ ] `mkdocs.yml`: final navigation.
- [ ] Release version in `manifest.json`, a changelog entry, and a check of `hacs.json` and the minimum HA version against the finished code.
- [ ] Final review of the spec, section by section, against the code. Report gaps rather than adding features.

### Checks

- [ ] `mkdocs build --strict` passes.
- [ ] Documented entity, service and blocker names match the code.
- [ ] No tokens, IP addresses or real snapshots in the repo or its history.
- [ ] Common checks pass from a clean checkout.
- [ ] **(manual)** HACS validation, Pages deployment and a test install through HACS, after the owner pushes and tags a release.

## Choices made in this plan

Small gaps in the spec, settled here so that each step makes the same choice:

- **Dataset cleanup.** §3 keeps dataset images after removal, while §12 cleans up leftover files at startup. Startup cleanup therefore deletes only items recorded as being deleted, never unknown files.
- **Mark as Clean** clears `obstacle_blocked_today` for that zone, since the check then counts as passed.
- **Simulated passages** confirm open at once in a simulated session, because the real cover never moves.
- **Frontend toolchain in step 1.** CI compares the bundle from the start, so the minimal bundle is created with the scaffold and the real panel in step 6.
- **Days.** The minimum and maximum intervals count local calendar days, so a zone mowed on Monday at 14:30 may be mowed again on Wednesday at 10:00.
- **Start action.** §8 has no row for `start_action_missing`. It blocks all four start types, because §4 makes the mow buttons unavailable without one.
- **Stale weather.** Base temperature, humidity and at least one forecast hour in the next 3 h are required, even if local sensors work. Otherwise `weather_stale` blocks. A forecast that cannot be refreshed is used for up to 2 h.
- **Forecast amount.** An hour that is only partly inside the 3 h counts in proportion.
- **Rain sensors.** A rainfall sensor in mm, cm or inches is read as a growing total that may reset, and one in mm/h or similar as a rate. A sensor for "rain in the last 24 h" is therefore not suitable. Current rain blocks if either the rain sensor or the weather source reports it.
- **Solar override.** If it fails, Open-Meteo's own solar value is used when that is the source, and the `Rs` estimate otherwise.
- **Soil water.** `S` is updated before `f_water` is read from it, in the order §6 lists them. Growth and soil use hourly averages, while wetness is updated at every evaluation.
- **Gaps.** More than 1 h without weather is a gap. Missing hours come from history, or else get the average weather of the last 24 known hours, and both growth and wetness are calculated from them. A new zone starts at the current hour.
- **Light on a new install.** Hours of the past day without any data are estimated from sun elevation with unknown cloud (0.5).
- **Priority.** The zone with the highest ratio among those within 15 minutes of their planned start is next, even if a lower one could start a few minutes sooner. A zone waiting for light is passed over.
- **Next mow** is an estimate that assumes growth stays as it is, so a zone below its target shows the date of its maximum interval.
- **Open-Meteo** is asked at most every 15 minutes, or 5 minutes after a failure.
