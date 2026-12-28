"""What a house rule sounds like: in the voice of whoever has said it themselves, or in that
of a pack that was recorded here, which says the words around the name once.

The words are those of somebody at the board, so what they may cost has its bounds
(docs/decisions/1156-house-rules-of-a-board.md):

- An engine that may cost says them only as somebody keeps the rule or taps on it, never as
  it comes true, within the limit of the month, not at all without one, and no more than so
  many characters a day: a page on the wall is no money machine. One question comes after
  the other, and each counts before the engine hears of it. So a hundred at the same moment
  get no more than one of them, and what a rule doesn't say any more once it is the turn of
  its part is said for nobody.
- The parts around the name are recorded, so no name of a player makes them cost again. They
  lie with the takes, see voice_takes.py, and stay as long as a rule says them.
- Where a part is missing, the browser says the rule, or on the speakers an engine that costs
  nothing.
- No page ever says what it wants to hear: it asks for a rule of the board by its number, or
  for one that the board has just told.
"""

from __future__ import annotations

import asyncio
import logging
import math
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any
from urllib.parse import quote
from uuid import uuid4

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .calls import speaks
from .const import DOMAIN
from .elevenlabs import async_glance, careful_price, known_price
from .engines import async_may_cost, async_purse, async_refusal
from .house_rules import Rule, pieces
from .moods import Mood
from .own_sounds import check_sound
from .pack_files import Mark
from .sayings import NAME
from .voice_budget import Why, books, worth
from .voice_takes import Asked, Line, takes
from .voices import async_mark

# How many characters of rules engines that may cost say in a day, in all voices together:
# more than thirty rules of the usual length.
A_DAY = 3000
# What the sentences of the rules begin with among the takes.
OF_A_RULE = "rule "


@dataclass
class _Today:
    """How many of them were said on the last day on which there were any, the lock of whoever
    has a part of a rule said, and which parts are about to be."""

    day: date = date.min
    said: float = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    coming: Counter[str] = field(default_factory=Counter)

    @property
    def room(self) -> float:
        day = dt_util.now().date()
        if day != self.day:
            self.day, self.said = day, 0
        return A_DAY - self.said


_TODAY: HassKey[_Today] = HassKey(f"{DOMAIN}_rules_today")
_LOGGER = logging.getLogger(__name__)


@callback
def _today(hass: HomeAssistant) -> _Today:
    return hass.data.setdefault(_TODAY, _Today())


def _sentence(of: str) -> str:
    """What the takes know a sound of a rule by."""
    return f"{OF_A_RULE}{of}"


def sentences_of(rule: Rule) -> list[str]:
    """The sounds of a rule, by what the takes know them by."""
    return [_sentence(of) for of in (*rule.parts, *filter(None, [rule.own]))]


@callback
def _asked(hass: HomeAssistant, mark: Mark, part: str) -> Asked | None:
    """What the engine of a pack is asked for with a part of a rule."""
    asked = takes(hass).asked(mark, Line(part, Mood.HAPPY))
    return asked and replace(asked, of=(_sentence(part),))


async def _voice_of(
    hass: HomeAssistant, pack: str | None, language: str
) -> Mark | None:
    """The recording of a pack that can say something in a language, None for any other."""
    mark = await async_mark(hass, pack) if pack else None
    if mark is None or _asked(hass, mark, "a") is None:
        return None
    assert mark.voice is not None
    return mark if speaks(mark.voice.language) == language else None


@dataclass
class Yes:
    """What somebody has said yes to with a tap, by what their page has shown: how much a
    character costs, None for what is known of that until now, and how much all of it does.
    And how much of it is `paid` already."""

    each: float | None = None
    most: float = math.inf
    paid: float = 0


async def async_ask_price(hass: HomeAssistant, pack: str | None) -> None:
    """Ask the account what a character costs right now in the voice of a pack, which is free,
    before somebody pays by a number that their page has shown."""
    if asked := await _anything(hass, pack):
        purse = await async_purse(hass, asked.voice, asked.mark.recipe.model)
        if purse:
            await purse.async_terms()


