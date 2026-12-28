"""ElevenLabs as an engine of the caller, by way of Home Assistant's own integration.

The key stays with Home Assistant: HomeDarts neither asks for it nor reads it. Home
Assistant's integration takes the voice and the model with each sentence, but how steady a
voice stays, so how much it acts, is one setting for everything. A caller needs it by the
mood of each call, so HomeDarts asks the client that the integration keeps, with the
sentence and its settings.

Home Assistant promises nothing about that client: it has no way for one integration to
offer something to another besides its entities and actions. So nothing here relies on it.
Without a client that looks as expected, ElevenLabs is an engine like every other, which
gets the voice, the model and the tags of the moods through Home Assistant and only stays
as steady as its own settings say. tests/test_elevenlabs.py compares what is used here with
the source of the integration, and the browser test with the client itself, so a change in
Home Assistant is noticed before it reaches anybody
(docs/decisions/1102-elevenlabs-through-home-assistants-client.md).
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import re
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping
from contextlib import suppress
from dataclasses import asdict, dataclass, replace
from datetime import date
from functools import partial
from typing import Any, NamedTuple

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .moods import ELEVENLABS, EXPRESSIVE
from .pack_files import Voice
from .voice_budget import (
    OutOfCreditsError,
    PausedError,
    Refusal,
    VoiceRefusedError,
    counted,
    worth,
)

_LOGGER = logging.getLogger(__name__)

# The settings of a voice that hold for every mood. Version 4 knows these two alone, and
# version 3 leaves out what it doesn't know.
SETTINGS = {"similarity_boost": 0.75}
# What its errors say when the credits of the month are used up, now and in earlier years.
_NO_CREDITS = {"insufficient_credits", "quota_exceeded"}
# What they say of a voice that it doesn't have, and of one that is not for this account, or not
# with that model, such as one of its library without a paid plan
# (https://elevenlabs.io/docs/eleven-api/resources/errors). Anything else may pass, such as a
# bill that is still open.
_GONE = {"voice_not_found"}
_DENIED = {
    *("voice_access_denied", "subscription_required", "feature_not_available"),
    "paid_plan_required",
}
# The voices that it once gave to every account, which it calls default voices today and
# premade in its answers, and their last day
# (https://elevenlabs.io/docs/overview/capabilities/voices).
_PREMADE = "premade"
DEFAULTS_END = date(2026, 12, 31)
DEFAULTS_PAGE = (
    "https://elevenlabs.io/docs/help-center/product/voices/my-voices/"
    "what-are-default-voices"
)
# Those that it names itself, as of December 27, 2026, see DEFAULTS_PAGE.
# Once they are gone, no account tells of them any more, and whoever updates HomeDarts only
# then has a pack that knows of no last day. Its legacy voices were default ones before, but
# their identifiers go on, in another voice, so they are none of these
# (https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-legacy-voices).
DEFAULTS = {
    "CwhRBWXzGAHq8TQ4Fs17": "Roger",
    "EXAVITQu4vr4xnSDxMaL": "Sarah",
    "FGY2WhTYpPnrIDTdsKH5": "Laura",
    "IKne3meq5aSn9XLyUdCD": "Charlie",
    "JBFqnCBsd6RMkjVDRZzb": "George",
    "N2lVS1w4EtoT3dr4eOWO": "Callum",
    "SAz9YHcvj6GT2YYXdXww": "River",
    "SOYHLrjzK2X1ezoPC6cr": "Harry",
    "TX3LPaxmHKxFdv7VOQHJ": "Liam",
    "Xb7hH8MSUJpSbSDYk0k2": "Alice",
    "XrExE9yKIg1WjnnlVkGX": "Matilda",
    "bIHbv24MWmeRgasZH58o": "Will",
    "cgSgspJ2msm6clMCkdW9": "Jessica",
    "cjVigY5qzO86Huf0OWal": "Eric",
    "iP95p4xoKVk53GoZ742B": "Chris",
    "nPczCjzI2devNBz1zQrb": "Brian",
    "onwK4e9ZLuTAKqWW03F9": "Daniel",
    "pFZP5JQG7iQjIQuC4Bku": "Lily",
    "pqHfZKP75CvOlQylNhV4": "Bill",
}
# The voice of its library that it names for each of them there. It says itself that they are
# alike and not the same.
SUCCESSORS = {
    # Roger, Sarah, Laura, Charlie
    "CwhRBWXzGAHq8TQ4Fs17": ("gOupLcAkjEnguROwi4oS", "Darian - Warm Grounded Storyteller"),
    "EXAVITQu4vr4xnSDxMaL": ("OZ0L6eISlOejga3XjDFt", "Talia - Warm Soft Guide"),
    "FGY2WhTYpPnrIDTdsKH5": ("WQP7cQUF5aAS6Axh5yaa", "Elara - Crisp Pro Narrator"),
    "IKne3meq5aSn9XLyUdCD": ("jSuBIjxMKhqIfb0wCK1F", "Baxter - Dry Calm Aussie"),
    # George, Callum, River, Harry
    "JBFqnCBsd6RMkjVDRZzb": ("6WwXjDDEMyNmFG95zycZ", "Eldrin - Crisp British Baritone"),
    "N2lVS1w4EtoT3dr4eOWO": ("fs2OqxduwXgp9foh2xjK", "Callum - Husky Trickster"),
    "SAz9YHcvj6GT2YYXdXww": ("dvbL7qkNGZY1IqPGZAjM", "Elowen - Upbeat Modern Narrator"),
    "SOYHLrjzK2X1ezoPC6cr": ("10NkTYmU7tSz3Kkl3Lex", "Kaelen - Amateur Warrior"),
    # Liam, Alice, Matilda, Will
    "TX3LPaxmHKxFdv7VOQHJ": ("ktkP7Nsj67dw2zcplQYt", "Lawrence - Bright and Informative"),
    "Xb7hH8MSUJpSbSDYk0k2": ("BFd5oBc2DDna33pSi4Gf", "Alicia - Polished Global Anchor"),
    "XrExE9yKIg1WjnnlVkGX": ("QtY3JBOUKEB5xzrRfOKc", "Maisie - Friendly Casual Neighbor"),
    "bIHbv24MWmeRgasZH58o": ("7QN34D2r3hCNwbOYIeK0", "Warren - Effortless and Cool"),
    # Jessica, Eric, Chris, Brian
    "cgSgspJ2msm6clMCkdW9": ("g7LVvkPWALzPxOQbF6OE", "Jade - Upbeat and Natural"),
    "cjVigY5qzO86Huf0OWal": ("l7kNoIfnJKPg7779LI2t", "Eddie - Natural and Helpful"),
    "iP95p4xoKVk53GoZ742B": ("AaOhDHYJ1XLZk74lXhdE", "Caleb - Trusted Guide"),
    "nPczCjzI2devNBz1zQrb": ("8dEUmyPMdDdK91vboYih", "Sawyer - Midnight Storyteller"),
    # Daniel, Lily, Bill
    "onwK4e9ZLuTAKqWW03F9": ("fnYMz3F5gMEDGMWcH1ex", "Finley - Articulate Anchor"),
    "pFZP5JQG7iQjIQuC4Bku": ("22N9cF8z0o7y23njdyaY", "Florence - Atmospheric Storyteller"),
    "pqHfZKP75CvOlQylNhV4": ("FrS6cKLB1wg4WYgPa9GW", "Wyatt - Seasoned Mentor"),
}  # fmt: skip
# The voices of an account by its engine, where Home Assistant doesn't keep them, with what its
# integration kept when they were asked for.
LISTS: HassKey[dict[str, tuple[Any, list[Any]]]] = HassKey(
    f"{DOMAIN}_elevenlabs_voices"
)
# The voices that came to an account since its integration has started, by their engine, with
# what the integration kept then: it asks for its voices only when it starts, and knows them
# itself from then on. Also what somebody has heard since of a voice that it knows, None for one
# that somebody has deleted at ElevenLabs.
ADDED: HassKey[dict[str, tuple[Any, dict[str, Any]]]] = HassKey(
    f"{DOMAIN}_elevenlabs_added"
)
# The day on which somebody has last asked for a voice of the library, by its engine.
LOOKED: HassKey[dict[tuple[str, str], date]] = HassKey(f"{DOMAIN}_elevenlabs_looked")
# The head of an answer in which it says what the sentence has cost, in credits.
_COST = "character-cost"
# What a voice of the library is as long as nobody has withdrawn it: the one that its owner
# shares, and what somebody has taken over from there.
_PUBLISHED = {"enabled", "copied"}
# What it says of a voice that somebody has taken over from the library, also once it is
# withdrawn there.
_TAKEN = {"copied", "copied_disabled"}
# What it calls the plan that costs nothing, with which nobody can use the library.
_FREE = "free"
# Whether an account has a paid plan, as far as it has told, by its engine, with what its
# integration kept then: another key may be one of another account, or may not tell its plan. And
# the voices of the library that have spoken all the same with a plan that costs nothing.
PLANS: HassKey[dict[str, tuple[Any, bool | None]]] = HassKey(
    f"{DOMAIN}_elevenlabs_plans"
)
SPOKE: HassKey[set[tuple[str, str | None]]] = HassKey(f"{DOMAIN}_elevenlabs_spoke")
# What the models of an account cost, as it has told last, by its engine, with what its
# integration kept then: a page shows the price that a tap pays.
PRICES: HassKey[dict[str, tuple[Any, list[Model]]]] = HassKey(
    f"{DOMAIN}_elevenlabs_prices"
)
# What the sentences of a voice should have cost by the prices that are told, and what they have
# by their answers, for each engine, voice and those prices.
TOOK: HassKey[dict[tuple[str, str | None, Any], tuple[float, float]]] = HassKey(
    f"{DOMAIN}_elevenlabs_took"
)
# Until when a page asks no more for a price that nobody has told, by the engine and the voice.
GLANCED: HassKey[dict[tuple[str, str | None], float]] = HassKey(
    f"{DOMAIN}_elevenlabs_glanced"
)
# What a voice costs for each credit of others where ElevenLabs says something of it that
# nobody can count with, or nothing at all: rather too much, until its answer says what a
# sentence has cost.
DEAR = 10
# The voice in the options of its integration: Home Assistant speaks with that one where
# nobody names any.
CONF_VOICE = "voice"
# The seconds for a look at the account, for one that holds up a page, and until the next of
# those where nobody has answered.
_LOOK = 10
_GLANCE = 3
_AGAIN = 60
# What makes a voice one for a caller, in its name, its description and its labels.
_ANNOUNCER = re.compile(
    r"announc|commentat|sport|stadium|arena|\bmc\b|\bhost\b|hype|wrestl|boxing|"
    r"energetic|dramatic|booming|powerful|epic|loud|trailer|entertain|"
    # And in the other languages of the callers.
    r"moderator|moderation|ansager|stadion|\bshows?\b|showm|"
    r"presentador|animador|locutor deportivo|estadio|animateur|stade\b|"
    r"commentateur|présentateur|presentator|omroeper",
    re.IGNORECASE,
)


class OddClientError(Exception):
    """The client doesn't look as expected, and ElevenLabs was asked for nothing."""


