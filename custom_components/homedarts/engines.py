"""The text-to-speech engines of Home Assistant as the voice packs use them: what each one
knows of the moods, whether it speaks at home and whether it may cost, and how it says one
sentence in a mood.
"""

from __future__ import annotations

import asyncio
import logging
import math
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from functools import partial
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Literal, NamedTuple

import aiohttp
import httpx
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .elevenlabs import (
    DEAR,
    DEFAULTS_END,
    NoSoundError,
    OddClientError,
    Said,
    added,
    async_account,
    async_perform,
    async_rate,
    called,
    causes,
    client_of,
    cost_of,
    explained,
    has_spoken,
    heard,
    is_over,
    is_priced,
    last_day,
    needs_plan,
    note_cost,
    price_of,
    rate_of,
    switched_off,
)
from .ffmpeg import SoundError, async_ffmpeg
from .moods import (
    CLOUD,
    ELEVENLABS,
    GEMINI,
    PIPER,
    PIPER_SPEAKERS,
    Mood,
    Way,
    Ways,
    ways,
)
from .pack_files import AUDIO_TYPES, Recipe, Voice
from .short_calls import last_word
from .voice_budget import Purse, Refusal, Terms, VoiceRefusedError, Why, books
from .voices import printable

if TYPE_CHECKING:
    from homeassistant.components.tts import TextToSpeechEntity

# Text-to-speech brings its own requirements, which Home Assistant installs with it, so its
# module is imported in the functions here, once there is an engine to speak.

# The seconds in which an engine says one short sentence, also on a slow computer.
PATIENCE = 60
# How Home Assistant makes the MP3 of a sentence.
_TO_MP3 = (
    *("-f", "wav", "-i", "pipe:0", "-f", "mp3", "-q:a", "0"),
    *("-fflags", "+bitexact", "pipe:1"),
)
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
# Of these, the ones without a connection: nobody has heard the question, so it cost nothing.
_UNHEARD = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.PoolTimeout,
    aiohttp.ClientConnectorError,
)
# The engines that make something of drawn words, such as "one hundred and eeeighty".
_ACTORS = {GEMINI, ELEVENLABS}
# The answers that are about whoever asks: they stay the same a moment later.
_NOT_US = {HTTPStatus.UNAUTHORIZED, HTTPStatus.PAYMENT_REQUIRED, HTTPStatus.FORBIDDEN}
# What somebody asks for who hears what comes of it.
_TAPS = {Why.TAP, Why.SAMPLE}
# How long a voice that its provider has refused says no words on the speakers, in seconds.
# Nobody taps there to ask once more, such as after a change of the plan, and each question
# counts in the month.
_RESTS = 3600


@dataclass
class _Rest:
    """When a voice was last asked in vain, and what lets one question follow the other."""

    asked: float = -math.inf
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_RESTING: HassKey[dict[tuple[str, str | None], _Rest]] = HassKey(
    f"{DOMAIN}_resting_voices"
)
# Says one sentence.
Speak = Callable[[], Awaitable[Said]]

_LOGGER = logging.getLogger(__name__)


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
def voice_ways(hass: HomeAssistant, voice: Voice, model: str | None = None) -> Ways:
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
        model,
    )


def acts(platform: str | None, moods: Ways) -> bool:
    """Whether an engine makes something of drawn words."""
    return platform in _ACTORS and bool(moods)


@callback
def missing_voice(
    hass: HomeAssistant, engine: str, language: str, voices: Mapping[Any, object]
) -> str | None:
    """The voice with moods that Piper has for a language and that isn't there, None where
    it is there or where there is none."""
    if platform_of(hass, engine) != PIPER:
        return None
    of = [voice for voice in PIPER_SPEAKERS if voice[:2] == language[:2].lower()]
    return of[0] if of and not voices.keys() & set(of) else None


