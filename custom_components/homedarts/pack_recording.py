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
import math
import shutil
import threading
from collections import Counter
from collections.abc import (
    AsyncIterator,
    Callable,
    Collection,
    Container,
    Iterable,
    Mapping,
)
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, replace
from enum import Enum
from functools import partial
from pathlib import Path
from secrets import token_hex
from typing import Any, NamedTuple

from homeassistant.core import HomeAssistant, callback
from homeassistant.core_config import Config
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .elevenlabs import (
    SETTINGS,
    async_ask_voices,
    async_look_after,
    day_to_tell,
    is_over,
    last_day,
)
from .engines import (
    acts,
    async_may_cost,
    async_purse,
    async_refusal,
    async_say,
    gives_up,
    platform_of,
    require_engine,
    says_no,
    speaker,
    voice_ways,
)
from .export import ExportFolderError, export_folder
from .moods import EXPRESSIVE, Feeling, Mood, Way, felt
from .own_takes import bring_back_names, put_away
from .pack_calls import (
    CALLS,
    Call,
    dialogue_calls,
    is_ragebait,
    pack_calls,
    pack_words,
)
from .pack_files import (
    AUDIO_TYPES,
    MARK,
    NOTHING,
    RECIPE,
    Budget,
    Mark,
    Recipe,
    Sound,
    Voice,
    aside_of,
    checksum,
    files_of,
    keep_sound,
    own_files,
    own_names,
    own_paths,
    pack_sounds,
    put_aside,
    read_mark,
    recorded_files,
    remember,
)
from .pack_names import Names, is_of, old_tones
from .sayings import CHEEK, NICE, OFF, UNFILTERED, Half, milder
from .short_calls import ways_to_say
from .voice_budget import (
    DearerError,
    PausedError,
    Purse,
    VoiceRefusedError,
    Why,
    books,
    over_at,
    worth,
)
from .voice_names import spoken_as
from .voices import (
    async_home,
    async_mark,
    pack_name_error,
    printable,
    valid_pack,
    voice_folder,
)

GENERATING: HassKey[asyncio.Lock] = HassKey(f"{DOMAIN}_voice_pack")
# The pack that is being recorded or deleted, and whether that is over in a moment.
RECORDED: HassKey[tuple[str, bool]] = HassKey(f"{DOMAIN}_recorded_pack")
# Sent with the name of a pack once it has new sounds, for the scoreboards that play it.
PACK_CHANGED = f"{DOMAIN}_voice_pack_changed"
# Tells how many sounds of how many are recorded.
Step = Callable[[int, int], None]
# After so many sounds, the pack keeps what it has, for the case that the power fails, and
# the scoreboards play it.
SAVE = 25
# The seconds after which an engine that couldn't say something is asked once more.
BREATH = 5

# How a pack is called while another one takes its place, and one of the two at a time.
_OLD = ".old"
_PLACES = threading.Lock()

_LOGGER = logging.getLogger(__name__)


class RecordedPackError(Exception):
    """A pack of that name exists and was not generated."""


def _lock(hass: HomeAssistant) -> asyncio.Lock:
    """One pack at a time."""
    return hass.data.setdefault(GENERATING, asyncio.Lock())


@asynccontextmanager
async def alone(
    hass: HomeAssistant, pack: str, brief: bool = False
) -> AsyncIterator[None]:
    """While nothing else is recorded, for whatever changes the sounds of a pack. Whoever
    comes meanwhile waits only for what is `brief`: deleting a pack, and what a pack gets by
    itself, which steps aside after a sound."""
    async with _lock(hass):
        hass.data[RECORDED] = pack, brief
        try:
            yield
        finally:
            del hass.data[RECORDED]


def recording(hass: HomeAssistant) -> bool:
    """Whether a pack is being recorded."""
    return _lock(hass).locked()


def recorded_pack(hass: HomeAssistant) -> str | None:
    """The pack that is being recorded."""
    return hass.data.get(RECORDED, (None, False))[0]


def over_soon(hass: HomeAssistant) -> bool:
    """Whether what goes on with that pack is over in a moment."""
    return hass.data.get(RECORDED, (None, False))[1]


# -- errors ---------------------------------------------------------------------------


def _recorded_pack(pack: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="voice_pack_recorded",
        translation_placeholders={"pack": pack},
    )


def no_folder(folder: Path) -> ServiceValidationError:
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
    model: str | None = None,
) -> Recipe:
    """How the engine of a voice is asked today."""
    return Recipe(
        platform_of(hass, voice.engine),
        name,
        feeling,
        {} if feeling is Feeling.SOBER else voice_ways(hass, voice, model),
        {},
        model,
        SETTINGS if model in EXPRESSIVE else {},
    )


@callback
def cheek_of(hass: HomeAssistant, *, asked: bool = True) -> str | None:
    """How far the sayings of a pack go: as far as some board wants to hear them, so that
    nothing is recorded, or paid for, that nobody hears. None where nobody wants any. As long
    as nobody was `asked`, that is as far as it is set for good, and not as far as Ragebait."""
    chosen = [
        entry.runtime_data.local.games.sayings
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
    ]
    levels = [
        NICE if one.children else one.far if asked else milder(one.cheek, UNFILTERED)
        for one in chosen
        if one.often != OFF or (asked and one.rages)
    ]
    return max(levels, key=CHEEK.index, default=None)


@callback
def _calls_beds(hass: HomeAssistant) -> bool:
    """Whether somebody has chosen for all screens of a board that every dart is called by its
    bed. What a single dashboard says is known to its card alone."""
    return any(
        entry.runtime_data.local.games.household.options.get("call_darts") == "bed"
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
    )


class Part(Enum):
    """Which of its calls somebody asks a pack for."""

    # What somebody wants to hear today.
    TODAY = "today"
    # What it gets by itself: an engine that costs nothing says its half of the dialogues as
    # well, which nobody needs, so whoever taps doesn't wait for them. One that may cost
    # begins no Ragebait without a tap.
    GROWS = "grows"
    # Nothing but that: who has to pay for it says yes to it alone.
    SECOND = "second"
    # Whatever somebody may want one day, but for the dialogues: those stay in any case.
    EVERY = "every"