class Said(NamedTuple):
    """A sentence: the type of its sound, such as mp3, the sound, and what its provider says
    that it has cost, None where it says nothing."""

    extension: str
    audio: bytes
    cost: float | None = None


@dataclass(frozen=True)
class Model:
    """A model that acts, and how much of a credit a character costs."""

    id: str
    name: str
    price: float


@dataclass(frozen=True)
class Account:
    """What ElevenLabs tells of the account: the models that act, the best first, and,
    where the key may ask for it, how many credits are left of how many, until when, whether
    it goes on after them, for money, how many of its places for own voices are taken, and
    whether somebody pays for it. The prices of the models are `guessed` where it names
    none: they are what they were when this was written."""

    models: list[Model]
    left: int | None = None
    limit: int | None = None
    resets: int | None = None
    extends: bool = False
    voices: int | None = None
    places: int | None = None
    paid: bool | None = None
    guessed: bool = False

    def told(self) -> dict[str, Any]:
        return {key: one for key, one in asdict(self).items() if key != "guessed"}


@callback
def _entry(hass: HomeAssistant, engine: str) -> ConfigEntry | None:
    """The integration of an engine, loaded or not, as its options stay."""
    entity = er.async_get(hass).async_get(engine)
    known = entity.config_entry_id if entity else None
    return hass.config_entries.async_get_entry(known) if known else None


