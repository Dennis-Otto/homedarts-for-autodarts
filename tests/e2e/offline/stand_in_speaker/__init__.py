"""A stand-in for a speaker of the home, such as a HomePod, for the end-to-end tests.

compose.yaml mounts this folder as custom_components/stand_in_speaker. It plays nothing:
it fetches what Home Assistant gives it as a speaker does, though from its own container
alone, is heard after a delay of its own, and writes down what it got and when. So the
tests see what the caller says on a speaker, and how much of its delay is that of
HomeDarts.
The browser test sets it up where it needs one, so the demo has none.
"""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.MEDIA_PLAYER])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(
        entry, [Platform.MEDIA_PLAYER]
    )