@callback
def lacks_voices(hass: HomeAssistant) -> bool:
    """Whether ElevenLabs answers, and its account has no voice that anybody could choose,
    such as a free one once ElevenLabs has switched its default voices off."""
    entities = {
        state.entity_id: entity
        for state in hass.states.async_all("tts")
        if platform_of(hass, state.entity_id) == ELEVENLABS
        and (entity := engine_entity(hass, state.entity_id))
    }
    return bool(entities) and not any(
        {
            *added(hass, engine),
            *(
                voice.voice_id
                for language in entity.supported_languages
                for voice in entity.async_get_supported_voices(language) or []
            ),
        }
        - switched_off(hass, engine)
        for engine, entity in entities.items()
    )


class Ending(NamedTuple):
    """What becomes of the voice of an engine where nobody names any: it is still there
    until its last day, its last day is over, or its provider refuses it, as `state` says.
    With what it is called, and what its provider suggests in its place."""

    state: Literal["leaving", "over", "refused"]
    voice: str
    successor: str | None
    until: date | None


async def async_ending(hass: HomeAssistant, engine: str) -> Ending | None:
    """The end of the voice with which an engine says words for a speaker, None for one that
    goes on. HomeDarts asks for it until its provider refuses it, also after its last day."""
    voice = heard(hass, Voice(engine, ""))
    if voice.voice is None:
        return None
    until = last_day(hass, voice, None)
    refusal = (await books(hass).async_of(engine)).refusal(voice, None)
    if refusal or needs_plan(hass, engine, voice.voice):
        # Without the plan for it, nobody even asks.
        state: Literal["leaving", "over", "refused"] = "refused"
    elif until is None:
        return None
    else:
        state = "over" if is_over(until) else "leaving"
    return Ending(state, *called(hass, engine, voice.voice), until)


async def async_refusal(
    hass: HomeAssistant, voice: Voice, recipe: Recipe
) -> Refusal | None:
    """Why nobody asks for anything in the voice of a pack without a tap, None for one that
    speaks."""
    allowed = await books(hass).async_of(voice.engine)
    if refusal := allowed.refusal(heard(hass, voice), recipe.model):
        return refusal
    return _ended(hass, voice, recipe)


@callback
def _ended(hass: HomeAssistant, voice: Voice, recipe: Recipe) -> Refusal | None:
    """Whether the last day of a voice is over, or its account has gone back to a plan
    without it. A default voice may still answer after its last day, in another voice, while
    one that its owner has taken back is gone."""
    day = last_day(hass, voice, recipe.until)
    if is_over(day):
        return Refusal.OVER if day == DEFAULTS_END else Refusal.GONE
    return Refusal.DENIED if needs_plan(hass, voice.engine, voice.voice) else None


async def async_purse(
    hass: HomeAssistant, voice: Voice, model: str | None, cap: float = math.inf
) -> Purse | None:
    """What pays for the sentences of a voice, None for one that nobody pays for. ElevenLabs
    itself tells what a character costs with the model and the voice, when its month turns
    and what is left until then."""
    engine = voice.engine
    if not await async_may_cost(hass, engine):
        return None
    if platform_of(hass, engine) == ELEVENLABS:
        return elevenlabs_purse(hass, engine, voice, model, cap)
    return Purse(hass, engine, None, cap)


def elevenlabs_purse(
    hass: HomeAssistant,
    engine: str,
    voice: Voice | None = None,
    model: str | None = None,
    cap: float = math.inf,
) -> Purse:
    """What pays at ElevenLabs. Without a voice that speaks and a model, such as for
    proposals for a new one, a character is a credit."""

    async def look() -> Terms:
        rate: float | None = 1
        named: float | None = 1
        if voice is None:
            account = await async_account(hass, engine)
        else:
            account, rate = await asyncio.gather(
                async_account(hass, engine), async_rate(hass, engine, voice.voice)
            )
            named = rate
            if rate is not None or is_priced(hass, voice):
                # By its answers it may cost more than anybody tells.
                rate = rate_of(hass, engine, voice.voice)
        price = price_of(account, model)
        # A voice of which nobody tells anything is a dear one: without a voice or a model,
        # Home Assistant speaks, which doesn't say what a sentence has cost.
        least = price if rate is None else None
        cost = price * (DEAR if rate is None else rate)
        told = rate is not None and not account.guessed
        return Terms(
            cost,
            account.resets,
            account.left,
            least,
            told,
            account.limit,
            None if named is None else price * named,
        )

    return Purse(hass, engine, look, cap)


