# Notifications

Choose on the **Settings** page where each type of message goes: to Home Assistant's own notifications, to one or more phones, to both or to neither. Phones appear there if they use the Home Assistant companion app.

| Message | Default | Sent when |
|---|---|---|
| Obstacle or failed check | In Home Assistant | An [obstacle check](vision.md) finds something or fails |
| Mower or passage problem (urgent) | In Home Assistant | The mower or a passage does not do what it should, or the mower is unavailable for 2 minutes. **Resume** questions are sent here too |
| Which zone was mowed? | In Home Assistant | Someone started the mower by hand, and MowSense does not know the zone |
| Started and finished | Off | A mow starts or ends |
| Delayed or skipped | Off | A zone that is due has to wait, or is not mowed that day |
| A sensor problem blocks mowing | In Home Assistant | An unavailable occupancy or battery sensor, or missing weather, has held up a zone for 30 minutes. At most once a day for each sensor |

Messages from a dry run begin with "Simulated".

Notifications in Home Assistant cannot have buttons, so they link to the MowSense page, where you find the same buttons. All messages are in English.

!!! note
    Notifications and their pictures have not been tested on real phones. To load a picture, the phone must be able to reach your Home Assistant.

## Obstacle alerts

| Button | Effect |
|---|---|
| **Mow Anyway** | Starts the zone without the weather, growth and obstacle checks. Look at the lawn first |
| **Skip Today** | The zone is not mowed by schedule today |
| **Mark as Clean** | Saves the picture as a clean reference and in the dataset, and mows if every other check passes |

- **Mow Anyway** and **Mark as Clean** can start a mow for 2 hours, unless there was a newer check of the zone. After that, **Mark as Clean** only saves the picture.
- **Mark as Clean** appears only if there is a picture to save.
- Each alert can be used once. If a mow was refused or the picture could not be saved, you can try again.
- An alert from a dry run never starts a real mow.

Everyone who gets the notification can use its buttons, whether or not they are an administrator.
