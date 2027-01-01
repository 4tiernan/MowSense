# First setup

Only administrators can change settings or start mows in the MowSense page. Other users can look at everything, including the pictures of your lawn.

A new installation is careful by default:

- **Dry run** is on, so the mower and passages get no commands.
- **Automatic mowing** is off for every new zone.

## 1. Check the mower settings

On the **Settings** page, choose the **Battery sensor** if your mower has one. Two more settings depend on your mower:

- **Recharge threshold** (default 30%): a mower that goes home with less battery than this is recharging. Set it a little above the level at which your mower goes home by itself.
- **Must report mowing within** (default 120 s): increase this if your mower leaves the dock slowly or waits for a position fix.

## 2. Add a zone

On the **Zones** page, add a zone with its grass type. The page then takes you to its **start action**. Set it, and then the **typical duration**. See [Zones and schedule](zones.md).

## 3. Add what you need

- [Passages](passages.md) for gates or doors on the route.
- [Occupancy rules](occupancy.md) to keep the mower away from people.
- A camera and an area for [obstacle checks](vision.md).
- Your phone for [notifications](notifications.md), on the Settings page.

## 4. Watch a dry run

Turn on **Automatic mowing** for the zone on the **Overview** page, and leave **Dry run** on for a few days.

In a dry run, MowSense uses your real weather, sensors, camera and mower state. It makes the same decisions and sends the same notifications, labelled "Simulated". A simulated mow lasts the typical duration. Its effect on growth is kept separately, so your real records do not change.

Check these things:

- The Overview page shows a sensible reason when a zone is not ready.
- **History > Decision log** shows mows at the times you expect.
- **Test Vision Now** gives good results, with and without something on the lawn.

To see a complete simulated mow at once, press **Force mow: bypass weather and growth**. Like a real one, it needs the mower to be docked.

!!! note
    A dry run does not run your start action or move your passages, so it cannot show whether they work.

## 5. Leave dry run

Stay near the mower for this step, with its stop button within reach.

1. Turn **Automatic mowing** off for every zone, so that nothing starts by schedule.
2. Make sure that the lawn is clear. Turn **Dry run** off.
3. Test each passage with **Open** and **Close** on the Passages page, and check that the status really follows.
4. Press **Force mow: bypass weather and growth** for one zone. Watch the whole trip: the passages open, the mower leaves, and the passages close.
5. Once the mower is well on its way, turn **Dry run** on. MowSense sends the mower home, opens the passages for the way back, and closes them 2 minutes after it has docked.
6. Turn **Dry run** off and repeat this for every zone. Then turn **Automatic mowing** on for the zones you want.

As in step 5, turning **Dry run** on never leaves a scheduled or forced mow half finished: MowSense first brings the mower home and closes the passages.

## The three global switches

| Switch | Default | Effect |
|---|---|---|
| Dry run | On | Every mow is simulated |
| Master enable | On | Off stops every mow except Just Mow |
| Vacation pause | Off | On stops every mow except Just Mow |

Turning Master enable off or Vacation pause on during a mow sends the mower home first. Neither controls a mow that you started with Just Mow or on the mower itself.
