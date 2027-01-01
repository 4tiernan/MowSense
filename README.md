# MowSense

MowSense is a Home Assistant custom integration that decides when your robot mower should mow. For each lawn zone it estimates grass growth and wetness from the weather, mows when the zone is due, and shows why it is not mowing. It can also open gates on the mower's route, keep the mower away while people are on the lawn, and ask a local AI model whether something is lying on the grass.

> [!WARNING]
> **AI obstacle detection is a convenience layer, not a safety-rated stop.** Never rely on it to protect people, pets or property. The same goes for occupancy rules and gate control.

> [!NOTE]
> **This project was vibe-coded with Claude Code.** It has automated tests, but it has not been tested on a real mower, gate, camera, Ollama model or phone. See [what has and has not been tested](docs/limits.md).

![The Schedule page of the MowSense panel, with example data](docs/images/schedule.png)

## Features

- Predicts growth for each zone from grass type, temperature, light and rain.
- Waits for dry grass, and avoids rain, frost, quiet hours and times you block out.
- Opens gates or doors before the mower leaves, and closes them when it is through.
- Pauses or docks the mower while your sensors report people.
- Compares a camera picture with pictures of the clean lawn, using a model on your own [Ollama](https://ollama.com) server. This is optional.
- Starts in **dry run**: everything is checked and logged, but nothing moves until you allow it.

## Requirements

- Home Assistant 2026.10.0 or newer.
- One robot mower with a `lawn_mower` entity, and a way to start it in a chosen zone from Home Assistant.
- A weather entity with an hourly forecast, or the online service Open-Meteo.

## Installation

1. In HACS, open the menu in the top right corner and choose **Custom repositories**.
2. Add `https://github.com/4tiernan/MowSense` with the type **Integration**.
3. Find MowSense in HACS, download it and restart Home Assistant.
4. Go to **Settings > Devices & services > Add integration** and choose **MowSense**.

Then follow the [first setup](docs/first-setup.md), which also explains how to leave dry run safely.

## Documentation

- [Installation](docs/installation.md) and [first setup](docs/first-setup.md)
- [Zones and schedule](docs/zones.md), [growth and weather](docs/weather.md)
- [Passages](docs/passages.md), [occupancy](docs/occupancy.md), [obstacle checks](docs/vision.md)
- [Notifications](docs/notifications.md), [entities and services](docs/entities.md)
- [Why is it not mowing?](docs/troubleshooting.md) and [known limits](docs/limits.md)
- [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