@callback
def _runtime(hass: HomeAssistant, engine: str) -> Any:
    """What the integration of an engine keeps while it is loaded, or None."""
    entry = _entry(hass, engine)
    loaded = entry is not None and entry.state is ConfigEntryState.LOADED
    return getattr(entry, "runtime_data", None) if loaded else None


@callback
def is_off(hass: HomeAssistant) -> bool:
    """Whether somebody has connected ElevenLabs, and it doesn't answer Home Assistant now,
    such as with a key that it no longer takes."""
    entries = hass.config_entries.async_entries(
        ELEVENLABS, include_ignore=False, include_disabled=False
    )
    return bool(entries) and all(
        entry.state is not ConfigEntryState.LOADED for entry in entries
    )


@callback
def client_of(hass: HomeAssistant, engine: str) -> Any:
    """The client of the integration, None for one that doesn't look as expected."""
    client = getattr(_runtime(hass, engine), "client", None)
    speech = getattr(client, "text_to_speech", None)
    return client if callable(getattr(speech, "convert", None)) else None


@callback
def announcers(hass: HomeAssistant, engine: str, voices: Mapping[Any, str]) -> set[Any]:
    """The voices that suit a caller, of those with their names: by what ElevenLabs says
    of them, where the integration keeps it."""
    texts = dict(voices)
    for voice in _told(hass, engine):
        known = getattr(voice, "voice_id", None)
        if known in texts:
            labels = getattr(voice, "labels", None)
            labels = labels.values() if isinstance(labels, Mapping) else ()
            about = getattr(voice, "description", None) or ""
            texts[known] = " ".join(map(str, [texts[known], about, *labels]))
    return {voice for voice, text in texts.items() if suits_a_show(text)}


