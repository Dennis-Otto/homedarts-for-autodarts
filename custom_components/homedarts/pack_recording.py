"""Records voice packs with a text-to-speech engine of Home Assistant.

The action records a complete pack beside the one before and puts it in its place at the
end. The settings record into the pack itself, the most useful calls first, so that it
speaks from the first minute on. When something stops them, such as an engine that ends or
Home Assistant that starts anew, whatever is there stays, and the recording goes on from
there later: a pack always knows what it lacks.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
from collections.abc import (
    AsyncIterator,
    Callable,
    Collection,
    Container,
    Iterable,
    Mapping,
)
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.core_config import Config
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .engines import (
    acts,
    async_say,
    platform_of,
    printable,
    request,
    require_engine,
    says_no,
    voice_ways,
)
from .export import ExportFolderError, export_folder
from .moods import Feeling, Mood, Way, felt
from .pack_calls import CALLS, NAME_MOOD, Call, pack_calls, pack_words
from .pack_files import (
    BEFORE,
    MARK,
    NAMES_LIMIT,
    RECIPE,
    Budget,
    Mark,
    Recipe,
    Sound,
    Voice,
    checksum,
    count,
    files_of,
    keep_sound,
    name_files,
    own_files,
    pack_sounds,
    read_mark,
    recorded_files,
    remember,
)
from .sayings import CHEEK, NICE, OFF
from .voices import (
    async_home,
    pack_name_error,
    valid_pack,
    voice_folder,
)

GENERATING: HassKey[asyncio.Lock] = HassKey(f"{DOMAIN}_voice_pack")
# Sent with the name of a pack once it has new sounds, for the scoreboards that play it.
PACK_CHANGED = f"{DOMAIN}_voice_pack_changed"
# Tells how many sounds of how many are recorded.
Step = Callable[[int, int], None]
# After so many sounds, the pack keeps what it has, for the case that the power fails, and
# the scoreboards play it.
SAVE = 25
# The seconds after which an engine that couldn't say something is asked once more.
BREATH = 5

_LOGGER = logging.getLogger(__name__)


class RecordedPackError(Exception):
    """A pack of that name exists and was not generated."""


class NoRoomError(Exception):
    """The month has no room for what an engine that may cost should say without a tap."""


@dataclass(frozen=True)
class Names:
    """The names of players for a pack: how each is written, and its file, by the key of
    its sound."""

    spelling: dict[str, str]
    files: dict[str, str]

    @classmethod
    def of(cls, players: Iterable[str]) -> Names:
        spelling = {name.strip().lower(): name for name in players}
        return cls(spelling, name_files(spelling.values(), CALLS))

    def without(self, sounds: Mapping[str, object]) -> Names:
        """Those that have no sound yet."""
        new = {key: file for key, file in self.files.items() if key not in sounds}
        return Names(self.spelling, new)

    def calls(self, feeling: Feeling | None) -> list[Call]:
        """What the engine says for them."""
        mood = felt(NAME_MOOD, feeling or Feeling.LIVELY)
        return [
            Call(file, self.spelling[key], mood) for key, file in self.files.items()
        ]


def _lock(hass: HomeAssistant) -> asyncio.Lock:
    """One pack at a time."""
    return hass.data.setdefault(GENERATING, asyncio.Lock())


def recording(hass: HomeAssistant) -> bool:
    """Whether a pack is being recorded."""
    return _lock(hass).locked()


# -- errors ---------------------------------------------------------------------------


def _recorded_pack(pack: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_recorded",
        translation_placeholders={"pack": pack},
    )


def _no_folder(folder: Path) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_folder",
        translation_placeholders={"folder": str(folder)},
    )


def failed(pack: str, err: Exception) -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_failed",
        translation_placeholders={"pack": pack, "error": str(err)},
    )


def packs_folder(hass: HomeAssistant) -> Path:
    """The folder of the voice packs."""
    found = voice_folder(hass)
    if found is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_no_media"
        )
    return found[1]


# -- what a pack says -------------------------------------------------------------------


def new_recipe(
    hass: HomeAssistant,
    voice: Voice,
    feeling: Feeling = Feeling.LIVELY,
    name: str | None = None,
) -> Recipe:
    """How the engine of a voice is asked today."""
    ways = {} if feeling is Feeling.SOBER else voice_ways(hass, voice)
    return Recipe(platform_of(hass, voice.engine), name, feeling, ways, {})


@callback
def _cheek(hass: HomeAssistant) -> str | None:
    """How far the sayings of a pack go: as far as some board wants to hear them, so that
    nothing is recorded, or paid for, that nobody hears. None where nobody wants any."""
    chosen = [
        entry.runtime_data.local.games.sayings
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
    ]
    levels = [NICE if one.children else one.cheek for one in chosen if one.often != OFF]
    return max(levels, key=CHEEK.index, default=None)


async def async_calls(hass: HomeAssistant, voice: Voice, recipe: Recipe) -> list[Call]:
    """What a pack with this recipe says, the most useful first, in the words of the
    caller in the language of the voice, such as German for de-CH."""
    language = speaks(voice.language)
    return pack_calls(
        await phrases(hass, language),
        language,
        recipe.feeling or Feeling.LIVELY,
        acts=acts(recipe.platform, recipe.ways),
        cheek=_cheek(hass),
    )


async def _known(hass: HomeAssistant, voice: Voice, mark: Mark) -> Recipe:
    """The recipe of a pack. One of an earlier release goes on being asked as it was, so
    the voice stays as it is: its moods come when somebody records it once more."""
    recipe = mark.recipe
    sounds = recipe.sounds
    if sounds is None:
        # A pack from before 2.20 was given the words of the screen.
        say = await phrases(hass, voice.language)
        sounds = {file: Sound(text) for file, text in pack_words(say).items()}
    if recipe.feeling is None:
        platform = platform_of(hass, voice.engine)
        recipe = Recipe(platform, recipe.name, Feeling.LIVELY)
    return replace(recipe, sounds=sounds)


@dataclass(frozen=True)
class State:
    """What a recorded pack lacks, and how many files somebody has put there, which stay."""

    lacking: list[Call]
    own: int


async def async_state(
    hass: HomeAssistant, folder: Path, voice: Voice, mark: Mark, files: set[str]
) -> State:
    """What a recorded pack lacks, or says with other words or in another mood than
    today. Runs before anything is recorded, so a file of somebody's own is known by its
    size alone."""
    recipe = await _known(hass, voice, mark)
    known = dict(recipe.sounds or {})
    changed = await hass.async_add_executor_job(own_files, folder, known, ())
    for file in changed:
        del known[file]
    lacking = replace(recipe, sounds=known).lacks(
        await async_calls(hass, voice, recipe), files
    )
    names = set((mark.names or {}).values())
    names -= await hass.async_add_executor_job(own_files, folder, mark.spoken, ())
    return State(lacking, len(files - known.keys() - names))


# -- a complete pack beside the one before ----------------------------------------------


def _keep_recorded(pack: Path, home: str) -> None:
    """Refuse a pack of that name that was not generated here; runs in the executor."""
    if (
        pack.exists()
        and read_mark(pack, home) is None
        and (not pack.is_dir() or any(pack.iterdir()))
    ):
        raise RecordedPackError(pack)


def _prepare(config: Config, target: Path, home: str) -> Path:
    """An empty folder next to the pack to record into, so a pack that fails
    halfway leaves the one before as it was; runs in the executor."""
    # The rules of the exports: not hidden, and where Home Assistant allows writing.
    voices = export_folder(config, str(target.parent))
    voices.mkdir(parents=True, exist_ok=True)
    _keep_recorded(voices / target.name, home)
    # What a recording left that a restart broke off.
    for left in voices.glob(".*.new"):
        if read_mark(left, home) is not None:
            shutil.rmtree(left, ignore_errors=True)
    staging = voices / f".{target.name}.new"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    remember(staging, Mark(None, None, home))
    return staging


def _finish(staging: Path, pack: str, mark: Mark, home: str) -> Path:
    """Put the recorded pack in place of the one before, whose files of somebody's own come
    along; runs in the executor."""
    target = staging.parent / pack
    # Checked again: a pack may have been copied there while the engine spoke.
    _keep_recorded(target, home)
    own = _bring_along(target, staging, home) if target.exists() else set()
    sounds = mark.recipe.sounds or {}
    left = {file: sound for file, sound in sounds.items() if file not in own}
    remember(staging, replace(mark, recipe=replace(mark.recipe, sounds=left)))
    old = staging.parent / f".{pack}.old"
    shutil.rmtree(old, ignore_errors=True)
    if target.exists():
        target.rename(old)
    try:
        staging.rename(target)
    except OSError:
        # The new pack stays out, so the one before comes back.
        if old.exists():
            old.rename(target)
        raise
    shutil.rmtree(old, ignore_errors=True)
    return target


def _bring_along(before: Path, pack: Path, home: str) -> set[str]:
    """Copy what somebody has put into a pack into the one that takes its place, and
    return the names of these files without their type; runs in the executor."""
    mark = read_mark(before, home)
    known = dict((mark and mark.recipe.sounds) or dict.fromkeys(CALLS, Sound("")))
    names = set(((mark and mark.names) or {}).values())
    if mark:
        # The names are those of the recording before; one that has none forgets them.
        known.update({file: mark.spoken.get(file, Sound("")) for file in names})
    ours = known.keys() - own_files(before, known, known)
    for file in names & ours:
        for aside in files_of(before / BEFORE, file):
            aside.unlink()
    brought = set()
    for path in before.iterdir():
        if path.name in (MARK, RECIPE) or (path.is_file() and path.stem in ours):
            continue
        for recorded in files_of(pack, path.stem) if path.is_file() else ():
            recorded.unlink()
        if path.is_dir():
            shutil.copytree(path, pack / path.name, symlinks=True)
        else:
            shutil.copy2(path, pack / path.name, follow_symlinks=False)
        brought.add(path.stem)
    return brought


async def async_generate_voice_pack(
    hass: HomeAssistant,
    engine: str,
    language: str,
    pack: str,
    voice: str | None = None,
    feeling: Feeling = Feeling.LIVELY,
) -> dict[str, Any]:
    """Record every sound of a voice pack with a text-to-speech engine, in the
    folder of the voice packs, and return the pack, its folder and the number
    of its sounds. One pack at a time; a pack of that name that was not
    generated, such as one of darts-caller, stays as it is. It has no names of
    players: they are personal, and an engine may speak in the cloud."""
    if not valid_pack(pack):
        raise pack_name_error(pack)
    require_engine(hass, engine)
    if recording(hass):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )
    async with _lock(hass):
        return await _generate(hass, Voice(engine, language, voice), pack, feeling)


async def _generate(
    hass: HomeAssistant, voice: Voice, pack: str, feeling: Feeling
) -> dict[str, Any]:
    folder = packs_folder(hass)
    recipe = new_recipe(hass, voice, feeling)
    calls = await async_calls(hass, voice, recipe)
    request(hass, voice, Way(), calls[0].text)
    home = await async_home(hass)
    try:
        staging = await hass.async_add_executor_job(
            _prepare, hass.config, folder / pack, home
        )
    except ExportFolderError as err:
        raise _no_folder(folder) from err
    except RecordedPackError as err:
        raise _recorded_pack(pack) from err
    try:
        performer = Performer(hass, voice, recipe)
        sounds = {
            call.file: sound
            async for call, sound in _record(
                hass, staging, performer, calls, set(), None
            )
        }
        mark = Mark(voice, None, home, replace(performer.recipe, sounds=sounds))
        done = await hass.async_add_executor_job(_finish, staging, pack, mark, home)
    except RecordedPackError as err:
        raise _recorded_pack(pack) from err
    except (HomeAssistantError, OSError, ValueError) as err:
        raise failed(pack, err) from err
    finally:
        # A pack that is done has moved away from there.
        await hass.async_add_executor_job(shutil.rmtree, staging, True)
    async_dispatcher_send(hass, PACK_CHANGED, pack)
    return {"pack": pack, "folder": str(done), "sounds": len(calls)}


# -- a pack that fills ------------------------------------------------------------------


class Purse:
    """What a pack may still ask of an engine that may cost while nobody has tapped, and the
    only place that decides it. Each attempt counts before the engine hears a word, in the
    month of that moment, and the count is on the disk by then: nobody knows whether the
    provider also bills one that fails, or that a power failure ends."""

    def __init__(self, hass: HomeAssistant, folder: Path, budget: Budget) -> None:
        self._hass = hass
        self._folder = folder
        self.budget = budget

    async def pay(self, text: str) -> None:
        """Count one attempt, or say that there is no room for it."""
        after = self.budget.pays(text, this_month())
        if after is None:
            raise NoRoomError
        await self._hass.async_add_executor_job(count, self._folder, after)
        self.budget = after


class Performer:
    """Says the calls of a pack as its recipe wants them, and finds another way where the
    engine refuses a mood, such as for a variant of a voice that its provider has taken
    away. The recipe then asks for that mood no more. Whatever it asks for goes through
    the purse, if there is one."""

    def __init__(
        self,
        hass: HomeAssistant,
        voice: Voice,
        recipe: Recipe,
        purse: Purse | None = None,
    ) -> None:
        self._hass = hass
        self._voice = voice
        self._purse = purse
        self.recipe = recipe

    async def _ask(self, way: Way, text: str) -> tuple[str, bytes]:
        source = request(self._hass, self._voice, way, text)
        if self._purse is not None:
            await self._purse.pay(text)
        return await async_say(self._hass, self._voice.engine, source)

    async def say(self, call: Call) -> tuple[str, bytes]:
        """The type of a sound and the sound."""
        way = self.recipe.way(call.mood)
        try:
            return await self._ask(way, call.text)
        except HomeAssistantError as err:
            if not says_no(err):
                await asyncio.sleep(BREATH)
                return await self._ask(way, call.text)
            refused = [way]
            for other in (self.recipe.way(Mood.CALM), Way()):
                if other in refused:
                    continue
                try:
                    calm = await self._ask(other, call.text)
                except HomeAssistantError as no:
                    if not says_no(no):
                        raise
                    refused.append(other)
                    continue
                return await self._once_more(way, call.text, refused, calm)
            raise

    async def _once_more(
        self, way: Way, text: str, refused: list[Way], calm: tuple[str, bytes]
    ) -> tuple[str, bytes]:
        """An engine that says it another way may only have stumbled, so a mood goes only
        when it is refused again a moment later. If the engine is just busy then, or the
        month is full, the pack keeps the mood, and this call stays as it is."""
        await asyncio.sleep(BREATH)
        try:
            return await self._ask(way, text)
        except NoRoomError:
            return calm
        except HomeAssistantError as err:
            return self._without(refused, calm) if says_no(err) else calm

    def _without(
        self, refused: list[Way], sound: tuple[str, bytes]
    ) -> tuple[str, bytes]:
        ways = {
            mood: way for mood, way in self.recipe.ways.items() if way not in refused
        }
        self.recipe = replace(self.recipe, ways=ways)
        return sound


async def _record(
    hass: HomeAssistant,
    folder: Path,
    performer: Performer,
    calls: Collection[Call],
    unsure: Container[str],
    step: Step | None,
) -> AsyncIterator[tuple[Call, Sound]]:
    """Record sounds into the folder of a pack, and tell of each one that is there. The
    file of one that is `unsure` may be somebody's own, so a copy of it stays."""
    for done, call in enumerate(calls, start=1):
        suffix, audio = await performer.say(call)
        sure = call.file not in unsure
        await hass.async_add_executor_job(
            keep_sound, folder, call.file, suffix, audio, sure
        )
        if step is not None:
            step(done, len(calls))
        yield call, Sound(call.text, call.mood, checksum(audio))


