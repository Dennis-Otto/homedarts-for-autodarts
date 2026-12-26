"""Records voice packs with a text-to-speech engine of Home Assistant.

The action records a complete pack beside the one before and puts it in its place at the
end. The settings record into the pack itself, the most useful calls first, so that it
speaks from the first minute on. When something stops them, such as an engine that ends or
Home Assistant that starts anew, whatever is there stays, and the recording goes on from
there later: a pack always knows what it lacks.
"""

from __future__ import annotations

import asyncio
import shutil
from collections.abc import AsyncIterator, Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.core_config import Config
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .calls import phrases, speaks
from .const import DOMAIN
from .elevenlabs import SETTINGS, OutOfCreditsError
from .engines import (
    Speak,
    acts,
    platform_of,
    printable,
    require_engine,
    speaker,
    voice_ways,
)
from .export import ExportFolderError, export_folder
from .moods import EXPRESSIVE, Feeling, felt
from .pack_calls import CALLS, NAME_MOOD, Call, pack_calls, pack_words
from .pack_files import (
    Budget,
    Mark,
    Recipe,
    Sound,
    Voice,
    keep_sound,
    name_files,
    pack_sounds,
    read_mark,
    recorded_files,
    remember,
)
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
# What a sound says that has to be said anew.
_OUTDATED = Sound("")


class RecordedPackError(Exception):
    """A pack of that name exists and was not generated."""


class PausedError(HomeAssistantError):
    """A recording that is over for now, as its engine has said what it may this month:
    what is there stays, and the rest comes later."""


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


async def async_calls(hass: HomeAssistant, voice: Voice, recipe: Recipe) -> list[Call]:
    """What a pack with this recipe says, the most useful first, in the words of the
    caller in the language of the voice, such as German for de-CH."""
    language = speaks(voice.language)
    return pack_calls(
        await phrases(hass, language),
        language,
        recipe.feeling or Feeling.LIVELY,
        acts=acts(recipe.platform, recipe.ways),
    )


async def _recipe(hass: HomeAssistant, voice: Voice, mark: Mark) -> Recipe:
    """The recipe of a pack; one of an earlier release gets the moods of its voice, and
    keeps the sounds that say the same as today."""
    recipe = mark.recipe
    if recipe.feeling is not None:
        return recipe
    known = recipe.sounds
    if known is None:
        # A pack from before 2.20 was given the words of the screen.
        say = await phrases(hass, voice.language)
        known = {file: Sound(text) for file, text in pack_words(say).items()}
    return replace(new_recipe(hass, voice), sounds=known)


async def async_lacking(
    hass: HomeAssistant, voice: Voice, mark: Mark, files: Iterable[str]
) -> list[Call]:
    """The calls that a recorded pack lacks, or says with other words or in another mood
    than today."""
    recipe = await _recipe(hass, voice, mark)
    return recipe.lacks(await async_calls(hass, voice, recipe), files)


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
    """Put the recorded pack in place of the one before; runs in the executor."""
    target = staging.parent / pack
    # Checked again: a pack may have been copied there while the engine spoke.
    _keep_recorded(target, home)
    remember(staging, mark)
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
    asked = _asked(hass, voice, recipe, calls)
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
        async for _ in _record(hass, staging, asked, None):
            pass
        sounds = {call.file: Sound(call.text, call.mood) for call in calls}
        mark = Mark(voice, None, home, replace(recipe, sounds=sounds))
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


def _asked(
    hass: HomeAssistant, voice: Voice, recipe: Recipe, calls: Iterable[Call]
) -> dict[str, Speak]:
    """What says each sound, by its file."""
    return {
        call.file: speaker(hass, voice, recipe, call.text, call.mood) for call in calls
    }


def price(recipe: Recipe, calls: Iterable[Call]) -> int:
    """How many characters an engine is given for some calls: what it is paid for, the
    tags of the moods included."""
    return sum(len(recipe.way(call.mood).tagged(call.text)) for call in calls)


async def _record(
    hass: HomeAssistant,
    folder: Path,
    asked: dict[str, Speak],
    step: Step | None,
) -> AsyncIterator[str]:
    """Record sounds into the folder of a pack, and tell of each one that is there."""
    for done, (file, speak) in enumerate(asked.items(), start=1):
        suffix, audio = await speak()
        await hass.async_add_executor_job(keep_sound, folder, file, suffix, audio)
        if step is not None:
            step(done, len(asked))
        yield file


