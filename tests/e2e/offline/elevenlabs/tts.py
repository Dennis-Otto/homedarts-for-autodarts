"""The engine of the stand-in for ElevenLabs, see __init__.py."""

from typing import Any

from custom_components.stand_in_voice.tts import tone
from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType, Voice
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([StandInElevenLabs(entry)])


class StandInElevenLabs(TextToSpeechEntity):
    _attr_name = "ElevenLabs"
    _attr_default_language = "en"

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = entry.entry_id
        self._attr_supported_languages = ["en", "de", "es", "fr", "nl"]
        self._attr_supported_options = ["voice", "model"]
        self._voices = [
            Voice(voice.voice_id, voice.name) for voice in entry.runtime_data.voices
        ]

    @callback
    def async_get_supported_voices(self, language: str) -> list[Voice] | None:
        return self._voices

    def get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> TtsAudioType:
        return "wav", tone(message)
