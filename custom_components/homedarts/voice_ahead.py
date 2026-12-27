"""Whole sentences with the names of those who play often, recorded before anybody needs them.

The best joint is none: "Alex, you require 40" from one breath sounds better than any name
beside any call. Within a visit nobody can wait for an engine, but the sentences are few: a
match says the same ones again and again. So whoever wants to has them recorded ahead, for the
players that they choose, while nobody plays. The scoreboard takes the whole sentence where it
is there, and the parts of the pack where it isn't.

It costs more than everything else about a name, so nothing of it comes without a yes to a
price: for so many sentences, for these players, in this voice. A new player, a new name or a
new spelling of an old one, another voice and a higher price each need another yes. The
sentences lie with the other takes of whole sentences, see voice_takes.py, and each knows which
one it is. So one that a later version words otherwise, or says in another mood, goes on
speaking as it was recorded, and nobody pays for it a second time. One that fails is tried
again later, by itself, and never counts more with all the others than somebody has seen
(docs/decisions/1149-the-sentences-of-the-regulars-are-recorded-ahead.md).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import quote

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .engines import gives_up
from .moments import parse_moment
from .moods import Mood
from .pack_calls import lead, ordinals
from .pack_files import Mark, read_mark
from .profiles import Profile
from .spelling import plain
from .takes import DRAWN, LEG
from .voice_budget import DearerError, PausedError, Purse, Terms, counted
from .voice_names import spoken_as
from .voice_takes import Asked, Line, takes
from .voices import async_home

AHEAD: HassKey[Ahead] = HassKey(f"{DOMAIN}_voice_ahead")
STORAGE_KEY = f"{DOMAIN}.voice_ahead"
# Between the key of a sentence and the name that it is said with, as in yr_40@alex.
TO = "@"
# Who plays often: so many legs, and one of them within this time.
LEGS, LATELY = 10, timedelta(days=90)
# How long a sentence rests that has failed once, and twice. After that, somebody has to tap,
# or where it costs nothing, it goes on resting as long each time.
_RESTS = (timedelta(hours=1), timedelta(hours=12))
# After so many failures in a row it isn't about the sentences: all of them wait.
_IN_A_ROW = 3


class Much(StrEnum):
    """How many sentences are recorded ahead."""

    OFTEN = "often"
    MOST = "most"
    NEARLY_ALL = "nearly_all"


# The sentences by their worth, counted in 36 evenings of four players with 12 matches of 501
# each: the first 13 are half of all calls with a name, the first 50 three of four, and all of
# them 98 of 100. What a player has left at the start of a visit is one of so many numbers
# above 60 that none of them comes often.
_LEFT_OFTEN = (40, 2, 16, 20, 32, 8, 4, 10)
_LEFT_MOST = (
    *(5, 56, 3, 130, 76, 60, 115, 68, 139, 54, 72, 160, 146, 64, 157, 39, 100, 150),
    *(24, 128, 136, 135, 155, 84, 118, 138, 119, 126, 156, 36, 170, 25, 154, 14, 123),
)
# What nobody has left before a visit but once in a blue moon, and what nobody can check out.
_LEFT_RARELY = frozenset(
    {
        *(7, 13, 15, 17, 21, 22, 23, 26, 27, 28, 29, 33, 34, 37, 42, 45, 46, 50, 57),
        *(77, 80, 81, 159, 162, 163, 165, 166, 168, 169),
    }
)


def _keys(lefts: Iterable[int]) -> tuple[str, ...]:
    return tuple(f"yr_{left}" for left in lefts)


_OFTEN = ("first", "leg_1", "leg_2", "leg_3", "leads_1_0", *_keys(_LEFT_OFTEN))
_MOST = (*_OFTEN, "leads_2_0", "leads_2_1", *_keys(_LEFT_MOST))
_KNOWN = {*_LEFT_OFTEN, *_LEFT_MOST, *_LEFT_RARELY}
SENTENCES: dict[Much, tuple[str, ...]] = {
    Much.OFTEN: _OFTEN,
    Much.MOST: _MOST,
    Much.NEARLY_ALL: (
        *_MOST,
        *("leg_4", "leg_5", "leads_3_0", "leads_3_1", "leads_3_2"),
        *_keys(left for left in range(2, 171) if left not in _KNOWN),
    ),
}


def line_ahead(sentence: str, say: Mapping[str, str], language: str, name: str) -> Line:
    """The finished words of a sentence, made of those that the parts of a pack say: `say`
    are the messages of the integration, and `name` is what a voice says for the player."""
    kind, *numbers = sentence.split("_")
    if kind == "first":
        words = f"{name} {say['voice_pack_first']} {say['voice_pack_game_on']}"
        return Line(words, Mood.HAPPY)
    if kind == "leg":
        ordinal = ordinals(say)[int(numbers[0]) - 1]
        words = _to(say["voice_pack_leg_number"].format(number=ordinal), name)
        acted = _to(DRAWN[language][LEG].format(number=ordinal), name)
        return Line(words, Mood.EXCITED, acted=acted)
    if kind == "leads":
        return Line(f"{name} {lead(say, *map(int, numbers))}", Mood.CALM)
    requires = say["voice_pack_require_score"].format(remaining=numbers[0])
    return Line(f"{name}, {requires[0].lower()}{requires[1:]}.", Mood.CALM)


def _to(words: str, name: str) -> str:
    """Words with a name at their end, before the marks: "the first leg, Alex!"."""
    said = words.rstrip("!\u00a0")
    return f"{said}, {name}{words[len(said) :]}"


@dataclass(frozen=True)
class Yes:
    """What somebody has said yes to: how many sentences, the names of the players as they
    were written then, each with how it was spelled for the voices, and the voice, its model
    and its feeling. `todo` are the sentences that they saw a price for and that are still to
    be said, by their keys: nothing else is ever paid for, whatever a later version adds or
    words otherwise, and whatever file is gone. `price` is what a character cost then, 0 for a
    voice that cost nothing and None where nobody told it, `left` how much of the price that
    they saw is still to be spent, None where there was none, and `dearer` whether a character
    costs more by now. `failed` is how often each of the `todo` has failed, and when last."""

    much: Much
    players: Mapping[str, str]
    voice: Mapping[str, Any]
    todo: tuple[str, ...] = ()
    price: float | None = None
    left: float | None = None
    failed: Mapping[str, tuple[int, float]] = field(default_factory=dict)
    # No other yes: it is what has become of its price.
    dearer: bool = field(default=False, compare=False)

    def times(self, key: str) -> int:
        """How often one of the `todo` has failed."""
        return self.failed.get(key, (0, 0.0))[0]

    def due(self, key: str, asked: Asked) -> float | None:
        """When one of the `todo` may be asked for, None for one that waits for a tap: it has
        failed too often, or what somebody has said yes to is spent, as a failure counts too.
        A voice that costs nothing may be away for days, and nobody has to tap for it."""
        times, at = self.failed.get(key, (0, 0.0))
        spent = self.left is not None and _cost(asked, self.price or 0) > self.left
        if spent or (times > len(_RESTS) and self.price != 0):
            return None
        rest = _RESTS[min(times, len(_RESTS)) - 1]
        return at + rest.total_seconds() if times else 0

    def spent(self, characters: float) -> Yes:
        """The same after its engine was asked for something, whatever came of it."""
        if self.left is None:
            return self
        return replace(self, left=max(0, round(self.left - characters, 6)))

    def without(self, key: str) -> Yes:
        """The same once one of the `todo` is there: so it costs what it did."""
        todo = tuple(one for one in self.todo if one != key)
        failed = {one: times for one, times in self.failed.items() if one != key}
        return replace(self, todo=todo, failed=failed, dearer=False)

    def after_failure(self, key: str) -> Yes:
        """The same once one of the `todo` has failed."""
        return replace(self, failed={**self.failed, key: (self.times(key) + 1, _now())})


@dataclass(frozen=True)
class _Found:
    """The sentences for some players: which one each is, where those are that are there, and
    what the engine gets for those that no recording knows, each by its key."""

    ids: Mapping[str, str]
    there: Mapping[str, str]
    asked: Mapping[str, Asked]

    @property
    def lacks(self) -> dict[str, Asked]:
        return {key: one for key, one in self.asked.items() if key not in self.there}


def _is_own(mark: Mark, key: str) -> bool:
    """Whether somebody has said a part of a sentence themselves, the name or the call: they
    want to hear that."""
    return not mark.mine.keys().isdisjoint(_parts(*key.split(TO, 1)))


def _parts(sentence: str, name: str) -> tuple[str, ...]:
    """The sounds of a pack that a sentence takes the place of."""
    kind, _, number = sentence.partition("_")
    if kind == "first":
        return name, "first_to_throw", "gameon"
    return name, f"gameshot_l{number}_n" if kind == "leg" else sentence


def _is_about_all(failure: HomeAssistantError) -> bool:
    """Whether a failure is about every sentence of an engine and not about this one: it is
    off, has no room or no credits left, or refuses the voice or the key."""
    return isinstance(failure, PausedError | ServiceValidationError) or gives_up(
        failure
    )


def _voice_of(mark: Mark) -> dict[str, Any]:
    """What a yes and a recording know a voice by, field by field: whatever a later version
    keeps besides makes no other voice of it."""
    voice, recipe = mark.voice, mark.recipe
    assert voice is not None
    return {
        "engine": voice.engine,
        "language": voice.language,
        "voice": voice.voice,
        "model": recipe.model,
        "feeling": recipe.feeling and recipe.feeling.value,
    }


def _key(name: str) -> str:
    return name.strip().lower()


def plays_often(profile: Profile) -> bool:
    """Whether a player comes again and again, and has been here lately."""
    last = parse_moment(profile.last_played)
    lately = last is not None and dt_util.utcnow() - last < LATELY
    return lately and profile.legs_played >= LEGS


@callback
def ahead(hass: HomeAssistant) -> Ahead:
    """The sentences of this home that are recorded ahead."""
    return hass.data.setdefault(AHEAD, Ahead(hass))


class Ahead:
    """What somebody has said yes to for each pack, and the sentences that this means."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, STORAGE_KEY, private=True, atomic_writes=True
        )
        self._said: dict[str, Yes] | None = None
        # The sentence that an engine is saying right now, with its pack.
        self._saying: tuple[str, str] | None = None

    async def _known(self) -> dict[str, Yes]:
        if self._said is None:
            kept = await self._store.async_load() or {}
            # Somebody else may have read it meanwhile, and changed it already.
            if self._said is None:
                self._said = {
                    pack: yes for pack, one in kept.items() if (yes := _read(one))
                }
        return self._said

    async def _save(self, said: dict[str, Yes]) -> None:
        self._said = said
        await self._store.async_save({pack: asdict(yes) for pack, yes in said.items()})

    async def async_of(self, pack: str, mark: Mark) -> Yes | None:
        """What somebody has said yes to for a pack, None for one of another voice: its
        price was another."""
        yes = (await self._known()).get(pack)
        return yes if yes and yes.voice == _voice_of(mark) else None

    async def async_agree(
        self,
        pack: str,
        mark: Mark,
        much: Much | None,
        players: Iterable[str],
        *,
        offered: Collection[str],
        terms: Terms | None,
        shown: int,
        ended: bool,
    ) -> None:
        """Somebody says yes to so many sentences for these players, or to none. Of those who
        aren't `offered`, by the keys of their names, a page that is still open may know, and
        nobody pays for them. Refused where it costs more by now than what was `shown`;
        `terms` are None for a voice that costs nothing. One that has `ended` says only what
        is there."""
        chosen = {_key(name): name.strip() for name in players if _key(name) in offered}
        spelled = self._spelled(chosen.values())
        before = await self.async_of(pack, mark)
        yes = None
        if much:
            found = await self._look(mark, much, spelled)
            lacks = {} if ended else _lacks(mark, found)
            now = sum(_costs(lacks, SENTENCES[much], key, terms) for key in chosen)
            if terms and now > shown:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="voice_ahead_dearer",
                    translation_placeholders={"now": str(now), "shown": str(shown)},
                )
            # Whoever isn't shown now, as their board is away or they have said their name
            # themselves, keeps what is there.
            hidden = {
                name: spelling
                for name, spelling in (before.players if before else {}).items()
                if _key(name) not in chosen
                and (_key(name) not in offered or _key(name) in mark.mine)
            }
            # Nobody has said yes to a price for a voice that costs nothing yet.
            price: float | None = 0
            left = None
            if terms:
                known = terms.least is None
                price, left = (terms.price, now) if known else (None, None)
            everybody = {**hidden, **spelled}
            yes = Yes(much, everybody, _voice_of(mark), tuple(lacks), price, left)
        said = {**await self._known()}
        said.pop(pack, None)
        if yes and yes.players:
            said[pack] = yes
        await self._save(said)

    async def async_forget(self, known: Collection[str]) -> None:
        """Forget the players who aren't `known` any more, by the keys of their names: who
        has another name now needs another yes."""
        before = await self._known()
        said = {
            pack: replace(
                yes,
                players=left,
                todo=tuple(one for one in yes.todo if one.split(TO, 1)[1] in known),
                failed={
                    one: failed
                    for one, failed in yes.failed.items()
                    if one.split(TO, 1)[1] in known
                },
            )
            for pack, yes in before.items()
            if (left := {k: v for k, v in yes.players.items() if _key(k) in known})
        }
        if said != before:
            await self._save(said)

    async def async_move(self, pack: str, to: str | None) -> None:
        """A yes goes with the folder of its pack: into the name of a deleted one, and back
        with it. With None, the pack is gone for good, and the yes as well: whoever records
        another one by that name has said yes to nothing yet."""
        said = dict(await self._known())
        if yes := said.pop(pack, None):
            await self._save({**said, to: yes} if to else said)

    async def async_remove(self) -> None:
        """The last board is gone, and every yes with it."""
        self._said = {}
        await self._store.async_remove()

    def _spelled(self, names: Iterable[str]) -> dict[str, str]:
        """How each of these names is spelled for the voices today."""
        spoken = spoken_as(self._hass)
        return {name: spoken.get(_key(name), name) for name in names}

    async def _look(self, mark: Mark, much: Much, players: Mapping[str, str]) -> _Found:
        """The sentences for some players, each with its spelling: the most frequent one
        first, for everybody. All that was ever recorded for them speaks, also where they have
        chosen fewer since, and what is missing is told of as `much` as somebody wants."""
        voice = json.dumps(_voice_of(mark), sort_keys=True)
        ids = {
            f"{sentence}{TO}{_key(name)}": json.dumps(
                [sentence, _key(name), spelling, voice], ensure_ascii=False
            )
            for sentence in SENTENCES[Much.NEARLY_ALL]
            for name, spelling in players.items()
        }
        known = await takes(self._hass).async_of({*ids.values()})
        asked = await self._asked(
            mark,
            SENTENCES[much],
            players,
            {key: one for key, one in ids.items() if one not in known},
        )
        # What an evening has said already, and what a power failure or a backup has taken the
        # sentence of, is found by its words.
        by_words = await takes(self._hass).async_there(asked.values())
        there = {key: known[one] for key, one in ids.items() if one in known}
        there |= {
            key: by_words[one.key] for key, one in asked.items() if one.key in by_words
        }
        return _Found(ids, {key: there[key] for key in ids if key in there}, asked)

    async def _asked(
        self,
        mark: Mark,
        sentences: Iterable[str],
        players: Mapping[str, str],
        ids: Mapping[str, str],
    ) -> dict[str, Asked]:
        """What the engine of a pack is asked for, by the keys of the sentences in `ids`."""
        assert mark.voice is not None
        language = speaks(mark.voice.language)
        say = await phrases(self._hass, language)
        found = {}
        for sentence in sentences:
            for name, spelling in players.items():
                key, words = f"{sentence}{TO}{_key(name)}", plain(spelling)
                if key not in ids or not words:
                    continue
                line = line_ahead(sentence, say, language, words)
                line = replace(line, names=(_key(name),))
                if asked := takes(self._hass).asked(mark, line):
                    found[key] = replace(asked, of=(ids[key],))
        return found

    async def _wanted(self, pack: str, mark: Mark) -> tuple[Yes, _Found] | None:
        """What a pack has a yes to, and what of it is there."""
        yes = await self.async_of(pack, mark)
        if yes is None:
            return None
        # A name that is spelled otherwise since then is wrong in all of its sentences, and as
        # many new ones are another price.
        today = self._spelled(yes.players)
        players = {
            name: spelling
            for name, spelling in yes.players.items()
            if today[name] == spelling
        }
        return yes, await self._look(mark, yes.much, players)

    async def async_sounds(self, pack: str, mark: Mark) -> dict[str, list[str]]:
        """The addresses of the sentences that are there, for the scoreboards."""
        wanted = await self._wanted(pack, mark)
        there = wanted[1].there if wanted else {}
        return {
            key: [quote(f"/media/{address}")]
            for key, address in there.items()
            if not _is_own(mark, key)
        }

    async def async_state(self, pack: str, mark: Mark) -> dict[str, Any] | None:
        """How many sentences of a pack are there, how many it gets, whether they wait for
        another yes as they cost more by now, and how many wait for one as they failed; None
        where nobody has any."""
        if (wanted := await self._wanted(pack, mark)) is None:
            return None
        yes, (done, lacks) = wanted[0], _still(mark, *wanted)
        total = done + len(lacks)
        if not total:
            return None
        return {
            "done": done,
            "total": total,
            "dearer": bool(lacks) and yes.dearer,
            "failed": sum(
                yes.due(key, one) is None
                for key, one in lacks.items()
                if (pack, key) != self._saying
            ),
        }

    async def async_due(self, pack: str, mark: Mark) -> float | None:
        """When the next sentence of a pack may be asked for, None where none is to come."""
        if (wanted := await self._wanted(pack, mark)) is None:
            return None
        lacks = _still(mark, *wanted)[1].items()
        due = [wanted[0].due(key, one) for key, one in lacks]
        return min((at for at in due if at is not None), default=None)

    async def async_speaks(self, mark: Mark, profiles: Iterable[Profile]) -> bool:
        """Whether a sentence for one of these players is there, whoever wants it."""
        names = self._spelled(one.name for one in profiles)
        found = await self._look(mark, Much.NEARLY_ALL, names)
        return any(not _is_own(mark, key) for key in found.there)

    async def async_say(
        self,
        pack: str,
        mark: Mark,
        purse: Purse | None,
        go_on: Callable[[], bool],
        step: Callable[[int, int], None],
    ) -> None:
        """Say what somebody has said yes to and what a pack still lacks, as long as `go_on`
        says so, and tell each `step`. Without its yes, it gets nothing more: somebody has
        deleted it meanwhile. One `purse` pays for all of it, None where nobody has to. A
        sentence that fails rests alone, and holds up no other one: what is wrong with all of
        them is raised."""
        if (wanted := await self._wanted(pack, mark)) is None:
            return
        yes, found = wanted
        done, lacks = _still(mark, yes, found)
        # Once it was recorded, nobody pays for it again, whatever becomes of its file.
        todo = tuple(one for one in yes.todo if one not in found.there)
        yes = await self._keep(pack, yes, replace(yes, todo=todo))
        if purse and yes.price is not None:
            purse.each = yes.price
        total, in_a_row = done + len(lacks), 0
        for key in sorted(lacks, key=yes.times):
            if not go_on() or (await self._known()).get(pack) != yes:
                return
            due = yes.due(key, lacks[key])
            if due is None or due > _now():
                continue
            said, is_there, failure = purse.said if purse else 0, False, None
            # It counts before the engine hears a word, as it does for the month: whatever ends
            # Home Assistant in the middle of it costs a sentence, and nobody more than they saw.
            before, self._saying = yes, (pack, key)
            yes = await self._keep(
                pack, yes, yes.spent(_cost(lacks[key], yes.price or 0))
            )
            try:
                is_there = await takes(self._hass).async_say_ahead(lacks[key], purse)
            except DearerError as err:
                # They are asked again, unless only nobody tells the price right now.
                dearer = replace(before, dearer=before.dearer or err.told)
                await self._keep(pack, yes, dearer)
                return
            except HomeAssistantError as err:
                failure = err
            finally:
                self._saying = None
            now = before.spent(purse.said - said) if purse else before
            alone = failure is not None and not _is_about_all(failure)
            if is_there:
                now = now.without(key)
            elif alone:
                now = now.after_failure(key)
            yes = await self._keep(pack, yes, now)
            in_a_row = in_a_row + 1 if alone else 0
            if failure and (not alone or in_a_row == _IN_A_ROW):
                raise failure
            if is_there:
                done += 1
                step(done, total)
            elif not failure:
                return

    async def _keep(self, pack: str, yes: Yes, now: Yes) -> Yes:
        """Keep what has become of a yes. Another one that somebody has said meanwhile knows
        itself what it lacks."""
        known = await self._known()
        if known.get(pack) != yes:
            return yes
        if now != yes or now.dearer != yes.dearer:
            await self._save({**known, pack: now})
        return now

    async def async_paid(self, voices: Path) -> tuple[dict[str, str], list[Asked]]:
        """Which sentences somebody has said yes to, each with the key of the name in it, and
        what those are asked for by that no recording knows. Their takes stay, whether anybody
        hears them or not: also those of a deleted pack that can come back, those that give way
        to somebody's own voice until they remove that, and those with a spelling that somebody
        has changed, until they say yes to another one."""
        home = await async_home(self._hass)
        said = await self._known()
        marks = await self._hass.async_add_executor_job(
            lambda: {pack: read_mark(voices / pack, home) for pack in said}
        )
        paid: dict[str, str] = {}
        asked: list[Asked] = []
        for pack, mark in marks.items():
            if mark is None or not mark.says_sentences:
                continue
            if yes := await self.async_of(pack, mark):
                found = await self._look(mark, yes.much, yes.players)
                paid |= {one: key.split(TO, 1)[1] for key, one in found.ids.items()}
                asked += found.asked.values()
        return paid, asked

    async def async_offer(
        self,
        pack: str,
        mark: Mark,
        profiles: Collection[Profile],
        terms: Terms | None,
        *,
        ended: bool,
    ) -> dict[str, Any]:
        """What somebody can choose for a pack: the players, those who play often as a
        suggestion, and what the sentences of each cost that aren't there yet, by the `terms`
        of now; None for a voice that costs nothing. Of one that has `ended`, only what is
        there, and for whom."""
        yes = await self.async_of(pack, mark)
        chosen = {_key(name): name for name in yes.players} if yes else {}
        # Whoever was chosen stays as they were written then: that is paid for.
        people = {
            _key(one.name): chosen.get(_key(one.name), one.name) for one in profiles
        }
        often = {_key(one.name) for one in profiles if plays_often(one)}
        found = await self._look(mark, Much.NEARLY_ALL, self._spelled(people.values()))
        # Of one without anything to say, or who has said their name themselves, there is no
        # sentence.
        speaks_of = {
            key.split(TO, 1)[1]
            for key in (*(() if ended else found.asked), *found.there)
            if not _is_own(mark, key)
        }
        lacks = {} if ended else _lacks(mark, found)
        return {
            "ended": ended,
            "much": yes.much if yes else None,
            "dearer": bool(yes and yes.dearer),
            "sentences": {
                much: sum(
                    mark.mine.keys().isdisjoint(_parts(one, ""))
                    for one in SENTENCES[much]
                )
                for much in Much
            },
            "players": [
                {
                    "name": name,
                    "chosen": key in (chosen if yes else often),
                    "characters": {
                        much: _costs(lacks, SENTENCES[much], key, terms)
                        for much in Much
                    },
                }
                for key, name in people.items()
                if key in speaks_of
            ],
            # Those are told of, so that nobody looks for them.
            "own": sorted(name for key, name in people.items() if key in mark.mine),
        }


