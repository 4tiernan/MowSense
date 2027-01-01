# Occupancy

An occupancy rule keeps the mower away while sensors report people on the lawn.

!!! warning "Not a safety device"
    Sensors can miss people and pets, and commands to the mower can take time or fail. Do not rely on these rules to protect anyone.

Add rules on the **Occupancy** page:

| Setting | Default | Meaning |
|---|---|---|
| Sensors | | One or more `binary_sensor` entities. The rule is active while any of them is on |
| Zones | Every zone | The zones that the rule is about |
| The mower should | Pause | Pause, go to the dock, or go somewhere else |
| When the lawn is clear again | Resume by itself | Or ask you with a notification that has a **Resume** button |
| Must be clear for | 10 min | Before the mow resumes |
| Wait at most | 30 min | Then the mower goes home, and the zone is scheduled again |

**Before a mow**, an active rule blocks scheduled and forced starts. **During a mow**, the rule interrupts it. Rules do not apply to Just Mow or to mows that you start by hand.

A sensor that is unavailable or unknown counts as occupied. Its zones are then blocked with the reason `occupancy_sensor_unavailable`.

## Go somewhere else

To send the mower to a place other than the dock, first add a **go-to action** under Mower on the **Settings** page. It is a list of Home Assistant actions in YAML, like a [start action](zones.md#start-action). If it fails, MowSense pauses the mower instead.

## How a mow resumes

- A mower that is paused on the lawn gets the resume command.
- A mower in the dock gets the complete start again: the passages open, and the zone's start action runs.
- A scheduled mow does not resume during rain, quiet hours or a blockout.

Resuming does **not** check for obstacles again. If people often leave things on the lawn, choose **Ask me with a notification**.

## Several rules at once

If more than one rule is active, going to the dock wins over going somewhere else, which wins over a pause. MowSense uses the longest clear time and the shortest wait of these rules, and asks you if any of them does.
