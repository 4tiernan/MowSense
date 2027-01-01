# Zones and schedule

A zone is a part of the lawn that your mower can mow separately. Zones are mowed one at a time. Add them on the **Zones** page.

## Start action

Every zone needs its own start action: the Home Assistant actions that start the mower **in that zone only**. It is blank at first, and MowSense never guesses one, because the standard action `lawn_mower.start_mowing` cannot choose a zone. Without a start action, automatic mowing cannot be turned on and the mow buttons are unavailable.

There are two ways to set it:

- **Press a button entity**: choose a `button` or `input_button` that starts the mower in this zone.
- **Run Home Assistant actions (YAML)**: for everything else. The easiest way is to build the actions in an automation, choose **Edit in YAML** and copy them.

If you already have a script for the zone:

```yaml
- action: script.mow_front_lawn
```

If your mower has a select entity for the zone (the entity and option here are examples):

```yaml
- action: select.select_option
  target:
    entity_id: select.my_mower_zone
  data:
    option: "{{ zone_name }}"
- action: lawn_mower.start_mowing
  target:
    entity_id: "{{ mower_entity_id }}"
```

These variables are available in templates:

| Variable | Value |
|---|---|
| `zone_id` | MowSense's own ID of the zone |
| `zone_name` | The name of the zone |
| `mower_entity_id` | The mower's entity |
| `reason` | Why it starts: `scheduled`, `force_bypass_weather`, `force_bypass_all` or `just_mow` |

The mower must report `mowing` within 120 s of the moment MowSense runs the action. You can change this time on the Settings page. Otherwise the start has failed: MowSense sends an urgent alert, closes the passages if the mower is still docked, and does not try that zone by schedule again that day.

## Typical duration

Enter how many minutes the mower needs for the whole zone (default 60). MowSense uses it to judge each run:

| Run | What happens |
|---|---|
| At least 70% of the typical duration | **Full mow**: growth starts again from 0, and the intervals count from now |
| Less than 70% | **Partial mow**: growth is reduced in proportion, and the zone stays due |

So if the value is much too long, every run counts as partial. After three partial runs in a row, the Zones page suggests checking it. Press **Record as Full Mow** to count the latest run as full.

After each full mow, MowSense uses the median of up to five recent full mows instead of your value. Entering a new value clears those measurements. Time that the mower is paused or docked does not count.

After a partial mow, a zone is mowed again on the same day only if MowSense itself ended the run, for example because of rain.

## When a zone is mowed

A zone is due when its predicted growth reaches the growth target, or when the maximum interval has passed.

| Setting | Default | Meaning |
|---|---|---|
| Growth target | 30% of the target cut height | Mow after this much growth |
| Minimum interval | 2 days | Never mow by schedule sooner than this after a full mow |
| Maximum interval | 14 days | Mow after this time, whatever the growth. `0` turns it off |
| Preferred start, latest start | 10:00 and 15:00, every day | When a mow may start, for each weekday |

**Next mow** is an estimate. Below the growth target, it assumes that the grass keeps growing as it did in the past 24 hours, and never goes past the maximum interval. It changes a few seconds after you save new settings. MowSense updates everything every 5 minutes; **Update all zones now** on the Overview page does it at once.

A new zone starts with a growth of 0. Its maximum interval counts from the day you added it.

If rain, dew or something else holds up a mow, MowSense waits until the latest start. After that, it tries again on the next allowed day.

If several zones are due, the one that is furthest over its target goes first. A zone that is blocked does not hold up the others. Use **Move up** and **Move down** to decide between zones that are equally due.

Grass hardly grows when it is dormant. In winter, consider a longer maximum interval, or `0`.

### Quiet hours and blockouts

Set these on the **Schedule** page, which also shows the week of each zone.

- **Quiet hours** apply to every zone on every day. The default is 18:00 to 08:00.
- **Blockouts** are other weekly times without mowing, for every zone or for some zones.

Either can cross midnight. A mow does not start if its typical duration would run into quiet hours or a blockout.

### Don't-mow countdown

After you apply fertilizer or another product, press **Log product** on the Zones page. The zone is then not mowed for the number of days you enter (default 3). **Clear** ends the countdown.

## Ways to start a mow

| Start | What is still checked |
|---|---|
| **Schedule** | Everything |
| **Force mow: bypass weather and growth** | Global switches, don't-mow countdown, obstacle check, occupancy, mower docked and available, passages |
| **Force mow: bypass all checks** | Global switches, occupancy, mower docked and available, passages |
| **Just Mow** | Only that no other mow is active |

All of them need a start action, and only one mow can be active at a time.

!!! danger "Just Mow does not open gates"
    Just Mow sends the start action and nothing else. MowSense does not open a passage, neither for the way out nor for the way home, and does not stop the mower for people or rain. Make sure that the lawn is clear and every passage stays open.

**Skip today** keeps a zone from being mowed by schedule until tomorrow. A forced mow still works, and the zone stays skipped afterwards.

## What can interrupt a mow

| Event | Scheduled mow | Forced mow |
|---|---|---|
| Rain, quiet hours or a blockout begins | The mower goes home | No effect |
| Someone is on the lawn | The [occupancy rule](occupancy.md) decides | The occupancy rule decides |
| A person pauses or docks the mower | Nothing starts by schedule until tomorrow, in any zone | The same |
| Master enable off, Vacation pause or Dry run on | The mower goes home first | The same |

**Recharging.** If the mower goes home by itself before the mow is complete, MowSense waits up to 3 hours for it to continue, and counts the runs as one mow. Many mowers report a recharge and a manual dock in the same way. MowSense tells them apart by the battery level when the return began, so this needs a battery sensor. Without one, every early return counts as a recharge.

**Custom actions.** MowSense uses `lawn_mower.dock`, `lawn_mower.pause` and, to resume, `lawn_mower.start_mowing`. If your mower needs something else, enter your own actions on the Settings page.

## Mows started by hand

If you start the mower yourself, MowSense records the mow but does not control it, and does not open passages for it. It credits the zone in this way:

1. If there is only one zone, that one.
2. Otherwise the zone that the **current zone** sensor or template on the Settings page reports. It must give the name or ID of a zone.
3. Otherwise MowSense asks you, in a notification and on the Overview page.