async def async_calls(
    hass: HomeAssistant,
    voice: Voice,
    recipe: Recipe,
    part: Part = Part.TODAY,
    half: Half | None = Half.BOTH,
) -> list[Call]:
    """What a pack with this recipe says, the most useful first, in the words of the
    caller in the language of the voice, such as German for de-CH: with the sayings that
    somebody wants to hear, see `Part`, and of the dialogues its `half`."""
    language = speaks(voice.language)
    feeling = recipe.feeling or Feeling.LIVELY
    grows = part is Part.GROWS
    paid = grows and await async_may_cost(hass, voice.engine)
    # Once somebody has said yes to it, the pack has some of it, and the rest may follow.
    asked = not paid or any(map(is_ragebait, recipe.sounds or ()))
    says = partial(
        dialogue_calls,
        language,
        feeling,
        acts=acts(recipe.platform, recipe.ways),
        cheek=CHEEK[-1] if part is Part.EVERY else cheek_of(hass, asked=asked),
        voice=voice.voice,
    )
    talks: list[Call] = []
    if half and (part is Part.SECOND or (grows and not paid)):
        talks = [replace(call, by=recipe.who(voice)) for call in says(half=half)]
    if part is Part.SECOND:
        return talks
    say = await phrases(hass, language)
    calm, happy = (recipe.way(felt(mood, feeling)) for mood in (Mood.CALM, Mood.HAPPY))
    calls = pack_calls(
        say,
        language,
        feeling,
        darts=_calls_beds(hass),
        moody=calm != happy,
        **says.keywords,
    )
    return [*calls, *talks]


async def _wanted(
    hass: HomeAssistant,
    voice: Voice,
    recipe: Recipe,
    mark: Mark | None,
    *,
    spared: Iterable[str] = (),
    part: Part = Part.TODAY,
) -> list[Call]:
    """What the engine says for a pack, see `async_calls`: nothing that somebody has spoken
    themselves, nor what is `spared`."""
    mine = {*(mark.mine if mark else ()), *spared}
    half = mark.half if mark else Half.BOTH
    calls = await async_calls(hass, voice, recipe, part, half)
    return [call for call in calls if call.file.split("+", 1)[0] not in mine]


async def async_known(hass: HomeAssistant, voice: Voice, mark: Mark) -> Recipe:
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
        recipe = Recipe(platform, recipe.name, Feeling.LIVELY, until=recipe.until)
    return replace(recipe, sounds=sounds)


@dataclass(frozen=True)
class State:
    """What a recorded pack lacks, and its sounds that a recording has made, without their
    type: whatever else is there is somebody's own, and stays. What it lacks of its half of
    the dialogues is apart: it comes with a tap of its own."""

    lacking: list[Call]
    ours: set[str]
    second: list[Call]


async def async_state(
    hass: HomeAssistant,
    folder: Path,
    voice: Voice,
    mark: Mark,
    files: set[str],
    new: Recipe | None = None,
) -> State:
    """What a recorded pack lacks, or says with other words or in another mood than
    today, or than a `new` recipe asks for. Runs before anything is recorded, so a file of
    somebody's own is known by its size alone. One that came with its sounds lacks only what
    has none."""
    recipe = await async_known(hass, voice, mark)
    known = dict(recipe.sounds or {})
    changed = await hass.async_add_executor_job(own_files, folder, known, ())
    for file in changed:
        del known[file]
    left = replace(recipe, sounds={} if mark.adopted else known)

    async def lacking(part: Part) -> list[Call]:
        wanted = await _wanted(hass, voice, new or recipe, mark, part=part)
        return left.lacks(wanted, files, new)

    names = set((mark.names or {}).values())
    names -= await hass.async_add_executor_job(
        own_files, folder, mark.spoken, mark.spoken
    )
    return State(
        await lacking(Part.TODAY),
        known.keys() | names,
        await lacking(Part.SECOND),
    )


# -- a complete pack beside the one before ----------------------------------------------


def _keep_recorded(pack: Path, home: str) -> None:
    """Refuse a pack of that name that was not generated here, as well as one that came from
    elsewhere and only goes on here; runs in the executor."""
    mark = read_mark(pack, home)
    empty = not pack.exists() or (pack.is_dir() and not any(pack.iterdir()))
    if (mark is None and not empty) or (mark is not None and mark.adopted):
        raise RecordedPackError(pack)


def _prepare(config: Config, target: Path, home: str) -> Path:
    """An empty folder next to the pack to record into, so a pack that fails
    halfway leaves the one before as it was; runs in the executor."""
    # The rules of the exports: not hidden, and where Home Assistant allows writing.
    voices = export_folder(config, str(target.parent))
    voices.mkdir(parents=True, exist_ok=True)
    bring_back(voices)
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
    # The dialogues have come along as well, and still know who has said them.
    left = {
        file: sound
        for file, sound in sounds.items()
        if file not in own or sound.by is not None
    }
    remember(staging, replace(mark, recipe=replace(mark.recipe, sounds=left)))
    take_place(staging, target)
    return target


def take_place(staging: Path, target: Path) -> None:
    """Put a pack that is complete in the place of the one before, which comes back when
    that fails; runs in the executor."""
    old = target.parent / f".{target.name}{_OLD}"
    with _PLACES:
        _remove(old)
        if target.exists():
            target.rename(old)
        try:
            staging.rename(target)
        except OSError:
            # The new pack stays out, so the one before comes back.
            if old.exists():
                old.rename(target)
            raise
        _remove(old)


