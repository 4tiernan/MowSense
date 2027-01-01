# Known limits

## What has been tested

MowSense was vibe-coded with Claude Code. Automated tests check its decisions, its commands and its settings in a **simulated** Home Assistant 2026.10.4. The MowSense page was checked in a desktop browser with example data, at the sizes of a computer and a phone.

The following has **not** been tested:

| Part | Not known yet |
|---|---|
| Mowers | Whether any real mower reports its states and follows commands as MowSense expects |
| Gates and doors | Timing, slow status updates and sensors on real passages |
| Cameras | Whether the brightness limits and reference matching suit real pictures |
| Ollama models | Which models answer in the required format, and how well they find obstacles |
| Phones | Notification buttons and pictures on Android and iOS |
| Home Assistant | The MowSense page inside a real installation, installing from the Marketplace, and versions after 2026.10.4 |
| Growth and wetness | The formulas were not compared with a real lawn |

Use a long [dry run](first-setup.md#4-watch-a-dry-run), and watch the first real mows.

## Mowers

- **Docking while charging.** When MowSense ends a mow while the mower recharges, it sends the dock command to stop the mower from continuing by itself. Some mowers may ignore this. The mower could then leave when its battery is full, and meet a closed passage. If yours does, limit the schedule in the mower's own app, or keep the passages open.
- **Recharge or manual dock.** Many mowers report both in the same way. Without a battery sensor, every early return counts as a recharge.
- **The mower's own schedule.** Turn it off. MowSense does not open passages for a mow that it did not start.
- **One mower.** Several mowers are not supported.

## Passages

- **Slow status updates.** If the mower or the gate reports its state only every minute or so, MowSense also reacts that late. Use **Keep open** while the mower charges, allow more time in the settings of the passage, and prefer a contact sensor that reports at once.
- **Connection problems.** If Home Assistant, the network or the gate fails during a mow, a passage can stay open or closed.

## Obstacle checks

- They run once before a mow, not during it, and not when an interrupted mow resumes.
- They see only what the camera sees inside the drawn area. Small or hidden objects can be missed.

## Language

The entities and settings can be translated, but only English is included. The MowSense page and its notifications are in English only.
