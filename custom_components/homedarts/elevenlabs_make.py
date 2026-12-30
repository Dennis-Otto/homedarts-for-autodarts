"""A voice of one's own at ElevenLabs, from nothing but a description of it.

ElevenLabs makes three proposals from a description, each with a sample, and keeps the one
that somebody chooses among the voices of the account. From then on, it is a voice like every
other one: it belongs to nobody else, and nobody switches it off. The samples of all three
together cost what their sentence costs, and it counts within the limit of the engine like
everything else that HomeDarts has it say. Keeping one costs nothing.

Everything goes through the client that Home Assistant's integration keeps, see elevenlabs.py:
where that looks different, nobody can invent a voice here, and nothing is sent. What a plan
allows, only the answer of ElevenLabs tells
(docs/decisions/1102-elevenlabs-through-home-assistants-client.md).
"""

from __future__ import annotations

import asyncio
import base64
import inspect
import secrets
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from http import HTTPStatus
from typing import Any, NamedTuple

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .elevenlabs import (
    OddClientError,
    add_voice,
    answer_of,
    client_of,
    cost_in,
    cost_of,
    explained,
)
from .engines import elevenlabs_purse
from .voice_budget import NoRoomError, OutOfCreditsError, Why, books
from .voices import printable

# The model that makes voices for the models that act. Without a name, an old one is taken.
MAKER = "eleven_ttv_v4"
# How a description begins, as the guide of ElevenLabs wants it: in English, whatever language
# the rest is in, else a voice may speak German with an accent
# (https://elevenlabs.io/docs/eleven-creative/voices/voice-design).
_NATIVE = {
    "pl": "Native Polish, standard Polish.",
    "de": "Native German, standard German.",
    "en": "Native English.",
    "es": "Native Spanish.",
    "fr": "Native French, standard French.",
    "nl": "Native Dutch, standard Dutch.",
}
_QUALITY = "Studio quality."
# What the proposals say: a greeting, a shout and a whisper. Whoever never gets excited says
# lines of their own instead, as a shout would make another voice of them.
_SAMPLE = "voice_make_sample"
_OWN_SAMPLES = {"expert": "voice_make_sample_expert"}
# The ideas of the settings with such lines, see invent-voice.js.
IDEAS = tuple(_OWN_SAMPLES)
# How long a description may be: with the words before it, no longer than the 1,000 characters
# that ElevenLabs takes.
DESCRIBED = 800
# How long the name of a voice may be.
NAMED = 60
# A number of its own for each request, else ElevenLabs may give the same three again.
_SEEDS = 2**31
# The seconds in which three samples are there, which takes longer than one sentence.
_PATIENCE = 120
# What ElevenLabs says of a key that lacks the right for it, of a plan without it, of an
# account whose places for own voices are all taken, and of one without credits
# (https://elevenlabs.io/docs/eleven-api/resources/errors).
_REFUSED = {
    "insufficient_permissions": "voice_make_right",
    "missing_permissions": "voice_make_right",
    "subscription_required": "voice_make_plan",
    "paid_plan_required": "voice_make_plan",
    "feature_not_available": "voice_make_plan",
    "voice_limit_reached": "voice_make_places",
    "insufficient_credits": "voice_make_no_credits",
    "quota_exceeded": "voice_make_no_credits",
}
_WORDS = {"slow": "voice_make_slow", "unable": "voice_make_unable"}
# The errors before which it has made nothing, so nothing of it counts.
_NOTHING = {*_REFUSED.values(), "voice_make_unable", "voice_pack_key"}

WORKSHOPS: HassKey[dict[str, Workshop]] = HassKey(f"{DOMAIN}_voice_workshops")


@dataclass(frozen=True)
class Proposal:
    """One of the three: what ElevenLabs calls it for now, and its sample in base64."""

    id: str
    audio: str
    type: str = "audio/mpeg"