def _begin(config: Config, folder: Path, mark: Mark, home: str) -> bool:
    """The folder of a pack to record into, and whether it is a new one; runs in the
    executor."""
    export_folder(config, str(folder.parent)).mkdir(parents=True, exist_ok=True)
    _keep_recorded(folder, home)
    new = not folder.exists()
    folder.mkdir(exist_ok=True)
    try:
        remember(folder, mark)
    except OSError:
        if new:
            shutil.rmtree(folder, ignore_errors=True)
        raise
    return new


def _leave(folder: Path, home: str) -> None:
    """Remove a new pack that got no sound at all; runs in the executor."""
    if not pack_sounds(folder, home):
        shutil.rmtree(folder, ignore_errors=True)


async def async_record_pack(
    hass: HomeAssistant,
    pack: str,
    voice: Voice,
    recipe: Recipe,
    players: Iterable[str],
    *,
    anew: bool,
    names_limit: int = NAMES_LIMIT,
    step: Step | None = None,
) -> int:
    """Record a voice into a pack, and return the number of new sounds: into a new one, or
    into one of the same voice, which then gets what it lacks and what it says otherwise
    than asked now, or, `anew`, every call once more. Files of somebody's own stay in
    either case. `names_limit` is how many characters new names may use in a month from
    then on, at an engine that may cost."""
    async with _lock(hass):
        folder = packs_folder(hass) / pack
        require_engine(hass, voice.engine)
        calls = await async_calls(hass, voice, recipe)
        # Refused before there is a folder.
        request(hass, voice, Way(), calls[0].text)
        home = await async_home(hass)
        try:
            before = await hass.async_add_executor_job(read_mark, folder, home)
            sounds = (
                await hass.async_add_executor_job(pack_sounds, folder, home)
            ) or {}
            old = await _known(hass, voice, before) if before else recipe
            known = dict(old.sounds or {})
            files = recorded_files(sounds)
            outdated = old.lacks(calls, files, recipe)
            for call in calls if anew else outdated:
                if call.file in known or call.file not in files:
                    known[call.file] = _outdated(known.get(call.file))
            named = (before and before.names) or {}
            names = _ours(Names.of(players), sounds, named)
            mark = Mark(
                voice,
                {**named, **names.files},
                home,
                replace(recipe, sounds=known),
                replace(before.budget if before else Budget(), names=names_limit),
                before.spoken if before else {},
            )
            new = await hass.async_add_executor_job(
                _begin, hass.config, folder, mark, home
            )
        except ExportFolderError as err:
            raise _no_folder(folder.parent) from err
        except RecordedPackError as err:
            raise _recorded_pack(pack) from err
        except OSError as err:
            raise failed(pack, err) from err
        try:
            return await _complete(
                hass, folder, mark, voice, names, calls=True, step=step
            )
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err
        finally:
            if new:
                await hass.async_add_executor_job(_leave, folder, home)


