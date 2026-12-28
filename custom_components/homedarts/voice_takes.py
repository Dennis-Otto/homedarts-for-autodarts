"""Whole sentences with the names of an evening, each said in one take.

A pack has the sound of every name and the parts of every sentence around it, so that it
can say anything at once. Glued together, they are heard as what they are: no voice goes on
to the next word as if it had known it. So what the host says about somebody, while nobody
throws, is said by the engine of the pack as one sentence as soon as it is told. Whoever
plays it waits a moment for it, and takes the parts where it isn't there in time.

The same sentence is never said, or paid, twice: a take is known by its voice, its model, the
mood and its finished words, and lies in a folder of its own beside the packs. A pack may be
shared, and what was said about guests must not go with it. A take goes when nobody has heard
it for a month, and with the players whose names are in it. One that somebody has said yes to
knows as well which sentence it is, see voice_ahead.py: a later version may say it in other
words or in another mood, and it still speaks and stays.

An engine that may cost says them only where somebody allowed it, up to a limit for each
evening within that of the month, see voice_budget.py. No engine is paid for what nobody can
keep: the folder has to take a file first. And one that is too slow for a moment is left
alone for a while, as the parts come without a silence before them.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence, Set
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .ago import WORDS, said_where
from .calls import speaks
from .const import DOMAIN
from .engines import (
    async_may_cost,
    async_purse,
    async_refusal,
    async_say,
    require_engine,
)
from .evening import Seat
from .export import ExportFolderError, export_folder
from .highlights import media_folder
from .host import BIRTHDAY, OF_BEFORE
from .moods import Mood, Way, felt, pointed
from .pack_files import AUDIO_TYPES, Mark, Voice
from .sayings import EVERY, HOST, PLACES, WHEN
from .spelling import plain, spelled
from .voice_budget import PausedError, Purse, VoiceRefusedError, Why, books, counted

FOLDER = Path("homedarts", "takes")
TAKES: HassKey[Takes] = HassKey(f"{DOMAIN}_voice_takes")
STORAGE_KEY = f"{DOMAIN}.voice_takes"
# The file of a take, and one that was never finished.
TAKE = re.compile(r"\.?[0-9a-f]{32}\.[a-z0-9]{3,4}(?:\.new)?")
# The moments after which nobody throws for a while, besides those of the host.
AT_REST = {"leg", "won", "lost", "finish", "bot_won", "bot_lost", "wins_again"}
# In the place of a name, for a sentence that goes as soon as it isn't among those that stay:
# no player is called like this.
NOBODY = "\n"
# How long a take stays that nobody hears.
KEPT = timedelta(days=30)
# How often its last use is written down, which is news on the disk.
USED = timedelta(days=1)
# An engine that failed or was too late so often in a row is left alone for a while: the show
# goes on.
FAILURES, REST = 3, timedelta(minutes=10)
# When a sentence is too late, in seconds: a scoreboard waits for three and has to load it
# as well. And when whoever still waits for the one before it has gone on for sure.
IN_TIME, GONE = 2.5, 10.0
# More than a sentence needs, in bytes: what the folder has to take before anybody pays.
ROOM_FOR_ONE = 256 * 1024

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Line:
    """A sentence with its finished words, the names as a voice should say them, its mood,
    and the keys of the names of people in it."""

    text: str
    mood: Mood
    names: tuple[str, ...] = ()
    # The same for a voice that acts, where that needs other letters.
    acted: str = ""
    # Whether a bot is named, which is called otherwise the next time.
    bot: bool = False
    # Whether it tells of an earlier evening, which somebody can have the host forget.
    before: bool = False
    # Whether it is of the report of an evening, see broadcast_sound.py.
    report: bool = False


def line_of(
    told: Mapping[str, Any],
    seats: Sequence[Seat],
    language: str,
    spoken: Mapping[str, str],
) -> Line | None:
    """The finished words of a saying in a language, as the board has `told` it, with every
    name as somebody has `spoken` it to the voices. None for one that a pack says as well by
    itself, as nobody is named in it, and for one between two darts, which has no time to
    wait for it."""
    saying = EVERY.get(told.get("say", {}).get(language, ""))
    if saying is None or not (
        told["moment"] in AT_REST or told["moment"].startswith(HOST)
    ):
        return None
    # Whom the host calls to the front need not play, and a number or the room is nobody.
    given: Mapping[str, str] = told.get("places", {})
    asked = PLACES.findall(saying.say)
    at_board = {"name": told["seat"], "other": told.get("other", 1)}
    playing = {
        place: seat
        for place, seat in at_board.items()
        if place in asked and place not in given
    }
    if max(playing.values(), default=1) > len(seats):
        # Others play by now.
        return None
    people = {place: seats[seat - 1] for place, seat in playing.items()}
    names = {place: one.name or "" for place, one in people.items()}
    names |= {place: name for place, name in given.items() if place in asked}
    said = {place: plain(spoken.get(_key(name), name)) for place, name in names.items()}
    if not all(said.values()) or not said:
        return None
    if when := names.get("when"):
        before = saying.say.partition(WHEN)[0]
        said["when"] = said_where(WORDS[language][when], before)
    text = PLACES.sub(lambda place: said[place[1]], saying.say)
    bots = [place for place, one in people.items() if one.bot]
    whose = tuple(
        _key(names[place]) for place in at_board if place in names and place not in bots
    )
    earlier = not OF_BEFORE.isdisjoint(saying.when.split())
    return Line(text, Mood(saying.mood), whose, bot=bool(bots), before=earlier)


def wish_of(told: Mapping[str, Any], wish: int) -> Mapping[str, Any] | None:
    """How the host congratulates somebody before a match, as the board has `told` it, in the
    form of a saying of its own."""
    wishes = told.get("wishes", ())
    return {**wishes[wish], "moment": BIRTHDAY} if wish < len(wishes) else None


def walk_on_of(
    told: Mapping[str, Any], walk: int, seats: Sequence[Seat], spoken: Mapping[str, str]
) -> Line | None:
    """The name with which somebody walks on, as the board has `told` it, called over the
    whole room, and the nickname after it where that goes with it; the first name of a bot,
    which has another one in every match and no nickname."""
    walks = told.get("walks", ())
    if walk >= len(walks) or walks[walk]["seat"] > len(seats):
        return None
    enters = walks[walk]
    one = seats[enters["seat"] - 1]
    if not one.name:
        return None
    name = plain(spoken.get(_key(one.name), one.name))
    if not name:
        return None
    called = one.nick if enters.get("nick") else None
    nick = called and plain(spoken.get(_key(called), called))
    after = f" {nick}!" if nick else ""
    whose = () if one.bot else (_key(one.name),)
    return Line(
        f"{name}!{after}", Mood.SHOUT, whose, f"{drawn_out(name)}!{after}", bot=one.bot
    )


def drawn_out(name: str) -> str:
    """A name as a hall announces it, as long as the breath lasts: ALEX with four A. Only
    the first vowel, and only one that stands alone, as two of them are another sound. A
    voice that acts reads capitals as loud, every other one may spell them."""
    return re.sub(
        r"(?<![AEIOUYÄÖÜ])([AEIOUÄÖÜ])(?![AEIOUYÄÖÜ])",
        r"\1\1\1\1",
        name.upper(),
        count=1,
    )


def _key(name: str) -> str:
    """A name as the packs know it."""
    return name.strip().lower()


@dataclass(frozen=True)
class Take:
    """The file of a sentence, whose names are in it, when it was last heard, which
    sentences it is among those that are recorded ahead: two players may be said alike,
    whether it tells of an earlier evening, and whether it is of a report."""

    file: str
    names: tuple[str, ...]
    used: float
    of: tuple[str, ...] = ()
    before: bool = False
    report: bool = False


@dataclass(frozen=True)
class Asked:
    """A sentence of a pack that isn't there yet: its key, its folder, its words as the engine
    gets them, the way in which it says them, whose names are in it, whether a bot is
    named, which sentence it is where it is recorded ahead, whether it tells of an earlier
    evening, and whether it is of a report."""

    key: str
    folder: Path
    mark: Mark
    voice: Voice
    way: Way
    words: str
    names: tuple[str, ...]
    bot: bool
    of: tuple[str, ...] = ()
    before: bool = False
    report: bool = False

    @property
    def tagged(self) -> str:
        """What the engine is paid for."""
        return self.way.tagged(self.words)


@callback
def takes(hass: HomeAssistant) -> Takes:
    """The takes of this home."""
    return hass.data.setdefault(TAKES, Takes(hass))


class Takes:
    """The sentences that were said, and one engine at a time for the next one."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, STORAGE_KEY, private=True, atomic_writes=True
        )
        self._takes: dict[str, Take] | None = None
        # How often each engine failed or was too late in a row, and when last.
        self._missed: dict[str, tuple[int, float]] = {}
        # Whether the sentence that is being said is too late already.
        self._late = False
        # The engine as it says one, and whether nobody wants to hear another one.
        self._saying: asyncio.Task[tuple[str, bytes]] | None = None
        self._ends = False
        # What an engine has said and the folder didn't take: said is paid.
        self._left: tuple[Asked, str, bytes] | None = None
        # Whether the folder refused the last file.
        self._refused = False

    async def async_take(self, mark: Mark, line: Line) -> str | None:
        """Where the take of a sentence is in the media folder, in the voice of a pack that
        was recorded here with the names of the players: a new one, unless it is there. None
        where there is none, and nobody has to know why: the parts of the pack speak."""
        if not mark.mine.keys().isdisjoint(line.names):
            # Whoever has said a name themselves wants to hear that.
            return None
        asked = self.asked(mark, line)
        if asked is None:
            return None
        # One that is there waits for no engine that says another one.
        take = await self._heard(asked) or await self._new(asked)
        return self._address(take.file) if take else None

    def _address(self, file: str) -> str:
        """Where a take is in the media folder."""
        found = media_folder(self._hass, FOLDER)
        assert found is not None
        return f"{found[0]}/{FOLDER.as_posix()}/{file}"

    @callback
    def asked(self, mark: Mark, line: Line) -> Asked | None:
        """What the engine of a pack is asked for with a sentence, None where it gets none:
        without a folder, in a pack without the names of the players, or in one that was
        recorded before there were moods."""
        found = media_folder(self._hass, FOLDER)
        voice, recipe = mark.voice, mark.recipe
        if not (mark.says_sentences and voice and recipe.feeling and found):
            return None
        mood = felt(line.mood, recipe.feeling)
        way = recipe.way(mood)
        text = line.acted if way.tag and line.acted else line.text
        words = pointed(spelled(text, speaks(voice.language)), mood)
        asked = [
            asdict(voice),
            recipe.model,
            dict(recipe.settings),
            way.kept(),
            words,
        ]
        what = json.dumps(asked, sort_keys=True)
        key = hashlib.sha256(what.encode()).hexdigest()[:32]
        return Asked(
            *(key, found[1], mark, voice, way, words, line.names, line.bot),
            before=line.before,
            report=line.report,
        )

    async def async_there(self, asked: Iterable[Asked]) -> dict[str, str]:
        """Where the takes are that are there already, by their keys."""
        folders = {one.key: one.folder for one in asked}
        files = await self._hass.async_add_executor_job(_list, set(folders.values()))
        return {key: self._address(files[key]) for key in folders if key in files}

    async def async_of(self, sentences: Set[str]) -> dict[str, str]:
        """Where these sentences are among those that were recorded ahead, whatever their
        words and their mood are by now."""
        found = media_folder(self._hass, FOLDER)
        if found is None:
            return {}
        files = await self._hass.async_add_executor_job(_list, {found[1]})
        return {
            one: self._address(files[key])
            for key, take in (await self._known()).items()
            if key in files
            for one in take.of
            if one in sentences
        }

    async def async_say_ahead(
        self, asked: Asked, purse: Purse | None, why: Why = Why.AHEAD
    ) -> bool:
        """Have the engine say a sentence that nobody waits for, unless it is there, and
        return whether it is now; `purse` pays for all of them. Whatever the engine or its
        limit has against it is raised."""
        async with self._lock:
            if self._ends or not await self._keeps(asked.folder):
                return False
            if await self._heard(asked):
                return True
            said = await self._perform(asked, why, purse)
            if said is None:
                return False
            self._left = asked, *said
            return await self._keeps(asked.folder)

    async def _new(self, asked: Asked) -> Take | None:
        """A sentence that isn't there yet, None where nobody should wait for it."""
        if self._late:
            # The engine is too late with another one.
            return None
        engine = asked.voice.engine
        if self._missed.get(engine, (0, 0.0))[0] < FAILURES:
            return await self._say(asked)
        if not (self._rests(engine) or self._lock.locked()):
            # After its rest it may show what it can do now. Nobody waits for that.
            self._hass.async_create_background_task(
                self._say(asked), f"{DOMAIN} whole sentence"
            )
        return None

    async def _say(self, asked: Asked) -> Take | None:
        """Have the engine say a sentence, one after the other."""
        loop, engine = self._hass.loop, asked.voice.engine
        since = loop.time()
        async with self._lock:
            if self._left:
                await self._keeps(asked.folder)
            # Another page may have asked for it first.
            if take := await self._heard(asked):
                return take
            waited = loop.time() - since
            if self._ends or waited > GONE or self._rests(engine):
                return None
            if not await self._may_say(asked):
                return None
            late = loop.call_later(IN_TIME, self._is_late, engine)
            try:
                said = await self._perform(asked, Why.SHOW)
                if said is None:
                    return None
            except PausedError as err:
                _LOGGER.debug("No take: %s", err)
                return None
            except HomeAssistantError as err:
                _LOGGER.debug("No take of %s: %s", engine, err)
                # The other voices of an engine that refuses one speak.
                if not (self._late or isinstance(err, VoiceRefusedError)):
                    self._misses(engine)
                return None
            else:
                if not self._late:
                    self._missed.pop(engine, None)
            finally:
                late.cancel()
                self._late = False
            # One that came too late is there for the next time.
            self._left = asked, *said
            return await self._heard(asked) if await self._keeps(asked.folder) else None

    async def _may_say(self, asked: Asked) -> bool:
        """Whether an engine may say something now that the folder then takes: one without
        room for this evening leaves the folder alone as well, and so does one that refuses
        the voice."""
        hass, engine = self._hass, asked.voice.engine
        if await async_refusal(hass, asked.voice, asked.mark.recipe):
            return False
        allowed = await books(hass).async_of(engine)
        # Of a bot, nobody would hear what they have paid for a second time. And in a voice
        # of somebody else, nothing is paid for without a tap.
        unpaid = asked.bot or asked.mark.adopted or allowed.room(Why.SHOW) <= 0
        if unpaid and await async_may_cost(hass, engine):
            return False
        return await self._keeps(asked.folder)

    async def _perform(
        self, asked: Asked, why: Why, purse: Purse | None = None
    ) -> tuple[str, bytes] | None:
        """What the engine makes of a sentence, None once nobody wants to hear another."""
        saying = self._saying = self._hass.async_create_background_task(
            self._said(asked, why, purse), f"{DOMAIN} engine"
        )
        await asyncio.wait({saying})
        return None if saying.cancelled() else saying.result()

    async def _said(
        self, asked: Asked, why: Why, purse: Purse | None
    ) -> tuple[str, bytes]:
        hass, voice, recipe = self._hass, asked.voice, asked.mark.recipe
        require_engine(hass, voice.engine)
        purse = purse or await async_purse(hass, voice, recipe.model)
        return await async_say(hass, purse, voice, recipe, asked.way, asked.words, why)

    async def _keeps(self, folder: Path) -> bool:
        """Whether the folder takes files, tried with what it still has to take, or with as
        much as a sentence may need: what can't be kept would be paid again and again."""
        hass, left = self._hass, self._left
        try:
            if left is None:
                await hass.async_add_executor_job(_try, hass, folder)
            else:
                asked, suffix, audio = left
                file = f"{asked.key}{suffix}"
                await hass.async_add_executor_job(_keep, hass, folder, file, audio)
                self._left = None
                take = _taken(file, asked, None)
                await self._save({**await self._known(), asked.key: take})
        except (ExportFolderError, OSError) as err:
            _LOGGER.debug("The folder of the takes takes nothing: %s", err)
            self._refused = True
            return False
        self._refused = False
        return True

    async def async_put(self, sentence: str, file: str, audio: bytes) -> bool:
        """Keep a sentence that somebody has said themselves as long as it is among those
        that stay, see async_tidy; return whether the folder takes it."""
        found = media_folder(self._hass, FOLDER)
        if found is None:
            return False
        async with self._lock:
            run = self._hass.async_add_executor_job
            try:
                await run(_keep, self._hass, found[1], file, audio)
            except (ExportFolderError, OSError) as err:
                _LOGGER.debug("The folder of the takes takes nothing: %s", err)
                return False
            take = Take(file, (NOBODY,), _now(), (sentence,))
            await self._save({**await self._known(), Path(file).stem: take})
            return True

    async def async_refused(self) -> bool:
        """Whether the folder takes no files, for the settings: one that refused the last
        file is tried again, as somebody may have made room."""
        found = media_folder(self._hass, FOLDER)
        if not (self._refused and found):
            return False
        async with self._lock:
            return not await self._keeps(found[1])

    async def async_tidy(
        self,
        known: Collection[str] | None,
        paid: Mapping[str, str] = MappingProxyType({}),
        asked: Iterable[Asked] = (),
        spare: str | None = None,
    ) -> None:
        """Remove what nobody has heard for a month, and what names somebody who isn't
        `known` any more, by the keys of the names; None while nobody knows who is. The takes
        of the sentences that are `paid` for stay, each of which comes with the key of the
        name in it: whoever is gone is named in none, also where somebody else is said alike.
        Those that were `asked` for by their words and are there know from now on which
        sentences they are. And those of sentences that begin with `spare` are left alone."""
        found = media_folder(self._hass, FOLDER)
        async with self._lock:
            if found is None:
                return
            run = self._hass.async_add_executor_job
            files = await run(_list, {found[1]})
            there = dict(await self._known())
            for one in asked:
                if file := files.get(one.key):
                    there[one.key] = _taken(file, one, there.get(one.key))
            old, stay = _now() - KEPT.total_seconds(), {}
            for key, take in there.items():
                if of := tuple(one for one in take.of if one in paid):
                    names = tuple(dict.fromkeys(paid[one] for one in of))
                    stay[key] = Take(take.file, names, _now(), of)
                elif (spare and any(one.startswith(spare) for one in take.of)) or (
                    take.used >= old
                    and (known is None or set(take.names) <= set(known))
                ):
                    stay[key] = take
            gone = [take.file for key, take in there.items() if key not in stay]
            named = {take.file for take in stay.values()}
            await run(_remove, found[1], gone, named, old)
            if gone or self._is_news(stay):
                await self._save(stay)

    async def async_forget(self) -> None:
        """The host forgets the evenings before, and the sentences in which he has told of
        them go: those of which nobody knows what they tell as well, as somebody has taken
        that away, or an older version has kept them. Those that were recorded ahead tell of
        a game."""
        await self._drop(lambda one: one.before and not one.of)

    async def async_unreport(self, *names: str) -> None:
        """Nothing in a report about these any more: what one has said of them goes."""
        keys = {*map(_key, names)}
        await self._drop(lambda one: one.report and not keys.isdisjoint(one.names))

    async def _drop(self, goes: Callable[[Take | Asked], bool]) -> None:
        """Remove some takes, also one that the folder hasn't taken yet."""
        found = media_folder(self._hass, FOLDER)
        async with self._lock:
            there = await self._known()
            stay = {key: one for key, one in there.items() if not goes(one)}
            if self._left and goes(self._left[0]):
                self._left = None
            if found is None:
                return
            named = {take.file for take in stay.values()}
            gone = [one.file for key, one in there.items() if key not in stay]
            try:
                await self._hass.async_add_executor_job(
                    _remove, found[1], gone, named, math.inf
                )
            except OSError as err:
                _LOGGER.debug("The folder of the takes stays: %s", err)
                return
            if gone:
                await self._save(stay)

    async def async_remove(self) -> None:
        """The last board is gone, and every take and what is known of them go with it. An
        engine that is saying one just now may take its time, and nobody waits for that."""
        found = media_folder(self._hass, FOLDER)
        self._ends = True
        if self._saying:
            self._saying.cancel()
        async with self._lock:
            self._ends = False
            self._takes, self._left = {}, None
            await self._store.async_remove()
            if found is not None:
                try:
                    await self._hass.async_add_executor_job(_remove_all, found[1])
                except OSError as err:
                    _LOGGER.debug("The folder of the takes stays: %s", err)

    async def _heard(self, asked: Asked) -> Take | None:
        """A take that is there, which somebody hears now, also where a power failure or a
        backup has taken what was known of it."""
        key = asked.key
        file = await self._hass.async_add_executor_job(_find, asked.folder, key)
        if file is None:
            return None
        there = await self._known()
        known = _taken(file, asked, there.get(key))
        if self._is_news({key: known}):
            await self._save({**there, key: known})
        return known

    def _is_news(self, there: Mapping[str, Take]) -> bool:
        """Whether what is known of some takes is news for the disk."""
        known, used = self._takes or {}, USED.total_seconds()
        return any(
            (before := known.get(key)) is None
            or (take.of, take.names, take.before, take.report)
            != (before.of, before.names, before.before, before.report)
            or take.used - before.used > used
            for key, take in there.items()
        )

    def _rests(self, engine: str) -> bool:
        times, at = self._missed.get(engine, (0, 0.0))
        return times >= FAILURES and 0 <= _now() - at < REST.total_seconds()

    def _misses(self, engine: str) -> None:
        self._missed[engine] = self._missed.get(engine, (0, 0.0))[0] + 1, _now()

    @callback
    def _is_late(self, engine: str) -> None:
        self._late = True
        self._misses(engine)

    async def _known(self) -> dict[str, Take]:
        if self._takes is None:
            kept = await self._store.async_load() or {}
            # Somebody else may have read them meanwhile, and changed them already.
            if self._takes is None:
                self._takes = {
                    key: take for key, one in kept.items() if (take := _read(one))
                }
        return self._takes

    async def _save(self, there: dict[str, Take]) -> None:
        self._takes = there
        await self._store.async_save({key: asdict(one) for key, one in there.items()})


