# Test checklist

Work through this list after you [install MowSense](installation.md), from top to bottom. The [first setup](first-setup.md) explains each step. Until the last section, leave **Dry run** on, so that the mower and the gates get no commands.

Skip what you do not use, such as gates or a camera.

## Installation

- [ ] MowSense can be added under **Settings > Devices & services**, and shows its icon
- [ ] **MowSense** appears in the sidebar
- [ ] All eight pages open without errors on a computer and on a phone
- [ ] Settings are still there after a restart of Home Assistant
- [ ] A user who is not an administrator can look at the pages, but not change anything

## Settings

- [ ] The mower's own schedule is turned off in the mower's app
- [ ] The mower's battery sensor is chosen
- [ ] The rain sensor is chosen under **Local sensors**, and **Rainfall sensor shows** matches it
- [ ] Each zone has a grass type, a start action and a typical duration

## Decisions, over a few days

- [ ] The Overview page gives sensible reasons when a zone is not ready
- [ ] The wetness score rises with rain and falls as the lawn dries
- [ ] The wetness score does not jump when yesterday's rain leaves the 24-hour total
- [ ] Predicted growth rises over the days, and **Reset growth** clears it
- [ ] The decision log shows simulated mows at the times you expect
- [ ] Quiet hours and blockouts stop a mow
- [ ] **Skip today** stops a scheduled mow until tomorrow
- [ ] The don't-mow countdown stops a mow
- [ ] **Vacation pause** on, and **Master enable** off, each stop a mow
- [ ] **Force mow: bypass weather and growth** logs a complete simulated mow, and nothing moves

## Camera and obstacle checks

- [ ] The drawn area matches the lawn in **Preview mask**
- [ ] 2 to 4 clean references are saved, in different light
- [ ] **Test Vision Now** says clear for an empty lawn
- [ ] **Test Vision Now** finds an object that you put on the lawn
- [ ] With the Ollama server stopped, the check fails and the zone is not mowed

## Notifications

- [ ] Alerts arrive on each phone, and the picture loads
- [ ] **Skip Today** works from the phone
- [ ] **Mark as Clean** works from the phone
- [ ] **Mow Anyway** works from the phone, and is only simulated during a dry run

## Real mower and gates

!!! danger "Stay beside the mower"
    Clear the lawn, and keep the mower's stop button within reach. Turn **Automatic mowing** off for every zone before you turn **Dry run** off.

- [ ] Each gate opens and closes from the Passages page, and its status follows
- [ ] On a forced mow, the gate is open before the mower leaves, and closes once the mower is through
- [ ] The mower goes to the right zone. Repeat this for every zone
- [ ] The gate opens when the mower returns, and closes after it has docked
- [ ] Turning **Dry run** on during a mow brings the mower home, and then closes the gate
- [ ] If a gate cannot open, the mower does not leave and you get an urgent alert
- [ ] An occupancy sensor pauses the mower, and the mow resumes when the lawn has been clear for long enough
- [ ] Pausing or docking the mower by hand stops scheduled mows until tomorrow
- [ ] A mow that is interrupted to recharge continues, and counts as one mow
- [ ] If MowSense ends a mow while the mower charges, the mower stays in the dock
- [ ] After a restart of Home Assistant during a mow, MowSense still follows the mow and closes the gate at the end
- [ ] **Just Mow** starts the mower. Open the gates yourself first, because Just Mow does not

When everything passes, turn **Automatic mowing** on for one zone at a time.
