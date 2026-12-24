"""A stand-in for an engine that speaks, such as Piper, for the end-to-end tests.

compose.yaml mounts this folder as custom_components/stand_in_voice. It says nothing at
all: every sentence is a tone between two silences, as long as the sentence, and loud in
one sentence and soft in the next, as engines are. So the tests can record a voice pack
without an engine and without the internet, and measure what the caller makes of it.
The browser test sets it up where it needs one, so the demo has none.
"""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.TTS])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, [Platform.TTS])