async def async_complete_voice_pack(
    hass: HomeAssistant,
    pack: str,
    players: Iterable[str],
    *,
    calls: bool,
    stay: Iterable[str] | None,
    thrifty: bool = False,
    say_names: bool = True,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
) -> int:
    """Record what a recorded pack lacks, in its own voice, and return the number of
    new sounds: the names of the players and, with `calls`, the calls that came with
    a later release or have other words since, as long as `go_on` says so. The names of
    others go, except those that `stay`, all of them with None. Only the files of names
    that the pack itself recorded are ever removed, and a pack that somebody copied there
    stays as it is. One without names, such as that of the action, stays without: nobody
    has chosen its engine for them. `thrifty` is for an engine that may cost while nobody
    has tapped: it says no more names than the pack allows in a month. Without `say_names`,
    no new name comes at all, and the others still go."""
    async with _lock(hass):
        found = voice_folder(hass)
        if found is None or not valid_pack(pack):
            raise _recorded_pack(printable(pack))
        folder = found[1] / pack
        home = await async_home(hass)
        mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None or (voice := mark.voice) is None:
            raise _recorded_pack(pack)
        try:
            mark = await _forget(hass, folder, mark, players, stay)
            sounds = (
                await hass.async_add_executor_job(pack_sounds, folder, home)
            ) or {}
            names = None
            if mark.names is not None and say_names:
                names = Names.of(players).without(sounds)
            if names and thrifty:
                names = _within(mark.budget, names)
            return await _complete(
                hass,
                folder,
                mark,
                voice,
                names,
                calls=calls,
                counts=thrifty,
                go_on=go_on,
                step=step,
            )
        except ServiceValidationError:
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err


