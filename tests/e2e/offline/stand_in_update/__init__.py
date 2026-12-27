"""A stand-in for an update of HomeDarts, for the browser test.

compose.yaml mounts this folder as custom_components/stand_in_update. An update brings new
cards with the restart of Home Assistant after it, which the browser test can't do. Its one
action, stand_in_update.install, does what the integration does then: it gives the cards the
folder of another version, which every page that loads from then on takes them from. With
`cached`, the pages go on with the folder before, as where a proxy keeps the old ones.
"""

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.typing import ConfigType

from custom_components.homedarts.card import (
    CARD_RESOURCES,
    STRATEGY,
    CardResources,
    versioned,
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def install(call: ServiceCall) -> None:
        folder = f"{call.data['version']}-0123abcd"
        # What the pages load, for the next update to take out.
        url = hass.data[CARD_RESOURCES].url
        if not call.data["cached"]:
            remove_extra_js_url(hass, url)
            url = versioned(folder, STRATEGY)
            add_extra_js_url(hass, url)
        hass.data[CARD_RESOURCES] = CardResources(url, folder)

    hass.services.async_register("stand_in_update", "install", install)
    return True
