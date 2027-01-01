"""A drawing of the lawn, with a ball if the toy switch is on."""

from io import BytesIO
from typing import Any

from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from PIL import Image, ImageDraw

from . import DOMAIN, SimEntity


class LawnCamera(SimEntity, Camera):
    """The camera."""

    def __init__(self, *args: Any) -> None:
        """Set up both parents."""
        Camera.__init__(self)
        SimEntity.__init__(self, *args)

    def camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes:
        """Draw it."""
        image = Image.new("RGB", (1280, 720), (150, 190, 230))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 240, 1280, 720), fill=(80, 150, 60))
        for x in range(0, 1280, 160):
            draw.rectangle((x, 240, x + 80, 720), fill=(90, 165, 70))
        draw.rectangle((0, 180, 1280, 240), fill=(120, 85, 55))
        if self.garden.switches.get("sim_toy"):
            draw.ellipse((600, 430, 700, 530), fill=(220, 40, 40), outline="white")
        data = BytesIO()
        image.save(data, "JPEG")
        return data.getvalue()


async def async_setup_platform(
    hass: HomeAssistant, _config: Any, add: AddEntitiesCallback, _info: Any = None
) -> None:
    """Add them."""
    garden = hass.data[DOMAIN]
    add([LawnCamera(garden, "sim_lawn_camera", "Sim lawn camera")])