async def async_terms(
    hass: HomeAssistant, pack: str | None, language: str
) -> dict[str, Any] | None:
    """What a page has to know of the voice of its caller before somebody keeps a rule: the
    `room` that is left for it, in characters, None for a voice that costs nothing, `why` it
    isn't more, how many each part has besides its words, and how much `each` costs. None for
    a voice that says no rules."""
    mark = await _voice_of(hass, pack, language)
    if mark is None:
        return None
    asked = _asked(hass, mark, "a")
    assert asked is not None
    room, why = await _left(hass, asked)
    more = len(asked.tagged) - len(asked.words)
    return {"room": room, "why": why, "more": more, "each": _price(hass, asked)}


async def _anything(hass: HomeAssistant, pack: str | None) -> Asked | None:
    """What the engine of a pack is asked for with a letter, None for one that isn't recorded
    here. What a character costs and how many are left is the same in every language."""
    mark = await async_mark(hass, pack) if pack else None
    return _asked(hass, mark, "a") if mark else None


@callback
def _price(hass: HomeAssistant, asked: Asked) -> float:
    return known_price(hass, asked.voice, asked.mark.recipe.model)


async def _left(hass: HomeAssistant, asked: Asked) -> tuple[int | None, str | None]:
    """The room for the rules in a voice, as a page counts it: None where it costs nothing.
    And what keeps it from more."""
    if not await async_may_cost(hass, asked.voice.engine):
        return None, None
    await async_glance(hass, [asked.voice])
    left, why = await _room(hass, asked)
    # A voice of which nobody tells the price counts as a dear one until its first answer.
    careful = careful_price(hass, asked.voice, asked.mark.recipe.model)
    return int(max(0, left) * _price(hass, asked) / careful), why


async def _room(hass: HomeAssistant, asked: Asked) -> tuple[float, str]:
    """How many characters somebody may still have said of the rules in a voice, and what
    keeps it from more: its provider, that nobody has set a limit, or that of the month or
    of the day."""
    if await async_refusal(hass, asked.voice, asked.mark.recipe):
        return 0, "refused"
    allowed = await books(hass).async_of(asked.voice.engine)
    if allowed.limit is None:
        return 0, "no_limit"
    return min((allowed.room(Why.RULE), "month"), (_today(hass).room, "day"))


@dataclass(frozen=True)
class Lacks:
    """What a voice hasn't said of the rules yet: what `each` of them costs, by their numbers,
    in characters, and what one tap has it say: those that are on, as many as there is `room`
    for, by their numbers, and what they cost `together`, as one part can be in several. The
    room is None where the voice costs nothing, and `why` tells what keeps it from more."""

    each: dict[int, int]
    fits: list[int]
    together: int
    room: int | None
    why: str | None


async def async_lacks(
    hass: HomeAssistant, pack: str | None, rules: Collection[Rule]
) -> Lacks:
    """What the voice of a pack hasn't said of some rules yet. What it is about to say
    counts as said."""
    anything = await _anything(hass, pack)
    room, why = await _left(hass, anything) if anything else (None, None)
    languages = {rule.language for rule in rules}
    marks = {one: await _voice_of(hass, pack, one) for one in languages}
    coming = _today(hass).coming
    asked = [
        (rule, [one for one in every if not coming[one.of[0]]])
        for rule in rules
        if (mark := marks[rule.language])
        and (every := _of_words(hass, mark, rule.for_a_voice))
    ]
    there = await takes(hass).async_there(one for _, every in asked for one in every)
    each: dict[int, int] = {}
    fits: list[int] = []
    together: dict[str, int] = {}
    for rule, every in asked:
        lacks = {
            one.key: worth(len(one.tagged), _price(hass, one))
            for one in every
            if one.key not in there
        }
        each[rule.number] = sum(lacks.values())
        all_of_them = together | lacks
        if not (rule.on and lacks):
            continue
        if room is None or sum(all_of_them.values()) <= room:
            fits.append(rule.number)
            together = all_of_them
    return Lacks(each, fits, sum(together.values()), room, why)


