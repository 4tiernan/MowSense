# Installation

## What you need

- Home Assistant **2026.10.0** or newer. MowSense is tested with 2026.10.4.
- One robot mower with a `lawn_mower` entity. MowSense supports one mower with any number of zones.
- A way to start the mower in a chosen zone from Home Assistant, such as an action, script or select entity of your mower's integration.
- A `weather` entity with an **hourly** forecast, or Open-Meteo.

Optional:

- A battery sensor for the mower. It is strongly recommended, because without one MowSense cannot tell a recharge from a mower that was sent home by hand.
- `cover` entities for gates or doors on the mower's route.
- `binary_sensor` entities that report people on the lawn.
- A camera that sees the lawn, and an [Ollama](https://ollama.com) server with a model that can read pictures.

## Install from the Marketplace

[![Open your Home Assistant and open MowSense in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=4tiernan&repository=MowSense&category=integration)

1. Press the button, or go to **Settings > Marketplace**, choose **Add from link** and enter `https://github.com/4tiernan/MowSense`. The Marketplace may ask you to connect to GitHub first.
2. Open MowSense in the Marketplace and install it.
3. Restart Home Assistant.

!!! note "Home Assistant 2026.10"
    On Home Assistant 2026.10, the Marketplace is still a separate integration named [HACS](https://hacs.xyz/docs/use/). Add the address there under **Custom repositories**, with the type **Integration**.

To install by hand instead, copy the folder `custom_components/mowsense` from the repository to `custom_components/mowsense` in your Home Assistant configuration folder, and restart.

## Add the integration

[![Open your Home Assistant and set up MowSense.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mowsense)

Press the button, or go to **Settings > Devices & services > Add integration** and choose **MowSense**. It asks for:

| Setting | Meaning |
|---|---|
| Mower | The `lawn_mower` entity |
| Weather source | A Home Assistant weather entity, or Open-Meteo |
| Ollama URL (optional) | The address of your Ollama server, such as `http://192.168.1.10:11434` |

Open-Meteo is an online service run by a third party. If you choose it, MowSense sends it your home coordinates, rounded to two decimals.

Everything else is set up in the **MowSense** page, which appears in the sidebar. You can change these three settings later on its Settings page, or under **Settings > Devices & services > MowSense** with **Reconfigure** in the menu of the entry. Continue with the [first setup](first-setup.md).

## Updates

Update through the Marketplace and restart Home Assistant. If the MowSense page still looks old, reload it in your browser.

## Where data is stored

| Data | Location in the configuration folder |
|---|---|
| Settings, records and history | `.storage/mowsense.config`, `.storage/mowsense.state`, `.storage/mowsense.history` |
| Pictures | `mowsense/history`, `mowsense/references`, `mowsense/dataset`, `mowsense/last_check` |

The pictures show your garden. Keep that in mind if you share the folder or a backup of it.

## Remove MowSense

Remove the integration under **Settings > Devices & services**. This deletes its settings, records, history and clean references. Pictures in `mowsense/dataset` stay until you delete the folder yourself.