def _now() -> float:
    return dt_util.utcnow().timestamp()


def _taken(file: str, asked: Asked, known: Take | None) -> Take:
    """What is kept of a take that is there, which counts as heard right now."""
    of = known.of if known else ()
    of = tuple(dict.fromkeys((*of, *asked.of)))
    return Take(file, asked.names, _now(), of, asked.before, asked.report)


def _read(kept: Any) -> Take | None:
    """A take of the storage, None for one that can't be."""
    kept = kept if isinstance(kept, Mapping) else {}
    file, names, used, of = (kept.get(key) for key in ("file", "names", "used", "of"))
    plain = isinstance(file, str) and Path(file).suffix in AUDIO_TYPES
    if not plain or Path(file).name != file or not isinstance(names, list | tuple):
        return None
    of = of if isinstance(of, list | tuple) else ()
    # Up to version 2.29, nobody has written down what it tells.
    before = kept.get("before") is not False
    return Take(
        *(file, tuple(map(str, names)), counted(used) or 0, tuple(map(str, of))),
        before=before,
        report=kept.get("report") is True,
    )


def _keep(hass: HomeAssistant, folder: Path, file: str, audio: bytes) -> None:
    """Write a take; runs in the executor. Whoever asks for it meanwhile gets none that is
    half there."""
    export_folder(hass.config, str(folder)).mkdir(parents=True, exist_ok=True)
    new = folder / f".{file}.new"
    new.write_bytes(audio)
    new.replace(folder / file)