@dataclass(frozen=True)
class Invention:
    """What somebody has described, what ElevenLabs was told of it, and what came of it."""

    words: str
    described: str
    proposals: list[Proposal]

    def told(self) -> dict[str, Any]:
        return {"words": self.words, "sounds": [asdict(one) for one in self.proposals]}


@dataclass
class Workshop:
    """What an engine makes, one thing at a time, and its last three proposals: whoever has
    closed the page meanwhile has paid for them, and finds them again."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    last: Invention | None = None


class _Tools(NamedTuple):
    design: Callable[..., Any]
    keep: Callable[..., Any]


@callback
def _workshop(hass: HomeAssistant, engine: str) -> Workshop:
    return hass.data.setdefault(WORKSHOPS, {}).setdefault(engine, Workshop())


async def _tools(hass: HomeAssistant, engine: str) -> _Tools | None:
    """What of the client makes a voice, None where it doesn't look as expected."""
    client = client_of(hass, engine)

    def look() -> _Tools | None:
        maker = getattr(client, "text_to_voice", None)
        # This one gives the head of the answer as well, which says what it has cost.
        design = getattr(getattr(maker, "with_raw_response", None), "design", None)
        keep = getattr(maker, "create", None)
        return _Tools(design, keep) if callable(design) and callable(keep) else None

    # The client reads each part of itself from the disk when it is first used.
    return await hass.async_add_executor_job(look)


async def async_makes(
    hass: HomeAssistant, engine: str, language: str
) -> dict[str, Any] | None:
    """What the settings say before anybody taps: how many characters three proposals count,
    also of the ideas that count something else, how long a description may be, and whether
    there are three already or on their way. None where nobody can invent a voice."""
    if await _tools(hass, engine) is None:
        return None
    shop = _workshop(hass, engine)
    return {
        "characters": len(await _sample(hass, language)),
        "ideas": {idea: len(await _sample(hass, language, idea)) for idea in IDEAS},
        "longest": DESCRIBED,
        "there": shop.last is not None or shop.lock.locked(),
    }


async def _sample(hass: HomeAssistant, language: str, idea: str | None = None) -> str:
    """What all three say, so that one can compare them, for an idea or for any description."""
    return (await phrases(hass, language))[_OWN_SAMPLES.get(idea or "", _SAMPLE)]


async def async_invent(
    hass: HomeAssistant,
    engine: str,
    words: str,
    language: str,
    limit: int | None,
    idea: str | None = None,
) -> dict[str, Any]:
    """Three proposals for the voice that somebody describes, for a caller of a language, with
    the lines of the idea that it comes from. As a recording, they need a limit, now or from
    before."""
    tools, shop = await _ready(hass, engine)
    async with shop.lock:
        if limit is not None:
            await books(hass).async_allow(engine, limit=limit)
        if (await books(hass).async_of(engine)).limit is None:
            raise refused("voice_pack_no_limit")
        words = printable(" ".join(words.split()))
        described = f"{_NATIVE[speaks(language)]} {_QUALITY} {words}"
        sample = await _sample(hass, language, idea)
        proposals = await _made(hass, engine, tools, described, sample)
        shop.last = Invention(words, described, proposals)
        return shop.last.told()


async def async_invented(hass: HomeAssistant, engine: str) -> dict[str, Any] | None:
    """The last three proposals, also those that are on their way, None without any."""
    shop = _workshop(hass, engine)
    async with shop.lock:
        return shop.last.told() if shop.last else None


