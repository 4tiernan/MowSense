# MowSense

MowSense is a Home Assistant custom integration that decides when your robot mower should mow. For each lawn zone it estimates grass growth and wetness from the weather, mows when the zone is due, and shows why it is not mowing.

It can also open gates on the mower's route, keep the mower away while people are on the lawn, and ask a local AI model whether something is lying on the grass.

!!! warning "Not a safety device"
    AI obstacle detection is a convenience layer, not a safety-rated stop. Never rely on it to protect people, pets or property. The same goes for occupancy rules and gate control.

!!! note "Vibe-coded, and not yet tested on hardware"
    This project was vibe-coded with Claude Code. It has automated tests, but it has not been tested on a real mower, gate, camera, Ollama model or phone. See [known limits](limits.md).

![The Schedule page of the MowSense panel, with example data](images/schedule.png)

## Where to start

1. [Install MowSense](installation.md).
2. Follow the [first setup](first-setup.md). MowSense starts in **dry run**, so nothing moves until you allow it.
3. If a zone is not mowed when you expect it, see [Why is it not mowing?](troubleshooting.md)

## Words used in this documentation

| Word | Meaning |
|---|---|
| Zone | A part of the lawn that your mower can mow separately |
| Passage | A gate or door between the dock and a zone |
| Start action | The Home Assistant action that starts the mower in one zone |
| Session | One mow, from its last checks until the mower is home and the passages are closed |
| Dry run | Mows are only simulated, and the mower and passages get no commands |