def suits_a_show(about: str) -> bool:
    """Whether a voice is one for a caller, by all that is said of it."""
    return _ANNOUNCER.search(about) is not None


@callback
def _told(hass: HomeAssistant, engine: str) -> list[Any]:
    """What ElevenLabs has told of the voices of the account, as far as anybody keeps it."""
    runtime = _runtime(hass, engine)
    asked, voices = hass.data.get(LISTS, {}).get(engine, (None, []))
    kept = getattr(runtime, "voices", voices if runtime is asked else None)
    newer = _added(hass, engine)
    older = kept if isinstance(kept, list) else []
    older = [one for one in older if getattr(one, "voice_id", None) not in newer]
    return [*older, *(one for one in newer.values() if one is not None)]


@callback
def _added(hass: HomeAssistant, engine: str) -> dict[str, Any]:
    """What came to the account, or was heard of its voices, since the integration has asked
    for them."""
    kept, voices = hass.data.get(ADDED, {}).get(engine, (None, {}))
    return voices if kept is _runtime(hass, engine) else {}


@callback
def add_voice(hass: HomeAssistant, engine: str, voice: Any) -> None:
    """Remember a voice as ElevenLabs has just told it, until its integration knows it."""
    _remember(hass, engine, voice.voice_id, voice)


@callback
def _remember(hass: HomeAssistant, engine: str, voice: str, told: Any) -> None:
    voices = {**_added(hass, engine), voice: told}
    hass.data.setdefault(ADDED, {})[engine] = _runtime(hass, engine), voices


@callback
def added(hass: HomeAssistant, engine: str) -> dict[str | None, str | None]:
    """The names of the voices that somebody has invented or taken here, which Home Assistant
    may not know yet."""
    return {
        voice: getattr(told, "name", None) or voice
        for voice, told in _added(hass, engine).items()
        if told is not None
    }


@callback
def origins(hass: HomeAssistant, engine: str) -> dict[str, str]:
    """What the account calls each of its voices, by what the library calls it: the same, or
    something of its own."""
    names = {}
    for voice in _told(hass, engine):
        if own := getattr(voice, "voice_id", None):
            shared = getattr(voice, "sharing", None)
            names[getattr(shared, "original_voice_id", None) or own] = own
            names[own] = own
    return names


async def async_look_up(hass: HomeAssistant, engine: str, voice: str) -> bool:
    """Hear once more what a voice of the account is, which is free: whoever has shared it may
    take it back, and then ElevenLabs says until when it stays. Returns whether it is still
    there, as far as anybody knows: somebody may have deleted it at ElevenLabs."""
    client = client_of(hass, engine)

    def question() -> Any:
        return partial(client.voices.get, voice)

    try:
        told = await _answer(hass, question)
    except Exception as err:
        _LOGGER.debug("ElevenLabs told nothing: %s", type(err).__name__)
        if refusal_of(err) is Refusal.GONE:
            _remember(hass, engine, voice, None)
            return False
        return True
    if getattr(told, "voice_id", None) == voice:
        add_voice(hass, engine, told)
    return True


async def async_look_after(hass: HomeAssistant, engine: str, voice: str | None) -> None:
    """The same once a day for a voice of the library, for which the integration asks only when
    it starts, and whether the plan of the account still has the library."""
    told = {getattr(one, "voice_id", None): one for one in _told(hass, engine)}
    looked, today = hass.data.setdefault(LOOKED, {}), dt_util.now().date()
    if voice is None or getattr(told.get(voice), "sharing", None) is None:
        return
    if looked.get((engine, voice)) != today:
        looked[engine, voice] = today
        await async_look_up(hass, engine, voice)
        await async_account(hass, engine)


async def async_ask_voices(hass: HomeAssistant, engine: str) -> None:
    """Home Assistant keeps the voices of the account since 2026.11. An earlier one asks for
    them when it starts, and so does HomeDarts then, once, which is free: else nobody would
    know which of them ElevenLabs switches off."""
    runtime, client = _runtime(hass, engine), client_of(hass, engine)
    lists = hass.data.setdefault(LISTS, {})
    known = hasattr(runtime, "voices") or lists.get(engine, (None,))[0] is runtime
    if client is None or known:
        return
    answer = await _ask(hass, lambda: client.voices.get_all)
    if isinstance(voices := getattr(answer, "voices", None), list):
        lists[engine] = runtime, voices


@callback
def _ends(hass: HomeAssistant, engine: str) -> dict[Any, date | None]:
    """The last day of each voice of which anybody knows what it is, None for one that stays:
    of the default voices by ElevenLabs' own list, and by what the account says, which counts
    first."""
    entity = er.async_get(hass).async_get(engine)
    ours = entity is not None and entity.platform == ELEVENLABS
    listed = dict.fromkeys(DEFAULTS if ours else (), DEFAULTS_END)
    return listed | {
        getattr(voice, "voice_id", None): _end(voice)
        for voice in _told(hass, engine)
        if getattr(voice, "category", None)
    }