async def async_say(
    hass: HomeAssistant,
    purse: Purse | None,
    voice: Voice,
    recipe: Recipe,
    way: Way,
    text: str,
    why: Why,
    instead: Sequence[str] = (),
) -> tuple[str, bytes]:
    """The type of a sentence, such as .mp3, and its sound, in one of the ways of a recipe.
    Whatever HomeDarts has an engine say comes through here, and what may cost through its
    purse: it counts before the engine hears a word. What the provider makes of the voice is
    remembered, of the one in the options of its integration where nobody names any: one that
    it refuses is asked for again only with a tap, and for the words of a speaker an hour
    later. So is one whose last day is over, as whatever comes then may be in another voice,
    and one that the plan of the account no longer has. The last day isn't that of one that
    nobody names: only its provider ends it, so no speaker falls silent by the calendar.
    Piper says a short call as the last word of what it is given `instead`."""
    if why not in _TAPS and (ended := _ended(hass, voice, recipe)):
        raise VoiceRefusedError(ended)
    if purse is None:
        if word := await _async_last_word(hass, voice, recipe, way, text, instead):
            return ".mp3", word
        speak = speaker(hass, voice, recipe, way, text)
        return (await _async_say(voice.engine, speak))[:2]
    if why is Why.LIVE:
        await _async_ask_again(hass, purse, voice, recipe)
    return await _async_paid(hass, purse, voice, recipe, way, text, why)


async def _async_last_word(
    hass: HomeAssistant,
    voice: Voice,
    recipe: Recipe,
    way: Way,
    text: str,
    ways: Sequence[str],
) -> bytes | None:
    """What Piper says after the pause of the first sentence in which a call is as long as
    alone, as the MP3 that Home Assistant would make of it; None where it is in none, or where
    FFmpeg fails: the call is then said as it always was. What goes wrong with Piper itself
    is an error as for any other call, so nobody waits longer for one that hangs."""
    if not ways or platform_of(hass, voice.engine) != PIPER:
        return None
    way = replace(way, options={**way.options, "preferred_format": "wav"})

    async def said(words: str) -> bytes:
        speak = speaker(hass, voice, recipe, way, words)
        return (await _async_say(voice.engine, speak)).audio

    alone = await said(text)
    for words in ways:
        sound = await said(words)
        if word := await hass.async_add_executor_job(last_word, sound, alone):
            break
    else:
        return None
    try:
        return await async_ffmpeg(hass, *_TO_MP3, data=word, patience=PATIENCE)
    except SoundError as err:
        _LOGGER.debug("Piper says no word behind another one: %s", err)
        return None


async def _async_ask_again(
    hass: HomeAssistant, purse: Purse, voice: Voice, recipe: Recipe
) -> None:
    """Refuse the words of a speaker in a voice that its provider refuses. Once an hour, one
    character asks whether it speaks again, however many words come at the same moment: they
    wait for that answer."""
    spoken = heard(hass, voice)
    rest = _rest(hass, spoken)
    async with rest.lock:
        allowed = await books(hass).async_of(spoken.engine)
        if (refusal := allowed.refusal(spoken, recipe.model)) is None:
            return
        if hass.loop.time() < rest.asked + _RESTS:
            raise VoiceRefusedError(refusal)
        # Before the question: it counts also where nothing comes of it.
        rest.asked = hass.loop.time()
        await _async_paid(hass, purse, voice, recipe, Way(), "1", Why.LIVE)


