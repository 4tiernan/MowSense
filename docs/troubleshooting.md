# Why is it not mowing?

The **Overview** page shows for each zone why it is not mowed. The first reason is in bold, followed by all others. The same reasons are in the status sensor of the zone. **History > Decision log** shows when they changed, and which commands MowSense sent.

## Reasons

These reasons apply to the schedule. [Forced mows](zones.md#ways-to-start-a-mow) ignore many of them.

| Reason | Shown as | What to do |
|---|---|---|
| `master_disabled` | MowSense is turned off | Turn on **Master enable** |
| `vacation_paused` | Paused for vacation | Turn off **Vacation pause** |
| `auto_mow_off` | Automatic mowing is off | Turn on **Automatic mowing** for the zone |
| `start_action_missing` | No start action set | Add a [start action](zones.md#start-action) |
| `skipped_today` | Skipped today | Wait until tomorrow, or force a mow |
| `stopped_by_person` | Stopped by a person today | Someone paused or docked the mower. Applies to every zone until tomorrow |
| `obstacle_blocked_today` | Obstacle found today | Look at the lawn, then use the [alert](notifications.md#obstacle-alerts) |
| `vision_failed_today` | Obstacle check failed today | See [Obstacle checks fail](#obstacle-checks-fail) |
| `partial_mow_today` | Already partly mowed today | The run was too short, or the start failed. If this happens often, check the [typical duration](zones.md#typical-duration) |
| `growth_below_target` | Grass is not long enough | Wait, or lower the growth target |
| `min_interval` | Mowed too recently | Wait, or lower the minimum interval |
| `outside_window` | Outside the mowing window | Wait for the preferred start, or change the window of this day |
| `blockout` | Blockout or quiet hours | Wait, or change the Schedule page |
| `would_overrun_blockout` | Would run into a blockout | Allow an earlier start. The typical duration must fit before the blockout |
| `product_countdown` | Waiting after a lawn product | Wait, or press **Clear** on the Zones page |
| `wet_lawn` | Lawn is too wet | Wait. If the lawn is in fact dry, raise the drying scale |
| `raining` | Raining | Wait |
| `rain_forecast` | Rain expected | Wait, or change the rain limits |
| `frost` | Frost | Wait for 3 hours above the limit |
| `weather_stale` | Weather data is missing or too old | Check the weather entity. It needs a temperature, a humidity and an hourly forecast |
| `occupied` | Lawn is occupied | Wait until the sensors of the rule are off |
| `occupancy_sensor_unavailable` | Occupancy sensor unavailable | Repair the sensor, or remove it from the rule |
| `session_active` | A mow is already active | Wait until the mower is home and the passages are closed |
| `mower_not_docked` | Mower is not docked | Send the mower to its dock |
| `mower_unavailable` | Mower unavailable | Check the mower's own integration |
| `battery_low` | Mower battery is low | Wait. A scheduled mow needs a charge of 80% |
| `battery_sensor_unavailable` | Battery sensor unavailable | Repair the sensor, or remove it on the Settings page |
| `vision_pending` | Waiting for the obstacle check | Normal until shortly before the mow |
| `low_light` | Too dark for the obstacle check | Wait for light, or change the limits on the Camera page |
| `passage_not_confirmed` | Passage not confirmed open | Test the passage and its contact sensor. The schedule tries again tomorrow |

## The mower never moves, although mows are logged

**Dry run** is probably on. The Overview page shows a banner if it is.

## "The mow was not started" after pressing a button

The message lists the reasons. Only one mow can be active at a time, and that includes simulated mows, which last the typical duration.

## The mow fails right after the start

- **The start action failed**: run the same actions in **Developer tools** to find the cause.
- **The mower did not report mowing in time**: increase **Must report mowing within** on the Settings page. Also check that the mower's entity really changes to `mowing`.

## Every mow counts as partial

The typical duration is too long. Press **Record as Full Mow** after a complete run, or enter a shorter duration.

## The passages stay open after the mower is home

- While the mower charges in the middle of a mow, a passage with **Keep open** stays open for up to 3 hours.
- Without a battery sensor, a mower that you send home early looks like one that is recharging. Turn **Vacation pause** or **Dry run** on to end the mow: the passages close 2 minutes after the mower is docked.

## Obstacle checks fail

Press **Test Vision Now** on the Camera page. It shows the cause:

| Message | What to do |
|---|---|
| The camera gave no picture | Check the camera entity in Home Assistant |
| The camera picture could not be read | The camera must give a JPEG, PNG, WebP, GIF or BMP picture |
| The Ollama server could not be reached | Check the address on the Settings page, and that Ollama accepts connections from other computers |
| No Ollama server and model are set up | Enter both on the Settings page, under **Ollama**. The Camera page has a button that takes you there |
| The model gave no valid answer | Try another model |
| It took too long | Use a smaller model or faster hardware |
| Http 404 | The model is not installed on the server |

## "MowSense settings are missing"

The file `.storage/mowsense.config` is gone. MowSense stops instead of continuing with default settings. Restore the file from a backup and restart Home Assistant. If you have no backup, remove the integration and add it again.

## Report a problem

Open an issue on [GitHub](https://github.com/4tiernan/MowSense/issues) with the lines of the decision log and any messages from MowSense in the Home Assistant log. Remove private details first: pictures, addresses and names.