def this_month() -> str:
    """The month of a budget, as the clock on the wall has it."""
    return dt_util.now().strftime("%Y-%m")


def _within(budget: Budget, names: Names) -> Names:
    """The new names for which the month still has room."""
    files = {}
    for key, file in names.files.items():
        if after := budget.pays(names.spelling[key], this_month()):
            budget, files[key] = after, file
    return Names(names.spelling, files)


def _ours(
    names: Names, sounds: Mapping[str, object], named: Mapping[str, str]
) -> Names:
    """The names that a recording may say: not one whose sound is there although no
    recording knows it, as somebody has put it there."""
    files = {
        key: file
        for key, file in names.files.items()
        if key not in sounds or key in named
    }
    return Names(names.spelling, files)


async def _forget(
    hass: HomeAssistant,
    folder: Path,
    mark: Mark,
    players: Iterable[str],
    stay: Iterable[str] | None,
) -> Mark:
    """Remove the names of players who are gone from a pack."""
    if stay is None or mark.names is None:
        return mark
    here = {name.strip().lower() for name in (*players, *stay)}
    gone = [file for key, file in mark.names.items() if key not in here]
    if not gone:
        return mark
    kept = {key: file for key, file in mark.names.items() if key in here}
    spoken = {file: sound for file, sound in mark.spoken.items() if file not in gone}
    left = replace(mark, names=kept, spoken=spoken)
    # A name that somebody has spoken themselves is no longer that of the recording.
    known = {file: mark.spoken[file] for file in gone if file in mark.spoken}
    own = await hass.async_add_executor_job(own_files, folder, known, known)
    gone = [file for file in gone if file not in own]
    await hass.async_add_executor_job(remember, folder, left, gone)
    return left