def bring_back(voices: Path) -> None:
    """Give a pack its name back that a power failure took away, between the two names of
    take_place: it has files of somebody's own, which the next recording would remove with
    it. Runs in the executor."""
    with _PLACES:
        for old in voices.glob(f".*{_OLD}"):
            target = voices / old.name[1 : -len(_OLD)]
            try:
                if target.exists():
                    _remove(old)
                elif valid_pack(target.name):
                    old.rename(target)
            except OSError as err:
                _LOGGER.warning("The voice pack %s can't come back: %s", target, err)


async def async_bring_back(hass: HomeAssistant) -> None:
    """The same once Home Assistant starts, before anybody looks at the packs."""
    if (found := voice_folder(hass)) is not None:
        await hass.async_add_executor_job(bring_back, found[1])


def _remove(old: Path) -> None:
    """Remove a pack that has made room, of a link only the link. It gets a name first by
    which nobody brings it back: something may keep one of its files, and what is left of it
    would come back as soon as the pack in its place is deleted."""
    if old.is_symlink():
        old.unlink()
        return
    with suppress(OSError):
        old = old.rename(old.with_name(given_up(old.name[1 : -len(_OLD)])))
    shutil.rmtree(old, ignore_errors=True)


def given_up(pack: str) -> str:
    """What the folder of a pack is called while its files are being removed. What is left
    of it goes later, see deleted_packs.py."""
    return f".{pack}.gone-{token_hex(4)}"


def forget_before(voices: Path, pack: str) -> None:
    """Remove what a pack that is being deleted has made room for, in case it is still there:
    it would come back in its place. Runs in the executor."""
    with _PLACES:
        _remove(voices / f".{pack}{_OLD}")


def _bring_along(before: Path, pack: Path, home: str) -> set[str]:
    """Copy what somebody has put into a pack into the one that takes its place, and
    return the names of these files without their type; runs in the executor."""
    mark = read_mark(before, home)
    known = dict((mark and mark.recipe.sounds) or dict.fromkeys(CALLS, Sound("")))
    # Somebody may have paid for the dialogues, and nobody says them anew here.
    known = {file: sound for file, sound in known.items() if sound.by is None}
    names = set(((mark and mark.names) or {}).values())
    if mark:
        # The names are those of the recording before; one that has none forgets them.
        known.update({file: mark.spoken.get(file, Sound("")) for file in names})
    own = own_paths(before, known, known)
    for file in names - {path.stem for path in own}:
        for aside in aside_of(before, file):
            aside.unlink()
    ours = {path for file in known for path in files_of(before, file)} - own
    return bring_along(before, pack, ours, (MARK, RECIPE))


def bring_along(
    before: Path, pack: Path, ours: Container[Path], but: Container[str]
) -> set[str]:
    """Copy the files of a pack into the one that takes its place, other than the sounds
    that are `ours` and some files of ours by their names, and return the names of the sounds
    among them without their type: each takes the place of the recorded one. Runs in the
    executor."""
    own = [
        path for path in before.iterdir() if path not in ours and path.name not in but
    ]
    sounds = {
        path.stem
        for path in own
        if path.suffix.lower() in AUDIO_TYPES and not path.is_dir()
    }
    # First they make room, and then they come: two files may differ only in their type.
    for file in sounds:
        for recorded in files_of(pack, file):
            recorded.unlink()
    for path in own:
        # A link stays one, also to a folder: what it leads to is elsewhere.
        if path.is_dir() and not path.is_symlink():
            shutil.copytree(path, pack / path.name, symlinks=True)
        else:
            shutil.copy2(path, pack / path.name, follow_symlinks=False)
    return sounds


async def async_generate_voice_pack(
    hass: HomeAssistant,
    engine: str,
    language: str,
    pack: str,
    voice: str | None = None,
    feeling: Feeling = Feeling.LIVELY,
    limit: int | None = None,
) -> dict[str, Any]:
    """Record every sound of a voice pack with a text-to-speech engine, in the
    folder of the voice packs, and return the pack, its folder and the number
    of its sounds, and of an engine that may cost what it was counted with. One
    pack at a time; a pack of that name that was not generated, such as one of
    darts-caller, stays as it is. It has no names of players: they are personal,
    and an engine may speak in the cloud. `limit` is how many characters an
    engine that may cost may say in the month."""
    if not valid_pack(pack):
        raise pack_name_error(pack)
    require_engine(hass, engine)
    if recording(hass):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="voice_pack_busy"
        )
    if await async_may_cost(hass, engine):
        return await _fill(hass, Voice(engine, language, voice), pack, feeling, limit)
    async with alone(hass, pack):
        return await _generate(hass, Voice(engine, language, voice), pack, feeling)


async def _fill(
    hass: HomeAssistant, voice: Voice, pack: str, feeling: Feeling, limit: int | None
) -> dict[str, Any]:
    """What the action does with an engine that may cost: it records into the pack itself,
    and only what the pack lacks, so that an automation pays for no sentence twice, not even
    after a recording that broke off. A limit that is there holds, whoever calls, and one of
    the call is kept where there is none. Without any, everything is said, as before there
    were limits: whoever wrote that automation has said yes to it. A pack of that voice goes
    on in its own way, with its model, and one of the settings with its feeling as well: else
    the two would record it anew in turns."""
    book = books(hass)
    if (await book.async_of(voice.engine)).limit is None:
        if limit is None:
            book.suggest(voice.engine)
        else:
            await book.async_allow(voice.engine, limit=limit)
    recipe = new_recipe(hass, voice, feeling)
    path = packs_folder(hass) / pack
    mark = await hass.async_add_executor_job(read_mark, path, await async_home(hass))
    old = mark.recipe if mark and mark.voice == voice else None
    if mark and old and old.feeling and old.platform == recipe.platform:
        recipe = new_recipe(hass, voice, feeling, old.name, old.model)
        if mark.names is not None or old.feeling is feeling:
            recipe = old
    cap = math.inf if limit is None else limit
    purse = await async_purse(hass, voice, recipe.model, cap)
    await async_record_pack(
        hass, pack, voice, recipe, None, anew=False, purse=purse, why=Why.ACTION
    )
    return {
        "pack": pack,
        "folder": str(packs_folder(hass) / pack),
        "sounds": len(await async_calls(hass, voice, recipe)),
        "characters": math.ceil(purse.said) if purse else 0,
    }