def _begin(config: Config, folder: Path, mark: Mark, home: str) -> bool:
    """The folder of a pack to record into, and whether it is a new one; runs in the
    executor."""
    export_folder(config, str(folder.parent)).mkdir(parents=True, exist_ok=True)
    _keep_recorded(folder, home)
    new = not folder.exists()
    folder.mkdir(exist_ok=True)
    remember(folder, mark)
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
    budget: Budget | None = None,
    step: Step | None = None,
) -> int:
    """Record a voice into a pack, and return the number of new sounds: into a new one, or
    into one of the same voice, which then gets what it lacks and what it says otherwise
    than asked now, or, `anew`, every call once more. With a budget, what it has said this
    month counts on."""
    async with _lock(hass):
        folder = packs_folder(hass) / pack
        require_engine(hass, voice.engine)
        calls = await async_calls(hass, voice, recipe)
        # Refused before there is a folder.
        _asked(hass, voice, recipe, calls[:1])
        home = await async_home(hass)
        try:
            before = await hass.async_add_executor_job(read_mark, folder, home)
            sounds = (
                await hass.async_add_executor_job(pack_sounds, folder, home)
            ) or {}
            old = before.recipe if before else recipe
            known = old.sounds or {}
            outdated = old.lacks(calls, recorded_files(sounds), recipe)
            for call in calls if anew else outdated:
                known = {**known, call.file: _OUTDATED}
            names = Names.of(players)
            files = {**((before and before.names) or {}), **names.files}
            if not anew and recipe.asks_like(old):
                # Whoever pays for a name gets it once.
                names = names.without(sounds)
            if budget and before and (spent := before.budget):
                budget = replace(budget, month=spent.month, spent=spent.spent)
            mark = Mark(voice, files, home, replace(recipe, sounds=known), budget)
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
                hass, folder, mark, voice, names, calls=True, go_on=None, step=step
            )
        except PausedError:
            raise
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
    go_on: Callable[[], bool] | None = None,
    step: Step | None = None,
) -> int:
    """Record what a recorded pack lacks, in its own voice, and return the number of
    new sounds: the names of the players and, with `calls`, the calls that came with
    a later release or have other words since, as long as `go_on` says so. The names of
    others go, except those that `stay`, all of them with None. Only the files of names
    that the pack itself recorded are ever removed, and a pack that somebody copied there
    stays as it is. One without names, such as that of the action, stays without: nobody
    has chosen its engine for them."""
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
            new = None if mark.names is None else Names.of(players).without(sounds)
            return await _complete(
                hass, folder, mark, voice, new, calls=calls, go_on=go_on, step=step
            )
        except (ServiceValidationError, PausedError):
            raise
        except (HomeAssistantError, OSError, ValueError) as err:
            raise failed(pack, err) from err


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
    left = replace(mark, names=kept)
    await hass.async_add_executor_job(remember, folder, left, gone)
    return left


async def _complete(
    hass: HomeAssistant,
    folder: Path,
    mark: Mark,
    voice: Voice,
    names: Names | None,
    *,
    calls: bool,
    go_on: Callable[[], bool] | None,
    step: Step | None,
) -> int:
    """Record the names given and, with `calls`, what the pack lacks, the names first."""
    kept = mark
    lacking: dict[str, Call] = {}
    if calls:
        if mark.recipe.feeling is None:
            # What its engine knows of the moods goes into the recipe for good.
            require_engine(hass, voice.engine)
        home = mark.home or await async_home(hass)
        found = await hass.async_add_executor_job(pack_sounds, folder, home)
        files = recorded_files(found or {})
        recipe = await _recipe(hass, voice, mark)
        said = {
            file: sound
            for file, sound in (recipe.sounds or {}).items()
            if file in files
        }
        recipe = replace(recipe, sounds=said)
        mark = replace(mark, recipe=recipe)
        wanted = await async_calls(hass, voice, recipe)
        lacking = {call.file: call for call in recipe.lacks(wanted, files)}
    if names is not None:
        # The names first, then their files: a file that nobody knows of would stay
        # behind its player.
        mark = replace(mark, names={**(mark.names or {}), **names.files})
    recipe = mark.recipe
    new = [*(names.calls(recipe.feeling) if names else ()), *lacking.values()]
    asked: dict[str, Speak] = {}
    if new:
        require_engine(hass, voice.engine)
        asked = _asked(hass, voice, recipe, new)
    if mark != kept:
        await hass.async_add_executor_job(remember, folder, mark)
    recorded = 0
    sounds = dict(recipe.sounds or {})
    budget = mark.budget and mark.budget.in_month(dt_util.now().strftime("%Y-%m"))
    left = [budget]
    # Only what the budget of the month reaches for.
    for call in new:
        after = left[-1] and left[-1].pays(recipe.way(call.mood).tagged(call.text))
        if budget and not after:
            break
        left.append(after)
    within = dict(list(asked.items())[: len(left) - 1]) if budget else asked

    async def keep() -> None:
        now = replace(
            mark,
            recipe=replace(recipe, sounds=dict(sounds)),
            budget=left[recorded] if budget else None,
        )
        await hass.async_add_executor_job(remember, folder, now)
        async_dispatcher_send(hass, PACK_CHANGED, folder.name)

    try:
        async for file in _record(hass, folder, within, step):
            recorded += 1
            if call := lacking.get(file):
                sounds[file] = Sound(call.text, call.mood)
                if recorded % SAVE == 0:
                    await keep()
            else:
                # Somebody may wait for this name.
                async_dispatcher_send(hass, PACK_CHANGED, folder.name)
            if go_on is not None and not go_on():
                return recorded
        if budget and len(within) < len(asked):
            raise PausedError(
                translation_domain=DOMAIN,
                translation_key="voice_pack_limit",
                translation_placeholders={"limit": str(budget.limit)},
            )
    except OutOfCreditsError as err:
        raise PausedError(
            translation_domain=DOMAIN, translation_key="voice_pack_no_credits"
        ) from err
    finally:
        if lacking or budget:
            await keep()
    return recorded