async def async_keep_voice(
    hass: HomeAssistant, engine: str, proposal: str, name: str
) -> dict[str, str]:
    """Keep one of the three among the voices of the account, under a name, and return what
    ElevenLabs calls it. The caller can speak with it at once."""
    tools, shop = await _ready(hass, engine)
    async with shop.lock:
        last = shop.last
        if last is None or proposal not in {one.id for one in last.proposals}:
            raise refused("voice_make_gone")
        try:
            kept = await async_asked(
                tools.keep,
                _PATIENCE,
                voice_name=printable(name.strip()),
                voice_description=last.described,
                generated_voice_id=proposal,
            )
        except Exception as err:
            source, _, codes = answer_of(err)
            status = getattr(source, "status_code", None)
            if status == HTTPStatus.NOT_FOUND or "voice_not_found" in codes:
                shop.last = None
                raise refused("voice_make_gone") from err
            raise in_words(err, _REFUSED, _WORDS) from err
        voice = getattr(kept, "voice_id", None)
        if not isinstance(voice, str) or not voice:
            raise refused("voice_make_odd")
        add_voice(hass, engine, kept)
        shop.last = None
        return {"voice": voice}


async def _ready(hass: HomeAssistant, engine: str) -> tuple[_Tools, Workshop]:
    """The tools and the workshop, which is free: another tap, here or on another page, pays
    for nothing."""
    tools, shop = await _tools(hass, engine), _workshop(hass, engine)
    if tools is None:
        raise refused("voice_make_unable")
    if shop.lock.locked():
        raise refused("voice_make_busy")
    return tools, shop


async def _made(
    hass: HomeAssistant, engine: str, tools: _Tools, described: str, sample: str
) -> list[Proposal]:
    """Three proposals, which count before ElevenLabs hears of them."""
    purse = elevenlabs_purse(hass, engine)
    try:
        receipt = await purse.async_pay(sample, Why.MADE)
    except NoRoomError as err:
        raise refused("voice_make_limit") from err
    except OutOfCreditsError as err:
        raise refused("voice_make_no_credits") from err
    cost = None
    try:
        answer = await async_asked(
            tools.design,
            _PATIENCE,
            voice_description=described,
            model_id=MAKER,
            text=sample,
            seed=secrets.randbelow(_SEEDS),
            output_format="mp3_44100_128",
        )
        cost = cost_in(getattr(answer, "headers", None))
    except Exception as err:
        told = in_words(err, _REFUSED, _WORDS)
        cost = 0 if told.translation_key in _NOTHING else cost_of(err)
        raise told from err
    finally:
        await purse.async_settle(receipt, cost)
    return _proposals(getattr(answer, "data", None))


async def async_asked(ask: Callable[..., Any], patience: float, **how: Any) -> Any:
    """What the client answers. One that wants something else is asked for nothing."""
    try:
        asked = ask(**how)
    except TypeError as err:
        raise OddClientError from err
    if not inspect.isawaitable(asked):
        raise OddClientError
    async with asyncio.timeout(patience):
        return await asked


def _proposals(answer: Any) -> list[Proposal]:
    """The proposals of an answer that somebody can hear and choose."""
    previews = getattr(answer, "previews", None)
    made = []
    for one in previews if isinstance(previews, list) else []:
        name = getattr(one, "generated_voice_id", None)
        audio = getattr(one, "audio_base_64", None)
        if (
            name
            and isinstance(name, str)
            and isinstance(audio, str)
            and _is_sound(audio)
        ):
            made.append(Proposal(name, audio))
    if not made:
        raise refused("voice_make_odd")
    return made


def _is_sound(audio: str) -> bool:
    try:
        return bool(base64.b64decode(audio, validate=True))
    except ValueError:
        return False


def refused(key: str) -> ServiceValidationError:
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)


def in_words(
    err: Exception, known: Mapping[str, str], ways: Mapping[str, str]
) -> HomeAssistantError:
    """An error on the way to a voice in the words of the settings: by what ElevenLabs calls
    it, and in `ways` for a client that looks different and for one that takes too long."""
    if isinstance(err, OddClientError):
        return refused(ways["unable"])
    if isinstance(err, TimeoutError):
        return refused(ways["slow"])
    codes = answer_of(err)[2]
    key = next((key for code, key in known.items() if code in codes), None)
    return refused(key) if key else explained(err)