async def _generate(
    hass: HomeAssistant, voice: Voice, pack: str, feeling: Feeling
) -> dict[str, Any]:
    folder = packs_folder(hass)
    recipe = new_recipe(hass, voice, feeling)
    calls = await async_calls(hass, voice, recipe)
    speaker(hass, voice, recipe, Way(), calls[0].text)
    home = await async_home(hass)
    try:
        staging = await hass.async_add_executor_job(
            _prepare, hass.config, folder / pack, home
        )
        before = await hass.async_add_executor_job(read_mark, folder / pack, home)
    except ExportFolderError as err:
        raise no_folder(folder) from err
    except RecordedPackError as err:
        raise _recorded_pack(pack) from err
    try:
        performer = Performer(hass, voice, recipe)
        wanted = await _wanted(hass, voice, recipe, before)
        sounds = {
            call.file: sound
            async for call, sound in async_record(
                hass, staging, performer, wanted, set()
            )
        }
        said = (before.recipe.sounds if before else None) or {}
        talks = {file: sound for file, sound in said.items() if sound.by is not None}
        recipe = replace(performer.recipe, sounds=sounds | talks)
        mark = Mark(voice, None, home, recipe)
        if before:
            mark = replace(
                mark, mine=before.mine, people=before.people, expert=before.expert
            )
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


async def async_names(
    hass: HomeAssistant,
    folder: Path,
    voice: Voice,
    mark: Mark,
    players: Iterable[str],
    sounds: Mapping[str, object],
    new: Recipe | None = None,
) -> Names:
    """The names that a pack gets with its next recording: those that it lacks, or all of
    them where a `new` recipe asks for them in another way."""
    mark = await _ours(hass, folder, mark)
    names = Names.of(players, spoken_as(hass), new or mark.recipe)
    if new is None or new.asks_like(await async_known(hass, voice, mark)):
        return names.without(sounds, mark)
    return names.ours(sounds, mark.names or {})


def lengths(recipe: Recipe, calls: Iterable[Call]) -> Counter[int]:
    """How many of some calls have how many characters for an engine: what it is paid for, the
    tags of the moods included."""
    return Counter(len(recipe.way(call.mood).tagged(call.text)) for call in calls)


def price(recipe: Recipe, calls: Iterable[Call], each: float = 1) -> int:
    """What some calls count at most where a character costs `each`."""
    counts = lengths(recipe, calls).items()
    return sum(worth(characters, each) * many for characters, many in counts)


class Performer:
    """Says the calls of a pack as its recipe wants them, and finds another way where the
    engine refuses a mood, such as for a variant of a voice that its provider has taken
    away. The recipe then asks for that mood no more. An engine that may cost is paid from
    the `purse`, for each attempt."""

    def __init__(
        self,
        hass: HomeAssistant,
        voice: Voice,
        recipe: Recipe,
        purse: Purse | None = None,
        why: Callable[[Call], Why] = lambda _: Why.TAP,
    ) -> None:
        self._hass = hass
        self._voice = voice
        self._why = why
        self.purse = purse
        self.recipe = recipe

    async def _ask(self, way: Way, call: Call) -> tuple[str, bytes]:
        return await async_say(
            self._hass,
            self.purse,
            self._voice,
            self.recipe,
            way,
            call.text,
            self._why(call),
            # A name is said as it always was: nobody has measured it.
            ways_to_say(call.text, self._voice.voice) if call.file in CALLS else (),
        )

    async def say(self, call: Call) -> tuple[str, bytes]:
        """The type of a sound and the sound."""
        way = self.recipe.way(call.mood)
        try:
            return await self._ask(way, call)
        except PausedError:
            raise
        except HomeAssistantError as err:
            if gives_up(err):
                raise
            if not says_no(err):
                await asyncio.sleep(BREATH)
                return await self._ask(way, call)
            refused = [way]
            for other in (self.recipe.way(Mood.CALM), Way()):
                if other in refused:
                    continue
                try:
                    calm = await self._ask(other, call)
                except HomeAssistantError as no:
                    if isinstance(no, PausedError) or not says_no(no):
                        raise
                    refused.append(other)
                    continue
                return await self._once_more(way, call, refused, calm)
            raise

    async def _once_more(
        self, way: Way, call: Call, refused: list[Way], calm: tuple[str, bytes]
    ) -> tuple[str, bytes]:
        """An engine that says it another way may only have stumbled, so a mood goes only
        when it is refused again a moment later. If the engine is just busy then, or the
        limit is reached, the pack keeps the mood, and this call stays as it is."""
        await asyncio.sleep(BREATH)
        try:
            return await self._ask(way, call)
        except PausedError:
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