def _of_words(hass: HomeAssistant, mark: Mark, words: Iterable[str]) -> list[Asked]:
    """What the engine of a pack is asked for with the parts of some words."""
    parts = dict.fromkeys(piece for one in words for piece in pieces(one) if piece)
    return [asked for part in parts if (asked := _asked(hass, mark, part))]


@contextmanager
def _coming(hass: HomeAssistant, rule: Rule) -> Iterator[None]:
    """While a voice is about to say a rule, no page offers that a second time."""
    parts = Counter(sentences_of(rule))
    _today(hass).coming += parts
    try:
        yield
    finally:
        _today(hass).coming -= parts


async def async_record(
    hass: HomeAssistant,
    pack: str | None,
    rule: Rule,
    words: Iterable[str],
    yes: Yes | None,
    now: Callable[[], Rule | None],
) -> bool:
    """Have the voice of a pack say what it lacks of a rule, and return whether it lacks
    nothing more. Without a `yes` it does so only where it costs nothing. `now` is the rule as
    the board has it once it is the turn of a part. Whatever goes wrong, another voice says
    the rule."""
    with _coming(hass, rule):
        mark = await _voice_of(hass, pack, rule.language)
        if mark is None:
            return False
        for asked in _of_words(hass, mark, words):
            async with _today(hass).lock:
                # Whoever has asked for the same just before has paid for it.
                if await takes(hass).async_there([asked]):
                    continue
                wanted = now()
                if not (wanted and set(asked.of) <= set(sentences_of(wanted))):
                    return False
                if not await _says(hass, asked, yes):
                    return False
        return True


async def _says(hass: HomeAssistant, asked: Asked, yes: Yes | None) -> bool:
    """Have an engine say a part, and return whether it is there now. Nobody else does that
    at the same time."""
    purse = await async_purse(hass, asked.voice, asked.mark.recipe.model)
    today, booked = _today(hass), 0.0
    if purse:
        if yes is None:
            return False
        purse.seen = _price(hass, asked) if yes.each is None else yes.each
        purse.most = yes.most - yes.paid
        booked = len(asked.tagged) * (await purse.async_terms()).price
        if booked > (await _room(hass, asked))[0]:
            return False
        today.said += booked
    try:
        there = await takes(hass).async_say_ahead(asked, purse, Why.RULE)
    except HomeAssistantError as err:
        _LOGGER.debug("A part of a house rule is missing: %s", err)
        there = False
    if purse:
        # What it has cost. Whoever doesn't get as far as this has paid for all of it.
        today.said = max(0, today.said + purse.said - booked)
        assert yes is not None
        yes.paid += purse.cost
    return there


async def async_sounds(
    hass: HomeAssistant, pack: str | None, rule: Rule, words: str
) -> list[str | None] | None:
    """The addresses of the sounds that say a rule in these words, one after the other, with
    None where the name of the player goes; None where one of them is missing."""
    store = takes(hass)
    if own := rule.sound(words):
        there = await store.async_of({_sentence(own)})
        if place := there.get(_sentence(own)):
            # Whoever says a rule for everybody can't know the name.
            return [*([None] if NAME in words else []), _address(place)]
    mark = await _voice_of(hass, pack, rule.language)
    said = pieces(words)
    if mark is None or not said:
        return None
    asked = {part: one for part in said if part and (one := _asked(hass, mark, part))}
    there = await store.async_there(asked.values())
    if any(one.key not in there for one in asked.values()):
        return None
    return [part and _address(there[asked[part].key]) for part in said]


def _address(place: str) -> str:
    return quote(f"/media/{place}")


async def async_own(hass: HomeAssistant, audio: bytes) -> str:
    """Keep what somebody has said themselves for a rule, and return what the rule knows it
    by. Refused where it is no short WAV file, or where the folder takes none."""
    check_sound(audio)
    own = uuid4().hex
    if not await takes(hass).async_put(_sentence(own), f"{own}.wav", audio):
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="own_sound_refused"
        )
    return own
