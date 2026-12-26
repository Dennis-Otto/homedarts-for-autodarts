"""An engine whose sentences are tones, see __init__.py."""

import io
import math
import struct
import wave
from typing import Any

from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType, Voice
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

RATE = 8000
# The silence that engines leave around a sentence, in seconds.
SILENCE = 0.25
VOICES = {
    "en_GB": [
        Voice("en_GB-alan-medium", "Alan (medium)"),
        # Those with moods, whose speakers the integration knows.
        Voice("en_GB-semaine-medium", "Semaine (medium)"),
    ],
    "de_DE": [
        Voice("de_DE-thorsten_emotional-medium", "Thorsten emotional (medium)"),
        Voice("de_DE-thorsten-high", "Thorsten (high)"),
        Voice("de_DE-kerstin-low", "Kerstin (low)"),
    ],
}


def tone(message: str) -> bytes:
    """A tone of a twentieth of a second for each letter, as a WAV file."""
    silence = [0.0] * int(RATE * SILENCE)
    height = 0.6 if len(message) % 2 else 0.06
    letters = [
        height * math.sin(math.tau * 440 * index / RATE)
        for index in range(int(RATE * 0.05 * len(message)))
    ]
    file = io.BytesIO()
    with wave.open(file, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        samples = [int(32767 * value) for value in (*silence, *letters, *silence)]
        sound.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return file.getvalue()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([StandInVoice(entry)])


class StandInVoice(TextToSpeechEntity):
    _attr_name = "Piper"
    _attr_default_language = "en_GB"

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = entry.entry_id
        self._attr_supported_languages = list(VOICES)
        self._attr_supported_options = ["voice", "speaker"]

    @callback
    def async_get_supported_voices(self, language: str) -> list[Voice] | None:
        return VOICES.get(language)

    def get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> TtsAudioType:
        return "wav", tone(message)
