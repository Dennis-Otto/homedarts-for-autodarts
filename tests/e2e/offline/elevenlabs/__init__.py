"""Home Assistant's integration for ElevenLabs, without ElevenLabs, for the end-to-end tests.

compose.yaml mounts this folder as custom_components/elevenlabs, which takes the place of
the integration that Home Assistant brings. It keeps what that one keeps: the client of
ElevenLabs, as Home Assistant installs it, and the voices of the account
(tests/test_elevenlabs.py compares this with its source). The client is the real one, so the
tests notice a change of it; only what it sends goes to the function below instead of to the
internet. Every sentence is a tone, as with the stand-in voice.
"""

import json
import time
from dataclasses import dataclass

import httpx
from custom_components.stand_in_voice.tts import tone
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from elevenlabs import AsyncElevenLabs
from elevenlabs.types import Voice, VoiceSharingResponse

MODELS = [
    {"model_id": "eleven_v4", "name": "Eleven v4", "price": 1.0},
    {"model_id": "eleven_v4_turbo", "name": "Eleven v4 Turbo", "price": 0.5},
    {"model_id": "eleven_multilingual_v2", "name": "Multilingual v2", "price": 1.0},
]
VOICES = [
    ("brian", "Brian - Deep, Resonant", "sports commentary"),
    ("bella", "Bella - Bright, Warm", "conversational"),
    ("harry", "Harry - Fierce Warrior", "stadium announcer"),
]
CREDITS = {
    "tier": "free",
    "character_count": 1_800,
    "character_limit": 10_000,
}


@dataclass(kw_only=True, slots=True)
class ElevenLabsData:
    client: AsyncElevenLabs
    voices: list[Voice]


def answer(request: httpx.Request) -> httpx.Response:
    """What ElevenLabs would answer; a request that it would refuse is refused."""
    path = request.url.path
    if request.headers.get("xi-api-key") != "stand-in":
        return httpx.Response(401, json={"detail": {"code": "invalid_api_key"}})
    if path == "/v1/models":
        rates = ("model_id", "name")
        return httpx.Response(
            200,
            json=[
                {key: model[key] for key in rates}
                | {"model_rates": {"character_cost_multiplier": model["price"]}}
                for model in MODELS
            ],
        )
    if path == "/v1/user/subscription":
        turns = int(time.time()) + 20 * 86_400
        return httpx.Response(
            200, json=CREDITS | {"next_character_count_reset_unix": turns}
        )
    asked = json.loads(request.content)
    steady = (asked.get("voice_settings") or {}).get("stability", 0.5)
    known = path.removeprefix("/v1/text-to-speech/") in {voice for voice, *_ in VOICES}
    if not known or steady not in (0.0, 0.5, 1.0):
        return httpx.Response(400, json={"detail": {"message": f"Refused: {asked}"}})
    [price] = [
        model["price"] for model in MODELS if model["model_id"] == asked["model_id"]
    ]
    cost = {"character-cost": str(round(len(asked["text"]) * price))}
    return httpx.Response(200, content=tone(asked["text"]), headers=cost)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    transport = httpx.MockTransport(answer)
    entry.runtime_data = ElevenLabsData(
        client=AsyncElevenLabs(
            api_key="stand-in", httpx_client=httpx.AsyncClient(transport=transport)
        ),
        voices=[
            Voice(
                voice_id=voice,
                name=name,
                labels={"use_case": use},
                category="professional",
                # From the library: the ones without this are switched off.
                sharing=VoiceSharingResponse(enabled_in_library=True, status="enabled"),
            )
            for voice, name, use in VOICES
        ],
    )
    # The real one looks for its model as well, before anything else uses the client.
    await entry.runtime_data.client.models.list()
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.TTS])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, [Platform.TTS])