def _outdated(sound: Sound | None) -> Sound:
    """What a recipe keeps of a sound that is about to be said anew, so that a power
    failure leaves nothing that it doesn't know. Its file still tells whether it is
    somebody's own."""
    return Sound("", None, sound.audio if sound else None)


async def _complete(
    hass: HomeAssistant,
    folder: Path,
    mark: Mark,
    voice: Voice,
    names: Names | None,
    *,
    calls: bool,
    counts: bool = False,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
) -> int:
    """Record the names given and, with `calls`, what the pack lacks, the names first.
    With `counts`, what was said counts to what new names may cost."""
    kept = mark
    wanted: list[Call] = []
    lacking: list[Call] = []
    unsure: set[str] = set()
    if calls:
        home = mark.home or await async_home(hass)
        found = await hass.async_add_executor_job(pack_sounds, folder, home)
        files = recorded_files(found or {})
        recipe = await _known(hass, voice, mark)
        sounds = {
            file: sound
            for file, sound in (recipe.sounds or {}).items()
            if file in files
        }
        wanted = await async_calls(hass, voice, recipe)
        replaced = {
            call.file for call in replace(recipe, sounds=sounds).lacks(wanted, files)
        }
        # What somebody has put there is none of the recording any more, and stays.
        for file in await hass.async_add_executor_job(
            own_files, folder, sounds, replaced
        ):
            del sounds[file]
        recipe = replace(recipe, sounds=sounds)
        lacking = recipe.lacks(wanted, files)
        unsure = {file for file, sound in sounds.items() if sound.audio is None}
        about = {call.file: _outdated(sounds.get(call.file)) for call in lacking}
        mark = replace(mark, recipe=replace(recipe, sounds={**sounds, **about}))
    if names is not None:
        names, mark = await _not_own(hass, folder, mark, names)
        unsure |= {file for file in names.files.values() if file not in mark.spoken}
        # The names first, then their files: a file that nobody knows of would stay
        # behind its player.
        mark = replace(mark, names={**(mark.names or {}), **names.files})
    recipe = mark.recipe
    new = [*(names.calls(recipe.feeling) if names else ()), *lacking]
    if new:
        require_engine(hass, voice.engine)
        _require_same(hass, voice.engine, recipe)
    if mark != kept:
        await hass.async_add_executor_job(remember, folder, mark)
    purse = Purse(hass, folder, mark.budget)
    performer = Performer(hass, voice, recipe, purse if counts else None)
    sounds, spoken = dict(recipe.sounds or {}), dict(mark.spoken)
    spoke = {call.file for call in new} - {call.file for call in lacking}
    recorded = 0

    async def keep(gone: Collection[str] = ()) -> None:
        recipe = performer.recipe
        if calls:
            recipe = replace(recipe, sounds=dict(sounds))
        now = replace(mark, recipe=recipe, spoken=dict(spoken), budget=purse.budget)
        await hass.async_add_executor_job(remember, folder, now, gone)
        async_dispatcher_send(hass, PACK_CHANGED, folder.name)

    try:
        async for call, sound in _record(hass, folder, performer, new, unsure, step):
            recorded += 1
            if call.file in spoke:
                spoken[call.file] = sound
                # Somebody may wait for this name.
                async_dispatcher_send(hass, PACK_CHANGED, folder.name)
            else:
                sounds[call.file] = sound
                if recorded % SAVE == 0:
                    await keep()
            if go_on is not None and not go_on():
                return recorded
        # What the pack says no more, such as the takes of one that is plain now.
        if gone := sounds.keys() - {call.file for call in wanted} if calls else ():
            own = await hass.async_add_executor_job(own_files, folder, sounds, gone)
            for file in gone:
                del sounds[file]
            await keep(gone - own)
    except NoRoomError:
        # A name that needed more than one attempt took the room of another.
        _LOGGER.debug("The month has no room for more names in %s", folder.name)
    finally:
        if new:
            await keep()
    return recorded


async def _not_own(
    hass: HomeAssistant, folder: Path, mark: Mark, names: Names
) -> tuple[Names, Mark]:
    """The names without those for which somebody has put a file of their own there, which
    are none of the recording from then on."""
    known = {file: mark.spoken.get(file, Sound("")) for file in names.files.values()}
    own = await hass.async_add_executor_job(own_files, folder, known, known)
    if not own:
        return names, mark
    left = {key: file for key, file in names.files.items() if file not in own}
    ours = {key: file for key, file in (mark.names or {}).items() if file not in own}
    spoken = {file: sound for file, sound in mark.spoken.items() if file not in own}
    return Names(names.spelling, left), replace(mark, names=ours, spoken=spoken)


def _require_same(hass: HomeAssistant, engine: str, recipe: Recipe) -> None:
    """Refuse an engine that took the name of the one that somebody chose for a pack: it
    is another voice, may be on the internet, and nobody has chosen it for the names."""
    if recipe.platform and platform_of(hass, engine) != recipe.platform:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_other_engine",
            translation_placeholders={"engine": engine},
        )
