"""Home Assistant's integration for ElevenLabs, without ElevenLabs, for the end-to-end tests.

compose.yaml mounts this folder as custom_components/elevenlabs, which takes the place of
the integration that Home Assistant brings. It keeps what that one keeps: the client of
ElevenLabs, as Home Assistant installs it, and the voices of the account
(tests/test_elevenlabs.py compares this with its source). The client is the real one, so the
tests notice a change of it; only what it sends goes to the function below instead of to the
internet. Every sentence is a tone, as with the stand-in voice. The library has two voices, and
a description becomes three.
"""

import base64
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
# Two that others share in the library, of which one suits a show.
LIBRARY = {
    "vera": ("Vera - Evening Show Host", "A warm host who loves a big moment."),
    "otis": ("Otis - Quiet Stories", "Slow and soft, for a book at night."),
}
# What the account has taken or made since it is there: the answer about each.
OWN: dict[str, dict[str, object]] = {}
CREDITS = {
    "tier": "creator",
    "character_count": 1_800,
    "character_limit": 10_000,
}


@dataclass(kw_only=True, slots=True)
class ElevenLabsData:
    client: AsyncElevenLabs
    voices: list[Voice]


def shared(voice: str) -> dict[str, object]:
    """A voice as the library lists it."""
    name, about = LIBRARY[voice]
    return {
        "public_owner_id": f"owner-of-{voice}",
        "voice_id": voice,
        "date_unix": 1_760_000_000,
        "name": name,
        "description": about,
        "accent": "neutral",
        "gender": "female" if voice == "vera" else "male",
        "age": "middle_aged",
        "descriptive": "warm",
        "use_case": "entertainment_tv" if voice == "vera" else "narrative_story",
        "category": "professional",
        "usage_character_count_1y": 1_000_000,
        "usage_character_count_7d": 10_000,
        "play_api_usage_character_count_1y": 1_000_000,
        "cloned_by_count": 100,
        "free_users_allowed": False,
        "live_moderation_enabled": False,
        "featured": False,
        "notice_period": 730,
        "rate": 1.0,
    }


def taken(voice: str) -> dict[str, object]:
    """What the account has of a voice of the library."""
    name, about = LIBRARY[voice]
    return {
        "voice_id": f"own-{voice}",
        "name": name,
        "description": about,
        "category": "professional",
        "labels": {"use_case": "entertainment_tv"},
        "sharing": {
            "status": "copied",
            "enabled_in_library": True,
            "original_voice_id": voice,
            "public_owner_id": f"owner-of-{voice}",
        },
    }


def about_voices(method: str, path: str, asked: dict[str, str]) -> object | None:
    """What of an answer is about a new voice, None for anything else."""
    if path == "/v1/shared-voices":
        return {"voices": [shared(voice) for voice in LIBRARY], "has_more": False}
    if path == "/v1/text-to-voice/design":
        audio = base64.b64encode(tone(asked["text"])).decode()
        previews = [
            {
                "audio_base_64": audio,
                "generated_voice_id": f"proposal-{number}",
                "media_type": "audio/mpeg",
                "duration_secs": 5.0,
            }
            for number in range(3)
        ]
        return {"previews": previews, "text": asked["text"]}
    if path == "/v1/text-to-voice":
        voice = asked["generated_voice_id"].replace("proposal", "made")
        OWN[voice] = {
            "voice_id": voice,
            "name": asked["voice_name"],
            "category": "generated",
        }
        return OWN[voice]
    *_, voice = path.split("/")
    if method == "POST" and path == f"/v1/voices/add/owner-of-{voice}/{voice}":
        OWN[f"own-{voice}"] = taken(voice)
        return {"voice_id": f"own-{voice}"}
    return OWN.get(voice) if path == f"/v1/voices/{voice}" else None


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
    asked = json.loads(request.content or b"{}")
    if (told := about_voices(request.method, path, asked)) is not None:
        return httpx.Response(200, json=told)
    steady = (asked.get("voice_settings") or {}).get("stability", 0.5)
    voices = {voice for voice, *_ in VOICES} | {*OWN}
    known = path.removeprefix("/v1/text-to-speech/") in voices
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