def _end(voice: Any) -> date | None:
    """ElevenLabs switches its default voices off. One that somebody has taken from its library
    is none of them, whatever it is called, but whoever shares it may take it back."""
    shared = getattr(voice, "sharing", None)
    if shared is None:
        return DEFAULTS_END if voice.category == _PREMADE else None
    until = counted(getattr(shared, "disable_at_unix", None))
    try:
        return (
            dt_util.as_local(dt_util.utc_from_timestamp(until)).date()
            if until
            else None
        )
    except (OverflowError, OSError, ValueError):
        return None


@callback
def leaving(hass: HomeAssistant, engine: str) -> dict[Any, date]:
    """The last day of each voice that goes."""
    return {voice: until for voice, until in _ends(hass, engine).items() if until}


@callback
def switched_off(hass: HomeAssistant, engine: str) -> set[Any]:
    """Those whose last day is over, whatever ElevenLabs still tells of them."""
    return {voice for voice, day in leaving(hass, engine).items() if is_over(day)}


@callback
def last_day(hass: HomeAssistant, voice: Voice, known: date | None) -> date | None:
    """The last day of a voice that goes, None for any other. Of one that the list of
    ElevenLabs doesn't name, nobody tells once it is gone, or while ElevenLabs doesn't answer,
    and what was `known` holds."""
    return _ends(hass, voice.engine).get(voice.voice, known)


@callback
def heard(hass: HomeAssistant, voice: Voice) -> Voice:
    """The voice that is heard: the one that somebody has chosen in the options of the
    integration where nobody names any."""
    return replace(voice, voice=_speaks(hass, voice.engine, voice.voice))


@callback
def day_to_tell(hass: HomeAssistant, voice: Voice, known: date | None) -> date | None:
    """The last day of a voice for whoever wants to hear of it. A voice that nobody names
    has one only until it comes: HomeDarts goes on asking then, as nobody knows what
    ElevenLabs will answer, and only a refusal of its own ends that."""
    if voice.voice is not None:
        return last_day(hass, voice, known)
    day = last_day(hass, heard(hass, voice), None)
    return None if is_over(day) else day


@callback
def called(hass: HomeAssistant, engine: str, voice: str) -> tuple[str, str | None]:
    """What a voice is called, and what ElevenLabs suggests in the place of a default one."""
    name = getattr(_known(hass, engine, voice), "name", None)
    _, successor = SUCCESSORS.get(voice, (None, None))
    return DEFAULTS.get(voice) or name or voice, successor


@callback
def is_over(until: date | None) -> bool:
    """Whether the last day of a voice is over."""
    return until is not None and dt_util.now().date() > until


async def _answer(hass: HomeAssistant, question: Callable[[], Any]) -> Any:
    """What the client answers."""
    async with asyncio.timeout(_LOOK):
        # The client reads each part of itself from the disk when it is first used.
        method = await hass.async_add_executor_job(question)
        return await method()


async def _ask(hass: HomeAssistant, question: Callable[[], Any]) -> Any:
    """The same, None where it doesn't answer."""
    try:
        return await _answer(hass, question)
    except Exception as err:
        _LOGGER.debug("ElevenLabs told nothing: %s", type(err).__name__)
        return None


@callback
def in_library(hass: HomeAssistant, engine: str, voice: str) -> bool:
    """Whether everybody can have a voice: one of the library in which people publish
    theirs, and in which nobody has withdrawn it. Of a voice that somebody has made of a
    person for themselves, ElevenLabs says something else or nothing. Those that came with
    every account are none: ElevenLabs switches them off."""
    for one in _told(hass, engine):
        if getattr(one, "voice_id", None) == voice:
            shared = getattr(one, "sharing", None)
            return (
                getattr(shared, "enabled_in_library", None) is True
                and getattr(shared, "status", None) in _PUBLISHED
            )
    return False


@callback
def needs_plan(hass: HomeAssistant, engine: str, voice: str | None) -> bool:
    """Whether a voice waits for a paid plan: ElevenLabs lets an account that costs nothing
    record with none of its library, also with one that it took over while it had paid. Where
    nobody names a voice, it is about the one that is heard."""
    voice = _speaks(hass, engine, voice)
    asked, paid = hass.data.get(PLANS, {}).get(engine, (None, None))
    free = paid is False and asked is _runtime(hass, engine)
    spoke = (engine, voice) in hass.data.get(SPOKE, ())
    return free and not spoke and is_borrowed(hass, engine, voice)


@callback
def is_borrowed(hass: HomeAssistant, engine: str, voice: str | None) -> bool:
    """Whether somebody has taken a voice of the account from the library."""
    return any(
        getattr(getattr(one, "sharing", None), "status", None) in _TAKEN
        for one in _told(hass, engine)
        if getattr(one, "voice_id", None) == voice
    )