async def async_record(
    hass: HomeAssistant,
    folder: Path,
    performer: Performer,
    calls: Iterable[Call],
    unsure: Container[str],
) -> AsyncIterator[tuple[Call, Sound]]:
    """Record sounds into the folder of a pack, and tell of each one that is there. The
    file of one that is `unsure` may be somebody's own, so a copy of it stays."""
    for call in calls:
        suffix, audio = await performer.say(call)
        keep = partial(
            keep_sound,
            *(folder, call.file, suffix, audio),
            known=call.file not in unsure,
            # What somebody pays for is on the disk before the next sentence.
            lasting=performer.purse is not None,
        )
        await hass.async_add_executor_job(keep)
        yield call, Sound(call.text, call.mood, checksum(audio), call.by)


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
    players: Iterable[str] | None,
    *,
    playing: Container[str] = (),
    bots: Iterable[str] = (),
    anew: bool,
    purse: Purse | None = None,
    why: Why = Why.TAP,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
    spared: Collection[str] = (),
) -> int:
    """Record a voice into a pack, and return the number of new sounds: into a new one, or
    into one of the same voice, which then gets what it lacks and what it says otherwise
    than asked now, or, `anew`, every call once more, but for the dialogues: at an engine
    that costs nothing, those come later by themselves. The keys of those who are `playing`
    say whose names are needed first, and after those of the `players` come the names that
    the `bots` may have. Files of somebody's own stay in either case. Without `players`, as
    from the action, a pack gets no names, and one of another voice loses those that it has
    with its first new sound, not before. An engine that may cost is paid from the `purse`,
    and says no more once `go_on` says no. The calls and names that are `spared` come from
    elsewhere, by their keys."""
    async with alone(hass, pack):
        folder = packs_folder(hass) / pack
        require_engine(hass, voice.engine)
        calls = await async_calls(hass, voice, recipe)
        # Refused before there is a folder.
        speaker(hass, voice, recipe, Way(), calls[0].text)
        home = await async_home(hass)
        try:
            await hass.async_add_executor_job(_keep_recorded, folder, home)
            before = await hass.async_add_executor_job(read_mark, folder, home)
            other = before is not None and before.voice != voice
            anew = anew or other
            # What somebody has said themselves is in the voice of nobody else.
            calls = await _wanted(hass, voice, recipe, before, spared=spared)
            told = before.recipe.until if before and not other else None
            recipe = replace(recipe, until=last_day(hass, voice, told))
            sounds = (
                await hass.async_add_executor_job(pack_sounds, folder, home)
            ) or {}
            old = await async_known(hass, voice, before) if before else recipe
            known = dict(old.sounds or {})
            files = recorded_files(sounds)
            if other:
                # Whatever it says in the voice of before, also what nobody wants today.
                known = {file: _outdated(sound) for file, sound in known.items()}
            if anew and purse is None:
                who = recipe.who(voice)
                known = {
                    file: replace(sound, by="") if sound.by == who else sound
                    for file, sound in known.items()
                }
            for call in calls if anew else old.lacks(calls, files, recipe):
                if call.file in known or call.file not in files:
                    known[call.file] = _outdated(known.get(call.file))
            kept = await _ours(hass, folder, before) if before else None
            old_names = kept.names if kept else None
            # Nothing but the mark tells whose name is in a file that is called otherwise,
            # such as that of J. R., so it knows that of somebody's own as well.
            odd = {
                key: file
                for key, file in ((before and before.names) or {}).items()
                if key != file and key not in (old_names or {})
            }
            # Else its names would be the only ones in the voice of before.
            named = None if other or old_names is None else {**old_names, **odd}
            names, spoken = None, dict(before.spoken) if before else {}
            if players is not None:
                everybody = Names.of(
                    players, spoken_as(hass), recipe, playing=playing, bots=bots
                )
                names = everybody.but(spared).ours(sounds, old_names or {})
                named = {**(named or {}), **odd, **names.files}
                if not anew and recipe.asks_like(old):
                    # Whoever pays for a name gets it once.
                    names = names.without(sounds, kept)
                # Like a call, one that is never said anew is known to be the old one.
                for key, file in names.files.items():
                    if file in files:
                        sound = _outdated(spoken.get(file))
                        spoken[file] = replace(sound, say=names.tone_mark(key))
                if (
                    before
                    and not other
                    and (who := old.who(voice)) != recipe.who(voice)
                ):
                    # The other names, such as those of the bot, stay with the model of before
                    # until somebody asks for them in this one.
                    said = names.files.values()
                    spoken |= {
                        file: replace(sound, by=sound.by or who)
                        for file, sound in spoken.items()
                        if file not in said
                    }
            mark = Mark(
                voice,
                named,
                home,
                replace(recipe, sounds=known),
                before.budget if before else Budget(names=0),
                spoken,
                before.mine if before else {},
                before.people if before else frozenset(),
                # Whoever records no names leaves the new ones as they are that have only begun.
                begun=before.begun
                if before and players is None and named is not None
                else frozenset(),
                # Who answers the host stays, whoever that is now.
                expert=before.expert if before else None,
            )
            new = await hass.async_add_executor_job(
                _begin, hass.config, folder, before or mark, home
            )
        except ExportFolderError as err:
            raise no_folder(folder.parent) from err
        except RecordedPackError as err:
            raise _recorded_pack(pack) from err
        except OSError as err:
            raise failed(pack, err) from err
        try:
            return await _complete(
                hass,
                folder,
                mark,
                voice,
                names,
                calls=True,
                purse=purse,
                why=why,
                go_on=go_on,
                step=step,
                before=before,
                spared=spared,
            )
        except PausedError:
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err
        finally:
            if new:
                await hass.async_add_executor_job(_leave, folder, home)


async def async_recorded_mark(hass: HomeAssistant, pack: str) -> Mark:
    """What a pack keeps that was recorded here, with its voice."""
    mark = await async_mark(hass, pack)
    if mark is None or mark.voice is None:
        raise _recorded_pack(printable(pack))
    return mark


class Stay(NamedTuple):
    """Whose names stay in a pack: the `names` that its engine has said, with those that the
    bot had or may have, as nobody pays for one twice, and what the `people` who are there
    have said themselves. A bot of the same name is none of them."""

    names: Collection[str]
    people: Collection[str]