def _try(hass: HomeAssistant, folder: Path) -> None:
    """Refuse a folder that takes no file; runs in the executor."""
    export_folder(hass.config, str(folder)).mkdir(parents=True, exist_ok=True)
    trial = folder / f".{'0' * 32}.mp3.new"
    try:
        trial.write_bytes(bytes(ROOM_FOR_ONE))
    finally:
        trial.unlink(missing_ok=True)


def _list(folders: Iterable[Path]) -> dict[str, str]:
    """Every take by its key; runs in the executor."""
    return {
        path.stem: path.name
        for folder in folders
        if folder.is_dir()
        for path in folder.iterdir()
        if path.suffix in AUDIO_TYPES
    }


def _find(folder: Path, key: str) -> str | None:
    """The file of a take, None without one; runs in the executor."""
    files = (f"{key}{suffix}" for suffix in AUDIO_TYPES)
    return next((file for file in files if (folder / file).is_file()), None)


def _remove_all(folder: Path) -> None:
    """Remove every take, and the folder if nothing else is in it; runs in the executor."""
    _remove(folder, (), (), math.inf)
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()


def _remove(
    folder: Path, gone: Collection[str], known: Collection[str], old: float
) -> None:
    """Remove takes, and those that nobody knows any more once they are as `old`; runs in the
    executor."""
    for path in folder.iterdir() if folder.is_dir() else ():
        ours = TAKE.fullmatch(path.name) is not None and path.name not in known
        if path.name in gone or (ours and path.stat().st_mtime < old):
            path.unlink(missing_ok=True)