@callback
def has_spoken(hass: HomeAssistant, engine: str, voice: str | None) -> None:
    """Remember that a voice speaks, whatever the plan of its account."""
    if needs_plan(hass, engine, voice):
        heard = _speaks(hass, engine, voice)
        hass.data.setdefault(SPOKE, set()).add((engine, heard))


async def async_account(hass: HomeAssistant, engine: str) -> Account:
    """What the account has. Both questions are free, and neither has to be answered: the
    key of Home Assistant may see the models, but the credits only with one more
    permission."""
    runtime, client = _runtime(hass, engine), client_of(hass, engine)
    if client is None:
        return Account(_models(None), guessed=True)
    models, credits = await asyncio.gather(
        _ask(hass, lambda: client.models.list),
        _ask(hass, lambda: client.user.subscription.get),
    )
    guessed = not models
    models = _keep_prices(hass, engine, runtime, models)
    plan = getattr(credits, "tier", None)
    paid = plan != _FREE if isinstance(plan, str) else None
    # Without an answer, what it has told last holds.
    if credits is not None:
        hass.data.setdefault(PLANS, {})[engine] = runtime, paid
    limit = getattr(credits, "character_limit", None)
    used = getattr(credits, "character_count", None)
    if not isinstance(limit, int) or not isinstance(used, int):
        return Account(models, paid=paid, guessed=guessed)
    resets = getattr(credits, "next_character_count_reset_unix", None)
    used_places = getattr(credits, "voice_slots_used", None)
    places = getattr(credits, "voice_limit", None)
    return Account(
        models,
        max(0, limit - used),
        limit,
        resets if isinstance(resets, int) else None,
        # A number of credits, or that there is no end to them.
        getattr(credits, "max_credit_limit_extension", 0) not in (0, None),
        used_places if isinstance(used_places, int) else None,
        places if isinstance(places, int) else None,
        paid,
        guessed=guessed,
    )


@callback
def _keep_prices(
    hass: HomeAssistant, engine: str, runtime: Any, told: Any
) -> list[Model]:
    """The models that act, with what they cost: as the account has just told, else as it has
    told last."""
    if not told:
        return _prices(hass, engine) or _models(None)
    models = _models(told)
    hass.data.setdefault(PRICES, {})[engine] = runtime, models
    return models


@callback
def _prices(hass: HomeAssistant, engine: str) -> list[Model] | None:
    """What the account has told last of its models, None where it has told nothing yet."""
    asked, models = hass.data.get(PRICES, {}).get(engine, (None, None))
    return models if asked is _runtime(hass, engine) else None


def _models(told: Any) -> list[Model]:
    """The models that act, of those that the account has; all we know of where it says
    nothing."""
    if not told or not isinstance(told, list | tuple):
        return [
            Model(model, name, price) for model, (name, price) in EXPRESSIVE.items()
        ]
    there = {getattr(model, "model_id", None): model for model in told}
    found = []
    for model, (name, price) in EXPRESSIVE.items():
        if model in there:
            rates = getattr(there[model], "model_rates", None)
            rate = getattr(rates, "character_cost_multiplier", None)
            own = getattr(there[model], "name", None)
            found.append(Model(model, own or name, counted(rate) or price))
    return found


def price_of(account: Account, model: str | None) -> float:
    """What a character costs with a model, by the account, else by what we know."""
    if model is None:
        return 1
    told = {one.id: one.price for one in account.models}
    return told.get(model, EXPRESSIVE[model][1])


@callback
def rate_of(hass: HomeAssistant, engine: str, voice: str | None) -> float:
    """How many times the price of its model a voice costs, as far as anybody has heard of
    it: some of the library have a rate of their own, which their owner set years ago
    (https://elevenlabs.io/docs/help-center/product/voices/voice-library/what-are-custom-rates-and-credit-multipliers)."""
    rate = _rate(_known(hass, engine, _speaks(hass, engine, voice)))
    # Its rate goes by the plan of whoever speaks as well, so its sentences may have cost more
    # than that: so many times as much, in steps of a hundredth.
    should, took = hass.data.get(TOOK, {}).get(_of_voice(hass, engine, voice), (1, 0))
    return rate * max(1, worth(100 * took / should) / 100)


async def async_rate(
    hass: HomeAssistant, engine: str, voice: str | None
) -> float | None:
    """The same for whoever is about to pay: a voice that Home Assistant hasn't heard of,
    such as one that is newer than its start, is asked for, which is free, and what comes of
    it is known from then on, also where somebody only looks at the price. None for one of
    which nobody tells anything."""
    await async_ask_voices(hass, engine)
    client, voice = client_of(hass, engine), _speaks(hass, engine, voice)
    told = _known(hass, engine, voice)
    if told is None and client and voice:
        told = await _ask(hass, lambda: partial(client.voices.get, voice))
        if getattr(told, "voice_id", None) == voice:
            add_voice(hass, engine, told)
    return None if told is None else _rate(told)