async def async_complete_voice_pack(
    hass: HomeAssistant,
    pack: str,
    players: Collection[str],
    *,
    playing: Container[str] = (),
    bots: Collection[str] = (),
    plainly: Container[str] = (),
    calls: bool,
    talks: Collection[str] | None = None,
    stay: Stay | None,
    by_itself: bool = False,
    say_names: bool = True,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
    purse: Purse | None = None,
) -> int:
    """Record what a recorded pack lacks, in its own voice, and return the number of
    new sounds: the names of the players, those that the `bots` may have and, with `calls`,
    those that came with a later release or have other words since, as long as `go_on` says
    so; with `talks`, nothing but the dialogues of these files. The keys of those who are
    `playing` say whose names are needed first. The names of others go, except those that
    `stay`, all of them with None. Only the files of names that the pack itself recorded are
    ever removed, and a pack that somebody copied there stays as it is. One without names, such as that of the action, stays without: nobody
    has chosen its engine for them. What comes `by_itself`, without a tap, an engine that
    may cost says only as far as somebody has allowed it: without `say_names` no new name
    at all, and those whose keys are in `plainly` in one tone. The `purse` is that of a tap,
    which has a price."""
    async with alone(hass, pack, brief=by_itself):
        found = voice_folder(hass)
        if found is None or not valid_pack(pack):
            raise _recorded_pack(printable(pack))
        folder = found[1] / pack
        home = await async_home(hass)
        mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None or (voice := mark.voice) is None:
            raise _recorded_pack(pack)
        try:
            before = mark
            mark = await _forget(hass, folder, mark, [*players, *bots], stay)
            if mark.mine != before.mine:
                async_dispatcher_send(hass, PACK_CHANGED, pack)
            sounds = (
                await hass.async_add_executor_job(pack_sounds, folder, home)
            ) or {}
            names = None
            if mark.names is not None and (say_names or calls):
                everybody = Names.of(
                    players, spoken_as(hass), mark.recipe, playing=playing, bots=bots
                )
                names = everybody.without(sounds, await _ours(hass, folder, mark))
                # Whoever taps gets everything that the settings have counted.
                if by_itself:
                    if not say_names:
                        # A tone that has begun is then no more than what the pack lacks.
                        names = replace(names, begun=frozenset()).more
                    elif not calls:
                        names = names.new
                    names = names.plainly(plainly)
            return await _complete(
                hass,
                folder,
                mark,
                voice,
                names,
                calls=calls,
                part=Part.SECOND
                if talks is not None
                else Part.GROWS
                if by_itself
                else Part.TODAY,
                talks=talks,
                purse=purse or await async_purse(hass, voice, mark.recipe.model),
                why=None if by_itself else Why.TAP,
                go_on=go_on,
                step=step,
            )
        except (ServiceValidationError, PausedError):
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err


@asynccontextmanager
async def changing(hass: HomeAssistant, pack: str) -> AsyncIterator[tuple[Path, Mark]]:
    """The folder and what a recorded pack keeps, for whoever changes something in it:
    nobody records meanwhile."""
    async with alone(hass, pack, brief=True):
        folder = packs_folder(hass) / pack
        home = await async_home(hass)
        mark = None
        if valid_pack(pack):
            mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None:
            raise _recorded_pack(printable(pack))
        try:
            yield folder, mark
        except OSError as err:
            raise failed(pack, err) from err


async def async_forget(hass: HomeAssistant, pack: str, stay: Stay | None) -> None:
    """Remove the names of players who are gone from a pack whose engine says no names, so
    those that it has are somebody's own."""
    try:
        async with changing(hass, pack) as (folder, mark):
            if await _forget(hass, folder, mark, (), stay) is not mark:
                async_dispatcher_send(hass, PACK_CHANGED, pack)
    except HomeAssistantError as err:
        _LOGGER.debug("The voice pack %s keeps its names: %s", pack, err)


async def async_agree(hass: HomeAssistant, pack: str) -> None:
    """Somebody has said yes to what a pack costs by now: what it lacks may come again
    without a tap."""
    try:
        async with changing(hass, pack) as (folder, mark):
            await hass.async_add_executor_job(
                remember, folder, replace(mark, dearer=False)
            )
    except HomeAssistantError as err:
        _LOGGER.debug("The voice pack %s waits for a tap: %s", pack, err)


async def _forget(
    hass: HomeAssistant,
    folder: Path,
    mark: Mark,
    said: Iterable[str],
    stay: Stay | None,
) -> Mark:
    """Remove the names of players who are gone from a pack, other than those that are `said`
    now. What somebody has said themselves of one is put away, also where the bot may have the
    same name, and is there again with the player."""
    if stay is None:
        return mark
    named = mark.names or {}
    here = {name.strip().lower() for name in (*said, *stay.names)}
    gone = [file for key, file in named.items() if not is_of(key, here)]
    if away := mark.people - {name.strip().lower() for name in stay.people}:
        mark = await hass.async_add_executor_job(put_away, folder, mark, away)
    begun = frozenset(key for key in mark.begun if is_of(key, here))
    if gone or away or begun != mark.begun:
        kept = {key: file for key, file in named.items() if is_of(key, here)}
        spoken = {
            file: sound for file, sound in mark.spoken.items() if file not in gone
        }
        recorded = await _recorded_names(hass, folder, mark, gone)
        mark = replace(mark, names=mark.names and kept, spoken=spoken, begun=begun)
        await hass.async_add_executor_job(remember, folder, mark, recorded)
    return await hass.async_add_executor_job(
        bring_back_names, folder, mark, stay.people
    )


async def _recorded_names(
    hass: HomeAssistant, folder: Path, mark: Mark, files: Iterable[str] | None
) -> set[str]:
    """Which files of names, all of them with None, the recording has made: one that somebody
    has spoken themselves is no longer that of it."""
    names = set((mark.names or {}).values() if files is None else files)
    known = {file: mark.spoken[file] for file in names if file in mark.spoken}
    return names - await hass.async_add_executor_job(own_files, folder, known, known)


async def async_remember_day(
    hass: HomeAssistant, pack: str, voice: Voice, recipe: Recipe
) -> None:
    """Keep the last day of a voice with its pack, for as long as anybody tells it: once the
    voice is gone, nobody may."""
    await async_ask_voices(hass, voice.engine)
    await async_look_after(hass, voice.engine, voice.voice)
    if last_day(hass, voice, recipe.until) == recipe.until:
        return
    async with _lock(hass):
        folder, home = packs_folder(hass) / pack, await async_home(hass)
        mark = await hass.async_add_executor_job(read_mark, folder, home)
        if mark is None or mark.voice is None:
            return
        until = last_day(hass, mark.voice, mark.recipe.until)
        mark = replace(mark, recipe=replace(mark.recipe, until=until))
        try:
            await hass.async_add_executor_job(remember, folder, mark)
        except OSError as err:
            _LOGGER.debug("The voice pack %s keeps nothing: %s", pack, err)


