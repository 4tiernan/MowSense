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

## Install with HACS

You need [HACS](https://hacs.xyz/docs/use/) for this. The button opens MowSense in HACS, where you can download it. Then restart Home Assistant.

[![Open your Home Assistant and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=4tiernan&repository=MowSense&category=integration)

If the button does not work:

1. In HACS, open the menu in the top right corner and choose **Custom repositories**.
2. Add `https://github.com/4tiernan/MowSense` with the type **Integration**.
3. Find MowSense in HACS and download it.
4. Restart Home Assistant.

To install by hand instead, copy the folder `custom_components/mowsense` from the repository to `custom_components/mowsense` in your Home Assistant configuration folder, and restart.

## Add the integration

[![Open your Home Assistant and set up MowSense.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mowsense)

Press the button, or go to **Settings > Devices & services > Add integration** and choose **MowSense**. It asks for:

| Setting | Meaning |
|---|---|
| Mower | The `lawn_mower` entity |
| Weather source | A Home Assistant weather entity, or Open-Meteo |
| Ollama URL (optional) | The address of your Ollama server, such as `http://ollama.local:11434` |

Open-Meteo is an online service run by a third party. If you choose it, MowSense sends it your home coordinates, rounded to two decimals.

Everything else is set up in the **MowSense** page, which appears in the sidebar. You can also change these three settings there, on the Settings page. Continue with the [first setup](first-setup.md).

## Updates

Update through HACS and restart Home Assistant. If the MowSense page still looks old, reload it in your browser.

## Where data is stored

| Data | Location in the configuration folder |
|---|---|
| Settings, records and history | `.storage/mowsense.config`, `.storage/mowsense.state`, `.storage/mowsense.history` |
| Pictures | `mowsense/history`, `mowsense/references`, `mowsense/dataset`, `mowsense/last_check` |

The pictures show your garden. Keep that in mind if you share the folder or a backup of it.

## Remove MowSense

Remove the integration under **Settings > Devices & services**. This deletes its settings, records, history and clean references. Pictures in `mowsense/dataset` stay until you delete the folder yourself.