def _still(mark: Mark, yes: Yes, found: _Found) -> tuple[int, dict[str, Asked]]:
    """How many sentences of a yes are there, and those that are still to be said, without
    those of which somebody has said a part themselves."""
    there = sum(not _is_own(mark, key) for key in found.there)
    todo = {*yes.todo}
    return there, {key: one for key, one in _lacks(mark, found).items() if key in todo}


def _lacks(mark: Mark, found: _Found) -> dict[str, Asked]:
    """What isn't there of some sentences, without those of which somebody has said a part
    themselves."""
    return {key: one for key, one in found.lacks.items() if not _is_own(mark, key)}


def _cost(asked: Asked, each: float) -> int:
    """What a sentence counts at most where a character costs `each`: its provider may count
    in whole ones."""
    return math.ceil(round(len(asked.tagged) * each, 6))


def _costs(
    lacks: Mapping[str, Asked],
    sentences: Iterable[str],
    player: str,
    terms: Terms | None,
) -> int:
    """How many characters the sentences of a player count that aren't there yet, as
    somebody sees it before they say yes."""
    keys = (f"{one}{TO}{player}" for one in sentences)
    each = terms.shown if terms else 1
    return sum(_cost(lacks[key], each) for key in keys if key in lacks)


def _now() -> float:
    return dt_util.utcnow().timestamp()


def _read(kept: Any) -> Yes | None:
    """A yes of the storage, None for one that can't be."""
    kept = kept if isinstance(kept, Mapping) else {}
    much, players, voice = (kept.get(key) for key in ("much", "players", "voice"))
    if much not in Much or not isinstance(voice, Mapping):
        return None
    if not isinstance(players, Mapping):
        return None
    todo, price, left = (kept.get(key) for key in ("todo", "price", "left"))
    return Yes(
        Much(str(much)),
        {str(name): str(spelling) for name, spelling in players.items()},
        dict(voice),
        tuple(map(str, todo)) if isinstance(todo, list) else (),
        counted(price),
        # Whatever nobody can read is spent: that costs a tap and no money.
        None if left is None else counted(left) or 0,
        _read_failed(kept.get("failed")),
        kept.get("dearer") is True,
    )


def _read_failed(kept: Any) -> dict[str, tuple[int, float]]:
    """How often sentences have failed, and when last, without what nobody can read."""
    found = {}
    for key, one in kept.items() if isinstance(kept, Mapping) else ():
        pair = one if isinstance(one, list) and len(one) == 2 else (None, None)
        times, at = map(counted, pair)
        if times is not None and at is not None:
            found[str(key)] = int(times), at
    return found