async def async_ask_voice(
    hass: HomeAssistant, pack: str, voice: Voice, recipe: Recipe
) -> None:
    """Hear from the provider of a pack whether it still refuses the voice, for somebody who
    taps."""
    require_engine(hass, voice.engine)
    require_same(hass, voice.engine, recipe)
    purse = await async_purse(hass, voice, recipe.model)
    try:
        await _ask_once(hass, purse, voice, recipe, Why.TAP)
    except (ServiceValidationError, PausedError):
        raise
    except HomeAssistantError as err:
        raise failed(pack, err) from err


async def _ask_once(
    hass: HomeAssistant, purse: Purse | None, voice: Voice, recipe: Recipe, why: Why
) -> None:
    """Have a refused voice say the shortest word there is, which nobody hears: a question
    that fails counts as well."""
    await async_say(hass, purse, voice, recipe, Way(), "1", why)


def _take_out(folder: Path, files: Iterable[str]) -> None:
    """Remove sounds of which nobody knows whether a recording has made them, so a copy of
    each stays; runs in the executor."""
    for path in [path for file in files for path in files_of(folder, file)]:
        put_aside(folder, path)
        path.unlink()


def _outdated(sound: Sound | None) -> Sound:
    """What a recipe keeps of a sound that is about to be said anew, so that a power
    failure leaves nothing that it doesn't know. Its file still tells whether it is
    somebody's own. A dialogue stays as it is until it is said anew: whoever goes back to
    the voice that has said it pays nothing."""
    if sound and sound.by is not None:
        return sound
    return Sound("", None, sound.audio if sound else None)