async def _async_paid(
    hass: HomeAssistant,
    purse: Purse,
    voice: Voice,
    recipe: Recipe,
    way: Way,
    text: str,
    why: Why,
) -> tuple[str, bytes]:
    """The same as `async_say` for what may cost. What a sentence costs in a voice of which
    nobody tells anything is a guess, and a high one. One that is refused said nothing in any
    voice, so without a word of its provider it counts with its characters at most."""
    speak = speaker(hass, voice, recipe, way, text)
    spoken, words = heard(hass, voice), way.tagged(text)
    receipt = await purse.async_pay(words, why)
    cost = None
    try:
        said = await _async_say(voice.engine, speak)
        cost = said.cost
    except HomeAssistantError as err:
        cost = cost_of(err)
        if cost is None and any(isinstance(one, _UNHEARD) for one in causes(err)):
            cost = 0
        if isinstance(err, VoiceRefusedError):
            if cost is None:
                cost = min(receipt.characters, len(words))
            await books(hass).async_note(spoken, recipe.model, err.refusal)
            _rest(hass, spoken).asked = hass.loop.time()
        if cost is None:
            # It counts for the limit, as it may have cost everything. But nobody can tell, so
            # what somebody has said yes to still comes to its end.
            purse.cost -= receipt.shown
        raise
    finally:
        await purse.async_settle(receipt, cost)
    if cost is not None:
        note_cost(hass, voice, recipe.model, len(words), cost)
    await books(hass).async_note(spoken, recipe.model, None)
    has_spoken(hass, voice.engine, voice.voice)
    return said[:2]


@callback
def _rest(hass: HomeAssistant, spoken: Voice) -> _Rest:
    one = spoken.engine, spoken.voice
    return hass.data.setdefault(_RESTING, {}).setdefault(one, _Rest())


def speaker(
    hass: HomeAssistant, voice: Voice, recipe: Recipe, way: Way, text: str
) -> Speak:
    """What says a sentence in one of the ways of a recipe. An engine that doesn't speak
    the language refuses it here, before the first sound."""
    words = way.tagged(text)

    async def by_home_assistant(source: str | None = None) -> Said:
        from homeassistant.components import tts

        asked = source or _source(hass, voice, words, recipe, way)
        return Said(*await tts.async_get_media_source_audio(hass, asked))

    client = client_of(hass, voice.engine) if recipe.platform == ELEVENLABS else None
    if not client or not voice.voice or not recipe.model:
        return partial(by_home_assistant, _source(hass, voice, words, recipe, way))
    model, settings = recipe.model, {**recipe.settings, **way.settings}

    async def by_client() -> Said:
        try:
            return await async_perform(client, voice, model, words, settings)
        except OddClientError:
            _LOGGER.debug("The client of ElevenLabs looks different than expected")
            return await by_home_assistant()

    return by_client


def _source(
    hass: HomeAssistant, voice: Voice, text: str, recipe: Recipe, way: Way
) -> str:
    """What the engine is asked for, as a media source."""
    from homeassistant.components import tts

    options = {
        **({"voice": voice.voice} if voice.voice else {}),
        **({"model": recipe.model} if recipe.model else {}),
        **way.options,
    }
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
    status = _status(err)
    return not gives_up(err) and (status is None or status in _CANT)


def gives_up(err: BaseException) -> bool:
    """Whether an engine says the same a moment later, such as with a wrong key or of a voice
    that is gone."""
    return isinstance(err, VoiceRefusedError) or _status(err) in _NOT_US


def _status(err: BaseException) -> int | None:
    """What the provider of an engine answered, None where nobody knows."""
    for cause in causes(err):
        if isinstance(cause, _OUT_OF_REACH):
            return HTTPStatus.REQUEST_TIMEOUT
        for name in ("status_code", "code", "status"):
            if isinstance(status := getattr(cause, name, None), int):
                return status
    return None


async def _async_say(engine: str, ask: Speak) -> Said:
    """The type of a sound and the sound. Whatever goes wrong in the engine is an error
    of Home Assistant, also an engine that never answers: nobody could record any more."""
    try:
        async with asyncio.timeout(PATIENCE):
            extension, audio, cost = await ask()
    except TimeoutError as err:
        raise HomeAssistantError(
            f"{engine} said nothing within {PATIENCE} seconds"
        ) from err
    except Exception as err:
        if (told := explained(err)) is err:
            raise
        raise told from err
    # It counts all the same, as it has said.
    if not audio:
        error = HomeAssistantError(f"{engine} gave an empty sound")
        raise error from NoSoundError(cost)
    suffix = f".{extension.lower()}"
    if suffix not in AUDIO_TYPES:
        error = HomeAssistantError(f"{engine} speaks {extension}, not mp3")
        raise error from NoSoundError(cost)
    return Said(suffix, audio, cost)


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
