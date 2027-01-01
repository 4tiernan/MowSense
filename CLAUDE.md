## Project Goal
Home Assistant custom integration for automated lawn mower scheduling, weather-based
growth tracking, optional local AI obstacle detection, passage control, and a
custom sidebar web GUI. Architecture should stay modular so new features (such as
hybrid vision detectors or mower-specific options) can be added cleanly later.

## Working Style
- Use the `AskUserQuestion` tool whenever requirements, UX flows, defaults, or
  edge cases are ambiguous before writing significant code.
- Treat `docs/SPEC.md` as the source of truth for v1 features and math. `docs/PLAN.md`
  records the smaller choices made where the spec is silent.
- Focus on v1 scope without hard-coding limits that block future extensions.
- Commit and push work to the `dev` branch, not to a new branch for each set of features.
  Only the owner decides when `dev` is merged into `main`, which the Marketplace installs.
- Keep commits/changes clean; never commit tokens, IP addresses, or real snapshots.

## Home Assistant Guardrails
- Keep integration dependencies light (prefer Pillow over OpenCV, as HA OS
  `musllinux` lacks wheels for `opencv-python-headless`).
- Never block the event loop: run image processing, disk I/O, and dataset writes
  through `hass.async_add_executor_job()`.
- Persist config, polygons, clean references, and state using versioned
  `homeassistant.helpers.storage.Store` (no loose JSON files in `/config`).
- Use `homeassistant.util.dt` for timezone-aware timestamps.
- Keep `strings.json` and `translations/en.json` in sync.
- Target standard `lawn_mower.*` entities for state, dock, pause, and resume, with
  optional templated overrides. Every zone requires its own explicit, templated
  start action (no default or prefill).

## Key Invariants (Cover with Unit Tests)
- An AI "clear" result can NEVER override a disabled zone `auto_mow` switch.
- `dry_run` blocks all real `lawn_mower.*` and `cover.*` actuation calls while
  still running logs, evaluations, and simulated notifications. Sole exception: if
  turned on mid-mow, the already-running session is docked and its passage sequence
  completed before `dry_run` takes full effect.
- Vision/camera timeouts obey the zone's fail-safe policy (default: fail closed).
- Passage `cover` control must confirm `open` before mower transit; abort and
  notify on timeout.
- Polygon coordinates are stored normalized (`0.0–1.0`) so resolution changes
  don't break zones.

## Vision Architecture
- v1 uses local Ollama via a pluggable `VisionProvider` interface so v2 can add
  external HTTP detectors (e.g., YOLO/anomaly sidecar) in a hybrid pipeline.

## Documentation
- Zensical docs (configured in `mkdocs.yml`) in `/docs` deployed to GitHub Pages via GitHub Actions.
- Clearly note that the project was vibe-coded with Claude Code and that AI
  obstacle detection is a convenience layer, not a safety-rated stop.
- Write "Marketplace", not "HACS" (renamed in Home Assistant 2026.11). `hacs.json` and the
  `hacs/action` GitHub action keep their names.

## Verification Commands
Run from the repo root in Git Bash on Windows. On Linux, run `bash scripts/check.sh ...`
directly. Setup details are in `docs/PLAN.md` (Development environment).
- Tests (`pytest`): `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh test`
- Lint (`ruff check .`): `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh lint`
- Docs (`zensical build --strict`): `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash scripts/check.sh docs`
- Frontend: `npm --prefix frontend ci`, then `npm --prefix frontend run typecheck` and
  `npm --prefix frontend run build`. Commit the rebuilt bundle.
- Real Home Assistant with simulated devices: `scripts\dev.cmd` (see `docs/PLAN.md`).
- Panel tests: `npm --prefix frontend test` (unit) and
  `npm --prefix frontend run test:browser` (needs Chrome).