async def _complete(
    hass: HomeAssistant,
    folder: Path,
    mark: Mark,
    voice: Voice,
    names: Names | None,
    *,
    calls: bool,
    part: Part = Part.TODAY,
    talks: Collection[str] | None = None,
    purse: Purse | None = None,
    why: Why | None = Why.TAP,
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
    before: Mark | None = None,
    spared: Collection[str] = (),
) -> int:
    """Record the names given and, with `calls`, what the pack lacks other than what is
    `spared`, each name once before that and its other tones after it, as far as the limit of
    an engine that may cost reaches. Without a reason `why`, it comes by itself. A pack that
    came with its sounds keeps every one of them, as does one that only gets its dialogues,
    of those no more than `talks`.
    Any is as it was `before` until its first new sound where that one speaks in another
    voice, and goes on so where the voice turns out to be gone."""
    kept = mark
    lacking: list[Call] = []
    unsure: set[str] = set()
    home = mark.home or await async_home(hass)
    found = await hass.async_add_executor_job(pack_sounds, folder, home)
    files = recorded_files(found or {})
    if calls:
        recipe = await async_known(hass, voice, mark)
        sounds = {
            file: sound
            for file, sound in (recipe.sounds or {}).items()
            if file in files
        }
        wanted = await _wanted(hass, voice, recipe, mark, spared=spared, part=part)
        if talks is not None:
            wanted = [call for call in wanted if call.file in talks]
        # What a pack from elsewhere has already is as good as the words of today.
        if mark.adopted:
            wanted = [call for call in wanted if call.file not in files]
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
        about = {
            call.file: _outdated(sounds.get(call.file))
            for call in lacking
            if call.by is None
        }
        mark = replace(mark, recipe=replace(recipe, sounds={**sounds, **about}))
    if names is not None:
        names, mark = await _not_own(hass, folder, mark, names)
        known = {file for file, sound in mark.spoken.items() if sound.audio}
        unsure |= set(names.files.values()) - known
        # The names first, then their files: a file that nobody knows of would stay
        # behind its player.
        mark = replace(mark, names={**(mark.names or {}), **names.files})
        # Whatever breaks off then, such as for the next guest, goes on without a tap.
        more = names.new.says.keys() - names.first.says.keys()
        begun = frozenset() if why else mark.begun | more
        soon = names.files.values()
        spoken = {
            file: sound
            for file, sound in mark.spoken.items()
            if sound.audio != NOTHING or file not in soon
        }
        for key, file in names.files.items():
            if file in spoken and mark.is_from_before(file):
                # From now on it is one of this model that has to be said otherwise.
                tone = names.tone_mark(key)
                spoken[file] = replace(spoken[file], say=tone, by=None)
        mark = replace(mark, begun=begun, spoken=spoken)
    if why and calls and part is Part.TODAY:
        # Whoever taps has said yes to the price of now.
        mark = replace(mark, dearer=False)
    recipe = mark.recipe
    new = names.around(lacking) if names else lacking
    # What has no file yet. One that is there before its turn comes is somebody's own.
    waits = {call.file for call in new} - files
    unsure |= waits
    if new:
        require_engine(hass, voice.engine)
        require_same(hass, voice.engine, recipe)
    earlier = before if before and before.voice != voice else None
    if mark != (before or kept) and earlier is None:
        await hass.async_add_executor_job(remember, folder, mark)
    leave = await _recorded_names(hass, folder, earlier, None) if earlier else set()
    # Whether the pack is still the one of before.
    stays = earlier is not None
    sounds, spoken = dict(recipe.sounds or {}), dict(mark.spoken)
    spoke = {call.file for call in new} - {call.file for call in lacking}
    unknown = {call.file for call in names.new.calls} if names else set()
    # In a game, whoever is new is called as soon as may be, and in the right tone.
    waited = {call.file for call in names.first.calls} if names and why else unknown

    def reason(call: Call) -> Why:
        return why or (Why.NAME if call.file in unknown else Why.GROWS)

    performer = Performer(hass, voice, recipe, purse, reason)
    recorded, total = 0, len(new)
    if purse and new:
        words = [recipe.way(call.mood).tagged(call.text) for call in new]
        total = await purse.async_reach(zip(words, map(reason, new), strict=True))

    async def keep(gone: Collection[str] = ()) -> None:
        recipe = performer.recipe
        if calls:
            recipe = replace(recipe, sounds=dict(sounds))
        says = names.files.items() if names else ()
        begun = mark.begun - {key for key, file in says if file not in waits}
        now = replace(mark, recipe=recipe, spoken=dict(spoken), begun=begun)
        await hass.async_add_executor_job(remember, folder, now, gone)

    @callback
    def tell() -> None:
        # Whoever records the dialogues, a few at a time, tells of all of them together.
        if part is not Part.SECOND:
            async_dispatcher_send(hass, PACK_CHANGED, folder.name)

    try:
        if new and why is Why.ACTION and await async_refusal(hass, voice, recipe):
            # An automation may call every day, so it asks for no whole sentence in vain.
            await _ask_once(hass, purse, voice, recipe, why)
        async for call, sound in async_record(hass, folder, performer, new, unsure):
            recorded += 1
            waits.discard(call.file)
            if step is not None:
                step(recorded, max(recorded, total))
            if stays:
                for file in leave:
                    spoken.pop(file, None)
            (spoken if call.file in spoke else sounds)[call.file] = sound
            if stays:
                stays = False
                await keep(leave - {call.file})
            elif purse or recorded % SAVE == 0:
                # What somebody has paid for, nobody forgets, whatever happens next.
                await keep()
            if call.file in waited or recorded % SAVE == 0:
                # Somebody may wait for this name.
                tell()
            if go_on is not None and not go_on():
                return recorded
        # What the pack says no more, such as the takes of one that is plain now. A saying
        # stays while nobody wants to hear it, or while a board is away: whoever wants it
        # again doesn't wait for it, nor pay for it twice.
        whole = calls and part is not Part.SECOND
        clears = whole and not mark.adopted
        says = (
            await _wanted(hass, voice, recipe, mark, part=Part.EVERY) if clears else []
        )
        no_more = sounds.keys() - {call.file for call in says} if clears else ()
        # A dialogue stays in any case, also one of a later release.
        if gone := {file for file in no_more if sounds[file].by is None}:
            own = await hass.async_add_executor_job(own_files, folder, sounds, gone)
            for file in gone:
                del sounds[file]
            await keep(gone - own)
        now = replace(mark, recipe=performer.recipe, spoken=spoken)
        if whole and (old := old_tones(now)):
            leave = await _recorded_names(hass, folder, now, old.values())
            names_left = {
                key: file
                for key, file in (now.names or {}).items()
                if file not in leave
            }
            mark = replace(mark, names=names_left)
            unsure = {file for file in leave if spoken[file].audio is None}
            await hass.async_add_executor_job(_take_out, folder, unsure)
            for file in old.values():
                # Somebody's own is heard on by its name, as one without a tone.
                spoken[file] = replace(spoken[file], say=spoken[file].say[:-1])
            for file in leave:
                del spoken[file]
            await keep(leave - unsure)
    except PausedError as err:
        if why and isinstance(err, DearerError):
            mark = replace(mark, dearer=True)
        allowed = await purse.async_allowance() if why and purse else None
        ends = allowed and _is_gone(hass, voice, recipe, allowed.until)
        if ends and (sooner := err.in_time()):
            raise sooner from err
        # What somebody has tapped goes on without them, where they have said yes to that,
        # other than the dialogues, which never come without a tap.
        grows = allowed and allowed.grows and part is Part.TODAY
        if grows and mark.names is not None:
            raise err.by_itself() from err
        raise
    except VoiceRefusedError:
        if before and not recorded:
            # Else it would lack for good whatever was asked of the voice this time.
            await hass.async_add_executor_job(remember, folder, before)
            stays = True
        raise
    finally:
        if new and not stays:
            # What has no sound yet is none of the pack's: a file that somebody puts there
            # before the next recording is their own, whatever its format.
            for file in waits:
                sounds.pop(file, None)
            if names:
                spoken |= {
                    file: Sound(names.tone_mark(key), None, NOTHING)
                    for key, file in names.files.items()
                    if file in waits
                }
            await keep()
            tell()
    return recorded


@callback
def _is_gone(hass: HomeAssistant, voice: Voice, recipe: Recipe, turns: float) -> bool:
    """Whether a voice that still speaks is switched off by the time at which the month of its
    limit turns."""
    day = day_to_tell(hass, voice, recipe.until)
    return day is not None and not is_over(day) and over_at(day) <= turns


async def _not_own(
    hass: HomeAssistant, folder: Path, mark: Mark, names: Names
) -> tuple[Names, Mark]:
    """The names without those for which somebody has put a file of their own there, which
    are none of the recording from then on."""
    known = {file: mark.spoken.get(file, Sound("")) for file in names.files.values()}
    own = await hass.async_add_executor_job(own_files, folder, known, known)
    if not own:
        return names, mark
    ours = {key: file for key, file in (mark.names or {}).items() if file not in own}
    spoken = {file: sound for file, sound in mark.spoken.items() if file not in own}
    left = names.but({key for key, file in names.files.items() if file in own})
    return left, replace(mark, names=ours, spoken=spoken)


async def _ours(hass: HomeAssistant, folder: Path, mark: Mark) -> Mark:
    """What a pack keeps, without the names in whose place somebody has put a file of their
    own since."""
    own = await hass.async_add_executor_job(own_names, folder, mark)
    if not own:
        return mark
    names = {key: file for key, file in (mark.names or {}).items() if key not in own}
    return replace(mark, names=names)


def require_same(hass: HomeAssistant, engine: str, recipe: Recipe) -> None:
    """Refuse an engine that took the name of the one that somebody chose for a pack: it
    is another voice, may be on the internet, and nobody has chosen it for the names."""
    if recipe.platform and platform_of(hass, engine) != recipe.platform:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="voice_pack_other_engine",
            translation_placeholders={"engine": engine},
        )