@callback
def _speaks(hass: HomeAssistant, engine: str, voice: str | None) -> str | None:
    """The identifier of the voice that is heard, see `heard`."""
    entry = _entry(hass, engine)
    return voice or (entry.options.get(CONF_VOICE) if entry else None)


@callback
def _known(hass: HomeAssistant, engine: str, voice: str | None) -> Any:
    """What ElevenLabs has told of a voice, None for one that nobody has heard of."""
    told = _told(hass, engine) if voice else ()
    return next((one for one in told if getattr(one, "voice_id", None) == voice), None)


def _rate(told: Any) -> float:
    """The rate in what ElevenLabs tells of a voice, 1 where it tells none. None of its pages
    names one below: it would cost less than it counts until the answer says so."""
    rate = getattr(getattr(told, "sharing", None), "rate", None)
    if rate is None:
        return 1
    number = counted(rate)
    return DEAR if number is None else max(1, number)


@callback
def known_price(hass: HomeAssistant, voice: Voice, model: str | None) -> float:
    """What a character costs with a voice and a model, as the account has told it last,
    without a look at it, which would hold up whoever only wants to see it."""
    return _model_price(hass, voice.engine, model) * rate_of(
        hass, voice.engine, voice.voice
    )


@callback
def _model_price(hass: HomeAssistant, engine: str, model: str | None) -> float:
    return price_of(Account(_prices(hass, engine) or []), model)


@callback
def _of_voice(
    hass: HomeAssistant, engine: str, voice: str | None
) -> tuple[str, str | None, Any]:
    """What the costs of a voice are kept by. Another price that is told begins anew."""
    spoken = _speaks(hass, engine, voice)
    prices = [(one.id, one.price) for one in _prices(hass, engine) or []]
    return engine, spoken, (_rate(_known(hass, engine, spoken)), *prices)


@callback
def note_cost(
    hass: HomeAssistant, voice: Voice, model: str | None, characters: int, cost: float
) -> None:
    """Remember what a sentence has cost by its answer. One that has cost another price than
    those before begins anew, as an owner may change the rate of a voice."""
    took = hass.data.setdefault(TOOK, {})
    one = _of_voice(hass, voice.engine, voice.voice)
    counts = worth(characters, _model_price(hass, voice.engine, model) * one[2][0])
    should, before = took.get(one, (0, 0))
    if should and abs(cost - counts * before / should) > 1:
        should = before = 0
    took[one] = should + counts, before + cost


async def async_glance(hass: HomeAssistant, voices: Iterable[Voice]) -> None:
    """Ask for the prices of some voices that nobody has told yet, which is free, for a page
    that is about to show them. It waits only for a moment: without an answer, the page says
    that a voice may cost more, and the tap asks again."""
    glanced, now = hass.data.setdefault(GLANCED, {}), hass.loop.time()
    asks: dict[tuple[str, str | None], Callable[[], Awaitable[Any]]] = {}
    for engine, voice in {(one.engine, one.voice) for one in voices}:
        if client_of(hass, engine) is None:
            continue
        if _prices(hass, engine) is None:
            asks[engine, ""] = partial(async_account, hass, engine)
        if not is_priced(hass, Voice(engine, "", voice)):
            asks[engine, voice] = partial(async_rate, hass, engine, voice)
    asks = {one: ask for one, ask in asks.items() if now >= glanced.get(one, now)}
    if asks:
        glanced |= dict.fromkeys(asks, now + _AGAIN)
        with suppress(TimeoutError):
            async with asyncio.timeout(_GLANCE):
                await asyncio.gather(*(ask() for ask in asks.values()))


@callback
def is_priced(hass: HomeAssistant, voice: Voice) -> bool:
    """Whether anybody has told what a voice costs, or its answers have. With an engine other
    than ElevenLabs, a character is one, whatever the voice."""
    entity = er.async_get(hass).async_get(voice.engine)
    if entity is None or entity.platform != ELEVENLABS:
        return True
    spoken = _speaks(hass, voice.engine, voice.voice)
    if _known(hass, voice.engine, spoken) is not None:
        return True
    return _of_voice(hass, voice.engine, spoken) in hass.data.get(TOOK, {})


@callback
def careful_price(hass: HomeAssistant, voice: Voice, model: str | None) -> float:
    """The same as `known_price` for whoever leaves room for it: a voice of which nobody has
    told anything needs that of a dear one, as it counts as one, see `async_purse`."""
    price = known_price(hass, voice, model)
    return price if is_priced(hass, voice) else price * DEAR


