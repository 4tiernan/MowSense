# Obstacle checks

Before a mow, MowSense can take a picture of the lawn and ask an AI model on your own Ollama server whether something is lying there, such as a toy, a hose or a tool.

!!! danger "A convenience layer, not a safety-rated stop"
    The model can miss obstacles and can report some that are not there. The check runs **once, before the mow**. Nothing watches the lawn while the mower is moving. Never rely on it to protect people, pets or property.

The check is optional. Zones without a camera **and** a drawn area are mowed without it.

## Set up Ollama

1. Install [Ollama](https://ollama.com) on a computer that Home Assistant can reach, and download a model that can read pictures.
2. On the **Settings** page, enter the address, such as `http://192.168.1.10:11434`.
3. Press **Find models**, choose a model and save.

Models that do not support pictures are left out of the list. If the server does not say what a model supports, the list shows "may not support pictures".

### Which model?

**No model has been tested with MowSense yet**, so this page cannot recommend one. A suitable model:

- can read pictures;
- follows Ollama's structured outputs, because MowSense requires an answer in a fixed JSON format;
- answers within 60 seconds on your hardware. MowSense tries twice before the check fails.

Try some models with **Test Vision Now**, with real objects on the lawn and without any. A larger model is not always better for your camera and lawn.

## Set up a zone

On the **Camera** page:

1. Choose the camera. Its current picture appears, with the area if there is one. **New picture** takes another.
2. Tap the picture to draw an outline around the lawn of this zone. Only this area is judged. **Preview mask** shows what the model will see.
3. Save.
4. Make sure that the lawn is clear, and press **Mark the lawn as clean now**. Do this 2 to 4 times, in different light.
5. Press **Test Vision Now**. A test never starts a mow and changes nothing.

If the camera is moved or zoomed, draw the area again and replace the references.

| Setting | Default | Meaning |
|---|---|---|
| If a check fails | Do not mow today | Or mow anyway. A failure is, for example, a camera or server that does not answer. This does not change what happens when an obstacle is found |
| Confidence needed | 70% | A less certain "clear" counts as an obstacle |
| Lowest sun | 5° above the horizon | Below this it counts as too dark |
| Darkest picture | 40 of 255 | Mean brightness inside the area |

## Clean references

A clean reference is a picture of the lawn without obstacles. MowSense shows the model the reference that looks most like the current picture, next to that picture.

- Look at each reference closely. One that contains an obstacle can hide a real one.
- With 4 references, a new one replaces the most similar one. **Pin** a reference to keep it.
- References with a different shape than the current camera picture are not used. The page marks them once it shows the picture.

## When checks run

A scheduled check runs only for the next zone in line, from 15 minutes before its planned start, and only when every other check passes. The result is valid for 30 minutes. **Force mow: bypass weather and growth** also runs a check. **Bypass all checks** and **Just Mow** do not.

If it is too dark for a scheduled check, MowSense waits for light until the latest start. Then the setting **If a check fails** decides. For a forced mow it decides at once.

## Results

| Result | What happens |
|---|---|
| Clear, no objects, and confident enough | The zone is mowed if every other check still passes |
| Anything else that the model answers | Counts as an obstacle: the zone is not mowed by schedule today, and you get an alert |
| No valid answer after two attempts, or no picture | **If a check fails** decides, and you get an alert |

MowSense does not check again by itself on the same day. Use the [buttons of the alert](notifications.md#obstacle-alerts). A "clear" result never overrides another check: a zone with automatic mowing off is not mowed.

## Judge the results

Under **History > Obstacle checks** you can see each checked picture, and say that a result was correct. **Mark as Clean** tells MowSense that an alert was wrong. These pictures are copied to the dataset, in the folder `mowsense/dataset`:

| Folder | Pictures |
|---|---|
| `clean` | Confirmed clear results, and clean references that you took |
| `obstacle` | Confirmed obstacles |
| `false_positive` | Alerts that you marked as clean |

MowSense does not train a model with them. They are kept so that you or a later version can. There is no button for an obstacle that the model missed.

History is kept for 30 days, and the dataset is limited to 1024 MB. When it is full, the oldest pictures are deleted first. Change both limits on the Settings page.

## Privacy

MowSense sends pictures only to the Ollama address that you enter. If that is not your own computer, the pictures leave your home. Every user who can sign in to Home Assistant can see them in the MowSense page. Pictures in phone notifications use a link that works for 24 hours, without signing in.
