# Changelog

## 0.1.0 (not released yet)

First version. It has not been tested on real hardware; see [known limits](https://4tiernan.github.io/MowSense/limits/).

- Schedules each lawn zone by predicted growth, wetness, weather and time of day.
- Runs complete mows: start confirmation, recharging, interruptions, partial mows and restarts of Home Assistant.
- Opens and closes passages on the mower's route.
- Interrupts mows with occupancy rules.
- Checks for obstacles with a local Ollama model, clean reference pictures and a dataset of judged pictures.
- Sends notifications with buttons to phones and to Home Assistant.
- Adds a sidebar panel, entities and services.
- Starts in dry run, which sends no commands to the mower or passages.
