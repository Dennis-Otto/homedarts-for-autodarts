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
from .engines import async_may_cost, async_purse, async_refusal
from .house_rules import Rule, pieces
from .moods import Mood
from .own_sounds import check_sound
from .pack_files import Mark
from .sayings import NAME
from .voice_budget import Why, books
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


async def async_terms(
    hass: HomeAssistant, pack: str | None, language: str
) -> dict[str, Any] | None:
    """What a page has to know of the voice of its caller before somebody keeps a rule: the
    `room` that is left for it, in characters, None for a voice that costs nothing, `why` it
    isn't more, and how many each part has besides its words. None for a voice that says no
    rules."""
    mark = await _voice_of(hass, pack, language)
    if mark is None:
        return None
    asked = _asked(hass, mark, "a")
    assert asked is not None
    room, why = None, None
    if await async_may_cost(hass, asked.voice.engine):
        left, why = await _room(hass, asked)
        room = int(max(0, left))
    more = len(asked.tagged) - len(asked.words)
    return {"room": room, "why": why, "more": more}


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
    """What a voice hasn't said of the rules yet: how many characters `each` of them lacks, by
    their numbers, and how many all that are on lack `together`, as one part can be in
    several."""

    each: dict[int, int]
    together: int


async def async_lacks(
    hass: HomeAssistant, pack: str | None, rules: Collection[Rule]
) -> Lacks:
    """What the voice of a pack hasn't said of some rules yet. What it is about to say
    counts as said."""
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
    together: dict[str, int] = {}
    for rule, every in asked:
        lacks = {one.key: len(one.tagged) for one in every if one.key not in there}
        each[rule.number] = sum(lacks.values())
        together |= lacks if rule.on else {}
    return Lacks(each, sum(together.values()))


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
    tap: bool,
    now: Callable[[], Rule | None],
) -> bool:
    """Have the voice of a pack say what it lacks of a rule, and return whether it lacks
    nothing more. Without a `tap` it does so only where it costs nothing. `now` is the rule as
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
                if not await _says(hass, asked, tap):
                    return False
        return True


async def _says(hass: HomeAssistant, asked: Asked, tap: bool) -> bool:
    """Have an engine say a part, and return whether it is there now. Nobody else does that
    at the same time."""
    purse = await async_purse(hass, asked.voice, asked.mark.recipe.model)
    today, booked = _today(hass), 0.0
    if purse:
        if not tap:
            return False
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
