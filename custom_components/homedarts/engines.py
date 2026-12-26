"""The text-to-speech engines of Home Assistant as the voice packs use them: what each one
knows of the moods, whether it speaks at home and whether it may cost, and how it says one
sentence in a mood.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator, Mapping
from http import HTTPStatus
from typing import TYPE_CHECKING

import aiohttp
import httpx
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .moods import CLOUD, GEMINI, PIPER, PIPER_SPEAKERS, Mood, Way, Ways, ways
from .pack_files import AUDIO_TYPES, Voice

if TYPE_CHECKING:
    from homeassistant.components.tts import TextToSpeechEntity

# Text-to-speech brings its own requirements, which Home Assistant installs with it, so its
# module is imported in the functions here, once there is an engine to speak.

# The seconds in which an engine says one short sentence, also on a slow computer.
PATIENCE = 60
# The engines in the internet that nobody pays for by the word: a subscription that is there
# anyway, and the voice that Home Assistant starts with.
_NO_BILL = {CLOUD, "google_translate"}
# The answers of a provider that are about the question.
_CANT = {HTTPStatus.BAD_REQUEST, HTTPStatus.NOT_FOUND, HTTPStatus.UNPROCESSABLE_ENTITY}
# The errors of a connection that was refused, lost or too slow, in the words of the two
# libraries that Home Assistant asks providers with: they say nothing about the question.
_OUT_OF_REACH = (
    OSError,
    httpx.TransportError,
    aiohttp.ClientConnectionError,
    aiohttp.ClientPayloadError,
)
# The engines that make something of drawn words, such as "one hundred and eeeighty".
_ACTORS = {GEMINI}


@callback
def platform_of(hass: HomeAssistant, engine: str) -> str | None:
    """The integration of Home Assistant that brings an engine, such as wyoming for
    Piper."""
    entity = er.async_get(hass).async_get(engine)
    return entity.platform if entity else None


async def async_at_home(hass: HomeAssistant, engine: str) -> bool:
    """Whether an engine speaks at home, by what its integration says of itself; one
    that says nothing may send its words anywhere."""
    platform = platform_of(hass, engine)
    if platform is None:
        return False
    integration = await async_get_integration(hass, platform)
    return (integration.iot_class or "").startswith("local")


async def async_may_cost(hass: HomeAssistant, engine: str) -> bool:
    """Whether somebody may get a bill for what an engine says."""
    if platform_of(hass, engine) in _NO_BILL:
        return False
    return not await async_at_home(hass, engine)


@callback
def engine_entity(hass: HomeAssistant, engine: str) -> TextToSpeechEntity | None:
    """The entity of an engine, None for one that isn't there now."""
    state = hass.states.get(engine)
    if state is None or state.state == "unavailable":
        return None
    from homeassistant.components import tts

    # What has a state is an entity, and no engine of YAML, which only has a name.
    return tts.get_engine_instance(hass, engine)  # type: ignore[return-value]


@callback
def require_engine(hass: HomeAssistant, engine: str) -> None:
    """Refuse an engine that Home Assistant doesn't have, or that is off right now: what
    it knows of the moods would be lost for good."""
    if engine_entity(hass, engine) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_engine_missing",
            translation_placeholders={"engine": engine},
        )


@callback
def voice_ways(hass: HomeAssistant, voice: Voice) -> Ways:
    """The moods that a voice has, and how its engine is asked for each."""
    entity = engine_entity(hass, voice.engine)
    if entity is None:
        return {}
    known = entity.async_get_supported_voices(voice.language) or []
    return ways(
        platform_of(hass, voice.engine),
        voice.voice,
        entity.supported_options or [],
        {one.voice_id for one in known},
    )


def acts(platform: str | None, moods: Ways) -> bool:
    """Whether an engine makes something of drawn words."""
    return platform in _ACTORS and bool(moods)


@callback
def missing_voice(
    hass: HomeAssistant, engine: str, language: str, voices: Mapping[str, object]
) -> str | None:
    """The voice with moods that Piper has for a language and that isn't there, None where
    it is there or where there is none."""
    if platform_of(hass, engine) != PIPER:
        return None
    of = [voice for voice in PIPER_SPEAKERS if voice[:2] == language[:2].lower()]
    return of[0] if of and not voices.keys() & set(of) else None


def printable(text: str) -> str:
    """A text for a message, with control characters as ?."""
    return "".join(char if char.isprintable() else "?" for char in text)


def request(hass: HomeAssistant, voice: Voice, way: Way, text: str) -> str:
    """What the engine is asked for, as a media source. An engine that doesn't speak the
    language refuses it here, before the first sound."""
    from homeassistant.components import tts

    options = {**({"voice": voice.voice} if voice.voice else {}), **way.options}
    try:
        return tts.generate_media_source_id(
            hass, text, voice.engine, voice.language, options or None, cache=False
        )
    except HomeAssistantError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_engine",
            translation_placeholders={
                "engine": voice.engine,
                "language": printable(voice.language),
                "error": str(err),
            },
        ) from err


def says_no(err: BaseException) -> bool:
    """Whether an engine can't say something in that way, such as in a mood that its
    provider no longer has, rather than not now: one that is busy, out of order, slow or
    out of reach says nothing about the way. Most tell by the status of their provider, and
    an error without one may be either."""
    for cause in _causes(err):
        if isinstance(cause, _OUT_OF_REACH):
            return False
        for name in ("status_code", "code", "status"):
            if isinstance(status := getattr(cause, name, None), int):
                return status in _CANT
    return True


def _causes(err: BaseException) -> Iterator[BaseException]:
    """An error and what caused it, each once: an engine may raise an error from itself."""
    seen: list[BaseException] = []
    cause: BaseException | None = err
    while cause is not None and cause not in seen:
        seen.append(cause)
        yield cause
        cause = cause.__cause__


async def async_say(hass: HomeAssistant, engine: str, source: str) -> tuple[str, bytes]:
    """The type of a sound and the sound. Whatever goes wrong in the engine is an error
    of Home Assistant, also an engine that never answers: nobody could record any more."""
    from homeassistant.components import tts

    try:
        async with asyncio.timeout(PATIENCE):
            extension, audio = await tts.async_get_media_source_audio(hass, source)
    except TimeoutError as err:
        raise HomeAssistantError(
            f"{engine} said nothing within {PATIENCE} seconds"
        ) from err
    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(str(err) or type(err).__name__) from err
    if not audio:
        raise HomeAssistantError(f"{engine} gave an empty sound")
    suffix = f".{extension.lower()}"
    if suffix not in AUDIO_TYPES:
        raise HomeAssistantError(f"{engine} speaks {extension}, not mp3")
    return suffix, audio


# The moods to show first where an engine is asked for several in the same way.
_TELLING = (
    *(Mood.CALM, Mood.HAPPY, Mood.SHOUT, Mood.ANNOYED, Mood.WHISPER),
    *(Mood.TIPSY, Mood.SLEEPY, Mood.SURPRISED, Mood.TEASING, Mood.EXCITED),
)


def moods_of(moods: Ways) -> list[Mood]:
    """The moods of a voice that sound different, in the order of moods.py: Piper has one
    speaker for a shout and for a surprise."""
    told: list[Mood] = []
    for mood in _TELLING:
        if mood in moods and moods[mood] not in [moods[other] for other in told]:
            told.append(mood)
    return [mood for mood in Mood if mood in told]
