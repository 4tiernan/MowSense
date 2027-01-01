# Passages

A passage is a gate or door between the dock and a zone. MowSense opens it before the mower leaves and for the way home, and closes it in between.

!!! danger "MowSense cannot see what is in the way"
    MowSense sends ordinary open and close commands to your `cover` entity. Your gate or door must have its own protection against closing on people, pets or the mower. Gate control has not been tested on real gates.

## Add a passage

1. Add it on the **Passages** page and choose its **Cover**.
2. Save it, then try **Open** and **Close** under **Test**. In a dry run, the test is only simulated.
3. On the **Zones** page, add it to the **Route** of every zone that the mower reaches through it. Passages are opened in the order of the list.

| Setting | Default | Meaning |
|---|---|---|
| Cover | | The `cover` entity that MowSense opens and closes |
| Open contact | None | A `binary_sensor` that tells whether the passage is really open. Without one, the state of the cover decides |
| Invert the contact | Off | Turn this on if the sensor is "on" while the passage is closed |
| Mower-passed sensor | None | A `binary_sensor` that turns on when the mower has passed |
| Must be open within | 60 s | Otherwise the mow is cancelled |
| Close after the mower left | 300 s | Counted from the moment the mower reports mowing. Not used with a mower-passed sensor, except after a mow resumes |
| Close after the mower docked | 120 s | |

Choose a delay that gives your mower more than enough time to get through.

## What happens during a mow

1. Every passage on the route opens. The mower starts only when each one is confirmed open. If one is not, the mow is cancelled, the passages are closed and you get an urgent alert.
2. When the mower is through, the passages close.
3. As soon as the mower returns, pauses or reports an error, they open again. If one does not open in time, MowSense pauses the mower and alerts you.
4. After the mower has docked, they close.

MowSense closes a passage only while the mower reports `docked` or `mowing`. It does not close one while the mower is returning, paused, in an error or unavailable.

This applies to scheduled and forced mows. MowSense does **not** operate passages for **Just Mow** or for mows that you start by hand.

## While the mower charges

A mower can leave the dock by itself after charging, and Home Assistant may notice that too late to open a closed gate. Each passage has a setting for this:

| Setting | Meaning |
|---|---|
| **Keep open** (default) | The passage may stand open for up to 3 hours |
| **Close, and open before departure** | Closes after docking, and opens at a battery level (default 80%). Needs a battery sensor; without a value from it, the passage stays open |
| **Stay closed** | Closes after docking. **The mower may hit this passage** |

For **Close, and open before departure**, the level must be below the one at which your mower continues by itself.

If the mower leaves while a passage is not confirmed open, MowSense pauses it, alerts you, opens the passage and sends the mower on. This is a last resort, and it may come too late to prevent a collision.

## If the mower is unavailable

After 2 minutes without a connection to the mower, MowSense sends an urgent alert and leaves the passages as they are.

**Open when the mower is unavailable** (default off) opens the passage instead during a mow. This suits an enclosed mower tunnel. Do not use it for gates at the edge of your property or gates that keep pets in, because they could stand open unnoticed.
