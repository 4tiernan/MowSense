# MowSense v1 Build Plan

This plan expands the build order in section 16 of `docs/SPEC.md` (the source of truth; "§" below means a section of it) into deliverables and checks. If the plan and the spec disagree, the spec wins. It includes the [owner's decisions](#owners-decisions) recorded here.

## How to use this plan

- Implement only the first step that still has unticked, non-manual items. Add nothing that is not in the spec.
- Tick an item only when it exists and its check passes. Items marked **(manual)** need real devices, GitHub or the owner: leave them unticked and report them. They do not block the next step.
- If you must depart from an interface below, update this file in the same commit, so later steps see the real one.
- Every step ends with the [common checks](#common-checks) passing and one local commit. Do not push. Stage files by explicit path, because `docs/SPEC.md` may carry an uncommitted edit by the owner.
- Each required test has one owning step, labelled **R1–R22** in the order of the §16 "Required tests" list. Key Invariants from `CLAUDE.md` are labelled **K1–K5**.

## Owner's decisions

Decided by the owner on 2027-01-01. `docs/SPEC.md` was updated to match on 2027-01-02; "Replaces" refers to its earlier wording. Do not settle new questions of this kind silently: stop and report them.

| # | Question | Decision | Replaces | Used in |
|---|---|---|---|---|
| Q1 | When does a session count as real, so that a drain may act on it? | Once it has sent **any real command, including opening a passage**. A drain may therefore close a passage that was opened before the mower started. Simulated sessions are still refused. | §2, "the session made a real start" | Step 3 |
| Q2 | What does Just Mow do while another session is active? | It is **rejected with `session_active`** while any session is active or draining. | §8 table, "Another session is active" for Just Mow | Step 2 (table), step 3 |
| Q3 | Which starts check that the mower is docked and available? | Scheduled and **both Force types** require it (`mower_not_docked`, `mower_unavailable`). Just Mow does not check. | §8 table, which has no such row | Step 2 (table), step 3 |

## Development environment

Probed on 2027-01-01:

| Item | Finding |
|---|---|
| Windows host | Python 3.13.6, uv 0.14.0, Node 22.13.1 and npm. No docker, `gh`, global ruff or zensical |
| WSL2 `Ubuntu` | Ubuntu 24.04, x86_64, network access, git, curl, rsync, Python 3.12.3 |
| Missing in WSL | uv, Python 3.14, `ensurepip` (so `python3 -m venv` fails), Node, gcc, ffmpeg. `sudo` needs a password, so `apt` is not available to agents |
| `npm` in WSL | Resolves to the Windows copy under `/mnt/c`. Do not use it |
| HA test harness | `pytest-homeassistant-custom-component` 0.13.375, the newest, pins `homeassistant==2026.10.4` with Pillow 12.3.0. The newest HA is 2026.12.4, with Pillow 13.0.0; it is not tested |
| Dependency resolution | `uv.lock` installs and runs on Python 3.14.11. The test package leaves some of HA's own requirements unpinned, and newer ones break its fixtures, so `pyproject.toml` constrains them to the versions in HA's `package_constraints.txt`. Update those constraints together with the test package |
| Camera integration | Importing it needs `PyTurboJPEG`, which the test package does not install, so the `test` group does. The native library is missing in WSL; HA logs that once, and nothing here uses it |

The setup needs no `sudo` and writes nothing outside the repo:

- `scripts/check.sh` downloads the standalone Linux uv 0.14.0 to `.tools/`, checks its checksum, and points uv's Python, cache and environment (`.venv-wsl`) at git-ignored folders in the repo. It creates whatever is missing.
- Run all Python checks in WSL. Importing `custom_components.mowsense.engine` also imports the package's `__init__.py`, so even the pure tests need HA installed.
- Run all frontend commands on the Windows host. Set `npm_config_cache` as shown below to keep npm's cache in the repo.
- The first install takes about 6 minutes, because `/mnt/c` is slow; use a long timeout or the background. After that, lint and docs take a few seconds. The tests are slow for the same reason; see the limits below.
- `.gitattributes` keeps scripts and the built bundle on LF, since the host has `core.autocrlf=true`.
- To add a Python dependency, edit `pyproject.toml`, then run `scripts/check.sh lock`. For npm, run `npm install` from inside `frontend/`; `npm --prefix frontend install` fails on Windows.

### Common checks

Correct these commands here and in `CLAUDE.md` if they change.

| Check | Run from the repo root in Git Bash |
|---|---|
| Tests | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh test [pytest args]` |
| Lint | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh lint` (runs `ruff check .`) |
| Docs | `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh docs` (runs `zensical build --strict`) |
| Frontend | `export npm_config_cache="$PWD/.tools/npm-cache"`, `npm --prefix frontend ci`, then `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` |
| Panel | After a build: `npm --prefix frontend test`, and `timeout -k 5 170 npm --prefix frontend run test:browser` (about 30 s). The second needs Chrome or Edge, uses `CHROME_PATH` if it is set, and never downloads one. `SCREENSHOTS=<folder>` keeps pictures of every page |
| Bundle is current | `git diff --exit-code -- custom_components/mowsense/frontend` after a build |

#### Trying it in a real Home Assistant

`scripts\dev.cmd` (Windows) builds the panel and runs Home Assistant in WSL at <http://localhost:8123>, with MowSense read directly from the repo. On Linux, build the panel and run `bash scripts/dev.sh`. It needs `scripts/check.sh setup` once.

- After a change, run it again: it replaces the running one. Ctrl+C stops it. A restart from within Home Assistant loads changed Python code, and the panel if it was built.
- `scripts\dev.cmd reset` deletes the account, settings and history of this Home Assistant, to try the first setup again.
- `dev/mowsense_sim` simulates a garden. Its entities start with "Sim": a mower that goes home after 10 minutes, its battery, a button for each of two zones, a gate, a camera and weather. Switches put people in the yard, a toy on the lawn, or make it rain. It is never part of a release.
- Everything is in `~/.mowsense-dev` inside WSL, because Home Assistant starts slowly from `/mnt/c`. The default network of WSL lets only this computer open it. On Linux, other devices on your network can too.

#### Time limits

A command without a limit, or one that hides its output, looks the same as a hang. Step 3 was once stopped for that reason: a 12-minute test run was piped through `tail`, which prints nothing until the end.

- `check.sh` stops any check after `CHECK_TIMEOUT_S` seconds (default 900) and gives it no terminal input. It runs the tests in `PYTEST_WORKERS` processes (default 8).
- Keep the default of 8 workers. Measured on 2027-01-01 for the same 774 tests (the first half below), one run each with nothing else running: 8 workers took 115 s (131 s with startup) and 4 workers 146 s (162 s). More than 8 was not timed. The owner suspects that 12 overloads file access on `/mnt/c`, so do not use it.
- `pyproject.toml` makes a stuck test print its stack after 60 s and fail after 150 s.
- Agents must also limit the WSL call itself, and write to a log in the git-ignored `.tools/logs/` instead of piping into `tail`:

    ```bash
    mkdir -p .tools/logs
    MSYS_NO_PATHCONV=1 timeout -k 10 170 wsl -d Ubuntu -- env CHECK_TIMEOUT_S=160 \
      bash scripts/check.sh test -q tests/test_drain.py </dev/null > .tools/logs/test.log 2>&1
    tail -20 .tools/logs/test.log
    ```

- Agent shells move a command to the background after 180 s, and the whole suite takes about 5 minutes. Run new test files one at a time first. Then run the suite in three parts of at most about 2 minutes, in place of the last arguments above:

    ```bash
    A="tests/test_session.py tests/test_invariants.py"
    B="tests/test_vision_images.py tests/test_vision_checker.py tests/test_alerts.py \
      tests/test_notify.py tests/test_http.py tests/test_entities.py tests/test_start.py"
    # Part 1: $A    Part 2: $B    Part 3: everything else, including any new file:
    printf -- '--ignore=%s ' $A $B
    ```

- `freezer` also stops the clock of the event loop. In a test that uses it, `asyncio.sleep` and timeouts end only when `Yard.nap` or `freezer.tick` moves the time.
- If a limit is reached, find out why before running the command again. Do not poll with `sleep`.

`scripts/check.sh lint --fix` applies automatic fixes. hassfest and Marketplace validation run only in GitHub Actions, since docker is not available locally.

## Module boundaries and shared interfaces

Paths are relative to `custom_components/mowsense/` and follow the §2 tree, plus a few modules marked "added". Names are binding between steps; private details are not.

| Interface | Owner | Contract |
|---|---|---|
| `devices.py`, `entity.py` and `services.py` (added) | Step 4 | `devices.py` keeps one device per zone in step with the settings. `entity.py` has the base classes `MowSenseEntity`, `ZoneEntity` and `SnapshotEntity`, and `async_add_zone_entities`. Entities update after each evaluation and each settings change. `services.py` has the service table and `async_start_mow`, which turns a rejected start into a translated error |
| `ZoneState.obstacle_check` in `models.py` | Step 4 defines, step 5 fills | `ObstacleState`: `checked_at`, `obstacle` (None after a failed check), confidence, objects, reasoning and model. The obstacle entities read it |
| `models.py` | Step 1 | Typed records for everything in §3, with `to_dict`/`from_dict` and validation that raises `ValidationError` with a field path; `validated()` returns a checked copy. Creating a record directly does not validate it. New fields with a default need no migration. Holds the shared enums, including `StartType` and `SessionPhase`. No HA imports |
| `store.py` | Step 1 | `ConfigStore`, `StateStore`, `HistoryStore`. `ConfigStore.async_update(mutator)` validates, saves and notifies listeners; it is the only way to change settings. The mutator edits a copy, and `data` is read-only. For state and history, edit `data` in place, then call `async_save()` (now, validated) or `async_schedule_save()` (within 30 s). All three are in `entry.runtime_data` (`MowSenseData`) |
| `engine/` | Step 2 | Pure functions on values and timezone-aware datetimes. No HA imports, I/O or clock reads. Compare and subtract datetimes in UTC, because Python ignores DST between two local times |
| `engine/gates.py` | Step 2 | `evaluate(facts, start_type) -> GateResult` with ordered `Blocker` items (§8 names, from `BlockerReason` in `const.py`), `first`, `ready`, `ready_except_vision`, `has(reason)`, `warnings` and `dry_run`. `GateFacts` holds the set of failing `BlockerReason`s and `dry_run`; the coordinator collects it. `StartType` (from `models.py`): `SCHEDULED`, `FORCE_BYPASS_WEATHER`, `FORCE_BYPASS_ALL`, `JUST_MOW` |
| `weather/` | Step 2 | `WeatherProvider` protocol: `async_get_snapshot()` (current values, hourly forecast, timestamp) and `async_get_history(start, end)`, which returns `WeatherHour` records. All values are metric and in UTC |
| `coordinator.py` | Step 2, extended in 3 | `MowSenseCoordinator`: evaluation, debounce and a per-zone `ZoneSnapshot` (in `snapshots`) for entities and the panel; `async_add_listener` reports each evaluation. `next_in_line` and `vision_check_due` tell step 3 what to check or start. `_vision_passed_at` holds passed vision checks. It applies vision results and the failure policy, starts scheduled mows, and holds the command facade below |
| Command facade | Step 3 | Coordinator methods used by entities, services, notification taps and the panel alike: `async_request_start(zone_id, start_type, origin) -> StartResult` (`accepted`, `blockers`, `warnings`), `async_skip_today`, `async_reset_growth`, `async_record_full_mow`, `async_log_product`, `async_clear_product`, `async_resume_session`, `async_assign_manual_mow`, `async_set_switch(SwitchName, on, zone_id)`, `async_test_passage(passage_id, open_it=...)`. `async_mark_clean_reference` and `async_test_vision(zone_id, on_state=None) -> CheckRun` raise a translated `HomeAssistantError`; `on_state` hears `queued` and `running`, and `CheckRun.stitched` is the image. `async_accept_clean` is for `AlertDesk`. `async_resume_session(prompt=None)` takes the ID of the question that is answered. Unknown targets raise `ServiceValidationError` with a translated message |
| `control/session.py` | Step 3 | `SessionManager`, in `coordinator.sessions`. The session is `state.data.session`; its record holds everything a restart needs. Only the facade and the coordinator call it |
| `control/actuator.py` | Step 3 | `async_execute(command, *, session_id=None, allow_during_dry_run_drain=False, guard=None) -> ActuationResult` (`SENT`, `SIMULATED`, `REFUSED`, `FAILED`). `command` has a kind (`START`, `DOCK`, `PAUSE`, `RESUME`, `GO_TO`, `OPEN_PASSAGE`, `CLOSE_PASSAGE`) and a target. `guard` is asked last, right before the call. `SENT` means that the call was made, not that it worked. Nothing else calls a mower, cover or custom action. `async_validate_action` checks a custom action, also for the panel |
| `VisionGate` in `vision/__init__.py` | Step 3 defines, step 5 implements | `async_check(zone_id, start_type) -> VisionOutcome`, which always returns. The status is `CLEAR`, `OBSTACLE`, `FAILED` or `LOW_LIGHT`, and the coordinator applies the day flags, the failure policy and waiting for light |
| `VisionProvider` in `vision/__init__.py` | Step 5 | Exactly as in §12. Raises `VisionError` with a stable `code` if there is no valid answer. Only `vision/checker.py` calls it. `vision/ollama.py` also has `async_list_models(hass, url)` for the panel |
| `VisionChecker` in `vision/checker.py` (added) | Step 5 | `coordinator.checker`. Implements `VisionGate`, tests and clean captures, and holds the image stores `snapshots`, `references` and `dataset`. Their shared base is `vision/images.py` (added): `records(zone_id)`, `get(id)`, `async_read(record)`, `async_delete(ids)`. `references.async_pin` pins, `dataset.async_add` takes feedback, and `has_same_aspect` in `references.py` finds mismatched references |
| `AlertDesk` in `alerts.py` (added) | Step 5 | `coordinator.alerts`. `async_use(alert_id, AlertAction, origin) -> AlertReply` is what each alert button does, on a phone and in the panel. It also handles taps on the Resume and zone buttons |
| `delays.py` (added) | Step 5 | `DelayWatcher`: delayed and skipped mows, and the sensor alert |
| `EventSink` in `notify.py` | Step 3 defines, step 5 implements | `async_emit(MowSenseEvent)` with type, code, zone, urgency, `simulated` and data. Types match the routes in `NotificationSettings`, plus `RESUME_PROMPT` for the Resume button. `Notifier` logs each event and sends it in the background, so a mow never waits for a phone |
| `http.py` | Step 5, extended in 6 | Step 5: `/api/mowsense/snapshot/<id>` and `async_sign_snapshot`. Step 6: the same for `reference/<id>` and `dataset/<id>`, static bundle and panel registration |
| `settings.py` (added) | Step 6 | Pure functions that the panel's commands pass to `ConfigStore.async_update`: save, delete and reorder zones, passages and rules, and change the other settings. Only the fields that are sent change |
| `websocket_api.py` | Step 6 | The whole panel API (listed in step 6). It calls the facade and `ConfigStore` and holds no business logic. `subscribe` sends an `overview` after each change, and `config_changed` when the panel should ask for the settings again. `SnapshotMeta.feedback` records what a person said about a picture |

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
- [x] `mkdocs.yml` (built with Zensical since 2027-01-01, in place of Material for MkDocs; task lists enabled) and a short `docs/index.md`, with this plan and the spec building under `--strict`.
- [x] `.github/workflows/`: tests, ruff, docs build, frontend type check and build with bundle comparison, hassfest and Marketplace validation; Pages deployment from `main`. Written but not yet run on GitHub (see the manual check below).

### Checks

- [x] **R18** Settings are read only from `mowsense.config` after first setup, including an interrupted first setup and the missing-config repair issue.
- [x] **R22** `strings.json` and `translations/en.json` match.
- [x] New-install defaults match §3, and a zone without a start action cannot enable `auto_mow`.
- [x] Store round trips, migrations and model validation, including out-of-range polygon coordinates.
- [x] Config flow: success, second entry refused, weather entity without hourly forecast refused.
- [x] Removal deletes stores, history and references, and keeps dataset images.
- [x] Verify while building: minimum HA version fixed from the APIs used.
- [x] Common checks pass.
- [ ] **(manual)** All GitHub Actions jobs pass once the owner pushes. hassfest 2026.10.4 was run by hand on the finished code (step 7) and passed. Marketplace validation is expected to fail until the owner adds GitHub topics. Pages must be set to deploy from GitHub Actions.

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

- [x] `control/actuator.py`: the only route for real service calls, with the §2 drain checks (a session is real once it has sent any real command, Q1), templated start and override actions, and `go_to_x`.
- [x] `control/session.py`: the §9 state machine, start confirmation, completion and partial credit, recharge, interruptions, "respect it for the day", draining, manual mow detection, simulated sessions and restart recovery. Only its teardown code may pass `allow_during_dry_run_drain=True`.
- [x] `control/passages.py`: open and confirm, transit close, reopen on return, safe closing, charging settings, mower-unavailable option, contact inversion, and the passage test (which also obeys safe closing).
- [x] `control/occupancy.py`: rules, resume behaviour, time limits, unavailable sensors.
- [x] `coordinator.py`: the scheduled start loop, immediate handling of session events, and the command facade.
- [x] `engine/records.py` (added): full, partial and simulated credit, Record as Full Mow and reset.
- [x] `VisionGate` with `UnavailableVisionGate`, and `EventSink` with the decision-log implementation.
- [x] `decision_log.py` (added): entries for evaluations (when the blockers of a zone change), commands (real, simulated or refused) and session changes, with expiry by the history retention setting.
- [x] Separate simulated growth and `last_mow`, discarded when `dry_run` turns off.

### Checks

- [x] **R1 / K1** With a fake vision gate returning "clear", a zone with `auto_mow` off never starts.
- [x] **R2 / K2** `dry_run` blocks every command kind outside a drain, while evaluation, logs and events continue; turned on mid-mow, the real session docks and its passages finish first.
- [x] **R3** The drain flag is refused for the wrong session, a session not in `DRAINING`, a simulated session, and any start, resume or `go_to_x`.
- [x] **R5 / K4** No start before passages are confirmed open; timeout aborts, closes opened passages and emits an urgent event.
- [x] **R6** Passages reopen on `returning`, `paused` and `error`, and never close in those states.
- [x] **R9** A single Force Mow ignores `skipped_today`, and the flag is still set afterwards.
- [x] **R10** No vision check runs while another scheduled check fails.
- [x] **R12** Partial runs leave `last_mow` unchanged; full mows, Record as Full Mow and `reset_growth` update it.
- [x] **R16** Passages stay open while recharging by default, and contact inversion works.
- [x] **R17** Auto-resume from the dock runs the full start sequence.
- [x] **R21** Restart during each session state, including `DRAINING` and an unknown mower state.
- [x] A drain from each active state, including after a passage has really opened but before the mower starts: the passage is closed (Q1).
- [x] Every row of the §9 interruption table, for scheduled and forced runs; Just Mow sends only the start action.
- [x] Just Mow is rejected with `session_active` while a session is active or draining (Q2). Both Force types are rejected unless the mower is docked and available (Q3).
- [x] A test that no module outside `control/actuator.py` calls mower, cover or custom actions.
- [x] Common checks pass.
- [ ] **(manual)** Verify while building: whether a dock command cancels the mower's own pending resume while charging.

**Deferred:** HA entities and services (step 4), the real vision check and sending notifications (step 5). Asking which zone was mowed only emits an event here.

## Step 4: Entities and services

**Goal:** everything from steps 2 and 3 can be seen and controlled from HA. Covers §14.

### Deliverables

- [x] `entity.py` and `devices.py` (added): shared base, device grouping, and adding or removing entities as zones change.
- [x] `switch.py`: three global switches and `auto_mow` per zone.
- [x] `sensor.py`: `status` with all failing checks, next mow, weather fallbacks and `dry_run`; `wetness_score`; `predicted_growth_mm`.
- [x] `binary_sensor.py`: `ready_to_mow`, `obstacle_detected` and `mowsense_any_obstacle`, read from stored obstacle state that is `unknown` until step 5 fills it.
- [x] `button.py`: all five buttons of §14. Mow buttons are unavailable without a start action.
- [x] `services.py` (added) and `services.yaml`: the nine services. `test_vision` is admin-only.
- [x] Names, descriptions and status texts in both translation files.

### Checks

- [x] Each entity reports the right state and attributes from a known `ZoneSnapshot`, and updates when it changes.
- [x] `mowsense_any_obstacle` follows its three rules.
- [x] `auto_mow` cannot be turned on without a start action.
- [x] Each button and service calls the matching facade method; invalid zones are rejected; a non-admin cannot call `test_vision`.
- [x] Adding, renaming and deleting a zone updates its entities and keeps unique IDs stable.
- [x] Common checks pass.

**Deferred:** `mark_clean_reference` and `test_vision` are registered but raise a "not available yet" error until step 5. `image.<zone>_last_check` also comes in step 5.

## Step 5: Vision pipeline and notifications

**Goal:** obstacle checks run against Ollama, and people are told about problems and can act on them. Covers §12, §13, the vision parts of §14 and the HTTP access rules in §15.

### Deliverables

- [x] `vision/__init__.py`: `VisionProvider`, `VisionRequest`, `VisionResult` and `ProviderHealth`.
- [x] `vision/ollama.py`: model listing, `/api/chat` with a JSON schema, prompt, timeout, retry and health.
- [x] `vision/preprocess.py`: the §12 image pipeline and low-light measurement. Synchronous Pillow code, always run in an executor.
- [x] `vision/references.py`: raw reference storage, matching inside the polygon, replacement and pinning.
- [x] `vision/dataset.py`: three-part items, size cap, retention and startup cleanup.
- [x] `vision/checker.py` (added): implements `VisionGate`; shared lock, priority and test queue, result rules, failure policy and low-light waiting.
- [x] `notify.py`: implements `EventSink`; per-event routing, mobile and persistent notifications, "Simulated" labels, and the 30-minute sensor alert.
- [x] Alert buttons: single-use IDs, 2-hour limit, Mow Anyway, Skip Today, Mark as Clean; also the resume and "which zone?" prompts.
- [x] `http.py`: snapshot view for signed-in users or signed URLs.
- [x] `vision/images.py`, `alerts.py` and `delays.py` (added): image files with their records, the alert buttons, and delayed or skipped mows.
- [x] `image.py`, real obstacle state, and working `mark_clean_reference` and `test_vision` in place of the step 4 errors.

### Checks

- [x] **R4 / K3** Camera and Ollama failures follow the zone's policy, and the default is fail closed.
- [x] **R7 / K5** Polygons stay correct when the camera resolution changes.
- [x] **R15** Reference matching gives the same result when only pixels outside the polygon change.
- [x] **R20** Expired and repeated notification taps.
- [x] Every row of the §12 result table; low light for scheduled and forced checks.
- [x] Lock: scheduled checks go ahead of waiting tests, waiting is not a timeout, and a second waiting test returns `busy`.
- [x] Mark as Clean still obeys `auto_mow`, weather and blockouts; Test Vision Now changes no obstacle state.
- [x] Deleting an item removes all three parts, `last_check` survives, and startup cleanup leaves files from an earlier install alone.
- [x] Logs contain no tokens, full URLs or coordinates, and the prompt contains no polygon coordinates.
- [x] Common checks pass.
- [ ] **(manual)** Verify while building: signed snapshot URLs display in the iOS and Android companion apps.
- [ ] **(manual)** Verify while building: which Ollama vision models reliably follow the JSON schema.

**Deferred:** polygon drawing, mask preview and reference review screens (step 6). Until then, persistent notifications link to the panel's address.

## Step 6: Panel

**Goal:** everything can be set up and operated from the sidebar. Covers §15 and the GUI notes and warnings in §5, §6, §9, §10 and §12.

### Deliverables

- [x] `websocket_api.py`, with every command under `mowsense/`. Reading is open to signed-in users; everything else checks for an admin on the server.

    | Group | Commands |
    |---|---|
    | Read | `subscribe`, `config/get`, `history/list`, `references/list`, `dataset/list` |
    | Settings (admin) | `config/update`, `zone/save`, `zone/delete`, `zone/reorder`, `passage/save`, `passage/delete`, `occupancy/save`, `occupancy/delete`, `ollama/models` |
    | Control (admin) | `zone/action`, `evaluate`, `session/resume`, `switch/set`, `alert/action`, `passage/test` |
    | Vision (admin) | `vision/test`, `polygon/preview`, `references/capture`, `references/pin`, `references/delete`, `history/feedback`, `dataset/delete` |

- [x] `http.py`: static bundle with a content hash in its URL, and sidebar registration for all users.
- [x] `frontend/src/`: app shell, typed API client, unit conversion and one module for each of the eight §15 pages.
- [x] Overview, Zones, Schedule and Occupancy pages, including start action editing and the partial-run hint.
- [x] Camera page: polygon editor, mask preview, references, Test Vision Now with `queued` and `running`.
- [x] Passages, History and Settings pages, including feedback buttons and alert actions.
- [x] Every GUI warning the spec asks for: Just Mow gates, winter interval, growth target, recharge and manual docks, charging settings, mower-unavailable option, too few references, mismatched references.
- [x] Confirmation for Just Mow and Bypass All Checks; controls hidden or disabled for non-admins.
- [x] Rebuilt bundle committed.

### Checks

- [x] Each WebSocket command: success, invalid input, and refusal for a non-admin where required.
- [x] Each HTTP endpoint: access rules for anonymous, signed-in and signed requests.
- [x] Invalid turf values and polygons are rejected by the API, not only the UI.
- [x] The panel URL hash changes when the bundle changes.
- [x] The passage test obeys `dry_run`.
- [x] Frontend type check and build pass, and the committed bundle matches.
- [x] Unit tests of the panel's logic (units, polygons, week plan, drafts), and the built bundle in an installed Chrome with Home Assistant mocked: every page at 1280 and 390 px, light, dark, as a normal user and without zones, with no console errors and nothing wider than the page; plus drawing, saving, confirmations and alerts.
- [x] The mocked answers have the fields of the real API (`test_browser_tests_use_real_answers`).
- [x] Common checks pass.
- [ ] **(manual)** Walk through all eight pages in a real HA instance as an admin and as a normal user, on desktop and mobile.

**Deferred:** user documentation and screenshots (step 7).

## Step 7: Documentation and release packaging

**Goal:** someone else can install, set up and understand MowSense. Covers §16 (tooling, packaging) and the safety note at the top of the spec.

### Deliverables

- [x] `README.md`: what it does, Marketplace installation, the vibe-coded with Claude Code notice and the AI safety note.
- [x] `docs/` user pages: installation, first setup (including leaving `dry_run`), zones and start actions, growth and weather, passages, occupancy, vision and Ollama, notifications, entities and services, troubleshooting by blocker reason. Both notices appear here too.
- [x] Ollama model suggestions, listing only models that were actually tested. If none were, say so.
- [x] Known limits: mowers that ignore the dock command while charging, and passages with slow polling.
- [x] `mkdocs.yml`: final navigation.
- [x] Release version in `manifest.json` (0.1.0, because nothing was tested on hardware), a changelog entry, and a check of `hacs.json` and the minimum HA version against the finished code.
- [x] Final review of the spec, section by section, against the code. Report gaps rather than adding features.

### Checks

- [x] `zensical build --strict` passes.
- [x] Documented entity, service and blocker names match the code (`tests/test_docs.py`, which also compares the grass types, the versions and both notices).
- [x] No tokens, IP addresses or real snapshots in the repo or its history.
- [x] Common checks pass from a clean checkout.
- [ ] **(manual)** Marketplace validation, Pages deployment and a test install from the Marketplace, after the owner pushes and tags a release.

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
- **Rain sensors.** A rainfall sensor in mm/h or similar is read as a rate. One in mm, cm or inches is a total: rain in the last 24 h by default, as the owner decided on 2027-01-01, or a growing total that may reset (`rainfall_kind`). Current rain blocks if either the rain sensor or the weather source reports it.
- **Solar override.** If it fails, Open-Meteo's own solar value is used when that is the source, and the `Rs` estimate otherwise.
- **Soil water.** `S` is updated before `f_water` is read from it, in the order §6 lists them. Growth and soil use hourly averages, while wetness is updated at every evaluation.
- **Gaps.** More than 1 h without weather is a gap. Missing hours come from history, or else get the average weather of the last 24 known hours, and both growth and wetness are calculated from them. A new zone starts at the current hour.
- **Light on a new install.** Hours of the past day without any data are estimated from sun elevation with unknown cloud (0.5).
- **Priority.** The zone with the highest ratio among those within 15 minutes of their planned start is next, even if a lower one could start a few minutes sooner. A zone waiting for light is passed over.
- **Next mow** is an estimate. A zone below its target is due when growth like that of the past 24 h takes it there, or at its maximum interval if that comes first. Only the display uses this; the schedule goes by the real growth.
- **Open-Meteo** is asked at most every 15 minutes, or 5 minutes after a failure.
- **Forced starts** are tried once. If a check fails, they are rejected with the reasons, and do not wait for it to pass.
- **Failed starts.** After a start that failed or was not confirmed, the schedule does not try the zone again that day (`partial_mow_today`). The same goes for a passage that did not open (`passage_not_confirmed`). A person can try again at once.
- **Late starts.** A mower may still leave after an unconfirmed start, so its passages stay open for at least 2 min after the start action. If it leaves while the session is still closing, the mow continues as a normal one.
- **All passages on the route** are opened and later closed, including one that was already open. Only one that already reports open after a reversed command must settle for 10 s first.
- **Passages open early** on the way home: as soon as MowSense sends the dock command, and not only when the mower reports `returning`.
- **After a pause at a closed passage**, MowSense sends the mower on by itself once the passage is open: home if it was returning, back to work if it was leaving.
- **Safe closing** allows closing only while the mower reports `docked` or `mowing`. `idle` and unknown states count as unsafe. With a mower-passed sensor, a passage waits for the sensor and is not closed by the timer, except after a resume.
- **Several occupancy rules.** `dock` wins over `go_to`, which wins over `pause`. Resuming uses the longest clear time, the shortest maximum pause, and asks if any of the rules asks. If a `go_to` action fails, the mower is paused instead.
- **Occupied again.** If the mower starts moving during a hold while the area is occupied, the rule runs again. After an unconfirmed resume, MowSense does not try again by itself, and the maximum pause still applies.
- **Resuming a mow** checks the global switches, occupancy and the dock, plus rain and blockouts for a scheduled one. The window and growth no longer matter.
- **Recharge limit.** A mow that ends after 3 h of charging counts as not interrupted, so the zone does not start over that day.
- **A person starts the mower** while a session is ending: the finished run is credited, and the new mow is a manual one. MowSense keeps the passages that it opened open until the mower is home.
- **Manual mows** never set `stopped_by_person_today`, but a partial one sets `partial_mow_today`. Without a zone the run is kept until someone assigns it, at most the last 10.
- **Just Mow** also gets a start confirmation alert, which is not a command.
- **Mowing time across a restart.** If the mower is still mowing afterwards, the time in between counts. If it is docked, only the time that was seen counts.
- **Restart during a hold.** The area must be clear for the full time again before the mow resumes.
- **Mower unavailable.** The alert is sent after 2 min with or without a session. Passages open only for a session that uses them, and not before the mower has reported once after a restart.
- **Passage test** is refused during any session.
- **Leaving during a drain.** A mower that starts mowing while a session is draining is sent home again, even if a person started it.
- **Restart before the start action.** The start is given up and its passages are closed. Only a mow that waits for occupancy to clear may start the mower again after a restart.
- **Obstacle check without an answer.** Each check has 170 s from the moment it gets the lock: 10 s for the camera, 60 s for each of two attempts, and the rest for the images. The coordinator also ends any check after 15 min, which is longer than a check can wait for its turn. Both count as a failed check.
- **Real mow during a dry run.** It ends a simulated session and changes the real values.
- **Custom actions** may take longer than 10 s and then continue in the background. Start, resume and go-to actions that are still running are stopped when a drain begins, `dry_run` turns on or a start fails.
- **Devices.** MowSense is one device and each zone another, named after the zone. Renaming a zone renames its device but keeps its entity IDs; deleting it removes its entities.
- **Entity IDs** use the names of §14 in every language, such as `sensor.front_lawn_predicted_growth_mm`.
- **Services** take the zone as `device_id`, one zone per call. `force_mow` has a `bypass` field, `weather` (default) or `all`. Every signed-in user may call the services, except `test_vision`; the owner confirmed this on 2027-01-01.
- **Rejected starts.** A mow button or service that is refused raises an error that lists the reasons. Warnings, such as the don't-mow countdown with Bypass All Checks, are only in the decision log until the panel shows them.
- **Status** is `ready` when nothing blocks. Its attribute `obstacle_check_enabled` tells whether the zone has a camera and a polygon (§12).
- **Growth sensor** shows the real growth, also during a dry run. After a simulated mow, the attribute `simulated_growth_mm` has the value that the schedule uses.
- **Any obstacle** counts a zone as camera-enabled once it has a camera, even without a polygon, so it then stays `unknown`.
- **Waiting for light** ends 1 min before the latest start, so that a `fail_open` zone can still start in time. A frame that was too dark is tried again after about 10 min. A dark frame is never sent to the model.
- **A failed check** without an evaluated image (camera, light, or no server and model set up) keeps the earlier `last_check` image.
- **Saving problems.** If the evaluated image cannot be saved, the verdict still counts.
- **Alert buttons** appear only if the zone is blocked, so not when a `fail_open` zone mows anyway. A failed check gets them too, with Mark as Clean only if there is an image.
- **Old alerts.** A newer check of the zone ends what an older alert can start, just like the 2 hours. An alert from a dry run never starts a real mow. Skip Today works only on the day of the alert.
- **Single use.** If a mow is rejected or the image cannot be saved, nothing happened, so the alert can be used again. Every other use is final. Each first use gets a reply, which replaces the alert; repeated taps are only logged.
- **Mark as Clean** tries to start at once, and the passed check is then valid for 30 min from the tap. Only after the latest start of the alert's day does the window not matter. If all 4 references are pinned, the frame goes only to the dataset.
- **Mark clean reference** also needs a polygon, because the dataset item includes a stitched image. With 4 pinned references it is refused.
- **Resume prompts** use the route for mower and passage problems, because §13 gives them none. An old button does not answer a newer question.
- **Delayed** is sent once a day per zone, when only weather, blockouts, occupancy, the mower, its battery or light hold up a due zone inside its window. **Skipped** follows if it still has not started after the latest start. A start given up because of the obstacle check is not reported twice.
- **Sensor alert.** A zone is otherwise due if nothing else blocks it. Rain, dew and frost do not count as something else while the weather is stale, because they come from the same old data.
- **Notification texts** are in English, in `notify.py`. Signed image links last 24 h. Android shows only the first 3 zone buttons of "Which zone?", and iOS 10.
- **Test service.** `test_vision` can return its result as response data. A test keeps no image.
- **Deletions.** Snapshots and references are marked before deletion in the same way as dataset items. Images are tidied at startup and hourly. References and images of a deleted zone stay until they expire or MowSense is removed.
- **Entity fields** search by name or ID and read the entities of Home Assistant each time their list is drawn, so new ones appear without a reload.
- **Start actions** can also be one button entity, which is stored as an ordinary `button.press` or `input_button.press` action.
- **Actions in the panel** are otherwise edited as YAML text, and Home Assistant validates them on saving. Its own action editor is not a public interface for custom panels.
- **Panel controls** are plain HTML inputs in the theme's colours, since Home Assistant loads its own components only when one of its pages needs them. The panel is in English.
- **The sidebar entry** exists while MowSense is loaded. If the bundle is missing, MowSense logs an error and keeps working without the panel.
- **What normal users see.** All pages, with the controls disabled or hidden. The Ollama address is shown without a user name or password. Signed-in users can open reference and dataset images, like snapshots.
- **Resume in the panel.** A mow that waits for a person gets a Resume button on the Overview, so `session/resume` was added to the commands.
- **Deleting a zone** also deletes the occupancy rules and blockouts that were only about it, because an empty list must not turn into "every zone". A passage that is on a zone's route cannot be deleted.
- **Alerts on the Overview** are the latest unanswered one of each zone, for the rest of the day and at least 2 h.
- **Feedback.** Each picture takes one answer, which confirms the result. Mark as Clean is offered in History only while its alert is unused. The spec has no button for an obstacle that the model missed, so there is none.
- **Dataset review** is a tab of the History page.
- **Confirmation** is also asked for Mow Anyway, which skips the obstacle check. Turning `dry_run` off does not ask.
- **Test Vision Now** is cancelled when the page is left, so that it does not hold up other checks.
- **Version.** The first release is 0.1.0 and not 1.0.0, until it has worked on real hardware. The owner can change it before tagging; `tests/test_docs.py` keeps the four places that name it equal.
- **Screenshot.** The documentation has one picture of the panel, made by the browser tests with example data. Pages that show camera pictures are left out, since the example data has none.