def cost_in(headers: Any) -> float | None:
    """What an answer says that it has cost, None for one that says nothing."""
    if not isinstance(headers, Mapping):
        return None
    told = {str(name).lower(): value for name, value in headers.items()}
    try:
        return counted(float(told[_COST]))
    except (KeyError, TypeError, ValueError):
        return None


def cost_of(err: BaseException) -> float | None:
    """What a sentence has cost that failed, where its provider says so: nothing where it takes
    no key or has no credits left, as it has said nothing then."""
    for cause in causes(err):
        cost = cost_in(getattr(cause, "headers", None))
        if isinstance(cause, NoSoundError):
            cost = cause.cost
        if cost is not None:
            return cost
    if isinstance(err, OutOfCreditsError) or (
        isinstance(err, HomeAssistantError) and err.translation_key == "voice_pack_key"
    ):
        return 0
    return None


def causes(err: BaseException) -> Iterator[BaseException]:
    """An error and what caused it, each once: an engine may raise an error from itself."""
    seen: list[BaseException] = []
    cause: BaseException | None = err
    while cause is not None and cause not in seen:
        seen.append(cause)
        yield cause
        cause = cause.__cause__


class NoSoundError(Exception):
    """An answer without a whole sound, with what its head says that it has cost."""

    def __init__(self, cost: float | None) -> None:
        super().__init__("The answer has no whole sound")
        self.cost = cost


async def async_perform(
    client: Any, voice: Voice, model: str, text: str, settings: Mapping[str, float]
) -> Said:
    """A sentence with settings of its own. The client that also gives the head of the
    answer tells what it has cost; without it, the one that Home Assistant uses will do."""
    how = {
        "text": text,
        "model_id": model,
        "language_code": re.split(r"[-_]", voice.language)[0].lower(),
        "voice_settings": dict(settings),
        "output_format": "mp3_44100_128",
    }
    speech = client.text_to_speech
    raw = getattr(speech, "with_raw_response", None)
    answer = _begun(getattr(raw, "convert", None), voice.voice, how, "__aenter__")
    if answer is not None:
        async with answer as heard:
            cost = cost_in(heard.headers)
            try:
                audio = b"".join([part async for part in heard.data])
            except Exception as err:
                raise err from NoSoundError(cost)
            return Said("mp3", audio, cost)
    parts = _begun(speech.convert, voice.voice, how, "__aiter__")
    if parts is None:
        raise OddClientError
    return Said("mp3", b"".join([part async for part in parts]))


def _begun(convert: Any, voice: str | None, how: dict[str, Any], has: str) -> Any:
    """What a method of the client gives before anything is sent, None for one that isn't
    there, wants something else or gives something else."""
    if not callable(convert):
        return None
    try:
        begun = convert(voice, **how)
    except TypeError:
        return None
    if hasattr(begun, has):
        return begun
    if inspect.iscoroutine(begun):
        begun.close()
    return None


def answer_of(err: BaseException) -> tuple[Any, dict[str, Any], set[Any]]:
    """The error of the client in an error, also in one of Home Assistant, None without one,
    with what ElevenLabs says in it, and its codes."""
    source = next((one for one in (err, *err.args) if hasattr(one, "body")), None)
    body = getattr(source, "body", None)
    detail = body.get("detail") if isinstance(body, dict) else None
    detail = detail if isinstance(detail, dict) else {}
    return source, detail, {detail.get("code"), detail.get("status")}


def refusal_of(err: BaseException) -> Refusal | None:
    """Whether ElevenLabs refuses the voice that it was asked for, whatever it shall say.
    None for whatever may pass, such as without an answer, with a key that it doesn't take or
    with a bill that is still open, and for an answer that nobody knows."""
    says = answer_of(err)[2]
    if _GONE & says:
        return Refusal.GONE
    return Refusal.DENIED if _DENIED & says else None


def explained(err: Exception) -> HomeAssistantError:
    """An error of ElevenLabs in its own words, also one that came through Home Assistant,
    and never with the head of its answer, which is nobody's business."""
    if isinstance(err, PausedError):
        return err
    source, detail, says = answer_of(err)
    if source is None:
        if isinstance(err, HomeAssistantError):
            return err
        return HomeAssistantError(str(err) or type(err).__name__)
    if _NO_CREDITS & says:
        return OutOfCreditsError()
    if refusal := refusal_of(err):
        _LOGGER.debug("ElevenLabs refuses a voice: %s", detail.get("message"))
        return VoiceRefusedError(refusal)
    if "invalid_api_key" in says:
        return HomeAssistantError(
            translation_domain=DOMAIN, translation_key="voice_pack_key"
        )
    message = detail.get("message")
    if isinstance(message, str):
        return HomeAssistantError(message)
    return HomeAssistantError(
        f"ElevenLabs answers with {getattr(source, 'status_code', None)}"
    )
