# MowSense

[![Open your Home Assistant and open MowSense in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=4tiernan&repository=MowSense&category=integration)

MowSense is a Home Assistant custom integration that decides when your robot mower should mow. For each lawn zone it estimates grass growth and wetness from the weather, mows when the zone is due, and shows why it is not mowing. It can also open gates on the mower's route, keep the mower away while people are on the lawn, and ask a local AI model whether something is lying on the grass.

> [!WARNING]
> **AI obstacle detection is a convenience layer, not a safety-rated stop.** Never rely on it to protect people, pets or property. The same goes for occupancy rules and gate control.

> [!NOTE]
> **This project was vibe-coded with Claude Code.** It has automated tests, but it has not been tested on a real mower, gate, camera, Ollama model or phone. See [what has and has not been tested](https://4tiernan.github.io/MowSense/limits/).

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

1. Press this button to open MowSense in the Home Assistant Marketplace, and install it. The Marketplace may ask you to connect to GitHub first.

   [![Open your Home Assistant and open MowSense in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=4tiernan&repository=MowSense&category=integration)

2. Restart Home Assistant.
3. Press this button to set up MowSense:

   [![Open your Home Assistant and set up MowSense.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mowsense)

If the first button does not work, go to **Settings > Marketplace**, choose **Add from link** and enter `https://github.com/4tiernan/MowSense`. Instead of the second button, you can go to **Settings > Devices & services > Add integration** and choose **MowSense**.

On Home Assistant 2026.10, the Marketplace is still a separate integration named [HACS](https://hacs.xyz/docs/use/). Add the address there under **Custom repositories**, with the type **Integration**.

Then follow the [first setup](https://4tiernan.github.io/MowSense/first-setup/), which also explains how to leave dry run safely.

## Documentation

- [Installation](https://4tiernan.github.io/MowSense/installation/) and [first setup](https://4tiernan.github.io/MowSense/first-setup/)
- [Zones and schedule](https://4tiernan.github.io/MowSense/zones/), [growth and weather](https://4tiernan.github.io/MowSense/weather/)
- [Passages](https://4tiernan.github.io/MowSense/passages/), [occupancy](https://4tiernan.github.io/MowSense/occupancy/), [obstacle checks](https://4tiernan.github.io/MowSense/vision/)
- [Notifications](https://4tiernan.github.io/MowSense/notifications/), [entities and services](https://4tiernan.github.io/MowSense/entities/)
- [Why is it not mowing?](https://4tiernan.github.io/MowSense/troubleshooting/) and [known limits](https://4tiernan.github.io/MowSense/limits/)
- [Test checklist](https://4tiernan.github.io/MowSense/test-checklist/) for a new installation
- [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
